import secrets
from datetime import datetime, timezone

from fastapi import (
    APIRouter,
    Depends,
    HTTPException,
    Request,
)
from fastapi.responses import JSONResponse, RedirectResponse
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.config import settings
from app.features.auth.models import User
from app.features.google_integration.encryption import encrypt_token
from app.features.google_integration.models import GoogleIntegration
from app.features.google_integration.oauth_client import (
    GOOGLE_SHEETS_SCOPE,
    create_google_authorization_url,
    exchange_google_authorization_code,
)
from app.features.google_integration.oauth_transaction_service import (
    create_oauth_transaction,
    consume_oauth_transaction,
)
from app.infrastructure.database.session import get_db
from app.shared.enums.roles import UserRole
from app.shared.security.authorization import require_roles


router = APIRouter(
    prefix="/integrations/google",
    tags=["Google Integration"],
)

GOOGLE_STATE_COOKIE = "google_oauth_state"
OAUTH_TRANSACTION_MAX_AGE = 600


def oauth_error_response(status_code: int, detail: str):
    response = JSONResponse(
        status_code=status_code,
        content={"detail": detail},
    )

    response.delete_cookie(
        key=GOOGLE_STATE_COOKIE,
        path="/integrations/google/callback",
    )

    return response


@router.get("/connect")
async def connect_google(
    db: Session = Depends(get_db),
    current_user: User = Depends(
        require_roles(UserRole.ADMIN)
    ),
):
    try:
        # 1. Create and store the OAuth transaction.
        transaction, state, code_verifier, nonce = (
            create_oauth_transaction(
                db=db,
                admin_user_id=current_user.id,
            )
        )

        # 2. Generate Google's authorization URL.
        authorization_url = (
            await create_google_authorization_url(
                state=state,
                code_verifier=code_verifier,
                nonce=nonce,
            )
        )

        # 3. Persist the transaction before redirecting.
        db.commit()

    except Exception as exc:
        db.rollback()

        raise HTTPException(
            status_code=500,
            detail="Unable to initiate Google authorization.",
        ) from exc

    # 4. Redirect the browser to Google.
    response = RedirectResponse(
        url=authorization_url,
        status_code=302,
    )

    # 5. Bind the callback to the initiating browser.
    response.set_cookie(
        key=GOOGLE_STATE_COOKIE,
        value=state,
        max_age=OAUTH_TRANSACTION_MAX_AGE,
        httponly=True,
        secure=settings.environment.lower()
        not in {"development", "local"},
        samesite="lax",
        path="/integrations/google/callback",
    )

    return response


@router.get("/callback")
async def google_callback(
    request: Request,
    code: str | None = None,
    state: str | None = None,
    error: str | None = None,
    db: Session = Depends(get_db),
):
    # Step 1: Read the state cookie.
    cookie_state = request.cookies.get(GOOGLE_STATE_COOKIE)

    if error:
        return oauth_error_response(
            400,
            "Google authorization was not completed.",
        )

    if not code or not state or not cookie_state:
        return oauth_error_response(
            400,
            "Invalid Google authorization response.",
        )

    # Step 2: Verify that this browser initiated the request.
    if not secrets.compare_digest(state, cookie_state):
        return oauth_error_response(
            400,
            "Invalid Google authorization response.",
        )

    # Step 3: Validate and consume the OAuth transaction.
    try:
        transaction, code_verifier = consume_oauth_transaction(
            db=db,
            state=state,
        )

        admin_user_id = transaction.initiated_by

        # Commit consumption before contacting Google.
        db.commit()

    except ValueError:
        db.rollback()

        return oauth_error_response(
            400,
            "Google authorization request is invalid or expired.",
        )

    except Exception:
        db.rollback()

        return oauth_error_response(
            500,
            "Unable to validate Google authorization.",
        )

    # Step 4: Verify that the initiating administrator
    # is still active and authorized.
    admin_user = db.get(User, admin_user_id)

    if (
        admin_user is None
        or not admin_user.is_active
        or admin_user.role != UserRole.ADMIN
    ):
        return oauth_error_response(
            403,
            "The initiating administrator is no longer authorized.",
        )

    # Step 5: Exchange Google's authorization code for tokens.
    try:
        token = await exchange_google_authorization_code(
            code=code,
            code_verifier=code_verifier,
        )

    except Exception:
        return oauth_error_response(
            502,
            "Unable to exchange Google authorization code.",
        )

    access_token = token.get("access_token")
    refresh_token = token.get("refresh_token")
    expires_at = token.get("expires_at")

    if not access_token or not expires_at:
        return oauth_error_response(
            502,
            "Google returned an incomplete token response.",
        )

    # Step 6: Verify the required Google Sheets permission.
    raw_scopes = token.get("scope") or ""

    granted_scopes = (
        raw_scopes.split()
        if isinstance(raw_scopes, str)
        else list(raw_scopes)
    )

    if GOOGLE_SHEETS_SCOPE not in granted_scopes:
        return oauth_error_response(
            403,
            "Google did not grant the required Sheets read-only permission.",
        )

    # Step 7: Find an existing Google integration.
    integration = db.scalar(
        select(GoogleIntegration).where(
            GoogleIntegration.provider == "google_sheets"
        )
    )

    # A first-time connection must receive a refresh token.
    if not refresh_token and integration is None:
        return oauth_error_response(
            502,
            "Google did not provide a refresh token.",
        )

    # Step 8: Encrypt tokens and persist the integration.
    try:
        integration_data = {
            "access_token_encrypted": encrypt_token(access_token),
            "token_expires_at": datetime.fromtimestamp(
                float(expires_at),
                tz=timezone.utc,
            ),
            "scopes": granted_scopes,
            "connected_by": admin_user_id,
        }

        # Preserve the previous refresh token if Google
        # does not issue a replacement during reconnection.
        if refresh_token:
            integration_data["refresh_token_encrypted"] = (
                encrypt_token(refresh_token)
            )

        if integration is None:
            integration = GoogleIntegration(
                provider="google_sheets",
                **integration_data,
            )
            db.add(integration)

        else:
            for field, value in integration_data.items():
                setattr(integration, field, value)

        db.commit()

    except Exception:
        db.rollback()

        return oauth_error_response(
            500,
            "Unable to save Google integration.",
        )

    # Step 9: Confirm success and remove the temporary cookie.
    response = JSONResponse(
        content={
            "status": "connected",
            "provider": "google_sheets",
            "message": "Google Sheets authorization completed.",
        }
    )

    response.delete_cookie(
        key=GOOGLE_STATE_COOKIE,
        path="/integrations/google/callback",
    )

    return response

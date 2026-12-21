import asyncio
import secrets
from datetime import datetime, timezone

from fastapi import (
    APIRouter,
    Depends,
    HTTPException,
    Request,
)
from fastapi import HTTPException
from app.core.config import settings

from app.features.google_integration.mcp_client import (
    call_google_sheets_mcp_tool,
)

from fastapi.responses import JSONResponse, RedirectResponse
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.config import settings
from app.features.auth.models import User
from app.features.google_integration.encryption import encrypt_token
from app.features.google_integration.id_token_verifier import (
    verify_google_id_token,
)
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
from app.features.google_integration.mcp_client import (
    list_google_sheets_mcp_tools,
)

import logging

logger = logging.getLogger(__name__)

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
        transaction, state, code_verifier, nonce = (
            create_oauth_transaction(
                db=db,
                admin_user_id=current_user.id,
            )
        )

        authorization_url = (
            await create_google_authorization_url(
                state=state,
                code_verifier=code_verifier,
                nonce=nonce,
            )
        )

        db.commit()

    except Exception as exc:
        db.rollback()

        raise HTTPException(
            status_code=500,
            detail="Unable to initiate Google authorization.",
        ) from exc

    response = JSONResponse(
        content={
            "status": "authorization_required",
            "authorization_url": authorization_url,
            "message": "Open the authorization URL to connect Google Sheets.",
        }
    )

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
    
    print("DEBUG - OAuth callback diagnostics:")
    print("Has authorization code:", bool(code))
    print("Has returned state:", bool(state))
    print("Has state cookie:", bool(cookie_state))

    if state and cookie_state:
        print(
            "State matches cookie:",
            secrets.compare_digest(state, cookie_state),
        )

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
        nonce_hash = transaction.nonce_hash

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
    encoded_id_token = token.get("id_token")

    if not access_token or not expires_at:
        return oauth_error_response(
            502,
            "Google returned an incomplete token response.",
        )

    # Step 6: Verify Google's ID token and OAuth nonce.
    if not encoded_id_token or not nonce_hash:
        return oauth_error_response(
            502,
            "Google did not provide the required identity information.",
        )

    try:
        google_claims = await asyncio.to_thread(
            verify_google_id_token,
            encoded_id_token,
            nonce_hash,
        )

        google_account_id = google_claims["sub"]

    except Exception:
        return oauth_error_response(
            401,
            "Google account identity verification failed.",
        )

    # Step 7: Verify the required Google Sheets permission.
    raw_scopes = token.get("scope") or ""
    print("DEBUG - Google returned scopes:", repr(raw_scopes))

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

    # Step 8: Find the existing Google integration.
    integration = db.scalar(
        select(GoogleIntegration).where(
            GoogleIntegration.provider == "google_sheets"
        )
    )

    # A refresh token must be available for a first-time
    # connection or when connecting a different Google account.
    if integration is None:
        if not refresh_token:
            return oauth_error_response(
                502,
                "Google did not provide a refresh token.",
            )

    else:
        existing_account_id = integration.google_account_id

        if existing_account_id != google_account_id and not refresh_token:
            return oauth_error_response(
                409,
                "Google did not provide a refresh token for the new account. "
                "The existing integration was not changed.",
            )

    # Step 9: Encrypt tokens and persist the integration.
    try:
        integration_data = {
            "google_account_id": google_account_id,
            "access_token_encrypted": encrypt_token(access_token),
            "token_expires_at": datetime.fromtimestamp(
                float(expires_at),
                tz=timezone.utc,
            ),
            "scopes": granted_scopes,
            "connected_by": admin_user_id,
        }

        # Save a newly issued refresh token.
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

    # Step 10: Confirm success and remove the temporary cookie.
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





#tell about mcp connection status
@router.get("/status")
async def google_integration_status(
    db: Session = Depends(get_db),
    current_user: User = Depends(
        require_roles(UserRole.ADMIN)
    ),
):
    # Step 1: Find the Google integration.
    integration = db.scalar(
        select(GoogleIntegration).where(
            GoogleIntegration.provider == "google_sheets"
        )
    )

    # Step 2: Handle the disconnected state.
    if integration is None:
        return {
            "connected": False,
            "provider": "google_sheets",
            "message": "Google Sheets is not connected.",
        }

    # Step 3: Return safe integration information.
    return {
        "connected": True,
        "provider": integration.provider,
        "google_account_id": integration.google_account_id,
        "token_expires_at": integration.token_expires_at,
        "scopes": integration.scopes,
    }
    


#disconnect google mcp endpoint
@router.delete("/disconnect")
async def disconnect_google(
    db: Session = Depends(get_db),
    current_user: User = Depends(
        require_roles(UserRole.ADMIN)
    ),
):
    # Find the existing Google integration.
    integration = db.scalar(
        select(GoogleIntegration).where(
            GoogleIntegration.provider == "google_sheets"
        )
    )

    if integration is None:
        return {
            "disconnected": False,
            "provider": "google_sheets",
            "message": "Google Sheets is already disconnected.",
        }

    try:
        db.delete(integration)
        db.commit()

    except Exception:
        db.rollback()

        raise HTTPException(
            status_code=500,
            detail="Unable to disconnect Google Sheets.",
        )

    return {
        "disconnected": True,
        "provider": "google_sheets",
        "message": "Google Sheets integration disconnected successfully.",
    }
    
    
   
@router.get("/mcp/tools")
async def inspect_google_sheets_mcp_tools(
    db: Session = Depends(get_db),
    current_user: User = Depends(
        require_roles(UserRole.ADMIN)
    ),
):
    try:
        tools_result = await list_google_sheets_mcp_tools(db)

        return {
            "provider": "google_sheets",
            "tools": [
                {
                    "name": tool.name,
                    "description": tool.description,
                    "input_schema": tool.input_schema,
                }
                for tool in tools_result.tools
            ],
        }

    except Exception:
        logger.exception(
            "Google Sheets MCP tool discovery failed."
        )

        raise HTTPException(
            status_code=502,
            detail="Unable to retrieve Google Sheets MCP tools.",
        )






@router.get("/mcp/spreadsheet-info")
async def get_google_spreadsheet_info(
    db: Session = Depends(get_db),
    current_user: User = Depends(
        require_roles(UserRole.ADMIN)
    ),
):
    spreadsheet_id = settings.google_supplier_spreadsheet_id

    if not spreadsheet_id:
        raise HTTPException(
            status_code=500,
            detail="Google supplier spreadsheet ID is not configured.",
        )

    try:
        result = await call_google_sheets_mcp_tool(
            db=db,
            tool_name="get_spreadsheet",
            arguments={
                "spreadsheetId": spreadsheet_id,
                "includeGridData": False,
                "fields": [
                    "properties.title",
                    "sheets.properties.sheetId",
                    "sheets.properties.title",
                ],
            },
        )

        if result.is_error:
            raise HTTPException(
                status_code=502,
                detail="Google Sheets MCP returned an error.",
            )

        if result.structured_content is not None:
            return result.structured_content

        return {
            "content": [
                block.model_dump(mode="json")
                for block in result.content
            ]
        }

    except HTTPException:
        raise

    except Exception:
        raise HTTPException(
            status_code=502,
            detail="Unable to retrieve Google spreadsheet information.",
        )


#testing endpoint for get supplier rows
@router.get("/mcp/supplier-rows")
async def get_supplier_rows(
    db: Session = Depends(get_db),
    current_user: User = Depends(
        require_roles(UserRole.ADMIN)
    ),
):
    spreadsheet_id = settings.google_supplier_spreadsheet_id

    if not spreadsheet_id:
        raise HTTPException(
            status_code=500,
            detail="Google supplier spreadsheet ID is not configured.",
        )

    try:
        result = await call_google_sheets_mcp_tool(
            db=db,
            tool_name="get_values",
            arguments={
                "spreadsheetId": spreadsheet_id,
                "range": "Supplier_Products!A1:H",
            },
        )

        if result.is_error:
            raise HTTPException(
                status_code=502,
                detail="Google Sheets MCP returned an error.",
            )

        if result.structured_content is not None:
            return result.structured_content

        return {
            "content": [
                block.model_dump(mode="json")
                for block in result.content
            ]
        }

    except HTTPException:
        raise

    except Exception:
        raise HTTPException(
            status_code=502,
            detail="Unable to retrieve supplier records from Google Sheets.",
        )
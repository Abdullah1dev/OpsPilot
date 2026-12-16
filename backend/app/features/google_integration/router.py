from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import RedirectResponse
from sqlalchemy.orm import Session

from app.core.config import settings
from app.infrastructure.database.session import get_db
from app.features.auth.models import User
from app.features.google_integration.oauth_client import (
    create_google_authorization_url,
)
from app.features.google_integration.oauth_transaction_service import (
    create_oauth_transaction,
)
from app.shared.enums.roles import UserRole
from app.shared.security.authorization import require_roles


router = APIRouter(
    prefix="/integrations/google",
    tags=["Google Integration"],
)

GOOGLE_STATE_COOKIE = "google_oauth_state"
OAUTH_TRANSACTION_MAX_AGE = 600


@router.get("/connect")
async def connect_google(
    db: Session = Depends(get_db),
    current_user: User = Depends(
        require_roles(UserRole.ADMIN)
    ),
):
    try:
        # 1. Create and store the OAuth transaction.
        transaction, state, code_verifier = (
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

    # 5. Bind the callback to the browser that initiated it.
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

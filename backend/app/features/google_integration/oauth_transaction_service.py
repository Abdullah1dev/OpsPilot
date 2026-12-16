import hashlib
import secrets

from datetime import datetime, timedelta, timezone

from sqlalchemy.orm import Session

from app.features.google_integration.encryption import (
    encrypt_token,
)
from app.features.google_integration.models import (
    GoogleOAuthTransaction,
)


OAUTH_TRANSACTION_EXPIRY_MINUTES = 10


def generate_oauth_state() -> str:
    return secrets.token_urlsafe(32)


def generate_code_verifier() -> str:
    return secrets.token_urlsafe(64)


def hash_oauth_state(state: str) -> str:
    return hashlib.sha256(
        state.encode("utf-8")
    ).hexdigest()


def create_oauth_transaction(
    db: Session,
    admin_user_id: int,
) -> tuple[GoogleOAuthTransaction, str, str]:
    state = generate_oauth_state()
    code_verifier = generate_code_verifier()

    transaction = GoogleOAuthTransaction(
        state_hash=hash_oauth_state(state),
        code_verifier_encrypted=encrypt_token(
            code_verifier
        ),
        initiated_by=admin_user_id,
        expires_at=(
            datetime.now(timezone.utc)
            + timedelta(
                minutes=OAUTH_TRANSACTION_EXPIRY_MINUTES
            )
        ),
    )

    db.add(transaction)
    db.flush()

    return transaction, state, code_verifier

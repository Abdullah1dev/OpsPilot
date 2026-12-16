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

from sqlalchemy import update
from app.features.google_integration.encryption import decrypt_token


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



def consume_oauth_transaction(
    db: Session,
    state: str,
) -> tuple[GoogleOAuthTransaction, str]:
    now = datetime.now(timezone.utc)

    statement = (
        update(GoogleOAuthTransaction)
        .where(
            GoogleOAuthTransaction.state_hash
            == hash_oauth_state(state),
            GoogleOAuthTransaction.expires_at > now,
            GoogleOAuthTransaction.consumed_at.is_(None),
        )
        .values(consumed_at=now)
        .returning(GoogleOAuthTransaction)
    )

    transaction = db.execute(
        statement
    ).scalar_one_or_none()

    if transaction is None:
        raise ValueError(
            "Invalid, expired, or already-used OAuth transaction."
        )

    code_verifier = decrypt_token(
        transaction.code_verifier_encrypted
    )

    return transaction, code_verifier

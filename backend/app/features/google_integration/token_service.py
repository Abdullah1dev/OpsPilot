from datetime import datetime, timedelta, timezone

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.features.google_integration.encryption import (
    decrypt_token,
    encrypt_token,
)
from app.features.google_integration.models import GoogleIntegration
from app.features.google_integration.oauth_client import (
    GOOGLE_TOKEN_URL,
    create_google_oauth_client,
)


TOKEN_EXPIRY_BUFFER_SECONDS = 60


async def get_valid_google_access_token(
    db: Session,
) -> str:

    # Step 1: Find the existing Google integration.
    integration = db.scalar(
        select(GoogleIntegration).where(
            GoogleIntegration.provider == "google_sheets"
        )
    )

    if integration is None:
        raise RuntimeError(
            "Google Sheets integration is not connected."
        )

    # Step 2: Check whether the current access token
    # is still valid, allowing a 60-second safety buffer.
    now = datetime.now(timezone.utc)

    if (
        integration.token_expires_at is not None
        and integration.token_expires_at
        > now + timedelta(
            seconds=TOKEN_EXPIRY_BUFFER_SECONDS
        )
    ):
        return decrypt_token(
            integration.access_token_encrypted
        )

    # Step 3: Retrieve the encrypted refresh token.
    if not integration.refresh_token_encrypted:
        raise RuntimeError(
            "Google refresh token is not available."
        )

    refresh_token = decrypt_token(
        integration.refresh_token_encrypted
    )

    # Step 4: Ask Google for a new access token.
    client = create_google_oauth_client()

    async with client:
        token = await client.refresh_token(
            GOOGLE_TOKEN_URL,
            refresh_token=refresh_token,
        )

    # Step 5: Validate Google's response.
    new_access_token = token.get("access_token")
    expires_at = token.get("expires_at")

    if not new_access_token or not expires_at:
        raise RuntimeError(
            "Google returned an incomplete refresh response."
        )

    # Step 6: Encrypt and update the new access token.
    try:
        integration.access_token_encrypted = encrypt_token(
            new_access_token
        )

        integration.token_expires_at = datetime.fromtimestamp(
            float(expires_at),
            tz=timezone.utc,
        )

        # Google may rotate the refresh token.
        # Replace the old one only if a new one is returned.
        new_refresh_token = token.get("refresh_token")

        if new_refresh_token:
            integration.refresh_token_encrypted = encrypt_token(
                new_refresh_token
            )

        db.commit()

    except Exception:
        db.rollback()
        raise

    # Step 7: Return the new access token.
    return new_access_token

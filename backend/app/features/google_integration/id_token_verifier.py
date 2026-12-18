import hashlib
import hmac
from typing import Any

from google.auth.transport.requests import Request
from google.oauth2 import id_token

from app.core.config import settings


def verify_google_id_token(
    encoded_id_token: str,
    expected_nonce_hash: str,
) -> dict[str, Any]:

    if not encoded_id_token:
        raise ValueError("Google ID token is missing.")

    if not expected_nonce_hash:
        raise ValueError("Expected OAuth nonce hash is missing.")

    if not settings.google_oauth_client_id:
        raise RuntimeError("Google OAuth client ID is not configured.")

    # Verify Google's signature and standard token claims.
    claims = id_token.verify_oauth2_token(
        encoded_id_token,
        Request(),
        settings.google_oauth_client_id,
    )

    # Extract Google's stable account identifier.
    google_account_id = claims.get("sub")

    if not isinstance(google_account_id, str) or not google_account_id:
        raise ValueError("Google ID token has no valid account identifier.")

    # Extract the nonce included in the verified ID token.
    nonce = claims.get("nonce")

    if not isinstance(nonce, str) or not nonce:
        raise ValueError("Google ID token has no valid nonce.")

    # Hash the nonce and compare it with the stored database hash.
    actual_nonce_hash = hashlib.sha256(
        nonce.encode("utf-8")
    ).hexdigest()

    if not hmac.compare_digest(
        actual_nonce_hash,
        expected_nonce_hash,
    ):
        raise ValueError("Google ID token nonce verification failed.")

    return claims

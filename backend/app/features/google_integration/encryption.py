
from cryptography.fernet import Fernet, InvalidToken

from app.core.config import settings


def get_fernet() -> Fernet:
    encryption_key = settings.google_token_encryption_key

    if not encryption_key:
        raise RuntimeError(
            "Google token encryption key is not configured."
        )

    try:
        return Fernet(encryption_key.encode("utf-8"))
    except (ValueError, TypeError) as exc:
        raise RuntimeError(
            "Google token encryption key is invalid."
        ) from exc


def encrypt_token(token: str) -> str:
    if not token:
        raise ValueError("Token cannot be empty.")

    fernet = get_fernet()

    encrypted_token = fernet.encrypt(
        token.encode("utf-8")
    )

    return encrypted_token.decode("utf-8")


def decrypt_token(encrypted_token: str) -> str:
    if not encrypted_token:
        raise ValueError("Encrypted token cannot be empty.")

    fernet = get_fernet()

    try:
        decrypted_token = fernet.decrypt(
            encrypted_token.encode("utf-8")
        )
    except InvalidToken as exc:
        raise RuntimeError(
            "Unable to decrypt Google token."
        ) from exc

    return decrypted_token.decode("utf-8")

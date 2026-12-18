
from authlib.integrations.httpx_client import AsyncOAuth2Client

from app.core.config import settings


GOOGLE_AUTHORIZATION_URL = (
    "https://accounts.google.com/o/oauth2/v2/auth"
)

GOOGLE_TOKEN_URL = (
    "https://oauth2.googleapis.com/token"
)

GOOGLE_SHEETS_SCOPE = (
    "https://www.googleapis.com/auth/spreadsheets.readonly"
)

GOOGLE_OIDC_SCOPES = (
    "openid email"
)

GOOGLE_REQUIRED_SCOPES = (
    GOOGLE_SHEETS_SCOPE,
    "openid",
    "email",
)


def create_google_oauth_client() -> AsyncOAuth2Client:
    if not settings.google_oauth_client_id:
        raise RuntimeError(
            "Google OAuth client ID is not configured."
        )

    if not settings.google_oauth_client_secret:
        raise RuntimeError(
            "Google OAuth client secret is not configured."
        )

    return AsyncOAuth2Client(
        client_id=settings.google_oauth_client_id,
        client_secret=settings.google_oauth_client_secret,
        scope=(
            f"{GOOGLE_SHEETS_SCOPE} "
            f"{GOOGLE_OIDC_SCOPES}"
        ),
        redirect_uri=settings.google_oauth_redirect_uri,
        code_challenge_method="S256",
    )


async def create_google_authorization_url(
    state: str,
    code_verifier: str,
    nonce: str,
) -> str:
    client = create_google_oauth_client()

    async with client:
        authorization_url, _ = (
            client.create_authorization_url(
                GOOGLE_AUTHORIZATION_URL,
                state=state,
                code_verifier=code_verifier,
                nonce=nonce,
                access_type="offline",
                prompt="consent",
                include_granted_scopes="true",
            )
        )

    return authorization_url


async def exchange_google_authorization_code(
    code: str,
    code_verifier: str,
) -> dict:
    client = create_google_oauth_client()

    async with client:
        token = await client.fetch_token(
            GOOGLE_TOKEN_URL,
            code=code,
            redirect_uri=settings.google_oauth_redirect_uri,
            code_verifier=code_verifier,
        )

    return token

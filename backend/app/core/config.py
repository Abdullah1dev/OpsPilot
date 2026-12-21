from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict

# Locate the OpsPilot project root
PROJECT_ROOT = Path(__file__).resolve().parents[3]


class Settings(BaseSettings):
    app_name: str = "OpsPilot"
    environment: str = "development"

    database_user: str = "postgres"
    database_password: str
    database_host: str = "localhost"
    database_port: int = 5432
    database_name: str = "opspilot"
    
    jwt_secret_key: str
    jwt_algorithm: str = "HS256"
    access_token_expire_minutes: int = 30
    
    
    openrouter_api_key: str
    openrouter_model: str
    openrouter_base_url: str = "https://openrouter.ai/api/v1"
    
    
    
    # Google OAuth integration
    google_oauth_client_id: str | None = None
    google_oauth_client_secret: str | None = None
    google_oauth_redirect_uri: str = (
        "http://localhost:8000/integrations/google/callback"
    )
    google_token_encryption_key: str | None = None
    
    google_supplier_spreadsheet_id: str | None = None
    
    model_config = SettingsConfigDict(
        env_file=PROJECT_ROOT / ".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )


settings = Settings()

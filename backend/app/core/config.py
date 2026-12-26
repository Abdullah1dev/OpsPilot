from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict
from typing import Literal

from pydantic import Field, field_validator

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
    jwt_algorithm: Literal["HS256"] = "HS256"
    access_token_expire_minutes: int = Field(default=30, gt=0)

    @field_validator("jwt_secret_key")
    
    @classmethod
    def validate_jwt_secret(cls, value: str) -> str:
        if len(value.encode("utf-8")) < 32:
            raise ValueError("JWT secret must be at least 32 bytes")
        return value
    
    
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

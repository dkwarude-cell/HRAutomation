from pydantic_settings import BaseSettings
from functools import lru_cache
from typing import Optional


class Settings(BaseSettings):
    # Core
    database_url: str = "postgresql+asyncpg://aria_user:aria_secret@localhost:5432/aria_db"
    redis_url: str = "redis://localhost:6379"
    openrouter_api_key: str = ""
    jwt_secret: str = "aria-super-secret-jwt-key-2026"
    jwt_expire_minutes: int = 10080
    refresh_token_expire_days: int = 30
    openrouter_base_url: str = "https://openrouter.ai/api/v1"

    # App metadata
    app_name: str = "ARIA Recruitment Intelligence"
    environment: str = "development"
    debug: bool = False
    log_level: str = "INFO"
    # Demo data (fake candidates, demo account) is only loaded when explicitly enabled.
    seed_demo_data: bool = False

    # Email (SendGrid)
    sendgrid_api_key: Optional[str] = None
    from_email: str = "noreply@aria.dev"

    # Frontend
    frontend_url: str = "http://localhost:3000"

    # Google OAuth
    google_client_id: Optional[str] = None
    google_client_secret: Optional[str] = None

    # Slack
    slack_bot_token: Optional[str] = None
    slack_channel_id: Optional[str] = None

    class Config:
        env_file = ".env"
        env_file_encoding = "utf-8"
        extra = "ignore"


@lru_cache()
def get_settings() -> Settings:
    return Settings()


settings = get_settings()

import logging
import secrets
from functools import lru_cache
from typing import Optional

from urllib.parse import parse_qsl, urlencode, urlsplit, urlunsplit

from pydantic import field_validator, model_validator
from pydantic_settings import BaseSettings

# Secret that used to be hard-coded (and is visible in the public repository history).
# Never accept it: anyone could forge login tokens with it.
_KNOWN_PUBLIC_SECRETS = {"aria-super-secret-jwt-key-2026"}
_MIN_SECRET_LENGTH = 32


class Settings(BaseSettings):
    # Core
    database_url: str = "postgresql+asyncpg://aria_user:aria_secret@localhost:5432/aria_db"
    redis_url: str = "redis://localhost:6379"
    openrouter_api_key: str = ""
    # Must be set via the JWT_SECRET environment variable (32+ random characters).
    jwt_secret: str = ""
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
    # More allowed browser origins, comma-separated (e.g. a deployed frontend URL)
    extra_cors_origins: str = ""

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

    @field_validator("database_url")
    @classmethod
    def _asyncpg_url(cls, url: str) -> str:
        """Accept connection strings as hosted providers (Neon, Render, Supabase) give them:
        postgres:// or postgresql:// with sslmode/channel_binding. Convert to the asyncpg
        driver form the app uses (postgresql+asyncpg://, ssl=require)."""
        url = (url or "").strip()
        for prefix in ("postgres://", "postgresql://"):
            if url.startswith(prefix):
                url = "postgresql+asyncpg://" + url[len(prefix):]
                break
        parts = urlsplit(url)
        if not parts.query:
            return url
        params = []
        for key, value in parse_qsl(parts.query, keep_blank_values=True):
            if key == "sslmode":
                if value in ("require", "verify-ca", "verify-full", "prefer"):
                    params.append(("ssl", "require"))
            elif key in ("channel_binding", "options"):
                continue  # not understood by asyncpg
            else:
                params.append((key, value))
        return urlunsplit(parts._replace(query=urlencode(params)))

    @model_validator(mode="after")
    def _check_jwt_secret(self):
        secret = (self.jwt_secret or "").strip()
        weak = (not secret or secret in _KNOWN_PUBLIC_SECRETS or len(secret) < _MIN_SECRET_LENGTH)
        if not weak:
            return self
        if self.environment.lower() in ("production", "prod", "staging"):
            raise ValueError(
                f"JWT_SECRET must be set to a random value of at least {_MIN_SECRET_LENGTH} characters "
                f"in {self.environment} (generate one with: "
                f"python -c \"import secrets; print(secrets.token_hex(32))\")"
            )
        # Development: never fall back to a public value. Use a random per-process secret;
        # logins reset whenever the server restarts until JWT_SECRET is configured.
        self.jwt_secret = secrets.token_hex(32)
        logging.getLogger("aria.config").warning(
            "JWT_SECRET is missing or too weak; using a random secret for this process. "
            "Users will be logged out on every restart. Set JWT_SECRET in .env to fix this."
        )
        return self


@lru_cache()
def get_settings() -> Settings:
    return Settings()


settings = get_settings()

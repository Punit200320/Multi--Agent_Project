"""Backend configuration loaded from environment variables."""

from functools import lru_cache
import secrets
from pydantic import model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class BackendSettings(BaseSettings):
    """Enterprise backend settings."""

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    app_name: str = "AgentFlow AI Backend"
    environment: str = "development"
    debug: bool = False

    # Database (Neon PostgreSQL or SQLite for local tests)
    database_url: str = "sqlite:///./agentflow_backend.db"

    # JWT Security
    jwt_secret_key: str = ""
    jwt_algorithm: str = "HS256"
    jwt_expire_minutes: int = 60

    # CORS & Rate Limiting
    cors_origins: list[str] = [
        "http://localhost:3000",
        "http://localhost:5173",
        "http://127.0.0.1:3000",
        "http://127.0.0.1:5173",
    ]
    rate_limit_per_minute: int = 120
    daily_app_usage_limit: int = 1000
    max_upload_size_bytes: int = 10 * 1024 * 1024  # 10 MB

    # Queueing: local (celery/redis) or cloud (qstash) or inline (tests)
    queue_backend: str = "inline"
    redis_url: str = "redis://localhost:6379/0"
    qstash_url: str = "https://qstash.upstash.io"
    qstash_token: str = ""
    qstash_current_signing_key: str = ""
    qstash_next_signing_key: str = ""
    internal_job_secret: str = ""
    public_base_url: str = "http://localhost:8000"

    @model_validator(mode="after")
    def validate_secrets(self):
        if self.environment == "production" and len(self.jwt_secret_key) < 32:
            raise ValueError("Production requires JWT_SECRET_KEY of at least 32 characters.")
        if not self.jwt_secret_key:
            self.jwt_secret_key = secrets.token_urlsafe(48)
        if not self.internal_job_secret:
            self.internal_job_secret = secrets.token_urlsafe(48)
        return self


@lru_cache
def get_backend_settings() -> BackendSettings:
    """Return cached backend settings."""
    return BackendSettings()

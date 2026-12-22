"""Configuration management for AgentFlow AI."""

from functools import lru_cache
import logging
from pydantic import model_validator

logger = logging.getLogger(__name__)
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Application settings loaded from environment variables."""

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    environment: str = "development"
    mock_llm: bool = True

    # Google Gemini API
    google_api_key: str = ""
    gemini_model_primary: str = "gemini-3.8-flash"
    gemini_model_fallback: str = "gemini-3.5-flash-lite"
    gemini_embedding_model: str = "models/gemini-embedding-001"

    # Groq API
    groq_api_key: str = ""
    groq_model_primary: str = "openai/gpt-oss-20b"
    groq_model_fallback: str = "openai/gpt-oss-120b"

    # Model Provider Limits & Retries
    model_timeout_seconds: int = 30
    model_max_retries: int = 3
    model_daily_token_limit: int = 500000

    # PostgreSQL + pgvector (Neon)
    database_url: str = "sqlite:///./agentflow_backend.db"
    database_url_unpooled: str = ""
    neon_branch: str = ""
    neon_branch_id: str = ""
    use_postgres_checkpointer: bool = False
    sqlite_checkpoint_path: str = ""
    allow_local_checkpoint_fallback: bool = True
    queue_backend: str = "inline"
    persist_rag: bool = False
    use_chroma_local: bool = True
    chroma_persist_dir: str = "./.chroma_db"

    @model_validator(mode="after")
    def migrate_legacy_models(self):
        # Upgrade old defaults even if an existing .env still contains them.
        legacy = {"gemini-2.0-flash", "gemini-2.0-flash-lite", "gemini-2.5-flash"}
        for field, replacement in (("gemini_model_primary", "gemini-3.8-flash"), ("gemini_model_fallback", "gemini-3.5-flash-lite")):
            model = getattr(self, field).strip().removeprefix("models/")
            if model in legacy:
                logger.warning("Migrating legacy model %s to %s", model, replacement)
                model = replacement
            setattr(self, field, model)
        return self

    # Orchestration
    max_workflow_iterations: int = 10


@lru_cache
def get_settings() -> Settings:
    """Return cached settings instance."""
    return Settings()

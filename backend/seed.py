"""Database seed script for the six AgentFlow AI agents."""

from sqlalchemy import select

from backend.db.session import Base, SessionLocal, engine
from backend.models.entities import Agent

SEED_AGENTS = [
    ("supervisor", "supervisor", "google", "gemini-2.5-flash"),
    ("technical_support", "technical_support", "groq", "openai/gpt-oss-20b"),
    ("billing", "billing", "groq", "openai/gpt-oss-20b"),
    ("research", "research", "google", "gemini-2.5-flash"),
    ("response_generation", "response_generation", "groq", "openai/gpt-oss-20b"),
    ("review", "review", "google", "gemini-2.5-flash"),
]


def seed() -> None:
    Base.metadata.create_all(bind=engine)
    from ai_engine.configuration import get_settings
    settings = get_settings()
    db = SessionLocal()
    try:
        for name, role, provider, model in SEED_AGENTS:
            exists = db.scalar(select(Agent).where(Agent.name == name))
            if exists is None:
                db.add(
                    Agent(
                        name=name,
                        role=role,
                        model_provider=provider,
                        model_name=settings.gemini_model_primary if provider == "google" else settings.groq_model_primary,
                    )
                )
        db.commit()
    finally:
        db.close()


if __name__ == "__main__":
    seed()

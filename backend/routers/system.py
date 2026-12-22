"""Analytics, internal job execution, and health endpoints."""

from typing import Any
from uuid import UUID

from fastapi import APIRouter, Depends, Header
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from backend.core.config import BackendSettings, get_backend_settings
from backend.core.exceptions import UnauthorizedError
from backend.core.security import get_current_token_payload
from backend.db.session import get_db
from backend.models.entities import AgentRun, LLMUsage, Ticket
from backend.queue.adapter import verify_internal_signature
from backend.schemas.dtos import AnalyticsDTO, JobExecuteRequest
from backend.services.ai_bridge import process_ticket_job

router = APIRouter(tags=["System & Analytics"])


@router.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok"}


@router.get("/api/system/config")
def runtime_config(_: dict[str, Any] = Depends(get_current_token_payload)):
    from ai_engine.configuration import get_settings
    cfg = get_settings()
    from ai_engine.memory.store import checkpoint_info
    info = checkpoint_info()
    return {"mode": "mock" if cfg.mock_llm else "live", "gemini": cfg.gemini_model_primary, "groq": cfg.groq_model_primary, "gemini_configured": bool(cfg.google_api_key.strip()), "groq_configured": bool(cfg.groq_api_key.strip()), "queue": get_backend_settings().queue_backend, **info, "ready": cfg.mock_llm or bool(cfg.google_api_key.strip() and cfg.groq_api_key.strip())}


@router.get("/api/analytics", response_model=AnalyticsDTO)
def get_analytics(
    user: dict[str, Any] = Depends(get_current_token_payload),
    db: Session = Depends(get_db),
) -> AnalyticsDTO:
    tickets = select(Ticket.id)
    if user["role"] == "customer":
        tickets = tickets.where(Ticket.customer_id == UUID(user["sub"]))
    runs = select(AgentRun.id).where(AgentRun.ticket_id.in_(tickets))
    total_tickets = db.scalar(select(func.count()).select_from(tickets.subquery())) or 0
    total_runs = db.scalar(select(func.count()).select_from(runs.subquery())) or 0
    def count_status(status):
        return db.scalar(select(func.count()).select_from(AgentRun).where(AgentRun.id.in_(runs), AgentRun.status == status)) or 0
    completed_runs = count_status("COMPLETED")
    awaiting_review_runs = count_status("AWAITING_REVIEW")
    failed_runs = count_status("FAILED")
    total_tokens_used = db.scalar(select(func.coalesce(func.sum(LLMUsage.total_tokens), 0)).where(LLMUsage.run_id.in_(runs))) or 0

    return AnalyticsDTO(
        total_tickets=total_tickets,
        total_runs=total_runs,
        completed_runs=completed_runs,
        awaiting_review_runs=awaiting_review_runs,
        failed_runs=failed_runs,
        total_tokens_used=int(total_tokens_used),
    )


@router.post("/internal/jobs/execute")
def execute_internal_job(
    body: JobExecuteRequest,
    x_internal_job_secret: str | None = Header(default=None),
    db: Session = Depends(get_db),
    settings: BackendSettings = Depends(get_backend_settings),
) -> dict[str, Any]:
    if not verify_internal_signature(x_internal_job_secret, settings=settings):
        raise UnauthorizedError("Invalid internal job signature.")
    return process_ticket_job(
        db=db,
        job_id=body.job_id,
        idempotency_key=body.idempotency_key,
        payload=body.payload,
    )

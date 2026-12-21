"""Analytics, internal job execution, and health endpoints."""

from typing import Any

from fastapi import APIRouter, Depends, Header
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from backend.core.config import BackendSettings, get_backend_settings
from backend.core.exceptions import UnauthorizedError
from backend.core.security import require_roles
from backend.db.session import get_db
from backend.models.entities import AgentRun, LLMUsage, Ticket
from backend.queue.adapter import verify_internal_signature
from backend.schemas.dtos import AnalyticsDTO, JobExecuteRequest
from backend.services.ai_bridge import process_ticket_job

router = APIRouter(tags=["System & Analytics"])


@router.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok"}


@router.get("/api/analytics", response_model=AnalyticsDTO)
def get_analytics(
    _: dict[str, Any] = Depends(require_roles("admin", "support_agent")),
    db: Session = Depends(get_db),
) -> AnalyticsDTO:
    total_tickets = db.scalar(select(func.count()).select_from(Ticket)) or 0
    total_runs = db.scalar(select(func.count()).select_from(AgentRun)) or 0
    completed_runs = db.scalar(select(func.count()).select_from(AgentRun).where(AgentRun.status == "COMPLETED")) or 0
    awaiting_review_runs = (
        db.scalar(select(func.count()).select_from(AgentRun).where(AgentRun.status == "AWAITING_REVIEW")) or 0
    )
    failed_runs = db.scalar(select(func.count()).select_from(AgentRun).where(AgentRun.status == "FAILED")) or 0
    total_tokens_used = db.scalar(select(func.coalesce(func.sum(LLMUsage.total_tokens), 0))) or 0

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

"""AI Engine integration bridge and idempotent job execution."""

from functools import lru_cache
import logging
from ai_engine.diagnostics import describe_error

logger = logging.getLogger(__name__)
from typing import Any
from uuid import UUID

from sqlalchemy.orm import Session

from ai_engine import AgentFlowService
from ai_engine.schemas.models import WorkflowStatus as AIStatus
from backend.models.entities import AgentRun, HumanReview, LLMUsage, Ticket
from backend.repositories.base import AgentRunRepository, HumanReviewRepository, JobRepository, TicketRepository


@lru_cache
def get_ai_engine() -> AgentFlowService:
    """Return shared AgentFlowService instance."""
    from ai_engine.configuration import get_settings
    cfg = get_settings().model_copy(update={"persist_rag": True})
    if not cfg.use_postgres_checkpointer and not cfg.sqlite_checkpoint_path and not cfg.database_url.endswith("test_backend.db"):
        cfg.sqlite_checkpoint_path = "agentflow_checkpoints.db"
    return AgentFlowService(cfg)


def map_workflow_status(ai_status: AIStatus) -> str:
    """Map ai_engine WorkflowStatus to backend status contract."""
    mapping = {
        AIStatus.PENDING: "QUEUED",
        AIStatus.RUNNING: "RUNNING",
        AIStatus.WAITING_FOR_HUMAN: "AWAITING_REVIEW",
        AIStatus.COMPLETED: "COMPLETED",
        AIStatus.FAILED: "FAILED",
    }
    return mapping.get(ai_status, "FAILED")


def process_ticket_job(
    db: Session,
    job_id: UUID,
    idempotency_key: str,
    payload: dict[str, Any],
) -> dict[str, Any]:
    """Execute a ticket processing job idempotently and persist AI results."""
    job_repo = JobRepository(db)
    job = job_repo.get_by_idempotency_key(idempotency_key)
    if job is not None and job.status == "COMPLETED":
        return {"status": "already_completed", "job_id": str(job.id)}

    if job is not None:
        job.status = "RUNNING"
        job.attempts += 1
        job_repo.save(job)

    ticket_id = UUID(payload["ticket_id"])
    run_id = UUID(payload["run_id"])
    ticket_repo = TicketRepository(db)
    run_repo = AgentRunRepository(db)
    review_repo = HumanReviewRepository(db)

    ticket = ticket_repo.get_by_id(ticket_id)
    run = run_repo.get_by_id(run_id)
    if ticket is None or run is None:
        if job is not None:
            job.status = "FAILED"
            job.last_error = "Ticket or AgentRun not found."
            job_repo.save(job)
        return {"status": "failed", "error": "Ticket or AgentRun not found."}

    try:
        run.status = "RUNNING"
        run_repo.save(run)
        ticket.status = "RUNNING"
        ticket_repo.create(ticket)
        engine = get_ai_engine()
        before = engine.usage_tracker.total_tokens_used
        result = engine.start_workflow(
            ticket_id=ticket.id,
            customer_id=ticket.customer_id,
            message=f"{ticket.subject}\n{ticket.description}",
            owner_id=str(ticket.customer_id),
        )
        mapped_status = map_workflow_status(result.status)
        run.thread_id = str(result.workflow_id)
        run.status = mapped_status
        run.final_response = result.final_response
        run.citations_json = [c.model_dump(mode="json") for c in result.citations]
        from backend.core.security import redact_secrets
        run.events_json = [{**e.model_dump(mode="json"), "message": redact_secrets(e.message)} for e in result.events]
        run.errors_json = [redact_secrets(str(e)) for e in result.errors]
        run_repo.save(run)

        ticket.status = mapped_status
        ticket_repo.create(ticket)

        if result.human_review_required:
            review_repo.create(
                HumanReview(
                    run_id=run.id,
                    reason=result.human_review_reason or "Human review required.",
                    status="PENDING",
                )
            )

        db.add(
            LLMUsage(
                run_id=run.id,
                provider="agentflow",
                model_name="multi-agent",
                total_tokens=max(0, engine.usage_tracker.total_tokens_used - before),
                latency_ms=0.0,
            )
        )
        db.commit()

        if job is not None:
            job.status = "FAILED" if mapped_status == "FAILED" else "COMPLETED"
            job.last_error = "; ".join(run.errors_json)[:2000] if mapped_status == "FAILED" else None
            job_repo.save(job)

        return {"status": mapped_status, "run_id": str(run.id), "thread_id": run.thread_id}
    except Exception as exc:
        db.rollback()
        message = describe_error(exc)
        logger.error("Workflow %s failed: %s", run_id, message)
        run.status = "FAILED"
        run.errors_json = [message]
        from ai_engine.schemas.models import ExecutionEvent
        run.events_json = [ExecutionEvent(workflow_id=run_id, agent="system", event_type="error", message=message).model_dump(mode="json")]
        run_repo.save(run)
        ticket.status = "FAILED"
        ticket_repo.create(ticket)
        if job is not None:
            job.status = "FAILED"
            job.last_error = message
            job_repo.save(job)
        return {"status": "FAILED", "error": message}

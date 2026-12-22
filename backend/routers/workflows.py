"""Agent, workflow run, and human review endpoints."""

from typing import Any
from uuid import UUID

from fastapi import APIRouter, Depends, Query
from sqlalchemy import select
from backend.models.entities import AgentRun, Ticket
from backend.core.exceptions import ConflictError
from sqlalchemy.orm import Session

from backend.core.exceptions import ForbiddenError, NotFoundError
from backend.core.security import get_current_token_payload, require_roles
from backend.db.session import get_db
from backend.repositories.base import (
    AgentRepository,
    AgentRunRepository,
    HumanReviewRepository,
    TicketRepository,
)
from backend.schemas.dtos import (
    AgentDTO,
    AgentRunDTO,
    HumanReviewDTO,
    PaginatedResponse,
    ResumeRunRequest,
)
from backend.services.ai_bridge import get_ai_engine, map_workflow_status

router = APIRouter(tags=["Agents & Workflows"])


@router.get("/api/agents", response_model=list[AgentDTO])
def list_agents(
    _: dict[str, Any] = Depends(get_current_token_payload),
    db: Session = Depends(get_db),
) -> list[AgentDTO]:
    agents = AgentRepository(db).list_all()
    return [AgentDTO.model_validate(a) for a in agents]


@router.get("/api/runs", response_model=list[AgentRunDTO])
def list_runs(payload: dict[str, Any] = Depends(get_current_token_payload), db: Session = Depends(get_db)):
    stmt = select(AgentRun).join(Ticket)
    if payload["role"] == "customer":
        stmt = stmt.where(Ticket.customer_id == UUID(payload["sub"]))
    return [AgentRunDTO.model_validate(run) for run in db.scalars(stmt.order_by(AgentRun.created_at.desc()).limit(100))]


@router.get("/api/runs/{run_id}", response_model=AgentRunDTO)
def get_run(
    run_id: UUID,
    payload: dict[str, Any] = Depends(get_current_token_payload),
    db: Session = Depends(get_db),
) -> AgentRunDTO:
    run = AgentRunRepository(db).get_by_id(run_id)
    if run is None:
        raise NotFoundError("Agent run not found.")
    ticket = TicketRepository(db).get_by_id(run.ticket_id)
    if payload["role"] == "customer" and ticket and str(ticket.customer_id) != payload["sub"]:
        raise ForbiddenError("You do not have access to this run.")
    return AgentRunDTO.model_validate(run)


@router.get("/api/runs/{run_id}/logs")
def get_run_logs(
    run_id: UUID,
    payload: dict[str, Any] = Depends(get_current_token_payload),
    db: Session = Depends(get_db),
) -> dict[str, Any]:
    run = AgentRunRepository(db).get_by_id(run_id)
    if run is None:
        raise NotFoundError("Agent run not found.")
    ticket = TicketRepository(db).get_by_id(run.ticket_id)
    if payload["role"] == "customer" and ticket and str(ticket.customer_id) != payload["sub"]:
        raise ForbiddenError("You do not have access to this run.")
    return {"run_id": str(run.id), "events": run.events_json, "errors": run.errors_json}


@router.post("/api/runs/{run_id}/resume", response_model=AgentRunDTO)
def resume_run(
    run_id: UUID,
    body: ResumeRunRequest,
    payload: dict[str, Any] = Depends(require_roles("admin", "support_agent")),
    db: Session = Depends(get_db),
) -> AgentRunDTO:
    run_repo = AgentRunRepository(db)
    run = run_repo.get_by_id(run_id)
    if run is None:
        raise NotFoundError("Agent run not found.")

    if run.status != "AWAITING_REVIEW":
        raise ConflictError("This workflow is not awaiting review.")
    engine = get_ai_engine()
    try:
        result = engine.resume_workflow(
            UUID(run.thread_id),
            {"approved": body.approved, "final_response": body.final_response},
        )
    except RuntimeError as exc:
        from ai_engine.diagnostics import describe_error
        raise ConflictError(describe_error(exc)) from exc
    run.status = map_workflow_status(result.status) if body.approved else "REJECTED"
    run.final_response = result.final_response if body.approved else None
    run.events_json = [e.model_dump(mode="json") for e in result.events]
    run_repo.save(run)
    ticket = TicketRepository(db).get_by_id(run.ticket_id)
    if ticket:
        ticket.status = run.status
        TicketRepository(db).create(ticket)

    review_repo = HumanReviewRepository(db)
    review = review_repo.get_by_run_id(run.id)
    if review is not None:
        review.status = "APPROVED" if body.approved else "REJECTED"
        review.reviewer_id = UUID(payload["sub"])
        review.decision_notes = body.decision_notes
        db.commit()

    return AgentRunDTO.model_validate(run)


@router.get("/api/reviews", response_model=PaginatedResponse[HumanReviewDTO])
def list_reviews(
    page: int = Query(1, ge=1),
    size: int = Query(20, ge=1, le=100),
    _: dict[str, Any] = Depends(require_roles("admin", "support_agent")),
    db: Session = Depends(get_db),
) -> PaginatedResponse[HumanReviewDTO]:
    items, total = HumanReviewRepository(db).list_pending(page=page, size=size)
    return PaginatedResponse(
        items=[HumanReviewDTO.model_validate(r) for r in items],
        total=total,
        page=page,
        size=size,
    )

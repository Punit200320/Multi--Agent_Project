"""Ticket endpoints with ownership enforcement and pagination."""

from typing import Any
from uuid import UUID, uuid4

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from backend.core.config import BackendSettings, get_backend_settings
from backend.core.exceptions import ForbiddenError, NotFoundError, AppException
from sqlalchemy import select
from backend.core.security import get_current_token_payload
from backend.db.session import get_db
from backend.models.entities import AgentRun, Job, Ticket
from backend.queue.adapter import InlineQueueAdapter, get_queue_adapter
from backend.repositories.base import AgentRunRepository, JobRepository, TicketRepository
from backend.schemas.dtos import AgentRunDTO, PaginatedResponse, TicketCreateRequest, TicketDTO
from backend.services.ai_bridge import process_ticket_job

router = APIRouter(prefix="/api/tickets", tags=["Tickets"])


@router.post("", response_model=TicketDTO, status_code=201)
def create_ticket(
    body: TicketCreateRequest,
    payload: dict[str, Any] = Depends(get_current_token_payload),
    db: Session = Depends(get_db),
) -> TicketDTO:
    repo = TicketRepository(db)
    ticket = repo.create(
        Ticket(
            customer_id=UUID(payload["sub"]),
            subject=body.subject,
            description=body.description,
            priority=body.priority,
            status="QUEUED",
        )
    )
    return TicketDTO.model_validate(ticket)


@router.get("", response_model=PaginatedResponse[TicketDTO])
def list_tickets(
    page: int = Query(1, ge=1),
    size: int = Query(20, ge=1, le=100),
    payload: dict[str, Any] = Depends(get_current_token_payload),
    db: Session = Depends(get_db),
) -> PaginatedResponse[TicketDTO]:
    repo = TicketRepository(db)
    customer_filter = UUID(payload["sub"]) if payload["role"] == "customer" else None
    items, total = repo.list_paginated(customer_id=customer_filter, page=page, size=size)
    return PaginatedResponse(
        items=[TicketDTO.model_validate(t) for t in items],
        total=total,
        page=page,
        size=size,
    )


@router.get("/{ticket_id}", response_model=TicketDTO)
def get_ticket(
    ticket_id: UUID,
    payload: dict[str, Any] = Depends(get_current_token_payload),
    db: Session = Depends(get_db),
) -> TicketDTO:
    repo = TicketRepository(db)
    ticket = repo.get_by_id(ticket_id)
    if ticket is None:
        raise NotFoundError("Ticket not found.")
    if payload["role"] == "customer" and str(ticket.customer_id) != payload["sub"]:
        raise ForbiddenError("You do not have access to this ticket.")
    return TicketDTO.model_validate(ticket)


@router.post("/{ticket_id}/process", response_model=AgentRunDTO, status_code=202)
def process_ticket(
    ticket_id: UUID,
    payload: dict[str, Any] = Depends(get_current_token_payload),
    db: Session = Depends(get_db),
    settings: BackendSettings = Depends(get_backend_settings),
) -> AgentRunDTO:
    ticket_repo = TicketRepository(db)
    ticket = ticket_repo.get_by_id(ticket_id)
    if ticket is None:
        raise NotFoundError("Ticket not found.")
    if payload["role"] == "customer" and str(ticket.customer_id) != payload["sub"]:
        raise ForbiddenError("You do not have access to this ticket.")

    run_repo = AgentRunRepository(db)
    existing = db.scalar(select(AgentRun).where(AgentRun.ticket_id == ticket.id, AgentRun.status.in_(["QUEUED", "RUNNING", "AWAITING_REVIEW"])).order_by(AgentRun.created_at.desc()))
    if existing:
        return AgentRunDTO.model_validate(existing)
    run = run_repo.create(
        AgentRun(
            ticket_id=ticket.id,
            thread_id=str(uuid4()),
            status="QUEUED",
        )
    )

    idempotency_key = f"process-ticket-{ticket.id}-{run.id}"
    job_repo = JobRepository(db)
    job = job_repo.create(
        Job(
            idempotency_key=idempotency_key,
            job_type="process_ticket",
            payload_json={"ticket_id": str(ticket.id), "run_id": str(run.id)},
            status="QUEUED",
        )
    )

    adapter = get_queue_adapter(settings)
    if isinstance(adapter, InlineQueueAdapter):
        process_ticket_job(db, job.id, idempotency_key, job.payload_json)
        run = run_repo.get_by_id(run.id) or run
    else:
        try:
            adapter.enqueue(job.id, idempotency_key, "process_ticket", job.payload_json)
        except Exception:
            run.status = ticket.status = job.status = "FAILED"
            job.last_error = "Queue unavailable; verify settings."
            db.commit()
            raise AppException("Queue unavailable. Verify queue configuration and retry.", status_code=503)

    return AgentRunDTO.model_validate(run)

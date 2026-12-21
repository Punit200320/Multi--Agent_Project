"""SQLAlchemy repositories with pagination and ownership enforcement."""

from uuid import UUID
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from backend.models.entities import (
    Agent,
    AgentRun,
    Document,
    HumanReview,
    Job,
    LLMUsage,
    Ticket,
    User,
)


class UserRepository:
    def __init__(self, db: Session) -> None:
        self.db = db

    def get_by_email(self, email: str) -> User | None:
        return self.db.scalar(select(User).where(User.email == email))

    def get_by_id(self, user_id: UUID) -> User | None:
        return self.db.get(User, user_id)

    def create(self, user: User) -> User:
        self.db.add(user)
        self.db.commit()
        self.db.refresh(user)
        return user


class TicketRepository:
    def __init__(self, db: Session) -> None:
        self.db = db

    def create(self, ticket: Ticket) -> Ticket:
        self.db.add(ticket)
        self.db.commit()
        self.db.refresh(ticket)
        return ticket

    def get_by_id(self, ticket_id: UUID) -> Ticket | None:
        return self.db.get(Ticket, ticket_id)

    def list_paginated(
        self,
        customer_id: UUID | None = None,
        page: int = 1,
        size: int = 20,
    ) -> tuple[list[Ticket], int]:
        stmt = select(Ticket)
        count_stmt = select(func.count()).select_from(Ticket)
        if customer_id is not None:
            stmt = stmt.where(Ticket.customer_id == customer_id)
            count_stmt = count_stmt.where(Ticket.customer_id == customer_id)
        total = self.db.scalar(count_stmt) or 0
        items = list(
            self.db.scalars(
                stmt.order_by(Ticket.created_at.desc()).offset((page - 1) * size).limit(size)
            ).all()
        )
        return items, total


class AgentRepository:
    def __init__(self, db: Session) -> None:
        self.db = db

    def list_all(self) -> list[Agent]:
        return list(self.db.scalars(select(Agent).order_by(Agent.name)).all())


class AgentRunRepository:
    def __init__(self, db: Session) -> None:
        self.db = db

    def create(self, run: AgentRun) -> AgentRun:
        self.db.add(run)
        self.db.commit()
        self.db.refresh(run)
        return run

    def get_by_id(self, run_id: UUID) -> AgentRun | None:
        return self.db.get(AgentRun, run_id)

    def save(self, run: AgentRun) -> AgentRun:
        self.db.add(run)
        self.db.commit()
        self.db.refresh(run)
        return run


class HumanReviewRepository:
    def __init__(self, db: Session) -> None:
        self.db = db

    def create(self, review: HumanReview) -> HumanReview:
        self.db.add(review)
        self.db.commit()
        self.db.refresh(review)
        return review

    def list_pending(self, page: int = 1, size: int = 20) -> tuple[list[HumanReview], int]:
        total = self.db.scalar(select(func.count()).select_from(HumanReview).where(HumanReview.status == "PENDING")) or 0
        items = list(
            self.db.scalars(
                select(HumanReview).where(HumanReview.status == "PENDING")
                .order_by(HumanReview.created_at.desc())
                .offset((page - 1) * size)
                .limit(size)
            ).all()
        )
        return items, total

    def get_by_run_id(self, run_id: UUID) -> HumanReview | None:
        return self.db.scalar(select(HumanReview).where(HumanReview.run_id == run_id))


class DocumentRepository:
    def __init__(self, db: Session) -> None:
        self.db = db

    def create(self, doc: Document) -> Document:
        self.db.add(doc)
        self.db.commit()
        self.db.refresh(doc)
        return doc

    def get_by_id(self, doc_id: UUID) -> Document | None:
        return self.db.get(Document, doc_id)

    def list_by_owner(
        self,
        owner_id: UUID | None = None,
        page: int = 1,
        size: int = 20,
    ) -> tuple[list[Document], int]:
        stmt = select(Document)
        count_stmt = select(func.count()).select_from(Document)
        if owner_id is not None:
            stmt = stmt.where(Document.owner_id == owner_id)
            count_stmt = count_stmt.where(Document.owner_id == owner_id)
        total = self.db.scalar(count_stmt) or 0
        items = list(
            self.db.scalars(
                stmt.order_by(Document.created_at.desc()).offset((page - 1) * size).limit(size)
            ).all()
        )
        return items, total

    def delete(self, doc: Document) -> None:
        self.db.delete(doc)
        self.db.commit()


class JobRepository:
    def __init__(self, db: Session) -> None:
        self.db = db

    def get_by_idempotency_key(self, key: str) -> Job | None:
        return self.db.scalar(select(Job).where(Job.idempotency_key == key))

    def get_by_id(self, job_id: UUID) -> Job | None:
        return self.db.get(Job, job_id)

    def create(self, job: Job) -> Job:
        self.db.add(job)
        self.db.commit()
        self.db.refresh(job)
        return job

    def save(self, job: Job) -> Job:
        self.db.add(job)
        self.db.commit()
        self.db.refresh(job)
        return job

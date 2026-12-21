"""Pydantic v2 DTOs for AgentFlow AI REST API."""

from datetime import datetime
from typing import Any, Generic, Literal, TypeVar
from uuid import UUID

from pydantic import BaseModel, ConfigDict, EmailStr, Field

T = TypeVar("T")


class PaginatedResponse(BaseModel, Generic[T]):
    items: list[T]
    total: int
    page: int
    size: int


class RegisterRequest(BaseModel):
    email: str = Field(min_length=3, max_length=255)
    full_name: str = Field(min_length=1, max_length=255)
    password: str = Field(min_length=8, max_length=128)
    role: Literal["customer", "support_agent", "admin"] = "customer"


class LoginRequest(BaseModel):
    email: str
    password: str


class UserDTO(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    email: str
    full_name: str
    role: str
    is_active: bool
    created_at: datetime


class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    user: UserDTO


class TicketCreateRequest(BaseModel):
    subject: str = Field(min_length=1, max_length=255)
    description: str = Field(min_length=1, max_length=5000)
    priority: Literal["low", "normal", "high", "urgent"] = "normal"


class TicketDTO(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    customer_id: UUID
    subject: str
    description: str
    status: str
    priority: str
    created_at: datetime
    updated_at: datetime


class AgentDTO(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    name: str
    role: str
    model_provider: str
    model_name: str
    is_active: bool


class AgentRunDTO(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    ticket_id: UUID
    thread_id: str
    status: str
    final_response: str | None = None
    citations_json: list[Any] = Field(default_factory=list)
    events_json: list[Any] = Field(default_factory=list)
    errors_json: list[Any] = Field(default_factory=list)
    created_at: datetime
    updated_at: datetime


class ResumeRunRequest(BaseModel):
    approved: bool = True
    final_response: str | None = None
    decision_notes: str | None = None


class HumanReviewDTO(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    run_id: UUID
    reason: str
    status: str
    reviewer_id: UUID | None = None
    decision_notes: str | None = None
    created_at: datetime


class DocumentDTO(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    owner_id: UUID
    title: str
    source_type: str
    ai_document_id: str
    created_at: datetime


class AnalyticsDTO(BaseModel):
    total_tickets: int
    total_runs: int
    completed_runs: int
    awaiting_review_runs: int
    failed_runs: int
    total_tokens_used: int


class JobExecuteRequest(BaseModel):
    job_id: UUID
    idempotency_key: str
    job_type: str
    payload: dict[str, Any]

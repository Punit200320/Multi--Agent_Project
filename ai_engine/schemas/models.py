"""Core Pydantic models for AgentFlow AI."""

from datetime import datetime, timezone
from enum import Enum
from typing import Any, Literal
from uuid import UUID, uuid4

from pydantic import BaseModel, Field


class AgentRole(str, Enum):
    """Supported agent roles in AgentFlow AI."""

    SUPERVISOR = "supervisor"
    TECHNICAL_SUPPORT = "technical_support"
    BILLING = "billing"
    RESEARCH = "research"
    RESPONSE_GENERATION = "response_generation"
    REVIEW = "review"


class WorkflowStatus(str, Enum):
    """Lifecycle status of a workflow execution."""

    PENDING = "pending"
    RUNNING = "running"
    WAITING_FOR_HUMAN = "waiting_for_human"
    COMPLETED = "completed"
    FAILED = "failed"


class Citation(BaseModel):
    """Document citation returned by RAG or specialist agents."""

    document_id: str
    title: str = "Untitled Document"
    chunk_index: int = 0
    snippet: str
    score: float = 0.0
    owner_id: str | None = None


class TaskItem(BaseModel):
    """A decomposed sub-task assigned to a specialist agent."""

    task_id: str = Field(default_factory=lambda: str(uuid4()))
    description: str
    assigned_agent: Literal["technical_support", "billing", "research"]
    dependencies: list[str] = Field(default_factory=list)
    status: Literal["pending", "completed", "failed"] = "pending"


class SupervisorDecision(BaseModel):
    """Structured output from the Supervisor Agent."""

    intent: str
    tasks: list[TaskItem] = Field(default_factory=list)
    execution_mode: Literal["sequential", "parallel"] = "parallel"
    reasoning: str = ""
    requires_human_review: bool = False
    human_review_reason: str | None = None


class SpecialistFinding(BaseModel):
    """Structured output from Technical Support, Billing, or Research agents."""

    agent: AgentRole
    summary: str
    recommendations: list[str] = Field(default_factory=list)
    citations: list[Citation] = Field(default_factory=list)
    confidence: float = Field(default=0.85, ge=0.0, le=1.0)
    escalate_to_human: bool = False
    escalation_reason: str | None = None
    error: str | None = None


class ReviewResult(BaseModel):
    """Structured output from the Review Agent."""

    approved: bool
    issues_found: list[str] = Field(default_factory=list)
    unsupported_claims: list[str] = Field(default_factory=list)
    policy_violations: list[str] = Field(default_factory=list)
    requires_human_review: bool = False
    human_review_reason: str | None = None
    feedback: str = ""


class ExecutionEvent(BaseModel):
    """Audit event emitted during workflow execution."""

    event_id: str = Field(default_factory=lambda: str(uuid4()))
    workflow_id: UUID
    timestamp: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    agent: str
    event_type: str
    message: str
    metadata: dict[str, Any] = Field(default_factory=dict)


class DocumentMetadata(BaseModel):
    """Metadata for an ingested knowledge base document."""

    document_id: str
    title: str
    owner_id: str
    source_type: Literal["pdf", "txt"]
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))


class WorkflowResult(BaseModel):
    """Final or intermediate result returned by AgentFlowService."""

    workflow_id: UUID
    ticket_id: UUID
    customer_id: UUID
    status: WorkflowStatus
    final_response: str | None = None
    citations: list[Citation] = Field(default_factory=list)
    events: list[ExecutionEvent] = Field(default_factory=list)
    human_review_required: bool = False
    human_review_reason: str | None = None
    errors: list[str] = Field(default_factory=list)

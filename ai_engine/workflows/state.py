"""Shared AgentState with reducers for LangGraph orchestration."""

import operator
from typing import Annotated, Any, TypedDict

from ai_engine.schemas.models import (
    Citation,
    ExecutionEvent,
    ReviewResult,
    SpecialistFinding,
    SupervisorDecision,
    WorkflowStatus,
)


class AgentState(TypedDict, total=False):
    """Shared state passed across LangGraph nodes."""

    workflow_id: str
    ticket_id: str
    customer_id: str
    owner_id: str
    customer_message: str
    iteration: int
    max_iterations: int
    status: WorkflowStatus
    supervisor_decision: SupervisorDecision | None
    findings: Annotated[list[SpecialistFinding], operator.add]
    citations: Annotated[list[Citation], operator.add]
    draft_response: str | None
    review_result: ReviewResult | None
    final_response: str | None
    human_review_required: bool
    human_review_reason: str | None
    human_feedback: dict[str, Any] | None
    events: Annotated[list[ExecutionEvent], operator.add]
    errors: Annotated[list[str], operator.add]

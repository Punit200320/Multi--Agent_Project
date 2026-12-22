"""LangGraph StateGraph builder with parallel specialist routing and HITL interrupt."""

from typing import Any
import logging
from ai_engine.diagnostics import describe_error
logger = logging.getLogger(__name__)
from uuid import UUID

from langgraph.graph import END, START, StateGraph
from langgraph.types import Send, interrupt

from ai_engine.agents.six_agents import (
    BillingAgent,
    ResearchAgent,
    ResponseGenerationAgent,
    ReviewAgent,
    SupervisorAgent,
    TechnicalSupportAgent,
)
from ai_engine.schemas.models import (
    AgentRole,
    ExecutionEvent,
    SpecialistFinding,
    WorkflowStatus,
)
from ai_engine.workflows.state import AgentState


def _event(workflow_id: str, agent: str, event_type: str, message: str) -> ExecutionEvent:
    return ExecutionEvent(
        workflow_id=UUID(workflow_id),
        agent=agent,
        event_type=event_type,
        message=message,
    )


def build_agentflow_graph(
    supervisor: SupervisorAgent,
    tech_agent: TechnicalSupportAgent,
    billing_agent: BillingAgent,
    research_agent: ResearchAgent,
    response_agent: ResponseGenerationAgent,
    review_agent: ReviewAgent,
    checkpointer: Any,
) -> Any:
    """Compile and return the AgentFlow LangGraph StateGraph."""

    def supervisor_node(state: AgentState) -> dict[str, Any]:
        iteration = state.get("iteration", 0) + 1
        max_iter = state.get("max_iterations", 10)
        wf_id = state["workflow_id"]
        if iteration > max_iter:
            return {
                "iteration": iteration,
                "status": WorkflowStatus.FAILED,
                "errors": [f"Maximum workflow iterations ({max_iter}) exceeded."],
                "events": [_event(wf_id, "supervisor", "max_iterations", "Stopped due to iteration limit.")],
            }
        try:
            decision = supervisor.run(state["customer_message"])
            return {
                "iteration": iteration,
                "status": WorkflowStatus.RUNNING,
                "supervisor_decision": decision,
                "events": [
                    _event(
                        wf_id,
                        "supervisor",
                        "delegated",
                        f"Intent={decision.intent}, tasks={len(decision.tasks)}, mode={decision.execution_mode}",
                    )
                ],
            }
        except Exception as exc:
            return {
                "iteration": iteration,
                "status": WorkflowStatus.FAILED,
                "errors": [f"Supervisor error: {describe_error(exc)}"],
                "events": [_event(wf_id, "supervisor", "error", describe_error(exc))],
            }

    def route_specialists(state: AgentState) -> list[Send] | str:
        if state.get("status") == WorkflowStatus.FAILED:
            return END
        decision = state.get("supervisor_decision")
        if not decision or not decision.tasks:
            return "response_generation"
        sends: list[Send] = []
        for task in decision.tasks:
            payload = {
                **state,
                "current_task": task.description,
            }
            sends.append(Send(task.assigned_agent, payload))
        return sends

    def technical_support_node(state: dict[str, Any]) -> dict[str, Any]:
        wf_id = state["workflow_id"]
        task = state.get("current_task", state["customer_message"])
        try:
            finding = tech_agent.run(task, state["customer_id"], state["owner_id"])
            return {
                "findings": [finding],
                "citations": finding.citations,
                "events": [_event(wf_id, "technical_support", "completed", finding.summary)],
            }
        except Exception as exc:
            err_finding = SpecialistFinding(
                agent=AgentRole.TECHNICAL_SUPPORT,
                summary="Technical investigation failed.",
                error=describe_error(exc),
            )
            return {
                "findings": [err_finding],
                "errors": [f"technical_support error: {describe_error(exc)}"],
                "events": [_event(wf_id, "technical_support", "error", describe_error(exc))],
            }

    def billing_node(state: dict[str, Any]) -> dict[str, Any]:
        wf_id = state["workflow_id"]
        task = state.get("current_task", state["customer_message"])
        try:
            finding = billing_agent.run(task, state["customer_id"], state["owner_id"])
            return {
                "findings": [finding],
                "citations": finding.citations,
                "events": [_event(wf_id, "billing", "completed", finding.summary)],
            }
        except Exception as exc:
            err_finding = SpecialistFinding(
                agent=AgentRole.BILLING,
                summary="Billing investigation failed.",
                error=describe_error(exc),
                escalate_to_human=True,
                escalation_reason=describe_error(exc),
            )
            return {
                "findings": [err_finding],
                "errors": [f"billing error: {describe_error(exc)}"],
                "events": [_event(wf_id, "billing", "error", describe_error(exc))],
            }

    def research_node(state: dict[str, Any]) -> dict[str, Any]:
        wf_id = state["workflow_id"]
        task = state.get("current_task", state["customer_message"])
        try:
            finding = research_agent.run(task, state["owner_id"])
            return {
                "findings": [finding],
                "citations": finding.citations,
                "events": [_event(wf_id, "research", "completed", finding.summary)],
            }
        except Exception as exc:
            err_finding = SpecialistFinding(
                agent=AgentRole.RESEARCH,
                summary="Research investigation failed.",
                error=describe_error(exc),
            )
            return {
                "findings": [err_finding],
                "errors": [f"research error: {describe_error(exc)}"],
                "events": [_event(wf_id, "research", "error", describe_error(exc))],
            }

    def response_generation_node(state: AgentState) -> dict[str, Any]:
        wf_id = state["workflow_id"]
        findings = state.get("findings", [])
        citations = state.get("citations", [])
        try:
            draft = response_agent.run(findings, citations)
            if not draft.strip():
                raise ValueError("Empty response")
        except Exception as exc:
            message = describe_error(exc)
            logger.error("Run %s response_generation: %s", wf_id, message)
            return {"status": WorkflowStatus.FAILED, "errors": [f"Response generation: {message}"], "events": [_event(wf_id, "response_generation", "error", message)]}
        return {
            "draft_response": draft,
            "events": [_event(wf_id, "response_generation", "drafted", "Generated customer response draft.")],
        }

    def review_node(state: AgentState) -> dict[str, Any]:
        wf_id = state["workflow_id"]
        draft = state.get("draft_response") or ""
        findings = state.get("findings", [])
        try:
            review = review_agent.run(draft, findings)
        except Exception as exc:
            message = describe_error(exc)
            logger.error("Run %s review: %s", wf_id, message)
            return {"status": WorkflowStatus.FAILED, "errors": [f"Review: {message}"], "events": [_event(wf_id, "review", "error", message)]}
        return {
            "review_result": review,
            "human_review_required": (review.requires_human_review or not review.approved or bool(state.get("errors")) or bool(state.get("supervisor_decision") and state["supervisor_decision"].requires_human_review)),
            "human_review_reason": review.human_review_reason,
            "events": [
                _event(
                    wf_id,
                    "review",
                    "reviewed",
                    f"approved={review.approved}, human_review={review.requires_human_review}",
                )
            ],
        }

    def route_after_review(state: AgentState) -> str:
        if state.get("status") == WorkflowStatus.FAILED:
            return END
        if state.get("human_review_required"):
            return "human_review"
        return "finalize"

    def human_review_node(state: AgentState) -> dict[str, Any]:
        wf_id = state["workflow_id"]
        feedback = interrupt(
            {
                "workflow_id": wf_id,
                "reason": state.get("human_review_reason") or "Human review required.",
                "draft_response": state.get("draft_response"),
            }
        )
        edited_response = None
        if isinstance(feedback, dict):
            edited_response = feedback.get("final_response") or feedback.get("edited_response")
        return {
            "human_feedback": feedback if isinstance(feedback, dict) else {"raw": feedback},
            "draft_response": edited_response or state.get("draft_response"),
            "human_review_required": False,
            "events": [_event(wf_id, "human_review", "resumed", "Human review completed.")],
        }

    def finalize_node(state: AgentState) -> dict[str, Any]:
        wf_id = state["workflow_id"]
        return {
            "final_response": state.get("draft_response"),
            "status": WorkflowStatus.COMPLETED,
            "events": [_event(wf_id, "workflow", "completed", "Workflow completed successfully.")],
        }

    graph = StateGraph(AgentState)
    graph.add_node("supervisor", supervisor_node)
    graph.add_node("technical_support", technical_support_node)
    graph.add_node("billing", billing_node)
    graph.add_node("research", research_node)
    graph.add_node("response_generation", response_generation_node)
    graph.add_node("review", review_node)
    graph.add_node("human_review", human_review_node)
    graph.add_node("finalize", finalize_node)

    graph.add_edge(START, "supervisor")
    graph.add_conditional_edges(
        "supervisor",
        route_specialists,
        ["technical_support", "billing", "research", "response_generation", END],
    )
    graph.add_edge("technical_support", "response_generation")
    graph.add_edge("billing", "response_generation")
    graph.add_edge("research", "response_generation")
    graph.add_conditional_edges("response_generation", lambda state: END if state.get("status") == WorkflowStatus.FAILED else "review", ["review", END])
    graph.add_conditional_edges(
        "review",
        route_after_review,
        {"human_review": "human_review", "finalize": "finalize", END: END},
    )
    graph.add_edge("human_review", "finalize")
    graph.add_edge("finalize", END)

    return graph.compile(checkpointer=checkpointer)

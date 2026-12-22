"""Reusable Python service interface for FastAPI backend integration."""

from pathlib import Path
from typing import Any
from uuid import UUID, uuid4

from langgraph.types import Command

from ai_engine.agents.six_agents import (
    BillingAgent,
    ResearchAgent,
    ResponseGenerationAgent,
    ReviewAgent,
    SupervisorAgent,
    TechnicalSupportAgent,
)
from ai_engine.configuration import Settings, get_settings
from ai_engine.memory.store import MemoryStore, get_checkpointer
from ai_engine.providers.base import ModelUsageTracker
from ai_engine.providers.gemini_provider import GeminiProvider
from ai_engine.providers.groq_provider import GroqProvider
from ai_engine.rag.pipeline import RAGPipeline
from ai_engine.schemas.models import (
    Citation,
    DocumentMetadata,
    ExecutionEvent,
    WorkflowResult,
    WorkflowStatus,
)
from ai_engine.tools.agent_tools import AgentToolkit
from ai_engine.workflows.graph import build_agentflow_graph


class AgentFlowService:
    """High-level orchestration service importable into FastAPI."""

    def __init__(
        self,
        settings: Settings | None = None,
        memory_db_path: str = ":memory:",
    ) -> None:
        self.settings = settings or get_settings()
        self.usage_tracker = ModelUsageTracker(daily_limit=self.settings.model_daily_token_limit)
        self.gemini = GeminiProvider(self.settings, usage_tracker=self.usage_tracker)
        self.groq = GroqProvider(self.settings, usage_tracker=self.usage_tracker)

        self.rag = RAGPipeline(self.settings)
        self.memory = MemoryStore(db_path=memory_db_path)
        self.toolkit = AgentToolkit(rag=self.rag, memory=self.memory)

        self.supervisor = SupervisorAgent(self.gemini)
        self.tech_agent = TechnicalSupportAgent(self.groq, self.toolkit)
        self.billing_agent = BillingAgent(self.groq, self.toolkit)
        self.research_agent = ResearchAgent(self.gemini, self.toolkit)
        self.response_agent = ResponseGenerationAgent(self.groq)
        self.review_agent = ReviewAgent(self.gemini)

        self.checkpointer = get_checkpointer(self.settings)
        self.graph = build_agentflow_graph(
            supervisor=self.supervisor,
            tech_agent=self.tech_agent,
            billing_agent=self.billing_agent,
            research_agent=self.research_agent,
            response_agent=self.response_agent,
            review_agent=self.review_agent,
            checkpointer=self.checkpointer,
        )

    def start_workflow(
        self,
        ticket_id: UUID,
        customer_id: UUID,
        message: str,
        owner_id: str | None = None,
    ) -> WorkflowResult:
        """Start a new multi-agent workflow for a customer support ticket."""
        workflow_id = uuid4()
        config = {"configurable": {"thread_id": str(workflow_id)}}
        initial_state = {
            "workflow_id": str(workflow_id),
            "ticket_id": str(ticket_id),
            "customer_id": str(customer_id),
            "owner_id": owner_id or str(customer_id),
            "customer_message": message,
            "iteration": 0,
            "max_iterations": self.settings.max_workflow_iterations,
            "status": WorkflowStatus.RUNNING,
            "findings": [],
            "citations": [],
            "events": [],
            "errors": [],
        }
        self.graph.invoke(initial_state, config=config)
        return self.get_workflow_state(workflow_id)

    def resume_workflow(
        self,
        workflow_id: UUID,
        human_input: dict[str, Any],
    ) -> WorkflowResult:
        """Resume a workflow paused for human-in-the-loop review."""
        config = {"configurable": {"thread_id": str(workflow_id)}}
        snapshot = self.graph.get_state(config)
        if not snapshot.values or not snapshot.next:
            raise RuntimeError("Workflow checkpoint is unavailable or not paused. Restore the original checkpoint database before resuming.")
        self.graph.invoke(Command(resume=human_input), config=config)
        return self.get_workflow_state(workflow_id)

    def get_workflow_state(self, workflow_id: UUID) -> WorkflowResult:
        """Retrieve the current state of a workflow."""
        config = {"configurable": {"thread_id": str(workflow_id)}}
        snapshot = self.graph.get_state(config)
        values = snapshot.values or {}

        is_interrupted = bool(snapshot.next) and "human_review" in snapshot.next or bool(
            getattr(snapshot, "tasks", None) and any(getattr(t, "interrupts", None) for t in snapshot.tasks)
        )
        status = values.get("status", WorkflowStatus.PENDING)
        if is_interrupted:
            status = WorkflowStatus.WAITING_FOR_HUMAN

        return WorkflowResult(
            workflow_id=workflow_id,
            ticket_id=UUID(values["ticket_id"]) if "ticket_id" in values else uuid4(),
            customer_id=UUID(values["customer_id"]) if "customer_id" in values else uuid4(),
            status=status,
            final_response=values.get("final_response") or (values.get("draft_response") if is_interrupted else None),
            citations=values.get("citations", []),
            events=values.get("events", []),
            human_review_required=bool(values.get("human_review_required", False) or is_interrupted),
            human_review_reason=values.get("human_review_reason"),
            errors=values.get("errors", []),
        )

    def get_workflow_events(self, workflow_id: UUID) -> list[ExecutionEvent]:
        """Return all execution events recorded for a workflow."""
        return self.get_workflow_state(workflow_id).events

    def ingest_document(
        self,
        content_or_path: str | Path,
        title: str,
        owner_id: str,
        is_file: bool = True,
        document_id: str | None = None,
    ) -> DocumentMetadata:
        """Ingest a PDF/TXT file or raw text into the RAG pipeline."""
        if is_file:
            return self.rag.ingest_file(
                file_path=content_or_path,
                owner_id=owner_id,
                title=title,
                document_id=document_id,
            )
        return self.rag.ingest_text(
            text=str(content_or_path),
            title=title,
            owner_id=owner_id,
            document_id=document_id,
        )

    def delete_document(self, document_id: str, owner_id: str) -> bool:
        """Delete a document if owned by owner_id."""
        return self.rag.delete_document(document_id=document_id, owner_id=owner_id)

    def search_documents(
        self,
        query: str,
        owner_id: str,
        top_k: int = 5,
    ) -> list[Citation]:
        """Search documents accessible to owner_id."""
        return self.rag.search(query=query, owner_id=owner_id, top_k=top_k)

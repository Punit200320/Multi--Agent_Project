"""Tool implementations for AgentFlow AI specialist agents."""

from typing import Any

from ai_engine.memory.store import MemoryStore
from ai_engine.rag.pipeline import RAGPipeline


class AgentToolkit:
    """Provides the 8 domain tools backed by RAG, MemoryStore, and mock billing data."""

    def __init__(self, rag: RAGPipeline, memory: MemoryStore) -> None:
        self.rag = rag
        self.memory = memory

    def search_knowledge_base(self, query: str, owner_id: str, top_k: int = 5) -> list[dict[str, Any]]:
        citations = self.rag.search(query=query, owner_id=owner_id, top_k=top_k)
        return [c.model_dump() for c in citations]

    def get_customer_history(self, customer_id: str) -> dict[str, Any]:
        return self.memory.get_customer_profile(customer_id)

    def get_ticket_status(self, ticket_id: str) -> dict[str, Any]:
        return {
            "ticket_id": ticket_id,
            "status": "open",
            "priority": "normal",
        }

    def get_payment_status(self, customer_id: str, transaction_id: str | None = None) -> dict[str, Any]:
        """Return simulated transaction status. Never executes real payments or refunds."""
        return {
            "customer_id": customer_id,
            "transaction_id": transaction_id or "txn_sim_001",
            "status": "settled",
            "amount_usd": 49.00,
            "simulated": True,
        }

    def retrieve_subscription_details(self, customer_id: str) -> dict[str, Any]:
        """Return simulated subscription details."""
        return {
            "customer_id": customer_id,
            "plan": "pro_monthly",
            "status": "active",
            "renewal_date": "2027-01-15",
            "simulated": True,
        }

    def search_previous_resolutions(self, query: str, top_k: int = 3) -> list[dict[str, Any]]:
        return self.memory.search_similar_cases(query=query, top_k=top_k)

    def create_response_draft(self, findings: list[str], citations: list[dict[str, Any]]) -> str:
        joined = "\n".join(f"- {f}" for f in findings)
        cite_str = ", ".join(c.get("title", "Doc") for c in citations[:3]) if citations else "Internal KB"
        return f"Draft Response:\n{joined}\n\nSources: {cite_str}"

    def request_human_review(self, reason: str) -> dict[str, Any]:
        return {"human_review_required": True, "reason": reason}

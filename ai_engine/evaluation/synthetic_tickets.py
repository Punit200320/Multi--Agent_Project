"""Generate 100 synthetic customer support tickets for evaluation."""

from uuid import uuid4


def generate_synthetic_tickets(count: int = 100) -> list[dict[str, str]]:
    """Return `count` synthetic tickets spanning technical, billing, research, and multi-issue cases."""
    templates = [
        ("technical", "I am getting a 401 API error when calling the /v1/workflows endpoint."),
        ("billing", "I was charged twice on my latest invoice and need a refund."),
        ("research", "Where can I find the documentation for configuring pgvector?"),
        ("multi", "My login fails with 500 error and my subscription billing status looks wrong."),
        ("technical", "The SDK times out after 30 seconds during document ingestion."),
    ]
    tickets: list[dict[str, str]] = []
    for i in range(count):
        category, text = templates[i % len(templates)]
        tickets.append(
            {
                "ticket_id": str(uuid4()),
                "customer_id": str(uuid4()),
                "category": category,
                "message": f"[Ticket #{i + 1}] {text}",
            }
        )
    return tickets

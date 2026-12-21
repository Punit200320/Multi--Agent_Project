# AgentFlow AI — Multi-Agent Orchestration Engine

AgentFlow AI is a modular, LangGraph-based multi-agent customer support orchestration engine built for FastAPI integration.

## Architecture

- **Six Agents**: Supervisor (Gemini), Technical Support (Groq GPT-OSS), Billing (Groq GPT-OSS), Research (Gemini), Response Generation (Groq GPT-OSS), Review (Gemini).
- **LangGraph Orchestration**: `StateGraph` with shared `AgentState`, parallel specialist routing (`Send`), PostgreSQL/in-memory checkpointing, max-iteration guards, and human-in-the-loop `interrupt`/`Command(resume=...)`.
- **RAG Pipeline**: PDF/TXT extraction, chunking, Gemini embeddings (with deterministic mock fallback), cosine similarity search, and `owner_id` authorization.
- **Persistent Memory**: SQLite/PostgreSQL-backed customer profiles, conversation history, and semantic case retrieval.

## Local Setup

```bash
python -m venv .venv
.\.venv\Scripts\activate
pip install -r requirements.txt
copy .env.example .env
pytest ai_engine/tests
```

## FastAPI Integration

```python
from uuid import uuid4
from ai_engine import AgentFlowService

service = AgentFlowService()
result = service.start_workflow(
    ticket_id=uuid4(),
    customer_id=uuid4(),
    message="I got a 401 API error and need a refund.",
)
```

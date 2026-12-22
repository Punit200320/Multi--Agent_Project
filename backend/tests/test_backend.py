"""Comprehensive tests for AgentFlow AI FastAPI backend."""

import os
from uuid import uuid4

os.environ["MOCK_LLM"] = "true"
os.environ["DATABASE_URL"] = "sqlite:///./test_backend.db"
os.environ["QUEUE_BACKEND"] = "inline"

from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from backend.core.security import redact_secrets
from backend.db.session import Base, get_db
from backend.main import create_app

_engine = create_engine("sqlite:///./test_backend.db", connect_args={"check_same_thread": False})
_TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=_engine)
Base.metadata.drop_all(bind=_engine)
Base.metadata.create_all(bind=_engine)


def _override_get_db():
    db = _TestingSessionLocal()
    try:
        yield db
    finally:
        db.close()


app = create_app()
app.dependency_overrides[get_db] = _override_get_db
client = TestClient(app)


def _register_and_login(email: str, role: str = "customer") -> str:
    resp = client.post(
        "/api/auth/register",
        json={
            "email": email,
            "full_name": "Test User",
            "password": "StrongPassword123!",
            "role": "customer",
        },
    )
    assert resp.status_code == 201
    if role != "customer":
        from backend.models.entities import User
        from backend.core.security import create_access_token
        from sqlalchemy import select
        with _TestingSessionLocal() as db:
            user = db.scalar(select(User).where(User.email == email))
            user.role = role
            db.commit()
            return create_access_token(user.id, role)
    return resp.json()["access_token"]


def test_health_and_secret_redaction() -> None:
    assert client.get("/health").json() == {"status": "ok"}
    redacted = redact_secrets("key=gsk_abcdefghij123456 db=postgresql://user:pass@host/db")
    assert "gsk_" not in redacted
    assert "postgresql://" not in redacted


def test_auth_register_login_me() -> None:
    token = _register_and_login(f"user_{uuid4()}@example.com")
    me = client.get("/api/auth/me", headers={"Authorization": f"Bearer {token}"})
    assert me.status_code == 200
    assert me.json()["role"] == "customer"


def test_ticket_ownership_and_rbac() -> None:
    token_a = _register_and_login(f"a_{uuid4()}@example.com", "customer")
    token_b = _register_and_login(f"b_{uuid4()}@example.com", "customer")

    t_resp = client.post(
        "/api/tickets",
        json={"subject": "API 401", "description": "Getting 401 on login"},
        headers={"Authorization": f"Bearer {token_a}"},
    )
    assert t_resp.status_code == 201
    ticket_id = t_resp.json()["id"]

    # Customer B cannot access Customer A's ticket
    forbidden = client.get(f"/api/tickets/{ticket_id}", headers={"Authorization": f"Bearer {token_b}"})
    assert forbidden.status_code == 403

    # Customer cannot access admin analytics
    analytics_forbidden = client.get("/api/analytics", headers={"Authorization": f"Bearer {token_a}"})
    assert analytics_forbidden.status_code == 200
    assert analytics_forbidden.json()["total_tickets"] == 1


def test_ticket_process_and_human_review_resume() -> None:
    cust_token = _register_and_login(f"cust_{uuid4()}@example.com", "customer")
    admin_token = _register_and_login(f"admin_{uuid4()}@example.com", "admin")

    t_resp = client.post(
        "/api/tickets",
        json={"subject": "Refund", "description": "Please issue a refund for my last payment."},
        headers={"Authorization": f"Bearer {cust_token}"},
    )
    ticket_id = t_resp.json()["id"]

    proc = client.post(
        f"/api/tickets/{ticket_id}/process",
        headers={"Authorization": f"Bearer {cust_token}"},
    )
    assert proc.status_code == 202
    run_id = proc.json()["id"]
    assert proc.json()["status"] == "AWAITING_REVIEW"

    reviews = client.get("/api/reviews", headers={"Authorization": f"Bearer {admin_token}"})
    assert reviews.status_code == 200
    assert reviews.json()["total"] >= 1

    resumed = client.post(
        f"/api/runs/{run_id}/resume",
        json={"approved": True, "final_response": "Refund approved by admin."},
        headers={"Authorization": f"Bearer {admin_token}"},
    )
    assert resumed.status_code == 200
    assert resumed.json()["status"] == "COMPLETED"
    assert resumed.json()["final_response"] == "Refund approved by admin."


def test_documents_upload_and_delete() -> None:
    token = _register_and_login(f"doc_{uuid4()}@example.com", "customer")
    up = client.post(
        "/api/documents",
        files={"file": ("guide.txt", b"Reset your API key in settings.", "text/plain")},
        data={"title": "API Guide"},
        headers={"Authorization": f"Bearer {token}"},
    )
    assert up.status_code == 201
    doc_id = up.json()["id"]

    listed = client.get("/api/documents", headers={"Authorization": f"Bearer {token}"})
    assert listed.status_code == 200
    assert listed.json()["total"] == 1

    deleted = client.delete(f"/api/documents/{doc_id}", headers={"Authorization": f"Bearer {token}"})
    assert deleted.status_code == 204


def test_internal_job_signature_required() -> None:
    resp = client.post(
        "/internal/jobs/execute",
        json={
            "job_id": str(uuid4()),
            "idempotency_key": "k1",
            "job_type": "process_ticket",
            "payload": {},
        },
    )
    assert resp.status_code == 401

def test_registration_cannot_create_admin():
    resp = client.post("/api/auth/register", json={"email": f"bad_{uuid4()}@example.com", "full_name":"Test", "password":"Strong123!", "role":"admin"})
    assert resp.status_code == 403

def test_persistent_rag_reloads(tmp_path):
    from ai_engine.configuration import Settings
    from ai_engine.rag.pipeline import RAGPipeline
    settings=Settings(mock_llm=True, persist_rag=True, database_url=f"sqlite:///{tmp_path/'rag.db'}")
    first=RAGPipeline(settings)
    document=first.ingest_text("Reset API key from settings.", "Testing", "owner")
    second=RAGPipeline(settings)
    assert second.search("API key", "owner")[0].document_id == document.document_id
    assert not second.search("API key", "other")
    assert second.delete_document(document.document_id,"owner")
    assert not RAGPipeline(settings).search("API key","owner")

def test_pdf_empty_upload_returns_400():
    token=_register_and_login(f"pdf_{uuid4()}@example.com")
    r=client.post("/api/documents", files={"file":("bad.pdf",b"not a pdf","application/pdf")}, headers={"Authorization":f"Bearer {token}"})
    assert r.status_code==400

def test_ticket_cases_and_retry(monkeypatch):
    from backend.services import ai_bridge
    token = _register_and_login(f"cases_{uuid4()}@example.com")
    headers = {"Authorization": f"Bearer {token}"}
    for subject, desc, expected in [
        ("Unable to log in", "401 Unauthorized error", "COMPLETED"),
        ("Billing issue", "Return my money", "AWAITING_REVIEW"),
        ("API documentation", "How to generate an API key?", "COMPLETED"),
        ("Premium subscription not activated", "Payment successful but API error 403; check policy and refund", "AWAITING_REVIEW"),
        ("Hello", "How to contact support?", "COMPLETED"),
    ]:
        ticket = client.post("/api/tickets", json={"subject":subject,"description":desc}, headers=headers).json()
        run = client.post(f"/api/tickets/{ticket['id']}/process",headers=headers).json()
        assert run["status"] == expected, run
        assert run["events_json"] and run["final_response"]
    ticket = client.post("/api/tickets",json={"subject":"Login failed","description":"401 error"},headers=headers).json()
    def missing_key():
        raise ValueError("GOOGLE API key is required when MOCK_LLM=false.")
    with monkeypatch.context() as mp:
        mp.setattr(ai_bridge, "get_ai_engine", missing_key)
        failed = client.post(f"/api/tickets/{ticket['id']}/process", headers=headers).json()
        assert failed["status"] == "FAILED"
        assert "GOOGLE_API_KEY" in failed["errors_json"][0]
        assert failed["events_json"][0]["event_type"] == "error"
    retried = client.post(f"/api/tickets/{ticket['id']}/process",headers=headers).json()
    assert retried["status"] == "COMPLETED" and retried["id"] != failed["id"]

def test_response_failure_keeps_trace(monkeypatch):
    from backend.services.ai_bridge import get_ai_engine
    from ai_engine.providers.base import ModelProviderError
    engine = get_ai_engine()
    def failed(*args):
        raise ModelProviderError("Model failed. Provider quota reached.")
    with monkeypatch.context() as mp:
        mp.setattr(engine.response_agent,"run",failed)
        result = engine.start_workflow(uuid4(),uuid4(),"Login 401 error")
    assert result.status.value == "failed"
    assert any(e.agent == "technical_support" for e in result.events)
    assert any(e.agent == "response_generation" and e.event_type == "error" for e in result.events)
    assert "quota" in result.errors[0]

def test_missing_sqlite_checkpoint_module_fallback(tmp_path, monkeypatch):
    import sys
    from ai_engine.configuration import Settings
    from ai_engine.service import AgentFlowService
    from ai_engine.memory.store import checkpoint_info
    monkeypatch.setitem(sys.modules, "langgraph.checkpoint.sqlite", None)
    cfg = Settings(mock_llm=True, environment="development", queue_backend="inline", use_postgres_checkpointer=False,
                   sqlite_checkpoint_path=str(tmp_path/"missing.db"), database_url=f"sqlite:///{tmp_path/'test.db'}")
    engine = AgentFlowService(cfg)
    assert checkpoint_info()["checkpoint"] == "In-memory (temporary)"
    assert checkpoint_info()["checkpoint_warning"]
    result = engine.start_workflow(uuid4(), uuid4(), "Login error 401")
    assert result.status.value == "completed", result
    refund = engine.start_workflow(uuid4(), uuid4(), "Refund my payment")
    assert refund.status.value == "waiting_for_human"
    resumed = engine.resume_workflow(refund.workflow_id, {"approved": True, "final_response":"Approved demo response"})
    assert resumed.status.value == "completed"
    import pytest
    with pytest.raises(ModuleNotFoundError):
        AgentFlowService(cfg.model_copy(update={"environment":"production"}))

def test_old_gemini_models_and_missing_module_diagnostic():
    from ai_engine.configuration import Settings
    from ai_engine.diagnostics import describe_error
    cfg = Settings(gemini_model_primary="gemini-2.5-flash", gemini_model_fallback="models/gemini-2.0-flash")
    assert cfg.gemini_model_primary == "gemini-3.8-flash"
    assert cfg.gemini_model_fallback == "gemini-3.5-flash-lite"
    exc = ModuleNotFoundError("No module named 'langgraph.checkpoint.sqlite'", name="langgraph.checkpoint.sqlite")
    assert "langgraph.checkpoint.sqlite" in describe_error(exc)

from celery import Celery
from uuid import UUID
from backend.core.config import get_backend_settings
from backend.db.session import SessionLocal
from backend.services.ai_bridge import process_ticket_job
app = Celery("agentflow", broker=get_backend_settings().redis_url)
@app.task(name="agentflow.execute_job")
def execute_job(job_id, idempotency_key, job_type, payload):
    with SessionLocal() as db:
        return process_ticket_job(db, UUID(job_id), idempotency_key, payload)

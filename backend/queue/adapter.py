"""Shared queue adapter interface for local (Celery/Redis) and cloud (Upstash QStash)."""

import hmac
import hashlib
from abc import ABC, abstractmethod
from typing import Any
from uuid import UUID

import httpx

from backend.core.config import BackendSettings, get_backend_settings


class QueueAdapter(ABC):
    """Abstract job queue interface."""

    @abstractmethod
    def enqueue(
        self,
        job_id: UUID,
        idempotency_key: str,
        job_type: str,
        payload: dict[str, Any],
    ) -> dict[str, Any]:
        """Enqueue a background job."""


class InlineQueueAdapter(QueueAdapter):
    """Executes jobs synchronously in-process (used for local tests)."""

    def __init__(self, executor=None) -> None:
        self.executor = executor

    def enqueue(
        self,
        job_id: UUID,
        idempotency_key: str,
        job_type: str,
        payload: dict[str, Any],
    ) -> dict[str, Any]:
        if self.executor is not None:
            return self.executor(job_id, idempotency_key, job_type, payload)
        return {"status": "queued_inline", "job_id": str(job_id)}


class CeleryQueueAdapter(QueueAdapter):
    """Dispatches jobs to Redis via Celery."""

    def __init__(self, redis_url: str) -> None:
        self.redis_url = redis_url

    def enqueue(
        self,
        job_id: UUID,
        idempotency_key: str,
        job_type: str,
        payload: dict[str, Any],
    ) -> dict[str, Any]:
        from celery import Celery

        app = Celery("agentflow", broker=self.redis_url, backend=self.redis_url)
        task = app.send_task(
            "agentflow.execute_job",
            args=[str(job_id), idempotency_key, job_type, payload],
        )
        return {"status": "queued_celery", "task_id": task.id}


class QStashQueueAdapter(QueueAdapter):
    """Dispatches signed HTTP jobs via Upstash QStash."""

    def __init__(self, settings: BackendSettings) -> None:
        self.settings = settings

    def enqueue(
        self,
        job_id: UUID,
        idempotency_key: str,
        job_type: str,
        payload: dict[str, Any],
    ) -> dict[str, Any]:
        target_url = f"{self.settings.public_base_url.rstrip('/')}/internal/jobs/execute"
        publish_url = f"{self.settings.qstash_url.rstrip('/')}/v2/publish/{target_url}"
        headers = {
            "Authorization": f"Bearer {self.settings.qstash_token}",
            "Upstash-Deduplication-Id": idempotency_key,
            "Upstash-Retries": "3",
            "Upstash-Forward-X-Internal-Job-Secret": self.settings.internal_job_secret,
        }
        body = {
            "job_id": str(job_id),
            "idempotency_key": idempotency_key,
            "job_type": job_type,
            "payload": payload,
        }
        with httpx.Client(timeout=10.0) as client:
            resp = client.post(publish_url, json=body, headers=headers)
            resp.raise_for_status()
            return {"status": "queued_qstash", "response": resp.json()}


def verify_internal_signature(
    secret_header: str | None,
    settings: BackendSettings | None = None,
) -> bool:
    """Verify internal job endpoint caller secret using constant-time comparison."""
    cfg = settings or get_backend_settings()
    if not secret_header:
        return False
    return hmac.compare_digest(secret_header, cfg.internal_job_secret)


def get_queue_adapter(settings: BackendSettings | None = None) -> QueueAdapter:
    cfg = settings or get_backend_settings()
    if cfg.queue_backend == "celery":
        return CeleryQueueAdapter(cfg.redis_url)
    if cfg.queue_backend == "qstash":
        return QStashQueueAdapter(cfg)
    return InlineQueueAdapter()

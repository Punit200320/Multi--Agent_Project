"""Base model provider with retries, backoff, fallback, and usage tracking."""

import logging
from ai_engine.diagnostics import describe_error
import time
from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from typing import Any, Type, TypeVar

from pydantic import BaseModel

logger = logging.getLogger(__name__)

T = TypeVar("T", bound=BaseModel)


class DailyTokenLimitExceededError(RuntimeError):
    """Raised when the configured daily token budget is exceeded."""


class ModelProviderError(RuntimeError):
    """Raised when both primary and fallback models fail."""


@dataclass
class ModelCallMetrics:
    """Latency and token usage for a single model invocation."""

    model_name: str
    latency_ms: float
    prompt_tokens: int = 0
    completion_tokens: int = 0
    total_tokens: int = 0
    used_fallback: bool = False


@dataclass
class ModelUsageTracker:
    """Tracks daily token usage and call metrics."""

    daily_limit: int = 500_000
    total_tokens_used: int = 0
    call_history: list[ModelCallMetrics] = field(default_factory=list)

    def check_budget(self) -> None:
        if self.total_tokens_used >= self.daily_limit:
            raise DailyTokenLimitExceededError(
                f"Daily token limit ({self.daily_limit}) reached: {self.total_tokens_used}"
            )

    def record(self, metrics: ModelCallMetrics) -> None:
        self.total_tokens_used += metrics.total_tokens
        self.call_history.append(metrics)


class BaseModelProvider(ABC):
    """Abstract provider with bounded retries, exponential backoff, and fallback."""

    def __init__(
        self,
        primary_model: str,
        fallback_model: str,
        timeout_seconds: int = 30,
        max_retries: int = 3,
        mock_mode: bool = True,
        usage_tracker: ModelUsageTracker | None = None,
    ) -> None:
        self.primary_model = primary_model
        self.fallback_model = fallback_model
        self.timeout_seconds = timeout_seconds
        self.max_retries = max_retries
        self.mock_mode = mock_mode
        self.usage_tracker = usage_tracker or ModelUsageTracker()

    @abstractmethod
    def _invoke_live(
        self,
        model_name: str,
        prompt: str,
        schema: Type[T] | None = None,
    ) -> tuple[Any, int, int]:
        """Invoke the live model API. Returns (result, prompt_tokens, completion_tokens)."""

    @abstractmethod
    def _invoke_mock(
        self,
        prompt: str,
        schema: Type[T] | None = None,
    ) -> Any:
        """Return a deterministic mock response."""

    def generate(
        self,
        prompt: str,
        schema: Type[T] | None = None,
    ) -> tuple[Any, ModelCallMetrics]:
        """Generate a response with retries, exponential backoff, and fallback."""
        self.usage_tracker.check_budget()

        if self.mock_mode:
            start = time.perf_counter()
            result = self._invoke_mock(prompt, schema=schema)
            latency_ms = (time.perf_counter() - start) * 1000.0
            metrics = ModelCallMetrics(
                model_name=f"mock:{self.primary_model}",
                latency_ms=latency_ms,
                prompt_tokens=len(prompt.split()),
                completion_tokens=20,
                total_tokens=len(prompt.split()) + 20,
                used_fallback=False,
            )
            self.usage_tracker.record(metrics)
            return result, metrics

        models_to_try = [self.primary_model]
        if self.fallback_model and self.fallback_model != self.primary_model:
            models_to_try.append(self.fallback_model)

        last_error: Exception | None = None
        for idx, model_name in enumerate(models_to_try):
            used_fallback = idx > 0
            for attempt in range(self.max_retries):
                try:
                    start = time.perf_counter()
                    result, p_tok, c_tok = self._invoke_live(model_name, prompt, schema=schema)
                    if schema is not None:
                        result = schema.model_validate(result)
                    elif not str(result or "").strip():
                        raise ValueError("Empty model output")
                    latency_ms = (time.perf_counter() - start) * 1000.0
                    metrics = ModelCallMetrics(
                        model_name=model_name,
                        latency_ms=latency_ms,
                        prompt_tokens=p_tok,
                        completion_tokens=c_tok,
                        total_tokens=p_tok + c_tok,
                        used_fallback=used_fallback,
                    )
                    self.usage_tracker.record(metrics)
                    return result, metrics
                except Exception as exc:
                    last_error = exc
                    logger.warning(
                        "Model %s failed (attempt %d/%d): %s",
                        model_name,
                        attempt + 1,
                        self.max_retries,
                        type(exc).__name__,
                    )
                    if attempt < self.max_retries - 1:
                        time.sleep(min(2**attempt * 0.25, 4.0))

        raise ModelProviderError(f"Model {self.primary_model} failed. {describe_error(last_error)}") from last_error

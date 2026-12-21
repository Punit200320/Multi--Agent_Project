"""Google Gemini model provider."""

from typing import Any, Type, TypeVar

from pydantic import BaseModel

from ai_engine.configuration import Settings, get_settings
from ai_engine.providers.base import BaseModelProvider, ModelUsageTracker
from ai_engine.schemas.models import (
    AgentRole,
    ReviewResult,
    SpecialistFinding,
    SupervisorDecision,
    TaskItem,
)

T = TypeVar("T", bound=BaseModel)


class GeminiProvider(BaseModelProvider):
    """Google Gemini provider with structured output and mock fallback."""

    def __init__(
        self,
        settings: Settings | None = None,
        usage_tracker: ModelUsageTracker | None = None,
    ) -> None:
        cfg = settings or get_settings()
        use_mock = cfg.mock_llm
        if not use_mock and not cfg.google_api_key.strip():
            raise ValueError("GOOGLE API key is required when MOCK_LLM=false.")
        super().__init__(
            primary_model=cfg.gemini_model_primary,
            fallback_model=cfg.gemini_model_fallback,
            timeout_seconds=cfg.model_timeout_seconds,
            max_retries=cfg.model_max_retries,
            mock_mode=use_mock,
            usage_tracker=usage_tracker,
        )
        self.api_key = cfg.google_api_key

    def _invoke_live(
        self,
        model_name: str,
        prompt: str,
        schema: Type[T] | None = None,
    ) -> tuple[Any, int, int]:
        from langchain_google_genai import ChatGoogleGenerativeAI

        llm = ChatGoogleGenerativeAI(
            model=model_name,
            google_api_key=self.api_key,
            timeout=self.timeout_seconds,
            temperature=0.1,
        )
        if schema is not None:
            structured = llm.with_structured_output(schema)
            result = structured.invoke(prompt)
            return result, len(prompt.split()), 50
        response = llm.invoke(prompt)
        content = getattr(response, "content", str(response))
        return content, len(prompt.split()), len(str(content).split())

    def _invoke_mock(
        self,
        prompt: str,
        schema: Type[T] | None = None,
    ) -> Any:
        lower = prompt.lower().split("customer request:", 1)[-1] if schema is SupervisorDecision else prompt.lower()
        if schema is SupervisorDecision:
            tasks: list[TaskItem] = []
            if any(k in lower for k in ["login", "api", "error", "500", "401", "timeout", "bug"]):
                tasks.append(
                    TaskItem(
                        description="Investigate technical/API/login issue: " + lower,
                        assigned_agent="technical_support",
                    )
                )
            if any(k in lower for k in ["refund", "billing", "charge", "invoice", "subscription", "payment"]):
                desc = "Investigate refund/billing/payment issue" if "refund" in lower else "Investigate billing/payment/subscription issue"
                tasks.append(
                    TaskItem(
                        description=desc + ": " + lower,
                        assigned_agent="billing",
                    )
                )
            if any(k in lower for k in ["policy", "docs", "documentation", "how to", "guide", "research"]) or not tasks:
                tasks.append(
                    TaskItem(
                        description="Search knowledge base for relevant documentation: " + lower,
                        assigned_agent="research",
                    )
                )
            return SupervisorDecision(
                intent="customer_support_resolution",
                tasks=tasks,
                execution_mode="parallel" if len(tasks) > 1 else "sequential",
                reasoning="Mock supervisor routed request based on detected keywords.",
                requires_human_review=False,
            )

        if schema is SpecialistFinding:
            return SpecialistFinding(
                agent=AgentRole.RESEARCH,
                summary="Retrieved relevant documentation from knowledge base.",
                recommendations=["Review the cited documentation for configuration steps."],
                confidence=0.88,
                escalate_to_human=False,
            )

        if schema is ReviewResult:
            requires_hr = "escalate" in lower or "refund" in lower and "over $500" in lower
            return ReviewResult(
                approved=not requires_hr,
                issues_found=[],
                unsupported_claims=[],
                policy_violations=[],
                requires_human_review=requires_hr,
                human_review_reason="Sensitive action detected during review." if requires_hr else None,
                feedback="Response verified against specialist findings.",
            )

        return "Mock Gemini response."

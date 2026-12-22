"""Groq model provider (GPT-OSS 20B primary, 120B fallback)."""

from typing import Any, Type, TypeVar

from pydantic import BaseModel

from ai_engine.configuration import Settings, get_settings
from ai_engine.providers.base import BaseModelProvider, ModelUsageTracker
from ai_engine.schemas.models import AgentRole, SpecialistFinding

T = TypeVar("T", bound=BaseModel)


class GroqProvider(BaseModelProvider):
    """Groq provider with structured output and mock fallback."""

    def __init__(
        self,
        settings: Settings | None = None,
        usage_tracker: ModelUsageTracker | None = None,
    ) -> None:
        cfg = settings or get_settings()
        use_mock = cfg.mock_llm
        if not use_mock and not cfg.groq_api_key.strip():
            raise ValueError("GROQ API key is required when MOCK_LLM=false.")
        super().__init__(
            primary_model=cfg.groq_model_primary,
            fallback_model=cfg.groq_model_fallback,
            timeout_seconds=cfg.model_timeout_seconds,
            max_retries=cfg.model_max_retries,
            mock_mode=use_mock,
            usage_tracker=usage_tracker,
        )
        self.api_key = cfg.groq_api_key

    def _invoke_live(
        self,
        model_name: str,
        prompt: str,
        schema: Type[T] | None = None,
    ) -> tuple[Any, int, int]:
        from langchain_groq import ChatGroq

        llm = ChatGroq(
            model=model_name,
            groq_api_key=self.api_key,
            timeout=self.timeout_seconds,
            temperature=0.1,
        )
        if schema is not None:
            structured = llm.with_structured_output(schema, method="json_schema", strict=False) if model_name.startswith("openai/gpt-oss-") else llm.with_structured_output(schema)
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
        lower = prompt.lower()
        task_part = lower.split("task:", 1)[-1] if "task:" in lower else lower
        if schema is SpecialistFinding:
            if lower.startswith("you are the billing agent"):
                escalate = "refund" in task_part or "chargeback" in task_part or "dispute" in task_part or "return my money" in task_part
                return SpecialistFinding(
                    agent=AgentRole.BILLING,
                    summary="Analyzed billing account and simulated transaction status.",
                    recommendations=[
                        "Verify transaction status and apply standard refund policy.",
                    ],
                    confidence=0.9,
                    escalate_to_human=escalate,
                    escalation_reason="Sensitive payment/refund action requires human approval." if escalate else None,
                )
            return SpecialistFinding(
                agent=AgentRole.TECHNICAL_SUPPORT,
                summary="Diagnosed technical issue and checked API/login error logs.",
                recommendations=[
                    "Refresh API credentials and verify endpoint authentication headers.",
                ],
                confidence=0.91,
                escalate_to_human=False,
            )

        return (
            "Thank you for contacting AgentFlow Support. Based on our investigation, "
            "we have reviewed your request and provided the recommended resolution steps "
            "along with supporting documentation."
        )

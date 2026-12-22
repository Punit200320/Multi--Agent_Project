"""Explicit AI configuration check. Never print credentials."""
from ai_engine.configuration import get_settings
from ai_engine.providers.gemini_provider import GeminiProvider
from ai_engine.providers.groq_provider import GroqProvider
from ai_engine.schemas.models import SupervisorDecision, SpecialistFinding
from ai_engine.diagnostics import describe_error
from ai_engine.prompts.templates import SUPERVISOR_PROMPT, TECHNICAL_SUPPORT_PROMPT

def main():
    cfg = get_settings()
    print("Mode:", "mock (no external calls)" if cfg.mock_llm else "live (small real API calls)")
    failed = False
    for provider, schema, prompt in [(GeminiProvider, SupervisorDecision, SUPERVISOR_PROMPT.format(request="Login gives 401")), (GroqProvider, SpecialistFinding, TECHNICAL_SUPPORT_PROMPT.format(context="No account data.",task="Investigate login 401"))]:
        try:
            instance = provider(cfg)
            _, metrics = instance.generate(prompt, schema)
            print(f"{provider.__name__}: OK ({metrics.model_name})")
        except Exception as exc:
            failed = True
            print(f"{provider.__name__}: FAILED — {describe_error(exc)}")
    return int(failed)

if __name__ == "__main__":
    raise SystemExit(main())

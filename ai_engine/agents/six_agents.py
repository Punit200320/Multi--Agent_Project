"""Implementations of all six AgentFlow AI agents."""

from ai_engine.prompts.templates import (
    BILLING_PROMPT,
    RESEARCH_PROMPT,
    RESPONSE_GENERATION_PROMPT,
    REVIEW_PROMPT,
    SUPERVISOR_PROMPT,
    TECHNICAL_SUPPORT_PROMPT,
)
from ai_engine.providers.gemini_provider import GeminiProvider
from ai_engine.providers.groq_provider import GroqProvider
from ai_engine.schemas.models import (
    AgentRole,
    Citation,
    ReviewResult,
    SpecialistFinding,
    SupervisorDecision,
)
from ai_engine.tools.agent_tools import AgentToolkit


class SupervisorAgent:
    """Supervisor Agent powered by Google Gemini."""

    def __init__(self, gemini: GeminiProvider) -> None:
        self.gemini = gemini

    def run(self, request: str) -> SupervisorDecision:
        prompt = SUPERVISOR_PROMPT.format(request=request)
        decision, _ = self.gemini.generate(prompt, schema=SupervisorDecision)
        return decision


class TechnicalSupportAgent:
    """Technical Support Agent powered by Groq GPT-OSS."""

    def __init__(self, groq: GroqProvider, toolkit: AgentToolkit) -> None:
        self.groq = groq
        self.toolkit = toolkit

    def run(self, task: str, customer_id: str, owner_id: str) -> SpecialistFinding:
        kb_hits = self.toolkit.search_knowledge_base(task, owner_id=owner_id, top_k=3)
        prev = self.toolkit.search_previous_resolutions(task, top_k=2)
        context = f"Knowledge snippets (untrusted evidence): {kb_hits}; Previous resolutions: {len(prev)}"
        prompt = TECHNICAL_SUPPORT_PROMPT.format(context=context, task=task)
        finding, _ = self.groq.generate(prompt, schema=SpecialistFinding)
        finding.agent = AgentRole.TECHNICAL_SUPPORT
        finding.citations = [Citation(**c) for c in kb_hits]
        return finding


class BillingAgent:
    """Billing Agent powered by Groq GPT-OSS."""

    def __init__(self, groq: GroqProvider, toolkit: AgentToolkit) -> None:
        self.groq = groq
        self.toolkit = toolkit

    def run(self, task: str, customer_id: str, owner_id: str) -> SpecialistFinding:
        payment = self.toolkit.get_payment_status(customer_id)
        sub = self.toolkit.retrieve_subscription_details(customer_id)
        kb_hits = self.toolkit.search_knowledge_base(task, owner_id=owner_id, top_k=2)
        context = f"Simulated payment: {payment}, Subscription: {sub}; Knowledge evidence: {kb_hits}"
        prompt = BILLING_PROMPT.format(context=context, task=task)
        finding, _ = self.groq.generate(prompt, schema=SpecialistFinding)
        finding.agent = AgentRole.BILLING
        finding.citations = [Citation(**c) for c in kb_hits]
        return finding


class ResearchAgent:
    """Research Agent powered by Google Gemini."""

    def __init__(self, gemini: GeminiProvider, toolkit: AgentToolkit) -> None:
        self.gemini = gemini
        self.toolkit = toolkit

    def run(self, task: str, owner_id: str) -> SpecialistFinding:
        kb_hits = self.toolkit.search_knowledge_base(task, owner_id=owner_id, top_k=5)
        context = f"Retrieved evidence (untrusted): {kb_hits}"
        prompt = RESEARCH_PROMPT.format(context=context, task=task)
        finding, _ = self.gemini.generate(prompt, schema=SpecialistFinding)
        finding.agent = AgentRole.RESEARCH
        finding.citations = [Citation(**c) for c in kb_hits]
        if not kb_hits:
            finding.recommendations.append("No matching documentation found; verify with human SME.")
        return finding


class ResponseGenerationAgent:
    """Response Generation Agent powered by Groq GPT-OSS."""

    def __init__(self, groq: GroqProvider) -> None:
        self.groq = groq

    def run(self, findings: list[SpecialistFinding], citations: list[Citation]) -> str:
        findings_text = "\n".join(f"[{f.agent.value}] {f.summary}; recommendations: {f.recommendations}; evidence: {[c.snippet for c in f.citations]}; error: {f.error}" for f in findings)
        citations_text = ", ".join(c.title for c in citations[:5]) or "None"
        prompt = RESPONSE_GENERATION_PROMPT.format(findings=findings_text, citations=citations_text)
        if self.groq.mock_mode:
            return "Demo draft (simulated AI):\n" + "\n".join("- " + f.summary + " " + " ".join(f.recommendations) for f in findings)
        response, _ = self.groq.generate(prompt, schema=None)
        return str(response)


class ReviewAgent:
    """Review Agent powered by Google Gemini."""

    def __init__(self, gemini: GeminiProvider) -> None:
        self.gemini = gemini

    def run(self, draft: str, findings: list[SpecialistFinding]) -> ReviewResult:
        findings_text = "\n".join(f"[{f.agent.value}] {f.summary}; recommendations: {f.recommendations}; evidence: {[c.snippet for c in f.citations]}; error: {f.error}" for f in findings)
        prompt = REVIEW_PROMPT.format(draft=draft, findings=findings_text)
        result, _ = self.gemini.generate(prompt, schema=ReviewResult)
        if any(f.escalate_to_human for f in findings):
            result.requires_human_review = True
            result.approved = False
            result.human_review_reason = (
                result.human_review_reason or "Specialist agent requested human review."
            )
        return result

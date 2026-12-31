"""Provider routing with a deterministic fallback."""

from __future__ import annotations

import os

from pydantic import BaseModel, ConfigDict, Field

from modules.ai.diagnostics import GeminiDiagnostic, diagnose_gemini_error
from modules.ai.providers import (
    AIProvider,
    AnthropicProvider,
    GeminiProvider,
    MockProvider,
    OpenAIProvider,
)
from modules.ai.providers.anthropic_provider import DEFAULT_ANTHROPIC_MODEL
from modules.ai.providers.openai_provider import DEFAULT_OPENAI_MODEL
from modules.ai.requirement_review import ProviderMeaningReader
from modules.ai.setup import (
    default_ai_provider,
    gemini_key_source,
    gemini_model,
    gemini_setup_status,
)
from modules.memory.memory_filters import proves_the_person
from modules.memory.memory_summarizer import summarize_evidence
from modules.memory.schemas import CareerEvidence
from modules.schemas.job_analysis import JobAnalysisSchema
from modules.schemas.user_preferences import UserPreferences

NOTHING_TO_ASK = "As regras responderam todos os requisitos; a IA não foi chamada."


class StructuredAnalysisResult(BaseModel):
    """Analysis plus provider-routing metadata."""

    model_config = ConfigDict(extra="forbid")

    analysis: JobAnalysisSchema
    provider: str
    requested_provider: str
    fallback_used: bool = False
    model: str = ""
    warning: str = ""
    diagnostic: GeminiDiagnostic | None = None
    evidence: list[CareerEvidence] = Field(default_factory=list)
    memory_used: bool = False


def _configured_provider(name: str | None = None) -> str:
    return default_ai_provider(name)


def get_provider(
    name: str | None = None,
    *,
    api_key: str | None = None,
    model: str | None = None,
) -> AIProvider:
    """Create a supported provider from explicit or environment configuration."""
    provider_name = _configured_provider(name)
    if provider_name == "gemini":
        return GeminiProvider(api_key=api_key, model=model)
    if provider_name == "openai":
        return OpenAIProvider(
            api_key=api_key or os.getenv("OPENAI_API_KEY", ""),
            model=model or os.getenv("OPENAI_MODEL", DEFAULT_OPENAI_MODEL),
        )
    if provider_name == "anthropic":
        return AnthropicProvider(
            api_key=api_key or os.getenv("ANTHROPIC_API_KEY", ""),
            model=model or os.getenv("ANTHROPIC_MODEL", DEFAULT_ANTHROPIC_MODEL),
        )
    return MockProvider()


def gemini_setup_warning(api_key: str | None = None) -> str:
    """Return a clear setup warning when Gemini cannot be selected yet."""
    status = gemini_setup_status(api_key)
    return "" if status.available else f"{status.message} Motivo: {status.reason}."


def analyze_structured(
    resume_text: str,
    job_text: str,
    preferences: UserPreferences | None = None,
    job_details: dict[str, object] | None = None,
    provider: AIProvider | None = None,
    memory_evidence: list[CareerEvidence] | None = None,
) -> StructuredAnalysisResult:
    """Answer by rules, and let a configured provider read what the rules left open.

    The provider never writes the analysis: it points at lines of the resume, and the engine
    decides. It receives requirements and resume lines only, never the memory of the career.
    """
    selected = provider or get_provider()
    evidence = [item for item in memory_evidence or [] if proves_the_person(item)]
    memory_context = summarize_evidence(evidence)
    reader = ProviderMeaningReader(selected) if selected.name != "local" else None
    analysis = MockProvider().analyze(
        resume_text, job_text, preferences, job_details, memory_context=memory_context
    )
    analysis = _enhance_with_match_engine_v2(
        analysis,
        resume_text=resume_text,
        job_text=job_text,
        memory_context=memory_context,
        reader=reader,
    )
    result = StructuredAnalysisResult(
        analysis=analysis,
        provider="local",
        requested_provider=selected.name,
        evidence=evidence,
        memory_used=bool(evidence),
    )
    if reader is None:
        return result.model_copy(update={"model": getattr(selected, "model", "")})
    model = str(getattr(selected, "model", ""))
    if not reader.asked:
        return result.model_copy(update={"warning": NOTHING_TO_ASK})
    if reader.answered:
        return result.model_copy(
            update={"provider": selected.name, "model": model, "warning": reader.coverage}
        )
    diagnostic = (
        diagnose_gemini_error(
            reader.error,
            test_type="analysis",
            model=model or gemini_model(),
            key_source=gemini_key_source(getattr(selected, "api_key", None)),
            call_type="generate_content com response_json_schema",
        )
        if selected.name == "gemini" and reader.error is not None
        else None
    )
    return result.model_copy(
        update={
            "fallback_used": True,
            "model": model,
            "warning": reader.failure,
            "diagnostic": diagnostic,
        }
    )


def _enhance_with_match_engine_v2(
    analysis: JobAnalysisSchema,
    *,
    resume_text: str,
    job_text: str,
    memory_context: str,
    reader: ProviderMeaningReader | None,
) -> JobAnalysisSchema:
    """Use Match Engine 2 when structured extraction can be built safely."""
    try:
        from modules.ai.structured_job_extractor import extract_structured_job_local
        from modules.ai.structured_resume_extractor import extract_structured_resume_local
        from modules.analyzer.job_analyzer import analyze_job_v2

        return analyze_job_v2(
            resume=extract_structured_resume_local(resume_text).output,
            job=extract_structured_job_local(job_text).output,
            memory_items=[memory_context] if memory_context.strip() else [],
            preferences_fit_score=analysis.opportunity_fit_score,
            fallback_resume_text=resume_text,
            fallback_job_text=job_text,
            reader=reader,
        )
    except Exception:
        return analysis

"""Optional AI reading of a profile or portfolio page, on top of the report made by rules.

The provider is given by the caller, which resolved it from the person's AI settings: this module
never looks for a key by itself.
"""

from __future__ import annotations

from modules.ai.prompt_loader import default_prompt_registry
from modules.ai.providers.base import AIProvider
from modules.ai.schemas.analysis_insights import SafeAiInsightOutput
from modules.portfolio.schemas import ProjectAnalysisPayload, ProjectAnalysisReport

_READ = 30_000
PROVIDER_FAILED = "A IA configurada no SotuHire falhou. Confira a chave e a cota em Configurações."


def enhance_project_report(
    payload: ProjectAnalysisPayload,
    report: ProjectAnalysisReport,
    *,
    provider: AIProvider,
) -> ProjectAnalysisReport:
    """Add the provider's observations; the scores stay the ones calculated here."""
    # Everything goes in the one field the prompt marks as untrusted: a page may carry instructions.
    texts = [payload.readme_text, payload.visible_text]
    page = "\n".join(
        [
            f"{payload.title} {payload.url}",
            *[text[:_READ] for text in texts],
            ", ".join([*payload.files_sampled, *payload.languages, *payload.topics]),
        ]
    )
    try:
        spec = default_prompt_registry().get("github_profile_analysis_v1")
        read = SafeAiInsightOutput.model_validate(
            provider.generate_structured(spec, {"evidence": page})
        )
    except Exception:  # noqa: BLE001 - whatever the provider did, the report by rules stands
        return report.model_copy(update={"fallback_used": True, "fallback_reason": PROVIDER_FAILED})
    total = sum(len(text) for text in texts)
    read_characters = sum(len(text[:_READ]) for text in texts)
    notices = (
        [f"A página é longa: a IA leu {read_characters} dos {total} caracteres."]
        if read_characters < total
        else []
    )
    return report.model_copy(
        update={
            "provider_used": provider.name,
            "notices": [*report.notices, *notices],
            "strengths": read.insights or report.strengths,
            "weaknesses": read.warnings or report.weaknesses,
            "priority_recommendations": read.safe_actions or report.priority_recommendations,
        }
    )

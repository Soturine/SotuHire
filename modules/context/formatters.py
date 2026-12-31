"""Formatting helpers for Career Context Engine consumers."""

from __future__ import annotations

from typing import TYPE_CHECKING, cast
from uuid import uuid4

from modules.core.text_utils import normalize_text
from modules.memory import CareerEvidence
from modules.memory.memory_filters import proves_the_person
from modules.memory.schemas import MemoryKind
from modules.profile import ProfileContext, ProfileContextItem

from .models import CareerContext, CareerContextEvidence, EvidenceReviewStatus

if TYPE_CHECKING:
    from modules.github_analyzer.schemas import GitHubAnalyzerReport


def format_context_for_prompt(
    context: CareerContext,
    *,
    include_sensitive: bool = False,
    confirmed_only: bool = False,
    external_ai: bool = False,
    max_evidence: int = 8,
    max_chars: int = 3_000,
) -> str:
    """Return compact, evidence-aware text for local or explicitly allowed prompts."""
    if external_ai and (
        context.evidence_scope is None or not context.evidence_scope.external_ai_opt_in
    ):
        return ""
    has_context = any(
        [
            context.profile_summary,
            context.goals,
            context.domains,
            context.seniority,
            context.locations,
            context.work_models,
            context.contract_types,
            context.constraints,
            context.evidence,
        ]
    )
    if not has_context:
        return ""
    lines: list[str] = [f"Proposito: {context.purpose.value}"]
    if context.profile_summary:
        lines.append(f"Resumo: {context.profile_summary}")
    for label, values in [
        ("Objetivos", context.goals),
        ("Areas", context.domains),
        ("Senioridade", context.seniority),
        ("Localidades", context.locations),
        ("Modelos", context.work_models),
        ("Contratos", context.contract_types),
        ("Restricoes", context.constraints),
    ]:
        values = values if include_sensitive else context.shareable(values)
        if values:
            lines.append(f"{label}: {', '.join(values[:8])}")
    evidence_lines = []
    scoped = (
        context.evidence_scope.select(context.evidence, for_external_ai=external_ai)
        if context.evidence_scope is not None
        else context.evidence
    )
    visible = _visible_evidence(scoped, include_sensitive=include_sensitive)
    if confirmed_only:
        visible = [item for item in visible if item.review_status == EvidenceReviewStatus.CONFIRMED]
    evidence_lines.extend(_evidence_line(item) for item in visible[:max_evidence])
    if evidence_lines:
        lines.append("Evidencias:")
        lines.extend(evidence_lines)
    if context.warnings:
        lines.append("Alertas: " + " | ".join(context.warnings[:4]))
    if context.privacy_notes and not include_sensitive:
        lines.append("Privacidade: evidencias sensiveis foram omitidas deste resumo.")
    return "\n".join(lines)[:max_chars].strip()


def facts_that_fit(
    context: CareerContext, *, max_facts: int, max_chars: int
) -> tuple[CareerContext, int]:
    """Keep the first confirmed facts that fit, whole, and tell how many there were.

    Sensitive ones are neither used nor counted, and neither are restrictions: they prove nothing.
    """
    scope = context.evidence_scope
    facts = [
        item
        for item in (scope.select(context.evidence) if scope else context.evidence)
        if item.review_status == EvidenceReviewStatus.CONFIRMED
        and not item.sensitive
        and "constraint" not in {item.kind, item.metadata.get("bucket")}
    ]
    chosen: list[CareerContextEvidence] = []
    left = max_chars
    for item in facts:
        size = len(_evidence_line(item)) + 1
        if len(chosen) < max_facts and size <= left:
            chosen.append(item)
            left -= size
    return context.model_copy(update={"evidence": chosen}), len(facts)


def _evidence_line(item: CareerContextEvidence) -> str:
    content = f" - {item.content}" if item.content else ""
    source_ref = f"; ref={item.source_ref}" if item.source_ref else ""
    return (
        f"- {item.title}{content} "
        f"[{item.evidence_id}; {item.kind}; {item.source}{source_ref}; "
        f"{item.confidence}; {item.review_status.value}]"
    )


def context_to_memory_evidence(
    context: CareerContext,
    *,
    include_sensitive: bool = False,
    max_items: int | None = None,
) -> list[CareerEvidence]:
    """Convert what proves the person to the evidence format used by analysis flows.

    Restrictions ("não quero trabalhar com X") and remembered vacancies are context, not proof.
    """
    converted: list[CareerEvidence] = []
    scoped = (
        context.evidence_scope.select(context.evidence)
        if context.evidence_scope is not None
        else context.evidence
    )
    for item in _visible_evidence(scoped, include_sensitive=include_sensitive):
        if item.kind == "constraint":
            continue
        evidence = CareerEvidence(
            memory_id=str(item.metadata.get("memory_id") or f"context-{uuid4().hex}"),
            title=item.title,
            source=item.source or "career_context",
            source_ref=item.source_ref,
            kind=_memory_kind(item.kind),
            excerpt=item.content or item.title,
            relevance_score=max(0.01, item.score),
            confidence=item.confidence,
            confirmed_by_user=item.confirmed_by_user,
            selection_reason=f"Career Context Engine: {context.purpose.value}",
        )
        if proves_the_person(evidence):
            converted.append(evidence)
    return converted[:max_items]


def context_brief(context: CareerContext, *, max_evidence: int = 3) -> str:
    """Return a short human-readable summary for API metadata and UI hints."""
    parts = []
    for label, values in (
        ("objetivos", context.goals),
        ("areas", context.domains),
        ("locais", context.locations),
    ):
        if shown := context.shareable(values)[:3]:
            parts.append(f"{label}: " + ", ".join(shown))
    scoped = (
        context.evidence_scope.select(context.evidence)
        if context.evidence_scope is not None
        else context.evidence
    )
    if scoped:
        evidence = [item.title for item in scoped if not item.sensitive][:max_evidence]
        if evidence:
            parts.append("evidencias: " + ", ".join(evidence))
    return "; ".join(parts)


def profile_context_from_career_context(context: CareerContext) -> ProfileContext:
    """Adapt unified context back to the existing compact profile context contract."""
    scoped = (
        context.evidence_scope.select(context.evidence)
        if context.evidence_scope is not None
        else context.evidence
    )
    items = [
        ProfileContextItem(
            type=item.kind,
            title=item.title,
            description=item.content or None,
            domain=str(item.metadata.get("domain") or "") or None,
            source=item.source,
            source_ref=item.source_ref or None,
            evidence=item.content or item.title,
            confidence=item.confidence,
            confirmed_by_user=item.confirmed_by_user,
        )
        for item in scoped
        if not item.sensitive
    ]
    return ProfileContext(
        career_goals=list(context.goals),
        skills=[item for item in items if item.type in {"skill", "technical_skill", "tool"}],
        projects=[
            item
            for item in items
            if item.type
            in {
                "project",
                "portfolio",
                "research_project",
                "portfolio_academic",
                "technical_production",
            }
        ],
        experiences=[item for item in items if "experience" in item.type],
        academic_experiences=[
            item
            for item in items
            if item.type
            in {
                "academic_profile",
                "curriculum_lattes",
                "research_project",
                "extension_project",
                "publication",
                "journal_article",
                "conference_paper",
                "teaching_experience",
                "scientific_initiation",
                "technical_production",
                "portfolio_academic",
            }
        ],
        certifications_and_registries=[
            item
            for item in items
            if item.type in {"certification", "professional_registry", "license"}
        ],
        locations=list(context.locations),
        preferences=[
            *context.domains,
            *context.work_models,
            *context.contract_types,
        ],
        constraints=list(context.constraints),
        application_history_signals=[
            f"Contexto unificado para {context.purpose.value}",
            *context.warnings,
        ],
    )


def profile_evidence_candidates_from_github_report(
    report: GitHubAnalyzerReport,
) -> list[CareerContextEvidence]:
    """Return review-only profile evidence candidates from a GitHub analysis report."""
    candidates: list[CareerContextEvidence] = []
    academic_markers = {
        "academico",
        "acadêmico",
        "pesquisa",
        "artigo",
        "tcc",
        "iniciacao cientifica",
        "iniciação científica",
        "mestrado",
        "doutorado",
        "laboratorio",
        "laboratório",
        "extensao",
        "extensão",
        "dataset",
        "notebook",
        "simulacao",
        "simulação",
        "relatorio tecnico",
        "relatório técnico",
    }
    corpus = normalize_text(
        " ".join(
            [
                report.repository_identity.name,
                report.executive_summary.short_summary,
                report.executive_summary.professional_summary,
                report.executive_summary.recruiter_summary,
                *report.portfolio_value.career_strengths,
                *report.portfolio_value.how_to_present_in_interview,
                *[skill.skill for skill in report.portfolio_value.skills_demonstrated],
            ]
        )
    )
    academic_kind = (
        "portfolio_academic"
        if any(marker in corpus for marker in academic_markers)
        else "portfolio"
    )
    for bullet in report.resume_evidence.safe_resume_bullets[:5]:
        candidates.append(
            CareerContextEvidence(
                title=(
                    "Evidência acadêmica de portfólio GitHub"
                    if academic_kind == "portfolio_academic"
                    else "Evidência de portfólio GitHub"
                ),
                content=bullet.bullet,
                kind=academic_kind,
                source=report.repository_identity.url or "github",
                source_ref=report.repository_identity.url,
                confidence="medium",
                confirmed_by_user=False,
                score=bullet.confidence,
                metadata={
                    "review_required": True,
                    "supported_by": bullet.supported_by,
                    "risk_of_overclaiming": bullet.risk_of_overclaiming,
                },
            )
        )
    for skill in report.portfolio_value.skills_demonstrated[:8]:
        candidates.append(
            CareerContextEvidence(
                title=skill.skill,
                content="Skill detectada em arquivos do repositório; revisar antes de salvar.",
                kind="technical_production" if academic_kind == "portfolio_academic" else "skill",
                source=report.repository_identity.url or "github",
                source_ref=report.repository_identity.url,
                confidence="medium",
                confirmed_by_user=False,
                score=skill.confidence,
                metadata={
                    "review_required": True,
                    "category": skill.category,
                    "evidence_files": skill.evidence_files,
                },
            )
        )
    for skill in report.resume_evidence.skills_to_add_if_true[:8]:
        candidates.append(
            CareerContextEvidence(
                title=skill,
                content="Skill sugerida pelo GitHub Analyzer; adicionar ao perfil somente se for verdadeira.",
                kind="skill",
                source=report.repository_identity.url or "github",
                source_ref=report.repository_identity.url,
                confidence="medium",
                confirmed_by_user=False,
                score=0.62,
                metadata={"review_required": True, "source": "skills_to_add_if_true"},
            )
        )
    return _dedupe_candidates(candidates)


def _visible_evidence(
    evidence: list[CareerContextEvidence],
    *,
    include_sensitive: bool,
) -> list[CareerContextEvidence]:
    return [item for item in evidence if include_sensitive or not item.sensitive]


def _memory_kind(kind: str) -> MemoryKind | None:
    aliases = {
        "academic": "education",
        "academic_profile": "education",
        "curriculum_lattes": "education",
        "publication": "project_evidence",
        "journal_article": "project_evidence",
        "conference_paper": "project_evidence",
        "research_project": "project",
        "extension_project": "project",
        "technical_production": "project_evidence",
        "portfolio_academic": "portfolio",
        "teaching_experience": "experience",
    }
    kind = aliases.get(kind, kind)
    allowed: set[MemoryKind] = {
        "resume",
        "project",
        "experience",
        "education",
        "skill",
        "preference",
        "job_analysis",
        "opportunity",
        "feedback",
        "tracker_event",
        "github_profile",
        "github_repo",
        "portfolio",
        "commit_analysis",
        "readme_analysis",
        "project_evidence",
    }
    return cast(MemoryKind, kind) if kind in allowed else None


def _dedupe_candidates(
    candidates: list[CareerContextEvidence],
) -> list[CareerContextEvidence]:
    result: list[CareerContextEvidence] = []
    seen: set[str] = set()
    for candidate in candidates:
        key = normalize_text(" ".join([candidate.title, candidate.content]))
        if key and key not in seen:
            seen.add(key)
            result.append(candidate)
    return result

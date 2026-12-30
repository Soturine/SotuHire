"""Deterministic, explainable ATS checks for pasted resume text."""

from __future__ import annotations

from modules.core.scoring import clamp_score
from modules.core.terms import split_by_mention
from modules.core.text_utils import normalize_text
from modules.parsers.job_requirements import job_terms
from modules.parsers.resume_parser import detected_sections

FORMAT_RISK_MARKERS = {"│", "┃", "┌", "┐", "└", "┘"}


def analyze_ats_issues(resume_text: str, job_text: str = "") -> list[str]:
    """Return simple ATS issues without depending on an AI provider."""
    if not resume_text.strip():
        return ["Curriculo vazio."]

    normalized_resume = normalize_text(resume_text)
    issues: list[str] = []

    if len(normalized_resume) < 250:
        issues.append("Currículo muito curto para demonstrar evidências suficientes.")

    if len(detected_sections(resume_text)) < 2:
        issues.append("Poucas secoes reconheciveis por ATS.")

    if any(marker in resume_text for marker in FORMAT_RISK_MARKERS) or resume_text.count("\t") >= 4:
        issues.append("Formatação em colunas ou tabelas pode dificultar a leitura por ATS.")

    ratio = keyword_coverage_ratio(resume_text, job_text)
    if ratio is not None and ratio < 0.3:
        issues.append("Baixa cobertura das palavras-chave da vaga.")

    return issues


def keyword_coverage_ratio(resume_text: str, job_text: str) -> float | None:
    """Return 0-1 coverage, or ``None`` when the vacancy has no term that can be assessed."""
    terms = job_terms(job_text)
    if not terms:
        return None
    present, _ = split_by_mention(terms, resume_text)
    return len(present) / len(terms)


def calculate_simple_ats_score(resume_text: str, job_text: str = "") -> int:
    """Calculate a simple ATS score clamped to the 0-100 range."""
    if not resume_text.strip():
        return 0

    score = 100
    issues = analyze_ats_issues(resume_text, job_text)
    penalties = {
        "Currículo muito curto para demonstrar evidências suficientes.": 25,
        "Poucas secoes reconheciveis por ATS.": 20,
        "Formatação em colunas ou tabelas pode dificultar a leitura por ATS.": 20,
        "Baixa cobertura das palavras-chave da vaga.": 35,
    }
    for issue in issues:
        score -= penalties.get(issue, 10)
    return clamp_score(score) or 0


__all__ = [
    "analyze_ats_issues",
    "calculate_simple_ats_score",
    "job_terms",
    "keyword_coverage_ratio",
]

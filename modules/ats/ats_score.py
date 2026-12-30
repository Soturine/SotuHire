"""Deterministic, explainable ATS checks for pasted resume text."""

from __future__ import annotations

import re

from modules.core.scoring import clamp_score
from modules.core.terms import split_by_mention
from modules.core.text_utils import extract_keywords, normalize_text
from modules.parsers.resume_parser import detected_sections

MAX_JOB_TERMS = 40
_REQUIREMENTS_HEADING = re.compile(
    r"^[\s#*•-]*(?:requisitos?|requirements?|qualificacoes|qualifications|o que (?:esperamos|buscamos|"
    r"procuramos)|what (?:you|we)[\w' ]*(?:bring|need|looking for)|perfil (?:desejado|esperado)|"
    r"conhecimentos?|habilidades|skills|must have|desejavel|diferenciais|nice to have)\b(?P<rest>.*)$"
)
_OTHER_HEADING = re.compile(
    r"^[\s#*•-]*(?:beneficios?|benefits?|perks|sobre (?:a|o|nos)\b|about\b|o que oferecemos|"
    r"what we offer|remuneracao|salario|como se candidatar|how to apply|processo seletivo|"
    r"diversidade|equal opportunity)(?P<rest>.*)$"
)
FORMAT_RISK_MARKERS = {"│", "┃", "┌", "┐", "└", "┘"}


def analyze_ats_issues(resume_text: str, job_text: str = "") -> list[str]:
    """Return simple ATS issues without depending on an AI provider."""
    if not resume_text.strip():
        return ["Curriculo vazio."]

    normalized_resume = normalize_text(resume_text)
    issues: list[str] = []

    if len(normalized_resume) < 250:
        issues.append("Curriculo muito curto para demonstrar evidencias suficientes.")

    if len(detected_sections(resume_text)) < 2:
        issues.append("Poucas secoes reconheciveis por ATS.")

    if any(marker in resume_text for marker in FORMAT_RISK_MARKERS) or resume_text.count("\t") >= 4:
        issues.append("Formatacao em colunas ou tabelas pode dificultar a leitura por ATS.")

    ratio = keyword_coverage_ratio(resume_text, job_text)
    if ratio is not None and ratio < 0.3:
        issues.append("Baixa cobertura das palavras-chave da vaga.")

    return issues


def job_terms(job_text: str, *, limit: int = MAX_JOB_TERMS) -> list[str]:
    """Return the terms a vacancy asks for, read from its requirements when it has that section.

    Company presentations and benefits usually come first; taking the first words of the ad made
    coverage measure the employer's marketing instead of the requirements.
    """
    selected: list[str] = []
    inside = False
    for raw in job_text.splitlines():
        line = normalize_text(raw)
        if _is_heading(_REQUIREMENTS_HEADING, line):
            inside = True
            selected.append(raw.partition(":")[2])  # "Requisitos: Python, SQL" on one line
        elif _is_heading(_OTHER_HEADING, line):
            inside = False
        elif inside:
            selected.append(raw)
    scoped = extract_keywords("\n".join(selected), limit=limit) if selected else []
    return scoped if len(scoped) >= 3 else extract_keywords(job_text, limit=limit)


def _is_heading(pattern: re.Pattern[str], line: str) -> bool:
    match = pattern.match(line)
    if match is None:
        return False
    rest = match["rest"]
    # A sentence that merely starts with the word is not a heading.
    return ":" in rest or len(rest.split()) <= 4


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
        "Curriculo muito curto para demonstrar evidencias suficientes.": 25,
        "Poucas secoes reconheciveis por ATS.": 20,
        "Formatacao em colunas ou tabelas pode dificultar a leitura por ATS.": 20,
        "Baixa cobertura das palavras-chave da vaga.": 35,
    }
    for issue in issues:
        score -= penalties.get(issue, 10)
    return clamp_score(score) or 0

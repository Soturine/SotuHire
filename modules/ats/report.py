"""Resume review in three separate answers: was it read, is it well built, does it fit this vacancy.

There is no blended score. Each count says out of how many, and no result claims to reproduce a
commercial applicant tracking system.
"""

from __future__ import annotations

import re
from collections import Counter
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field

from modules.ats.ats_score import FORMAT_RISK_MARKERS
from modules.core.text_utils import counted, normalize_text, tokenize
from modules.matching.models import MatchResultV2, RequirementMatch
from modules.parsers.job_requirements import stated_requirements
from modules.parsers.resume_parser import (
    PERIOD_PATTERN,
    detected_sections,
    parse_resume_text,
    split_entries,
    split_sections,
)

REPORT_VERSION = "ats-report-1"
CheckStatus = Literal["ok", "attention", "problem"]
CheckCode = Literal[
    "contact",
    "sections",
    "experience",
    "dates",
    "results",
    "length",
    "long_paragraphs",
    "repetition",
    "unusual_characters",
]
AdherenceStatus = Literal[
    "met", "similar", "in_profile", "partial", "missing", "unknown", "not_applicable"
]


class _Model(BaseModel):
    model_config = ConfigDict(extra="forbid")


class StructureCheck(_Model):
    code: CheckCode
    status: CheckStatus
    message: str
    action: str = ""


class StructureReport(_Model):
    checks: list[StructureCheck] = Field(default_factory=list)
    passed: int = Field(ge=0)
    total: int = Field(ge=0)


class AdherenceItem(_Model):
    requirement: str
    importance: Literal["required", "preferred"]
    status: AdherenceStatus
    evidence: str = ""
    note: str = ""
    denied: bool = Field(
        default=False, description="The resume speaks of it and says the person does not have it."
    )


class AdherenceCount(_Model):
    met: int = Field(ge=0)
    partial: int = Field(ge=0)
    missing: int = Field(ge=0)
    assessed: int = Field(ge=0, description="met + partial + missing: the denominator.")
    not_assessed: int = Field(ge=0)
    similar: int = Field(
        default=0, ge=0, description="Inside partial: looks like the same thing; not confirmed."
    )


class MeaningUse(_Model):
    """What an optional model read, so the page can say who read what and what stayed out."""

    provider: str
    model: str = ""
    asked: int = Field(ge=0, description="Requirements sent to the model.")
    answered: int = Field(ge=0)
    note: str = ""


class AdherenceReport(_Model):
    source: Literal["requirements_section", "whole_text"]
    items: list[AdherenceItem] = Field(default_factory=list)
    required: AdherenceCount
    preferred: AdherenceCount
    meaning: MeaningUse | None = None


class AtsReport(_Model):
    version: str = REPORT_VERSION
    structure: StructureReport | None = None
    adherence: AdherenceReport | None = None


def build_structure_report(resume_text: str) -> StructureReport:
    """Check what the text itself shows; name, photo, age and career gaps are never judged."""
    lines = resume_text.splitlines()
    checks = [
        _contact(resume_text),
        _sections(resume_text),
        *_experience(lines),
        _length(resume_text),
        _paragraphs(lines),
        _repetition(resume_text),
        _characters(resume_text),
    ]
    return StructureReport(
        checks=checks, passed=sum(check.status == "ok" for check in checks), total=len(checks)
    )


def build_adherence_report(
    in_resume: MatchResultV2,
    with_profile: MatchResultV2,
    *,
    job_text: str,
    meaning: MeaningUse | None = None,
) -> AdherenceReport:
    """Tell what the resume shows from what only the confirmed profile shows."""
    known = {_key(match): match for match in with_profile.requirement_matches}
    items = [_item(match, known.get(_key(match), match)) for match in in_resume.requirement_matches]
    return AdherenceReport(
        source="requirements_section" if stated_requirements(job_text) else "whole_text",
        items=items,
        required=_count(items, "required"),
        preferred=_count(items, "preferred"),
        meaning=meaning,
    )


def _key(match: RequirementMatch) -> str:
    return match.requirement.requirement_text


def _item(match: RequirementMatch, with_profile: RequirementMatch) -> AdherenceItem:
    status: AdherenceStatus = match.match_status
    shown = match
    note = match.note
    if status != "met" and with_profile.match_status == "met":
        status, shown = "in_profile", with_profile
        note = "Está confirmado no seu Perfil, mas o currículo não mostra."
    elif status == "partial" and match.basis == "meaning":
        status = "similar"
    return AdherenceItem(
        requirement=match.requirement.requirement_text,
        importance="required" if match.requirement.importance == "required" else "preferred",
        status=status,
        evidence=next((item.evidence_text for item in shown.candidate_evidence), "")[:400],
        note=note,
        denied=status == "missing" and match.basis == "denied",
    )


def _count(items: list[AdherenceItem], importance: str) -> AdherenceCount:
    status = Counter(item.status for item in items if item.importance == importance)
    # What only the profile proves is still absent from the document an employer receives.
    missing = status["missing"] + status["in_profile"]
    return AdherenceCount(
        met=status["met"],
        partial=status["partial"] + status["similar"],
        similar=status["similar"],
        missing=missing,
        assessed=status["met"] + status["partial"] + status["similar"] + missing,
        not_assessed=status["unknown"] + status["not_applicable"],
    )


def _contact(text: str) -> StructureCheck:
    profile = parse_resume_text(text)
    if profile.email and profile.phone:
        return _ok("contact", "E-mail e telefone aparecem no texto.")
    if profile.email:
        said = "Não encontrei telefone no texto."
    elif profile.phone:
        said = "Não encontrei e-mail no texto."
    else:
        said = "Não encontrei e-mail nem telefone no texto."
    return StructureCheck(
        code="contact",
        status="attention" if profile.email or profile.phone else "problem",
        message=said,
        action="Escreva o contato como texto no corpo do documento, não em imagem ou cabeçalho.",
    )


def _sections(text: str) -> StructureCheck:
    found = detected_sections(text)
    if len(found) >= 3:
        return _ok("sections", f"{len(found)} seções com título reconhecível.")
    return StructureCheck(
        code="sections",
        status="attention" if found else "problem",
        message=counted(f"{len(found)} [seção|seções] com título reconhecível."),
        action="Use títulos comuns em linha própria: Experiência, Formação, Habilidades, Idiomas.",
    )


def _experience(lines: list[str]) -> list[StructureCheck]:
    sections = split_sections(lines)
    practice = [s for s in sections if s.name in {"experiences", "projects"}]
    if not any(line.strip() for section in practice for line in section.lines):
        return [
            StructureCheck(
                code="experience",
                status="attention",
                message="Não encontrei uma seção de experiência ou de projetos.",
                action="Estágio, voluntariado, projeto de curso e trabalho informal também contam.",
            )
        ]
    checks = [_ok("experience", "Há experiência ou projetos em seção própria.")]
    jobs = [
        "\n".join(section.lines[index] for index in entry)
        for section in practice
        if section.name == "experiences"
        for entry in split_entries(section)
    ]
    if jobs:
        dated = sum(bool(PERIOD_PATTERN.search(normalize_text(job))) for job in jobs)
        checks.append(
            _ok("dates", f"{dated} de {len(jobs)} experiências têm período.")
            if dated == len(jobs)
            else StructureCheck(
                code="dates",
                status="attention",
                message=f"{dated} de {len(jobs)} experiências têm período.",
                action="Informe mês/ano de início e fim, no mesmo formato em todas.",
            )
        )
    body = [line for section in practice for line in section.lines if len(line.split()) >= 5]
    measured = [line for line in body if _shows_a_result(line)]
    if body:
        message = f"{len(measured)} de {len(body)} frases de experiência trazem um número."
        checks.append(
            _ok("results", message)
            if measured
            else StructureCheck(
                code="results",
                status="attention",
                message=message,
                action="Se você tiver números reais (volume, prazo, equipe), eles dão contexto. "
                "Não estime nem invente.",
            )
        )
    return checks


def _shows_a_result(line: str) -> bool:
    without_dates = PERIOD_PATTERN.sub(" ", normalize_text(line))
    without_dates = re.sub(r"\b(?:19|20)\d{2}\b", " ", without_dates)
    return bool(re.search(r"\d", without_dates))


def _length(text: str) -> StructureCheck:
    words = len(text.split())
    if words < 120:
        return StructureCheck(
            code="length",
            status="attention",
            message=f"{words} palavras: pouco texto para avaliar.",
            action="Descreva o que você fez em cada experiência, curso ou projeto.",
        )
    if words > 1100:
        return StructureCheck(
            code="length",
            status="attention",
            message=f"{words} palavras: mais de duas páginas, em geral.",
            action="Priorize o que tem relação com a vaga. Currículo acadêmico pode ser longo.",
        )
    return _ok("length", f"{words} palavras.")


def _paragraphs(lines: list[str]) -> StructureCheck:
    long = sum(len(line.split()) > 80 for line in lines)
    if not long:
        return _ok("long_paragraphs", "Nenhum parágrafo com mais de 80 palavras.")
    return StructureCheck(
        code="long_paragraphs",
        status="attention",
        message=counted(f"{long} [parágrafo|parágrafos] com mais de 80 palavras."),
        action="Divida em frases curtas, uma realização por linha.",
    )


def _repetition(text: str) -> StructureCheck:
    words = [word for word in tokenize(text) if len(word) >= 4 and not word.isdigit()]
    word, times = Counter(words).most_common(1)[0] if words else ("", 0)
    if times < 10 or times / len(words) < 0.06:
        return _ok("repetition", "Nenhuma palavra repetida em excesso.")
    return StructureCheck(
        code="repetition",
        status="attention",
        message=f"“{word}” aparece {times} vezes.",
        action="Repetir palavras da vaga não prova experiência e cansa quem lê.",
    )


def _characters(text: str) -> StructureCheck:
    strange = sorted(
        {
            char
            for char in text
            if char == "\ufffd" or "\ue000" <= char <= "\uf8ff" or char in FORMAT_RISK_MARKERS
        }
    )
    if not strange:
        return _ok("unusual_characters", "Nenhum ícone ou símbolo ilegível no texto.")
    return StructureCheck(
        code="unusual_characters",
        status="attention",
        message=counted(
            f"{len(strange)} [símbolo|símbolos] que outros leitores podem não entender."
        ),
        action="Troque ícones e bordas por texto simples, como “E-mail:” e “Telefone:”.",
    )


def _ok(code: CheckCode, message: str) -> StructureCheck:
    return StructureCheck(code=code, status="ok", message=message)


__all__ = [
    "REPORT_VERSION",
    "AdherenceReport",
    "AtsReport",
    "StructureReport",
    "build_adherence_report",
    "build_structure_report",
]

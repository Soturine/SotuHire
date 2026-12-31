"""A line proves a requirement by a form the engine recognises, not for lack of an objection.

``review_pairs.json`` came from an independent review: 27 of 91 and 34 of 47 of its lines were called
proven when they were not. It was opened after that count, so it guards; it no longer measures.
"""

from __future__ import annotations

import json
from datetime import date
from pathlib import Path

import pytest
from modules.ai.schemas.requirement_review import RequirementReading
from modules.ai.structured_job_extractor import extract_structured_job_local
from modules.ai.structured_resume_extractor import extract_structured_resume_local
from modules.matching.engine import analyze_match_v2
from modules.matching.meaning import supports
from modules.matching.plainly import in_context, no_longer_valid

PAIRS = json.loads(
    (Path(__file__).parent / "fixtures" / "review_pairs.json").read_text(encoding="utf-8")
)
_AROUND = "Marina Teste\nCampinas - SP\n\nResumo\n{}\n\nExperiência\nAssistente geral - Loja, 2020"


def _statuses(resume: str, requirement: str) -> list[str]:
    result = analyze_match_v2(
        resume=extract_structured_resume_local(resume).output,
        job=extract_structured_job_local(f"Requisitos:\n- {requirement}").output,
        resume_text=resume,
    )
    return [match.match_status for match in result.requirement_matches]


@pytest.mark.parametrize("pair", PAIRS, ids=lambda pair: f"{pair['requirement']}")
def test_what_the_review_found_is_not_proven_again(pair: dict[str, object]) -> None:
    resume, requirement = str(pair["resume"]), str(pair["requirement"])
    found = _statuses(resume, requirement)
    assert found
    if pair["holds"]:
        assert set(found) <= {"met", "partial"}
        return
    assert "met" not in found
    if "\n" not in resume:
        assert "met" not in _statuses(_AROUND.format(resume), requirement)


@pytest.mark.parametrize(
    ("line", "requirement"),
    [
        ("Operei empilhadeira por 3 anos", "Operação de empilhadeira"),
        ("Auxiliar de logística, 2017 a 2022", "Mínimo de 3 anos em logística"),
        ("Fechei folha de pagamento de 200 funcionários", "Folha de pagamento"),
        ("Atendi chamados no Freshdesk", "Freshdesk"),
        ("Relatórios em Power BI e consultas em SQL", "SQL"),
        ("Excel avançado", "Excel"),
        ("COREN-SP 123456 ativo", "COREN ativo"),
        ("Fisioterapeuta com CREFITO ativo", "CREFITO ativo"),
        ("CNH D, válida até 12/2099", "CNH D"),
        ("CNH categoria AB", "CNH A e B"),
        ("Bacharelado em Química, 2015", "Bacharelado em Química"),
        ("AWS Certified Solutions Architect", "AWS certification"),
        ("Managed payroll for 300 employees", "Payroll"),
    ],
)
def test_ordinary_forms_still_prove(line: str, requirement: str) -> None:
    assert _statuses(line, requirement) == ["met"]


def test_a_heading_that_changes_the_meaning_goes_with_its_items() -> None:
    read = in_context(["Quero aprender", "- Docker", "", "Habilidades", "- Python"])
    assert read == ["Quero aprender", "Quero aprender: Docker", "Habilidades", "Python"]


def test_the_state_of_a_course_joins_the_course_above_it() -> None:
    read = in_context(["Formação", "Bacharelado em Direito", "UNIP", "Conclusão: 12/2099"])
    assert read[1:] == ["Bacharelado em Direito, Conclusão: 12/2099", "UNIP, Conclusão: 12/2099"]


@pytest.mark.parametrize(
    ("text", "over"),
    [
        ("NR-35 válida até 12/2023", True),
        ("CNH D, validade 05/2022", True),
        ("valid through June 2021", True),
        ("válida até 02/2030", False),
        ("Validade: 2030", False),
        ("NR-35 concluída em 2023", False),
        ("Ativo desde 2015", False),
    ],
)
def test_a_validity_is_compared_with_today(text: str, over: bool) -> None:
    assert no_longer_valid(text, today=date(2026, 12, 31)) is over


@pytest.mark.parametrize(
    ("requirement", "line"),
    [
        ("Vigilante com CNV válida", "CNV nº 00000, Validade: 05/2023"),
        ("Experience with pediatric patients", "Units I have no exposure to: Pediatrics"),
        ("CPA license", "REFERENCES: Dana Holt, CPA"),
        ("Valid passport", "( ) Passport"),
        ("Experience with C#", "Languages: C, assembly"),
    ],
)
def test_a_model_cannot_suggest_what_the_context_undoes(requirement: str, line: str) -> None:
    said = RequirementReading(
        requirement=1,
        line=1,
        link="same",
        who="candidate",
        when="done_or_current",
        depth="practice",
    )
    # Before: a small local model said "same" to each of these, and the screen offered it.
    assert not supports(requirement, line, said)

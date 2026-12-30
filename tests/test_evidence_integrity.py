"""Whose experience it is, whether it happened, how much, and for how long."""

from __future__ import annotations

from datetime import date

import pytest
from modules.ai.structured_job_extractor import extract_structured_job_local
from modules.ai.structured_resume_extractor import extract_structured_resume_local
from modules.matching.engine import analyze_match_v2
from modules.matching.models import RequirementMatch
from modules.matching.periods import Length, length_said, months_asked
from modules.matching.statement_evidence import assess_statement
from tests.evidence_integrity_corpus import READ_BY_THE_RULES, WORDS_ALONE_DO_NOT_SHOW


def _matches(requirement: str, lines: list[str]) -> list[RequirementMatch]:
    text = "\n".join(lines)
    return analyze_match_v2(
        resume=extract_structured_resume_local(text).output,
        job=extract_structured_job_local(f"Vaga\nRequisitos:\n- {requirement}").output,
        resume_text=text,
    ).requirement_matches


@pytest.mark.parametrize(("requirement", "lines", "expected"), READ_BY_THE_RULES)
def test_the_whole_engine_reads_the_line_as_a_person_would(
    requirement: str, lines: list[str], expected: str
) -> None:
    found = {match.match_status for match in _matches(requirement, lines)}

    assert found == {"missing" if expected == "denied" else expected}


@pytest.mark.parametrize(("requirement", "lines", "expected"), WORDS_ALONE_DO_NOT_SHOW)
def test_what_words_do_not_show_is_never_called_proven(
    requirement: str, lines: list[str], expected: str
) -> None:
    assert "met" not in {match.match_status for match in _matches(requirement, lines)}


@pytest.mark.parametrize(
    ("requirement", "line", "reason"),
    [
        ("Enfermeira", "Minha mãe é enfermeira", "outra pessoa"),
        ("AWS", "Experiência da equipe: AWS; minha atuação foi administrativa", "outra pessoa"),
        ("Java", "Treinei estagiários que usam Java", "pessoas com quem você trabalhou"),
        ("NR-35", "NR-35 a fazer", "ainda não está concluído"),
        ("SAP", "Pouco conhecimento de SAP", "conhecimento limitado"),
        ("Experiência com soldagem", "Curso de soldagem em 2021", "mostra um curso"),
        ("5 anos de vendas", "Vendas, 2 anos", "menor que o pedido"),
    ],
)
def test_the_person_is_told_why(requirement: str, line: str, reason: str) -> None:
    assert reason in assess_statement(requirement, [line]).reason


@pytest.mark.parametrize(
    ("line", "expected"),
    [
        ("Liderei uma equipe de vendas", "met"),
        ("Supervisionei 12 operadores", "met"),
        ("Gerenciei 3 computadores", "missing"),
        ("Gerenciei clientes estratégicos", "missing"),
        ("Coordenei a agenda da equipe", "missing"),
        ("Minha chefe coordenou 5 analistas", "missing"),
    ],
)
def test_leading_people_is_told_from_managing_things(line: str, expected: str) -> None:
    assert assess_statement("Gestão de pessoas", [line]).status == expected


def test_a_period_is_read_with_its_doubt() -> None:
    today = date(2026, 12, 30)

    assert length_said("Vendedor, 03/2019 - 08/2022", today=today) == Length(41, 42)
    assert length_said("Vendedor, 2019 a 2022", today=today) == Length(25, 48)
    assert length_said("Vendedor há 5 anos", today=today) == Length(60, 60)
    assert length_said("2015-2017 e 2016-2019", today=today) == Length(37, 60)
    assert length_said("Vendedor, 2027 a 2030", today=today) is None
    assert length_said("Vendedor", today=today) is None


@pytest.mark.parametrize(
    ("statement", "months"),
    [
        ("Mínimo de 3 anos", 36),
        ("2 a 4 anos", 24),
        ("6-12 meses", 6),
        ("two years", 24),
        ("SAP", 0),
    ],
)
def test_the_least_time_asked(statement: str, months: int) -> None:
    assert months_asked(statement) == months


def test_years_without_months_that_only_may_reach_the_time_stay_a_doubt() -> None:
    found = assess_statement("Mínimo de 3 anos de vendas", ["Vendas, 2019 a 2022"])

    assert found.status == "partial"
    assert "meses" in found.reason

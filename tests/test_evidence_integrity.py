"""Whose experience it is, whether it happened, how much, and for how long."""

from __future__ import annotations

import json
from datetime import date
from pathlib import Path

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


# Written by independent agents who had not seen the rules, and scored once before being opened.
# Published 2.2.3 called 65 of these 440 "met" when they were not. Now opened, they only guard.
OPENED = json.loads(
    (Path(__file__).parent / "fixtures" / "opened_blind_sets.json").read_text(encoding="utf-8")
)


def test_nothing_a_person_does_not_have_is_called_met() -> None:
    wrong = [
        (case["id"], case["requirement"], case["lines"])
        for case in OPENED
        if case["expected"] != "met"
        and {m.match_status for m in _matches(case["requirement"], case["lines"])} == {"met"}
    ]
    assert wrong == []


def test_caution_does_not_silence_what_is_plainly_there() -> None:
    held = [case for case in OPENED if case["expected"] == "met"]
    proven = [
        case
        for case in held
        if {m.match_status for m in _matches(case["requirement"], case["lines"])} == {"met"}
    ]
    assert len(proven) >= 64, f"{len(proven)} of {len(held)}"


@pytest.mark.parametrize(
    ("line", "requirement", "expected"),
    [
        ("Excel avançado", "Excel", "met"),
        ("Atendi chamados no Freshdesk", "Freshdesk", "met"),
        ("Gestão de não conformidades", "Gestão de não conformidades", "met"),
        ("Atendimento ao público sem supervisão", "Atendimento ao público", "met"),
        ("Operei caixa e nunca tive quebra de caixa", "Caixa", "met"),
        # none of these uses a pattern written for it: a small word asks for a second look
        ("Solda ficava com outra equipe", "Solda", "partial"),
        ("Abro o AutoCAD só para imprimir", "AutoCAD", "partial"),
        ("AutoCAD quando precisar", "AutoCAD", "partial"),
        ("Welding was left to someone else", "Welding", "partial"),
        ("Someday a real estate license", "Real estate license", "partial"),
    ],
)
def test_met_carries_the_burden_of_proof(line: str, requirement: str, expected: str) -> None:
    assert assess_statement(requirement, [line]).status == expected


def test_one_plain_line_is_enough_beside_another_with_a_catch() -> None:
    lines = ["Python só na faculdade", "APIs em Python no banco fictício"]

    found = assess_statement("Python", lines)

    assert (found.status, found.evidence) == ("met", lines[1])


@pytest.mark.parametrize(
    ("requirement", "line", "status"),
    [
        ("Elaboração de relatórios", "Elaborava relatórios mensais", "met"),
        ("Conferência de cargas", "Conferia cargas na doca", "met"),
        ("Carregamento de caminhões", "Carregava caminhões", "met"),
        # the verb alone does not say of what
        ("Experiência com compras", "Comprava material de escritório", "partial"),
        ("Administração", "Administrava medicação intramuscular", "partial"),
        # words that only look like the same family
        ("Partos", "Partia cedo para o trabalho", "missing"),
        ("Consultoria", "Consultei o médico", "missing"),
        ("Assistência técnica", "Assistia aulas técnicas", "missing"),
        # and it proves no more than the noun would
        ("Conferência de cargas", "Nunca conferi cargas", "missing"),
        ("Elaboração de relatórios", "Meu chefe elaborava relatórios", "partial"),
    ],
)
def test_the_verb_says_the_same_as_its_noun_when_the_object_is_there(
    requirement: str, line: str, status: str
) -> None:
    assert assess_statement(requirement, [line]).status == status

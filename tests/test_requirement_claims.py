"""A requirement is met by what the person affirms, at the level, number and state asked.

Every case came from the independent audit of 2026-12-30: words were compared, and what changes
their meaning (a number, a level, a denial, an unfinished course) was thrown away.
"""

from __future__ import annotations

import pytest
from modules.ai.structured_job_extractor import extract_structured_job_local
from modules.ai.structured_resume_extractor import extract_structured_resume_local
from modules.matching.engine import analyze_match_v2
from modules.matching.statement_evidence import assess_statement
from modules.parsers.job_requirements import job_terms


def status(resume: str, requirement: str, *, facts: list[str] | None = None) -> tuple[str, str]:
    job = extract_structured_job_local(f"Vaga de teste\nRequisitos:\n- {requirement}").output
    result = analyze_match_v2(
        resume=extract_structured_resume_local(resume).output,
        job=job,
        resume_text=resume,
        profile_items=facts,
    )
    assert len(result.requirement_matches) == 1, [
        m.requirement.requirement_text for m in result.requirement_matches
    ]
    match = result.requirement_matches[0]
    return match.match_status, match.note


@pytest.mark.parametrize(
    ("line", "requirement", "expected"),
    [
        # the number is the standard, the exam or the class
        ("NR-10", "NR-35", "missing"),
        ("NR 10, 12 e 35", "NR-35", "met"),
        ("Treinamento de NR10 e NR35 em dia", "NR 35", "met"),
        ("Certificação ISO 14001", "ISO 9001", "missing"),
        ("Auditoria ISO 9001:2015", "ISO 9001", "met"),
        ("CPA-10", "CPA-20", "missing"),
        ("CNH categoria A", "CNH categoria B", "missing"),
        ("CNH D", "CNH B", "met"),
        ("CNH AB", "CNH A ou B", "met"),
        ("Carteira nacional de habilitação categoria B", "CNH B", "met"),
        ("Python", "Python 3", "met"),
        # the level belongs to the thing it was written beside
        ("Inglês básico, espanhol avançado", "Inglês avançado", "partial"),
        ("Inglês básico, espanhol avançado", "Espanhol intermediário", "met"),
        ("Basic English and fluent Portuguese", "Fluent English", "partial"),
        ("Inglês: avançado", "Inglês avançado", "met"),
        ("Inglês (fluente)", "Inglês avançado", "met"),
        ("Inglês", "Inglês fluente", "partial"),
        ("Inglês: leitura avançada, conversação básica", "Inglês avançado", "partial"),
        # the degree
        ("Ensino médio completo", "Ensino superior completo", "missing"),
        ("Mestrado em Educação", "Ensino superior completo", "met"),
        ("Superior incompleto em Administração", "Ensino médio completo", "met"),
        ("Técnico em Enfermagem", "Superior em Enfermagem", "missing"),
        ("Curso livre de Psicologia", "Superior completo em Psicologia", "partial"),
        ("Bacharelado em Psicologia, 2019", "Superior completo em Psicologia", "met"),
        ("Graduação em Economia", "Graduação em Administração, Economia ou Contabilidade", "met"),
        (
            "Graduação em História",
            "Graduação em Administração, Economia ou Contabilidade",
            "missing",
        ),
        ("Técnico em Enfermagem, graduação em História", "Superior em Enfermagem", "missing"),
        # not finished, not valid
        ("Superior incompleto em Administração", "Superior completo em Administração", "partial"),
        ("Cursando graduação em Enfermagem", "Graduação em Enfermagem completa", "partial"),
        ("Graduação em Enfermagem trancada", "Graduação em Enfermagem", "partial"),
        ("Graduação em Enfermagem (em andamento)", "Graduação em Enfermagem", "partial"),
        (
            "Bachelor of Nursing (in progress, expected 2027)",
            "Bachelor degree in Nursing",
            "partial",
        ),
        ("Cursando Engenharia Civil", "Superior completo ou cursando em Engenharia Civil", "met"),
        ("Graduação em Engenharia, em andamento", "Cursando Engenharia", "met"),
        ("COREN vencido", "COREN ativo", "partial"),
        ("COREN 123456 ativo", "COREN ativo", "met"),
        # denied or only wished
        ("Ainda sem COREN, em processo de emissão", "COREN ativo", "partial"),
        ("No certification in First Aid yet", "First Aid certification", "missing"),
        ("Without a driver's license", "Driver's license", "missing"),
        ("I lack experience in payroll processing", "Payroll processing", "missing"),
        ("Estudei Python e quero aprender Docker", "Docker", "missing"),
        ("Interested in learning phlebotomy", "Phlebotomy", "missing"),
        # a denial says nothing about the rest of the line
        ("Uso Excel todos os dias. Nunca usei SAP", "Excel", "met"),
        ("Uso Excel todos os dias. Nunca usei SAP", "SAP", "missing"),
        ("Operei caixa por 3 anos e nunca tive quebra de caixa", "Caixa", "met"),
        ("Nunca usei SAP, mas uso Excel avançado", "Excel avançado", "met"),
        ("Gestão de não conformidades", "Não conformidades", "met"),
        ("Atendimento ao público sem supervisão", "Atendimento ao público", "met"),
        ("Gestão de projetos em andamento", "Gestão de projetos", "met"),
        ("Machine learning aplicado a crédito", "Machine learning", "met"),
        # the period is never assumed
        ("Python em análise de dados", "5 anos de experiência com Python", "partial"),
    ],
)
def test_the_qualifier_decides(line: str, requirement: str, expected: str) -> None:
    found, note = status(f"Resumo\n{line}", requirement)
    assert found == expected, note


def test_a_denial_is_quoted_and_a_pending_course_is_explained() -> None:
    assert "diz que não" in status("Resumo\nNão tenho COREN", "COREN ativo")[1]
    assert (
        "ainda não está concluído" in status("Resumo\nCursando Direito", "Graduação em Direito")[1]
    )


def test_confirmed_facts_follow_the_same_rule() -> None:
    facts = ["NR-10: ", "Ensino médio completo: ", "Inglês básico, espanhol avançado: "]
    for requirement in ("NR-35", "Ensino superior completo", "Inglês avançado"):
        assert status("Resumo\nAtendimento", requirement, facts=facts)[0] != "met"
    assert status("Resumo\nAtendimento", "NR-10", facts=facts)[0] == "met"


@pytest.mark.parametrize(
    "requirement",
    [
        "Experiência de cinco anos em enfermagem",
        "Há mais de 5 anos em enfermagem",
        "Mínimo de 5 (cinco) anos em enfermagem",
        "Pelo menos um ano em enfermagem",
    ],
)
def test_a_time_asked_in_words_is_a_time(requirement: str) -> None:
    """The line proves the subject; how long is for the person to confirm, never a missing word."""
    assert assess_statement(requirement, ["Enfermagem assistencial"]).status == "partial"


def test_an_ad_in_prose_is_not_reduced_to_its_verbs() -> None:
    ad = "Precisamos de vendedor. Não é necessário experiência. Exigimos pontualidade."
    assert job_terms(ad) == ["vendedor", "pontualidade"]

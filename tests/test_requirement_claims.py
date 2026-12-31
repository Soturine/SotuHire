"""A requirement is met by what the person affirms, at the level, number and state asked.

Every case came from the independent audit of 2026-12-30: words were compared, and what changes
their meaning (a number, a level, a denial, an unfinished course) was thrown away.
"""

from __future__ import annotations

import re
import time
from datetime import date

import pytest
from modules.ai.structured_job_extractor import extract_structured_job_local
from modules.ai.structured_resume_extractor import extract_structured_resume_local
from modules.matching.claims import plain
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


@pytest.mark.parametrize(
    ("line", "requirement", "expected"),
    [
        # the classes of a licence, however they are written
        ("CNH A e B", "CNH B", "met"),
        ("CNH: A e D", "CNH D", "met"),
        ("CNH categoria: B", "CNH B", "met"),
        ("CNH, categoria B", "CNH B", "met"),
        ("CNH definitiva categoria B", "CNH B", "met"),
        ("Habilitação categoria D", "CNH D", "met"),
        ("Carteira D com EAR", "CNH D", "met"),
        ("Carteira de clientes e B2B", "CNH B", "missing"),
        # a number is a number
        ("NR-6", "NR-06", "met"),
        ("NR 01", "NR-1", "met"),
        ("NRs 10 e 35", "NR-35", "met"),
        # a place is not a degree, and neither is a course that does not say so
        ("Secretária da graduação da UFRJ", "Ensino superior completo", "missing"),
        ("Professora no ensino médio", "Ensino médio completo", "missing"),
        ("Conclusão do ensino médio em 2015", "Ensino médio completo", "met"),
        ("Diploma de graduação em Direito", "Ensino superior completo", "met"),
        ("Especialização em solda subaquática", "Ensino superior completo", "partial"),
        ("Associate degree in Accounting", "Bachelor's degree in Accounting", "partial"),
        # denied, wished, not valid
        ("COREN inativo", "COREN ativo", "partial"),
        ("CRM cancelado", "CRM ativo", "partial"),
        ("SAP: não", "SAP", "missing"),
        ("Excel: sim, SAP: não", "Excel", "partial"),
        ("Não fiz curso de NR-10", "NR-10", "missing"),
        ("Pretendo tirar CNH B em 2027", "CNH B", "missing"),
        ("Learning Docker", "Docker", "missing"),
        ("Machine learning com Python", "Machine learning", "met"),
        ("Learning management systems", "Learning management systems", "met"),
        # someone else's course, and work about what is not finished
        ("Orientei estudante de mestrado em estatística aplicada", "Estatística aplicada", "met"),
        ("Gestão de turmas em formação de professores", "Formação de professores", "partial"),
        ("Taught high school student groups in biology", "Biology", "met"),
        ("Experiência em emissão de notas fiscais", "Emissão de notas fiscais", "met"),
        ("Técnica de enfermagem em formação", "Técnico em enfermagem", "partial"),
        ("Law student at USP", "Law degree", "partial"),
        # one level said for the whole list
        ("Fluent in English and Spanish", "Fluent Spanish", "met"),
        ("Fluente em inglês e espanhol", "Espanhol fluente", "met"),
        ("Inglês, francês e espanhol avançados", "Francês avançado", "met"),
        ("Pacote Office (Word, Excel) nível intermediário", "Excel intermediário", "met"),
        ("Designer: Photoshop e Illustrator avançados", "Photoshop avançado", "met"),
        ("Inglês fluente e francês", "Francês fluente", "partial"),
        # the work, said by who did it
        ("Enfermeira no Hospital Alfa", "Experiência em enfermagem", "met"),
        ("Técnica de enfermagem", "Enfermeiro", "missing"),
        ("Operador de caixa", "Operação de empilhadeira", "missing"),
        ("Vendedora de loja", "Gestão de vendas", "missing"),
        ("Produzi relatórios mensais", "Experiência em produção", "partial"),
        ("Contador de histórias em escolas", "Contabilidade", "missing"),
        ("Assistente do advogado", "Direito", "missing"),
        ("Preparei refeições para 200 pessoas", "Preparo de refeições", "met"),
        ("Drove a delivery van", "Delivery driving", "met"),
        ("GED, 2016", "High school diploma or equivalent", "met"),
        # a level goes only to a bare name of the same list
        ("Fluente em português, inglês técnico", "Inglês fluente", "partial"),
        ("Fluent in Portuguese and some English", "Fluent English", "partial"),
        ("Inglês, cursos avançados de Excel", "Inglês avançado", "partial"),
        ("Word e conhecimentos avançados em Excel", "Word avançado", "partial"),
        # a portfolio of clients is not a licence; a system is not a medical council
        ("Gestor da carteira B de clientes", "CNH B", "missing"),
        ("COREN ativo, CRM do sistema de vendas cancelado", "COREN ativo", "met"),
        ("Habilitação: B", "CNH B", "met"),
        ("CNH na categoria D", "CNH D", "met"),
        ('CNH "AB"', "CNH B", "met"),
        # who is still learning, and who works where others learn
        ("Learning specialist in onboarding", "Onboarding", "met"),
        ("Student nurse at City Hospital", "Nursing degree", "partial"),
        ("Zero experiência com SAP", "SAP", "missing"),
        ("Farei o curso de NR-35 em março", "NR-35", "missing"),
        ("I'm studying Docker", "Docker", "partial"),
        ("Bacharelado em Direito, 7º semestre", "Superior completo em Direito", "partial"),
        ("Bacharelado em Direito desde 2024", "Superior completo em Direito", "partial"),
        ("Merendeira de escola de ensino médio", "Ensino médio completo", "missing"),
        ("Coordenação de cursos de graduação", "Ensino superior completo", "missing"),
        (
            "Bacharel em Direito (2015), advogada na Silva Ltda, 2018 - atual",
            "Superior completo em Direito",
            "met",
        ),
    ],
)
def test_ordinary_ways_of_saying_it(line: str, requirement: str, expected: str) -> None:
    assert status(f"Resumo\n{line}", requirement)[0] == expected


def test_a_degree_that_ends_in_the_future_is_not_finished() -> None:
    later = date.today().year + 2
    for line in (
        f"Bacharelado em Direito, conclusão em {later}",
        f"Bacharelado em Direito ({later - 4} - {later})",
        f"Bacharelado em Direito ({later - 4} - atual)",
    ):
        assert status(f"Formação\n{line}", "Superior completo em Direito")[0] == "partial", line
    assert (
        status(f"Cursos\nNR-35 válido até {later}", "NR-35")[0] == "met"
    )  # a validity is not a course under way


@pytest.mark.parametrize("space", ["\t", " ", "\n"])
@pytest.mark.parametrize(
    "before", ["cnh", "carteira", "habilitação", "habilitação categoria", "NR"]
)
def test_long_runs_of_space_do_not_stop_the_reading(before: str, space: str) -> None:
    started = time.process_time()

    plain(before + space * 20_000 + "!")

    assert time.process_time() - started < 2


@pytest.mark.parametrize(
    "written", ["CNH, categoria B", "CNH , cat. B", "CNH:B", 'CNH – "B"', "CNH (na categoria B)"]
)
def test_a_licence_is_read_with_any_separator(written: str) -> None:
    assert re.search(r"\bcnhb\b", plain(written))

"""A word in the resume is not the person's skill until the sentence says so.

The first four came from an outside audit of 2.3.0, which called them proven. The others say the
same things in other ways, or are ordinary sentences the new rules must not lose.
"""

from __future__ import annotations

import pytest
from modules.ats.review import review_adherence
from modules.matching.areas import names_an_area, work_of_the_area


def _read(requirement: str, resume: str) -> tuple[str, str]:
    report = review_adherence(resume, f"Vaga\nRequisitos:\n- {requirement}", [])
    assert len(report.items) == 1
    return report.items[0].status, report.items[0].note


@pytest.mark.parametrize(
    ("requirement", "line"),
    [
        ("SQL", "Experiência em SQL; nunca utilizei a linguagem"),
        ("SQL", "Experiência em SQL\nNunca utilizei a linguagem"),
        ("Tableau", "Tableau: I have never used the tool"),
        ("Docker", "Docker é uma habilidade que preciso desenvolver"),
        ("Kubernetes", "Kubernetes is a skill I need to develop"),
        ("Docker", "Docker: preciso estudar"),
    ],
)
def test_a_denial_or_a_need_to_learn_is_quoted_back(requirement: str, line: str) -> None:
    status, note = _read(requirement, line)

    assert status == "missing"
    assert "diz que não" in note


@pytest.mark.parametrize(
    ("requirement", "line"),
    [
        ("AWS", "AWS é obrigatório para a vaga que desejo"),
        ("Inglês avançado", "Inglês avançado é o nível exigido na vaga"),
        ("AWS", "AWS is required for the job I want"),
        ("Docker", "Requisito: Docker"),
        ("Docker", "Docker (exigido pela empresa)"),
        ("Docker", "Docker é essencial na área"),
        ("Power BI", "Power BI seria um diferencial para mim"),
        ("Python", "Python é meu próximo objetivo"),
        ("Vendas", "Vendas é minha paixão"),
        ("Experiência com SAP", "O SAP entrou na usina em 2021, eu já tinha saído"),
        ("PHP 8 ou superior", "Fiz sites em PHP 4 entre 2003 e 2005"),
    ],
)
def test_what_a_job_asks_or_what_a_thing_is_does_not_prove_it(requirement: str, line: str) -> None:
    status, note = _read(requirement, line)

    assert status == "partial"
    assert "Confira" in note


@pytest.mark.parametrize(
    "resume",
    [
        "SQL, Excel, Power BI\nNunca usei SQL no trabalho",
        "SQL avançado\nPython\nAinda não tive contato com SQL",
    ],
)
def test_two_lines_that_disagree_are_both_shown(resume: str) -> None:
    status, note = _read("SQL", resume)

    assert status == "partial"
    assert "duas coisas" in note
    assert "SQL" in note.split("“")[1]


@pytest.mark.parametrize(
    ("requirement", "resume"),
    [
        ("Python", "Python é minha linguagem principal"),
        ("Excel", "Excel é o que mais uso"),
        ("SAP", "SAP was the system I used daily"),
        ("Inglês avançado", "Meu inglês é avançado"),
        # Denying one use of it, or something else, is not denying it.
        ("Excel", "Excel avançado\nNunca usei Excel para macros"),
        ("Vendas", "Vendas internas por 3 anos\nNão tenho experiência com vendas externas"),
        ("Caixa", "Operei caixa por 3 anos e nunca tive quebra de caixa"),
        ("Gestão de equipe", "Coordenei cinco analistas"),
        ("PHP 7 ou superior", "Fiz sites em PHP 8"),
        ("Conhecimento prático em Docker", "Docker e docker-compose"),
        ("CNH categoria E com EAR", "CNH E c/ EAR, validade 2099"),
        ("Bachelor's degree in Education", "B.Ed. in Education, State University, 2012"),
        ("Fiscalização de obras", "Fiscalizei 5 obras residenciais"),
        ("Project management", "Project Manager, 2014 - 2021"),
    ],
)
def test_ordinary_sentences_still_prove(requirement: str, resume: str) -> None:
    assert _read(requirement, resume)[0] == "met"


@pytest.mark.parametrize(
    ("requirement", "line"),
    [
        ("Hotelaria", "Camareira em hotel durante dois anos"),
        ("Experiência no setor hoteleiro", "Recepcionista de hotel, 2019 a 2022"),
        ("Contabilidade", "Realizei conciliação bancária e fechamento contábil mensal"),
        ("Retail experience", "Sales assistant in a shoe shop, 2008-2012"),
        ("Experiência na construção civil", "Servente de obras de 2015 a 2019"),
    ],
)
def test_work_of_the_area_is_shown_to_be_confirmed_without_a_model(
    requirement: str, line: str
) -> None:
    status, note = _read(requirement, line)

    assert status == "similar"
    assert note.endswith("confirme.")
    assert "IA" not in note


@pytest.mark.parametrize(
    ("requirement", "line"),
    [
        ("Hotelaria", "Vendas de enxoval para hotéis"),
        ("Hotelaria", "Nunca trabalhei em hotel"),
        ("Hotelaria", "Minha mãe é camareira em hotel"),
        ("Hotelaria", "Quero trabalhar em hotel"),
        ("Mínimo de 5 anos em hotelaria", "Camareira em hotel, 2 anos"),
        ("Graduação em Contabilidade", "Realizei conciliação bancária"),
        ("CRC ativo", "Contadora, fechamento contábil mensal"),
        ("Contabilidade", "Contador de histórias em escolas"),
        ("Direito", "Assistente do advogado"),
        ("Hotelaria de luxo", "Camareira em hotel"),
    ],
)
def test_an_area_never_stands_for_a_degree_a_licence_or_someone_else(
    requirement: str, line: str
) -> None:
    assert _read(requirement, line)[0] not in {"similar", "met"}


@pytest.mark.parametrize(
    ("requirement", "line"),
    [
        ("Phlebotomist", "Taught medical English to a class of phlebotomists"),
        ("CREA ativo", "CREA: pedido de registro protocolado, em análise"),
        ("Power BI", "Excel 4 | Word 5 | Power BI 0"),
        ("Caldeiraria", "Caldeiraria está fora do que eu faço"),
    ],
)
def test_other_people_and_what_is_still_to_come_prove_nothing(requirement: str, line: str) -> None:
    assert _read(requirement, line)[0] != "met"


@pytest.mark.parametrize(
    ("requirement", "line"),
    [
        ("Experience in geriatrics", "Porter on every floor but geriatrics"),
        ("Experiência em pediatria", "Atendi em todas as alas, menos pediatria"),
        ("Alemão fluente", "Alemão: já falei fluente, hoje estou enferrujado"),
        ("Fluent German", "Fluent German years ago, now rusty"),
        ("Experiência em fonoaudiologia", "Um ano de fonoaudiologia depois da minha cirurgia"),
        ("Experience as a kitchen manager", "Assistant kitchen manager, 2020-2024"),
        ("Physical therapist", "Physical therapist assistant, 3 years"),
    ],
)
def test_what_is_left_out_let_go_received_or_a_step_below_is_not_met(
    requirement: str, line: str
) -> None:
    assert _read(requirement, line)[0] != "met"


@pytest.mark.parametrize(
    ("requirement", "line"),
    [
        ("Experience as a kitchen manager", "Kitchen manager, 2020-2024"),
        ("Assistant kitchen manager", "Assistant kitchen manager, 2020-2024"),
        (
            "Experience as a kitchen manager",
            "Assistant kitchen manager\nKitchen manager since 2023",
        ),
        ("Experiência em fisioterapia", "Fisioterapeuta: fisioterapia após cirurgia de joelho"),
        ("Experience in geriatrics", "Nurse on all wards, geriatrics included"),
    ],
)
def test_the_same_words_with_no_catch_still_count(requirement: str, line: str) -> None:
    assert _read(requirement, line)[0] == "met"


@pytest.mark.parametrize(
    ("requirement", "line"),
    [
        (
            "Experiência com controle de estoque",
            "Almoxarife com experiência em controle de estoque",
        ),
        ("Copywriting", "Marketing specialist with solid experience in copywriting and SEO"),
        ("Experiência com planejamento de eventos", "Planejo os eventos da região"),
        ("Experiência com monitoramento de redes", "Monitoro as redes de três filiais"),
        ("Event planning", "Plan the events of the whole region"),
        ("Event planning", "Planned events for 200 guests"),
        ("Ensino superior em Gastronomia", "Tecnologia em Gastronomia, Universidade Exemplo, 2020"),
        ("Ensino superior em Gastronomia", "Curso superior de Tecnologia em Gastronomia, 2020"),
        ("Experiência em treinamento de equipe", "Treinei quatro funcionários no caixa"),
        ("Experience training a team", "Trained five new employees on safety"),
    ],
)
def test_ordinary_ways_of_saying_what_one_does_count(requirement: str, line: str) -> None:
    assert _read(requirement, line)[0] == "met"


@pytest.mark.parametrize(
    ("requirement", "line"),
    [
        ("Experiência com controle de estoque", "Empresa com experiência em controle de estoque"),
        ("Copywriting", "Hired a specialist with experience in copywriting"),
        ("Inglês fluente", "Planejo fazer inglês fluente em 2027"),
        ("Experiência em contratação", "Contrato de trabalho por tempo determinado"),
        (
            "Ensino superior em Gastronomia",
            "Tecnologia em Gastronomia, Universidade Exemplo, trancado",
        ),
        ("Ensino superior em Gastronomia", "Tecnologia em Gastronomia, curso livre de 20 horas"),
        ("Experiência em gestão de equipe", "Treinei quatro funcionários no caixa"),
        ("Experience training a team", "Trained for five marathons with colleagues"),
    ],
)
def test_and_what_only_looks_like_them_does_not(requirement: str, line: str) -> None:
    assert _read(requirement, line)[0] != "met"


def test_an_area_is_only_the_area() -> None:
    assert names_an_area("Experiência em hotelaria")
    assert not names_an_area("Excel avançado")
    assert not work_of_the_area("Contabilidade", "Camareira em hotel")

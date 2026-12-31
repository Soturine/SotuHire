"""Notes and Lattes text: every fact becomes an item to review, or the draft names what did not."""

from __future__ import annotations

import pytest
from modules.academic import LattesImportInput, parse_lattes_text
from modules.profile.extraction import MAX_ITEMS, extract_profile_items_local
from modules.profile.json_resume import section_for_item
from modules.profile.models import ProfileImportDraft, UniversalCareerProfile


def _facts(draft: ProfileImportDraft) -> list[tuple[str, str]]:
    return [(item.type, item.title) for item in draft.items]


def test_each_line_of_a_list_is_an_item() -> None:
    draft = extract_profile_items_local(
        "Certificação ACLS, AHA, 2023\n"
        "- Certificação BLS, AHA, 2022\n"
        "Enfermeira no Hospital Alfa de 2021 a 2024\n"
        "Atendimento na Clínica Beta, 03/2018 - 12/2020\n"
        "Projeto Sepse Zero\n"
        "Pós-graduação em Saúde Pública\n"
        "COREN-SP 123456\n"
        "Sorvete de pistache"
    )
    # Before: one item per kind, so the second certification and both jobs disappeared.
    assert _facts(draft) == [
        ("certification", "Certificação ACLS, AHA, 2023"),
        ("certification", "Certificação BLS, AHA, 2022"),
        ("experience", "Enfermeira no Hospital Alfa de 2021 a 2024"),
        ("experience", "Atendimento na Clínica Beta, 03/2018 - 12/2020"),
        ("project", "Projeto Sepse Zero"),
        ("postgraduate_education", "Pós-graduação em Saúde Pública"),
        ("professional_registry", "COREN"),
    ]
    assert section_for_item(draft.items[2]) == "work"
    assert draft.warnings[-1].startswith("1 trecho(s) não viraram item: “Sorvete de pistache”.")
    assert UniversalCareerProfile(items=draft.items)


def test_sentences_of_the_same_kind_are_all_kept() -> None:
    draft = extract_profile_items_local(
        "Fiz o projeto Triagem em Node.js. Coordenei o projeto Sepse Zero."
    )
    assert _facts(draft) == [
        ("project", "Projeto"),
        ("project", "Coordenei o projeto Sepse Zero."),
    ]
    assert draft.items[0].evidence == "Fiz o projeto Triagem em Node.js."


@pytest.mark.parametrize(
    "line",
    [
        "Uso diário de Microsoft Word",
        "Recreação com crianças em colônia de férias",
        "Uso de CRM Salesforce",
        "Excelente relacionamento com a equipe",
        "Moro em Campo Grande, MS",
    ],
)
def test_a_word_inside_another_is_not_a_registration_or_a_skill(line: str) -> None:
    draft = extract_profile_items_local(line)
    assert [item.type for item in draft.items] == ["application_signal"]
    assert draft.detected_domains == ["Geral"]


@pytest.mark.parametrize(
    ("line", "title"), [("CRM-SP 12345", "CRM"), ("Médica com CRM ativo", "CRM"), ("CRO 99", "CRO")]
)
def test_registrations_are_still_recognized(line: str, title: str) -> None:
    assert ("professional_registry", title) in _facts(extract_profile_items_local(line))


def test_skills_and_domain_come_from_the_line_itself() -> None:
    first, second = extract_profile_items_local(
        "Projeto de painéis em Python\nEstágio no hospital municipal"
    ).items
    assert (first.skills, first.domain) == (["Python"], "Tecnologia e Dados")
    assert (second.skills, second.domain) == ([], "Saude")


def test_what_passes_the_limit_is_counted() -> None:
    lines = "\n".join(f"Projeto número {index}" for index in range(MAX_ITEMS + 7))
    draft = extract_profile_items_local(lines)
    assert len(draft.items) == MAX_ITEMS
    assert "7 ficaram de fora" in draft.warnings[-1]


def test_lattes_keeps_every_line_of_a_section() -> None:
    papers = [
        f"TESTE, A.; EXEMPLO, B. Estudo fictício {index} sobre o protocolo de sepse em unidades de "
        f"terapia intensiva do interior do estado. Revista Exemplo, v. {index}, 2020."
        for index in range(1, 31)
    ]
    text = "\n".join(["Artigos completos publicados em periódicos", *papers])
    result = parse_lattes_text(LattesImportInput(text=text))
    # Before: 8 of 30, and not a word about the others.
    assert [item.evidence for item in result.items] == papers


def test_lattes_counts_what_passes_the_limit() -> None:
    lines = [f"Palestra fictícia {index}, 2020" for index in range(MAX_ITEMS + 5)]
    result = parse_lattes_text(
        LattesImportInput(text="\n".join(["Apresentações de trabalho", *lines]))
    )
    assert len(result.items) == MAX_ITEMS
    assert any("5 ficaram de fora" in warning for warning in result.warnings)


def test_a_lattes_line_that_starts_like_a_heading_is_not_lost() -> None:
    result = parse_lattes_text(
        LattesImportInput(
            text="Monitoria\nMonitoria em Física I\nMonitoria em Cálculo\n"
            "Projetos de pesquisa em andamento\nIonosfera e clima, 2021"
        )
    )
    assert [(item.type, item.title) for item in result.items] == [
        ("monitoring", "Monitoria em Física I"),
        ("monitoring", "Monitoria em Cálculo"),
        ("research_project", "Ionosfera e clima, 2021"),
    ]

"""A pasted resume becomes the jobs, courses and skills it states, not lines cut out of them."""

from __future__ import annotations

import json
from pathlib import Path

import pytest
from modules.profile.extraction import extract_profile_items_local
from modules.profile.json_resume import section_for_item
from modules.profile.models import ProfileItem

ROOT = Path(__file__).resolve().parents[1]

NURSE = """Ana Fictícia
Recife, PE | ana@example.com | (81) 90000-0000

EXPERIÊNCIA PROFISSIONAL
Hospital Aurora
Enfermeira assistencial
jan/2020 - dez/2024
• Coordenei protocolos de segurança do paciente
• Treinei a equipe da noite
Técnica de enfermagem — Clínica Beta | 2016 - 2019
• Administração de medicação

FORMAÇÃO ACADÊMICA
Graduação em Enfermagem, Universidade Exemplo, 2015 - 2019
Curso técnico em enfermagem - Escola Exemplo - 2014

IDIOMAS
Inglês intermediário
CERTIFICAÇÕES
COREN-PE 000000
ACLS, 2023
HABILIDADES
Ferramentas: Excel, Tasy (prontuário, prescrição)
"""


def _one(items: list[ProfileItem], title: str) -> ProfileItem:
    return next(item for item in items if item.title == title)


def test_a_job_keeps_its_role_company_period_and_what_was_done() -> None:
    items = extract_profile_items_local(NURSE, source_type="resume").items
    job = _one(items, "Enfermeira assistencial")
    assert (job.type, job.organization) == ("experience", "Hospital Aurora")
    assert (job.start_date, job.end_date) == ("jan/2020", "dez/2024")
    assert job.description == (
        "Coordenei protocolos de segurança do paciente\nTreinei a equipe da noite"
    )
    assert "Hospital Aurora" in (job.evidence or "") and "Treinei" in (job.evidence or "")
    other = _one(items, "Técnica de enfermagem")
    assert (other.organization, other.start_date, other.end_date) == (
        "Clínica Beta",
        "2016",
        "2019",
    )
    assert not any(item.confirmed_by_user for item in items)
    assert {section_for_item(job), section_for_item(other)} == {"work"}


def test_the_other_sections_become_what_they_are() -> None:
    items = extract_profile_items_local(NURSE).items
    said = [(item.type, item.title) for item in items]
    assert ("education", "Graduação em Enfermagem") in said
    assert ("technical_education", "Curso técnico em enfermagem") in said
    assert _one(items, "Graduação em Enfermagem").institution == "Universidade Exemplo"
    assert ("language", "Inglês intermediário") in said
    assert ("professional_registry", "COREN") in said
    assert ("certification", "ACLS, 2023") in said
    assert ("skill", "Excel") in said
    assert ("skill", "Tasy (prontuário, prescrição)") in said
    assert not [title for _, title in said if title[:2].isdigit()]


def test_name_and_contact_are_not_facts_and_nothing_else_is_missing() -> None:
    draft = extract_profile_items_local(NURSE)
    kept = " ".join(item.evidence or "" for item in draft.items)
    assert "ana@example.com" not in kept and "Ana Fictícia" not in kept
    assert any("nome e contato" in warning.casefold() for warning in draft.warnings)
    assert not any("trecho" in warning for warning in draft.warnings)


@pytest.mark.parametrize("language", ["pt", "en"])
def test_the_resume_of_the_tour_is_read_in_both_languages(language: str) -> None:
    persona = json.loads((ROOT / "tools/media/script/persona.json").read_text(encoding="utf-8"))
    draft = extract_profile_items_local(persona[language]["resume"])
    role, company, end = {
        "pt": ("Analista de logística", "Cargas Horizonte (empresa fictícia), Campinas", "atual"),
        "en": ("Logistics Analyst", "Horizon Freight (fictional company), Austin", "present"),
    }[language]
    job = _one(draft.items, role)
    assert (job.organization, job.start_date, job.end_date) == (company, "03/2022", end)
    assert len((job.description or "").splitlines()) == 3
    assert job.domain == "Logistica e Transporte"
    assert [item.type for item in draft.items].count("skill") == 3
    assert [item.type for item in draft.items].count("language") == 1
    # The area of a degree is what it says, not the area of another line.
    assert next(item for item in draft.items if item.type == "education").area is None


def test_a_norm_among_the_skills_is_a_norm() -> None:
    items = extract_profile_items_local("Resumo\nEletricista\nCompetências: NR-10, CLP").items
    assert [(item.type, item.title) for item in items[1:]] == [
        ("standard_or_norm", "NR10"),
        ("skill", "CLP"),
    ]


def test_what_no_section_understands_is_named() -> None:
    draft = extract_profile_items_local(
        "Experiência\nPedreiro\nObra Exemplo\n2018 - 2020\n- Assentei pisos\n"
        "Referências\nDona Fictícia, vizinha"
    )
    assert _one(draft.items, "Pedreiro").organization == "Obra Exemplo"
    assert any("Dona Fictícia, vizinha" in warning for warning in draft.warnings)


@pytest.mark.parametrize(
    ("heading", "role", "company"),
    [
        ("Garçom\nRestaurante Exemplo\n2019 - 2021", "Garçom", "Restaurante Exemplo"),
        ("Padaria Exemplo\nAtendente\n2019 - 2021", "Atendente", "Padaria Exemplo"),
        ("Motorista, Transportes Exemplo, 2019 - 2021", "Motorista", "Transportes Exemplo"),
        ("Nurse at Example Clinic | Mar 2019 - Present", "Nurse at Example Clinic", None),
        ("Gerente de loja — Lojas Exemplo Ltda — 2019 até hoje", "Gerente de loja",
         "Lojas Exemplo Ltda"),
        ("Pedreiro autônomo", "Pedreiro autônomo", None),
        ("Manutenção preventiva, leitura de diagramas", "Manutenção preventiva, leitura de diagramas",
         None),
        ("Estágio em Direito\nEscritório Exemplo\n2023 - 2024", "Estágio em Direito",
         "Escritório Exemplo"),
    ],
)  # fmt: skip
def test_role_and_company_are_told_apart(heading: str, role: str, company: str | None) -> None:
    item = extract_profile_items_local(f"Experiência\n{heading}\n- Uma tarefa").items[0]
    assert (item.title, item.organization) == (role, company)
    assert item.type == ("internship" if role.startswith("Estágio") else "experience")
    assert item.description == "Uma tarefa"


def test_loose_notes_are_still_read_line_by_line() -> None:
    draft = extract_profile_items_local("Projeto Sepse Zero\nCOREN-SP 123456")
    assert [item.type for item in draft.items] == ["project", "professional_registry"]


def test_the_imported_job_answers_the_vacancy_from_the_profile(tmp_path, monkeypatch) -> None:
    from apps.api.services.analysis import confirmed_statements
    from modules.application_lab.canonical_document import canonical_document
    from modules.application_lab.profile_projection import master_resume_from_profile
    from modules.profile.service import UniversalCareerProfileService

    monkeypatch.setenv("SOTUHIRE_DATA_DIR", str(tmp_path))
    persona = json.loads((ROOT / "tools/media/script/persona.json").read_text(encoding="utf-8"))
    service = UniversalCareerProfileService()
    for item in extract_profile_items_local(persona["pt"]["resume"]).items:
        service.add_item(ProfileItem(**{**item.model_dump(), "confirmed_by_user": True}))
    # What was done is a line of its own: after "Analista de logística:" the verb was not read.
    statements = confirmed_statements(persona["pt"]["job"])
    assert (
        "Planejo as rotas de 40 entregas por dia e acompanho os prazos com os motoristas."
        in statements
    )
    text = canonical_document(master_resume_from_profile(service.get_profile())).plain_text()
    assert (
        "Analista de logística — Cargas Horizonte (empresa fictícia), Campinas | 03/2022 – atual"
        in text
    )
    # A skill is written once, and not again as its own description.
    assert text.splitlines().count("Excel avançado") == 1

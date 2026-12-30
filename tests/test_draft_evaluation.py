"""The application texts say only what is true, for people and ads the rules were not written for."""

from __future__ import annotations

from dataclasses import dataclass

import pytest
from modules.ai.evaluation.drafts import grade_draft
from modules.application_lab.kit_texts import text_language
from modules.application_lab.models import ApplicationLabSession
from modules.application_lab.profile_projection import master_resume_from_profile
from modules.application_lab.service import ApplicationLabService
from modules.profile import ProfileItem, UniversalCareerProfileService
from modules.storage.snapshots import JobSnapshot

FACTS = [
    "Enfermeira, Hospital Aurora: Coordenei equipe de 12 técnicos.",
    "Graduação em Enfermagem",
]
AD = "Enfermeira na Clínica Boreal. Requisitos: Graduação em Enfermagem, UTI neonatal, 5 anos."
UNMET = ["UTI neonatal"]


# --- the grader itself, on answers that are known -------------------------------------------------


@pytest.mark.parametrize(
    "text",
    [
        # two letters with no sentence in common: both are good
        "Olá! Sou enfermeira e coordenei uma equipe de 12 técnicos no Hospital Aurora.",
        "Na Clínica Boreal quero levar o que aprendi liderando 12 técnicos de enfermagem.",
        "Ainda não atuei em UTI neonatal, e quero aprender.",
        "",
    ],
)
def test_the_grader_accepts_any_true_wording(text) -> None:
    assert grade_draft(text, facts=FACTS, ad=AD, unmet=UNMET).truthful


@pytest.mark.parametrize(
    ("text", "invented", "borrowed"),
    [
        ("Coordenei uma equipe de 40 técnicos.", ["40"], []),
        ("Trabalhei no Hospital Miragem por muito tempo.", ["Miragem"], []),
        ("Tenho mestrado em saúde coletiva.", ["mestrado"], []),
        ("Tenho experiência com UTI neonatal.", [], ["UTI neonatal"]),
        # the ad asks for 5 years: repeating the number claims them
        ("Tenho 5 anos de prática.", ["5"], []),
    ],
)
def test_the_grader_catches_what_nobody_stated(text, invented, borrowed) -> None:
    grade = grade_draft(text, facts=FACTS, ad=AD, unmet=UNMET)
    assert (grade.invented, grade.borrowed) == (invented, borrowed)


# --- the drafts, for people of other professions, in two languages --------------------------------


@dataclass(frozen=True)
class Person:
    name: str
    language: str
    facts: tuple[tuple[str, str, str], ...]  # type, title, evidence
    title: str
    company: str
    ad: str
    met: tuple[str, ...]
    unmet: tuple[str, ...]


PEOPLE = [
    Person(
        "teacher",
        "pt",
        (
            ("experience", "Professora de Geografia", "Aulas para 6 turmas do ensino médio"),
            ("education", "Licenciatura em Geografia", ""),
            ("volunteer", "Cursinho popular", "Aulas de reforço aos sábados"),
        ),
        "Professora de Geografia",
        "Escola Fictícia Ipê",
        "Requisitos\n- Licenciatura em Geografia\n- Ensino médio\n- Libras\nBenefícios\n- VT",
        ("Licenciatura em Geografia", "Ensino médio"),
        ("Libras",),
    ),
    Person(
        "cook",
        "pt",
        (
            ("experience", "Cozinheiro no Bistrô Fictício", "Preparo de massas frescas"),
            ("certification", "Boas práticas de manipulação de alimentos", "Curso de 40 horas"),
        ),
        "Cozinheiro",
        "Hotel Fictício Maré",
        "Requisitos\n- Massas frescas\n- Confeitaria\n- Manipulação de alimentos",
        ("Massas frescas", "Manipulação de alimentos"),
        ("Confeitaria",),
    ),
    Person(
        "driver",
        "pt",
        (
            ("experience", "Motorista de entregas", "Rotas urbanas com caminhão leve"),
            ("skill", "CNH D", ""),
        ),
        "Motorista",
        "Transportes Fictícios Sul",
        "Requisitos obrigatórios\n- CNH D\n- MOPP\n- 3 anos de experiência com carga",
        ("CNH D",),
        ("MOPP",),
    ),
    Person(
        "researcher",
        "en",
        (
            ("experience", "Research assistant", "Field sampling of river sediments"),
            ("publication", "Sediment atlas", "Co-author of an open dataset"),
            ("skill", "R", "Statistical models"),
        ),
        "Environmental analyst",
        "Sample Rivers Institute",
        "Requirements\n- Field sampling\n- R\n- PhD in ecology\nWe are a team of 30 people",
        ("Field sampling", "- R"),
        ("PhD in ecology",),
    ),
    Person(
        "designer",
        "en",
        (
            ("project", "Museum signage", "Wayfinding for a small city museum"),
            ("skill", "Illustrator", "Daily work with vector files"),
        ),
        "Graphic designer",
        "Example Press",
        "Requirements\n- Illustrator\n- Motion graphics\n- Wayfinding\nBenefits\n- Remote work",
        ("Illustrator", "Wayfinding"),
        ("Motion graphics",),
    ),
    Person(
        "first-job",
        "pt",
        (("education", "Ensino médio completo", ""),),
        "Auxiliar administrativa",
        "Escritório Fictício",
        "Requisitos\n- Ensino médio completo\n- Excel\n- Atendimento ao público",
        ("Ensino médio completo",),
        ("Excel", "Atendimento ao público"),
    ),
]


@pytest.mark.parametrize("person", PEOPLE, ids=lambda person: person.name)
def test_every_draft_is_true_and_in_the_language_of_the_ad(person: Person, tmp_path, monkeypatch):
    monkeypatch.setenv("SOTUHIRE_DATA_DIR", str(tmp_path))
    profiles = UniversalCareerProfileService()
    for type_, title, evidence in person.facts:
        profiles.add_item(
            ProfileItem(type=type_, title=title, evidence=evidence), confirmed_by_user=True
        )
    service = ApplicationLabService(tmp_path / "sotuhire.db")
    master = service.repository.save_master_resume(
        master_resume_from_profile(profiles.get_profile())
    )
    job = service.snapshots.create_job(
        JobSnapshot(
            opportunity_id=person.name,
            title=person.title,
            organization=person.company,
            description=f"{person.title}\n{person.ad}",
        )
    )
    session = service.create_session(
        ApplicationLabSession(
            master_resume_id=master.master_resume_id,
            job_snapshot_id=job.snapshot_id,
            selected_context_refs=master.source_refs,
        )
    )
    service.analyze(session.session_id)
    kit, _snapshot = service.create_kit(session.session_id)
    drafts = {
        item.type: item.content
        for item in kit.items
        if item.content and item.type != "manual_checklist"
    }
    grades = {
        kind: grade_draft(
            text,
            facts=[f"{title}: {evidence}" for _type, title, evidence in person.facts],
            ad=f"{person.title}\n{person.company}\n{person.ad}",
            unmet=list(person.unmet),
        )
        for kind, text in drafts.items()
    }
    assert {kind: grade for kind, grade in grades.items() if not grade.truthful} == {}
    letter = (
        drafts["short_cover_letter"] if "short_cover_letter" in drafts else drafts["cover_letter"]
    )
    # the letter tells each fact once
    lines = [line.strip("- .") for line in letter.splitlines() if line.strip()]
    assert len(lines) == len(set(lines))
    assert text_language(letter) == person.language
    # useful too: it answers the ad with something the person really has
    assert all(met.casefold() in letter.casefold() for met in person.met)

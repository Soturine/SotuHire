"""JSON Resume in and out: a fact goes to its field, or the warning names it."""

from __future__ import annotations

import json
import re
from itertools import product
from pathlib import Path
from typing import Any

import pytest
from modules.application_lab.export import prepare_resume_export, resume_plain_text
from modules.application_lab.ingestion_service import ResumeIngestionService
from modules.application_lab.models import MasterResume, ResumeEntry, ResumeSection
from modules.evidence import EvidenceReviewStatus
from modules.parsers.document_ingestion import IngestedDocument, LocalDocumentIngestionPipeline
from modules.schemas.json_resume import JSONResume


def _words(value: Any) -> set[str]:
    text = value if isinstance(value, str) else json.dumps(value, ensure_ascii=False)
    return set(re.findall(r"\w+", text.replace("\\n", " ")))


def _read(payload: dict[str, Any]) -> IngestedDocument:
    content = json.dumps(payload, ensure_ascii=False).encode()
    return LocalDocumentIngestionPipeline().ingest("cv.json", content)


def _export(resume: MasterResume) -> tuple[dict[str, Any], list[str]]:
    ready, payload = prepare_resume_export(resume, export_format="json_resume")
    JSONResume.model_validate(payload)
    return payload, ready.warnings


def _resume(*sections: ResumeSection, **fields: Any) -> MasterResume:
    contact = ResumeSection(section_type="contact", title="Contato", content="Ana Teste")
    for position, section in enumerate(sections, 1):
        section.position = position
    return MasterResume(title="CV", sections=[contact, *sections], **fields)


def _fact(**fields: Any) -> ResumeEntry:
    return ResumeEntry(confirmed_by_user=True, **fields)


FULL = {
    "basics": {
        "name": "Ana Teste",
        "label": "Enfermeira",
        "email": "ana@example.com",
        "phone": "(11) 98888-7777",
        "url": "https://ana.example.com",
        "summary": "Atua em UTI adulto.",
        "location": {"city": "Recife", "region": "PE"},
        "profiles": [{"network": "LinkedIn", "url": "https://linkedin.com/in/ana-teste"}],
    },
    "work": [
        {
            "name": "Alfa",
            "position": "Enfermeira",
            "startDate": "2021-01",
            "endDate": "2024-02",
            "summary": "Escala da UTI",
            "highlights": ["Reduziu a espera", "Treinou 40 pessoas"],
        },
        {"name": "Beta", "position": "Enfermeira", "startDate": "2018-01", "endDate": "2021-01"},
    ],
    "volunteer": [{"organization": "ONG Gama", "position": "Socorrista"}],
    "education": [
        {"institution": "USP", "studyType": "Bacharelado", "area": "Enfermagem", "courses": ["UTI"]}
    ],
    "awards": [{"title": "Destaque", "awarder": "Alfa", "date": "2022"}],
    "certificates": [{"name": "ACLS", "issuer": "AHA", "date": "2023"}],
    "publications": [{"name": "Sepse", "publisher": "Revista Delta", "releaseDate": "2020"}],
    "skills": [{"name": "Dados", "level": "Avançado", "keywords": ["Excel", "SQL"]}],
    "languages": [{"language": "Inglês", "fluency": "Fluente"}],
    "interests": [{"name": "Xadrez", "keywords": ["torneios"]}],
    "references": [{"name": "Bia", "reference": "Ótima colega"}],
    "projects": [{"name": "Triagem", "description": "App da UTI", "highlights": ["Em uso"]}],
    "x-sotuhire": {"professionalRegistrations": [{"name": "COREN-SP 123456"}]},
}


def test_every_standard_field_reaches_the_draft(tmp_path: Path) -> None:
    document, draft = ResumeIngestionService(tmp_path / "resume.db").ingest(
        "cv.json", json.dumps(FULL).encode()
    )
    assert document.status == "accepted"
    sections = {one.title: [entry.content for entry in one.entries] for one in draft.sections}
    # Before: one block with the values in a row, each value only once in the whole file.
    assert sections == {
        "Identificação e contato": [
            "Ana Teste\nEnfermeira\nana@example.com\n(11) 98888-7777\nRecife, PE\n"
            "https://ana.example.com\nhttps://linkedin.com/in/ana-teste"
        ],
        "Resumo": ["Atua em UTI adulto."],
        "Experiência": [
            "Enfermeira — Alfa | 2021-01 – 2024-02\nEscala da UTI\n• Reduziu a espera\n"
            "• Treinou 40 pessoas",
            "Enfermeira — Beta | 2018-01 – 2021-01",
        ],
        "Formação": ["Bacharelado — Enfermagem — USP\n• UTI"],
        "Projetos": ["Triagem\nApp da UTI\n• Em uso"],
        "Certificações": ["ACLS — AHA | 2023", "COREN-SP 123456"],
        "Competências": ["Dados — Avançado\nExcel, SQL"],
        "Idiomas": ["Inglês — Fluente"],
        "Publicações": ["Sepse — Revista Delta | 2020"],
        "Prêmios": ["Destaque — Alfa | 2022"],
        "Voluntariado": ["Socorrista — ONG Gama"],
        "Interesses": ["Xadrez\ntorneios"],
        "Referências": ["Bia\nÓtima colega"],
    }


def test_a_field_with_no_place_is_named() -> None:
    result = _read(
        {
            "$schema": "https://example.com/schema.json",
            "basics": {"name": "Ana Teste", "pronouns": "ela"},
            "work": [{"position": "Enfermeira", "team": {"size": 4}, "remote": False}],
            "customSection": [{"value": 42}],
            "meta": {"version": "1"},
            "x-sotuhire": {"later": {"kept": "não"}, "empty": []},
        }
    )
    finding = result.readability.findings[0]
    assert (finding.code, finding.severity) == ("fields_left_out", "problem")
    named = finding.message.split(": ", 1)[1].split(". Se", 1)[0].split(", ")
    assert set(named) == {"basics.pronouns", "work.team", "customSection", "x-sotuhire.later"}
    assert not result.readability.complete


def test_an_english_resume_gets_english_headings() -> None:
    result = _read(
        {
            "basics": {"summary": "Nurse with experience in the ICU of a public hospital."},
            "work": [{"position": "Nurse", "summary": "Worked with the team of the ICU"}],
        }
    )
    assert [section.title for section in result.sections] == ["Summary", "Experience"]


TYPES = [
    "experience",
    "volunteer",
    "education",
    "awards",
    "skills",
    "projects",
    "certifications",
    "publications",
    "professional_registrations",
    "languages",
    "interests",
    "references",
]


@pytest.mark.parametrize("kind", TYPES)
def test_every_confirmed_word_is_exported_or_named(kind: str) -> None:
    for title, subtitle, content, start, end in product(
        ("", "Alvo"),
        ("", "Lugar"),
        ("", "Uma linha", "• Primeira coisa\n• Segunda coisa\nTerceira"),
        ("", "2019"),
        ("", "2023"),
    ):
        if not (title or content):
            continue
        entry = _fact(
            title=title, subtitle=subtitle, content=content, start_date=start, end_date=end
        )
        resume = _resume(
            ResumeSection(section_type=kind, title="", content="Dito acima", entries=[entry])
        )
        payload, warnings = _export(resume)
        payload.pop("evidence")
        assert warnings == []
        missing = _words(resume_plain_text(resume)) - _words(payload)
        assert not missing, (kind, entry.heading, content, missing)


def test_what_json_resume_has_no_place_for_is_named() -> None:
    resume = _resume(
        ResumeSection(section_type="imported", title="Conteúdo", entries=[_fact(content="Texto")]),
        ResumeSection(
            section_type="experience",
            title="Experiência",
            entries=[ResumeEntry(title="Rascunho"), _fact(title="Enfermeira")],
        ),
    )
    resume.sections[0].content = "Ana Teste\nana@example.com\noutra@example.com | CNH 12345"
    payload, warnings = _export(resume)
    assert [item["position"] for item in payload["work"]] == ["Enfermeira"]
    # Before: warnings == [].
    assert [warning.split(": ", 1)[1].split(". ")[0].rstrip(".") for warning in warnings] == [
        "Rascunho",
        "Conteúdo",
        "outra@example.com; CNH 12345",
    ]


def test_contact_lines_go_to_their_fields() -> None:
    resume = _resume(target_role="Enfermeira")
    resume.sections[0].content = (
        "Ana Teste\nE-mail: ana@example.com | Tel.: (11) 98888-7777\nRecife, PE\n"
        "ana.example.com | https://www.linkedin.com/in/ana-teste/ | github.com/ana-teste"
    )
    payload, warnings = _export(resume)
    assert warnings == []
    assert payload["basics"] == {
        "name": "Ana Teste",
        "label": "Enfermeira",
        "email": "ana@example.com",
        "phone": "(11) 98888-7777",
        "location": {"city": "Recife", "region": "PE"},
        "url": "ana.example.com",
        "profiles": [
            {
                "network": "LinkedIn",
                "username": "ana-teste",
                "url": "https://www.linkedin.com/in/ana-teste/",
            },
            {"network": "GitHub", "username": "ana-teste", "url": "github.com/ana-teste"},
        ],
    }


def test_a_resume_read_from_a_file_goes_out_and_comes_back(tmp_path: Path) -> None:
    service = ResumeIngestionService(tmp_path / "resume.db")
    _, draft = service.ingest("cv.json", json.dumps(FULL).encode())
    for section in draft.sections:
        for entry in section.entries:
            entry.confirmed_by_user = True
            entry.review_status = EvidenceReviewStatus.CONFIRMED
    payload, warnings = _export(MasterResume.model_validate(draft.model_dump()))
    assert warnings == []
    _, again = service.ingest("again.json", json.dumps(payload).encode())
    said = _words("\n".join(e.content for section in again.sections for e in section.entries))
    before = _words("\n".join(e.content for section in draft.sections for e in section.entries))
    assert before - said == set()

"""From the Profile, or a file, to the resume: nothing is dropped, moved or invented.

Cases from the independent audit of 2026-12-30.
"""

from __future__ import annotations

import base64
import io

import pytest
from apps.api.services.application_lab import ApplicationLabApiService
from docx import Document
from modules.application_lab.export import prepare_resume_export, resume_plain_text
from modules.application_lab.models import (
    ApplicationLabSession,
    MasterResume,
    ResumeEntry,
    ResumeSection,
    SuggestionStatus,
)
from modules.application_lab.profile_projection import master_resume_from_profile
from modules.application_lab.service import ApplicationLabService
from modules.ats.report import build_structure_report
from modules.parsers.document_ingestion import LocalDocumentIngestionPipeline
from modules.profile import ProfileItem, UniversalCareerProfileService
from modules.storage.snapshots import JobSnapshot
from pypdf import PdfReader

OFFERED_IN_THE_FORM = [
    "experience",
    "education",
    "project",
    "certification",
    "skill",
    "language",
    "publication",
    "award",
    "volunteer",
    "course",
    "license",
]
READ_BY_IMPORTS = [
    "professional_registry",
    "professional_experience",
    "teaching_experience",
    "master_degree",
    "short_course",
    "journal_article",
    "scholarship",
    "scientific_initiation",
    "technical_skill",
    "tool",
]


@pytest.fixture
def data(tmp_path, monkeypatch):
    monkeypatch.setenv("SOTUHIRE_DATA_DIR", str(tmp_path))
    return tmp_path


def _fact(type_: str, title: str, description: str = "") -> None:
    UniversalCareerProfileService().add_item(
        ProfileItem(type=type_, title=title, description=description), confirmed_by_user=True
    )


@pytest.mark.parametrize("type_", [*OFFERED_IN_THE_FORM, *READ_BY_IMPORTS])
def test_every_confirmed_fact_reaches_the_resume(type_: str, data) -> None:
    _fact(type_, "Fato confirmado")
    master = master_resume_from_profile(UniversalCareerProfileService().get_profile())
    assert "Fato confirmado" in resume_plain_text(master)


def test_a_fact_without_a_section_is_said(data) -> None:
    _fact("hobby_from_elsewhere", "Radioamador")
    _fact("target_role", "Enfermeira")
    master = master_resume_from_profile(UniversalCareerProfileService().get_profile())
    warnings = " ".join(master.validation_warnings)
    assert "Radioamador" in warnings and "Enfermeira" not in warnings


def _lab(data, facts: list[tuple[str, str, str]], ad: str, **job: str):
    service = ApplicationLabService(data / "sotuhire.db")
    master = service.repository.save_master_resume(
        master_resume_from_profile(UniversalCareerProfileService().get_profile())
    )
    for fact in facts:
        _fact(*fact)
    snapshot = service.snapshots.create_job(
        JobSnapshot(
            title=job.get("title", "Enfermeira"), organization="Hospital Alfa",
            description=ad, raw_text=ad, source_url="https://alfa.example/jobs/1",
            source_refs=["https://alfa.example/jobs/1"],
        )
    )  # fmt: skip
    session = service.create_session(
        ApplicationLabSession(
            master_resume_id=master.master_resume_id, job_snapshot_id=snapshot.snapshot_id
        )
    )
    return service, session.session_id


def test_a_confirmed_registration_is_offered_and_enters_the_resume(data) -> None:
    _fact("experience", "Enfermeira", "UTI adulto por dois anos")
    service, session_id = _lab(
        data, [("license", "COREN-SP 123456", "")], "Requisitos:\n- COREN ativo\n- UTI adulto"
    )
    service.analyze(session_id)
    offered = [
        item
        for item in service.repository.list_suggestions(session_id)
        if item.suggestion_type == "profile_fact"
    ]
    assert [item.after for item in offered] == ["COREN-SP 123456"]
    service.review_suggestion(session_id, offered[0].suggestion_id, "accepted")
    assert "COREN-SP 123456" in resume_plain_text(service.create_variant(session_id))


def test_a_decision_is_not_asked_again_and_the_summary_stays(data) -> None:
    profile = UniversalCareerProfileService()
    _fact("experience", "Enfermeira", "UTI adulto")
    profile.update_profile({"summary": "Enfermeira de terapia intensiva."})
    service, session_id = _lab(data, [("license", "COREN-SP 1", "")], "Requisitos:\n- COREN ativo")
    service.analyze(session_id)
    first = service.repository.list_suggestions(session_id)[0]
    service.review_suggestion(session_id, first.suggestion_id, "rejected")
    service.analyze(session_id)
    again = service.repository.list_suggestions(session_id)
    assert [item.status for item in again if item.after == first.after] == [
        SuggestionStatus.REJECTED
    ]
    variant = service.create_variant(session_id)
    assert "Enfermeira de terapia intensiva." in resume_plain_text(variant)
    payload = prepare_resume_export(variant, export_format="json_resume")[1]
    assert payload["basics"]["summary"] == "Enfermeira de terapia intensiva."


def test_a_new_analysis_and_kit_reach_the_card_already_saved(data) -> None:
    _fact("experience", "Enfermeira", "UTI adulto")
    service, session_id = _lab(data, [], "Requisitos:\n- UTI adulto")
    service.analyze(session_id)
    card = service.save_to_tracker(session_id, privacy_acknowledged=True)
    service.create_variant(session_id)
    kit, _ = service.create_kit(session_id)
    service.analyze(session_id)
    assert service.save_to_tracker(session_id, privacy_acknowledged=True) == card
    saved = service.applications.get(card)
    assert saved is not None
    assert saved.application_kit_id == kit.application_kit_id
    session = service.repository.get_session(session_id)
    assert session is not None and session.status == "completed"


def test_a_vacancy_without_a_title_still_reads_as_a_sentence(data) -> None:
    _fact("experience", "Enfermeira", "UTI adulto")
    service, session_id = _lab(data, [], "Requisitos:\n- UTI adulto", title="")
    service.analyze(session_id)
    service.create_variant(session_id)
    text = "\n".join(item.content for item in service.create_kit(session_id)[0].items)
    assert "vaga de ." not in text and "Quero me candidatar à vaga." in text


def _word_resume(style: str) -> bytes:
    document = Document()
    document.add_paragraph("Bruna Teste")
    document.add_heading("Experiência", 1)
    for heading, duties in (
        ("Enfermeira — Hospital Alfa | 01/2021 - 02/2024", ["Escala", "Protocolo de sepse na UTI"]),
        ("Recepcionista — Clínica Beta | 01/2018 - 12/2020", ["Agenda", "Controle de caixa"]),
        ("Vendedora — Loja Gama | 01/2016 - 12/2017", ["Vendas de calçados"]),
    ):
        document.add_paragraph(heading)
        for duty in duties:
            document.add_paragraph(duty, style=style)
    output = io.BytesIO()
    document.save(output)
    return output.getvalue()


@pytest.mark.parametrize("style", ["List Bullet", "Normal"])
def test_each_duty_stays_with_its_job(style: str) -> None:
    document = LocalDocumentIngestionPipeline().ingest("cv.docx", _word_resume(style))
    jobs = [
        entry.content
        for section in document.sections
        if section.kind == "experiences"
        for entry in section.entries
    ]
    assert len(jobs) == 3
    assert "Protocolo de sepse" in jobs[0] and "Protocolo de sepse" not in jobs[1]
    assert "Controle de caixa" in jobs[1] and "Controle de caixa" not in jobs[2]


def test_importing_the_same_file_again_does_not_touch_the_edited_resume(data) -> None:
    service = ApplicationLabApiService(ApplicationLabService(data / "sotuhire.db"))
    content = base64.b64encode(_word_resume("List Bullet")).decode()
    service.save_master(service.ingest_resume("cv.docx", content).master_resume_draft)
    edited = service.master().resume
    edited.sections[1].entries[0].content = "Texto revisado pela pessoa"
    service.save_master(edited)
    draft = service.ingest_resume("cv.docx", content).master_resume_draft
    assert draft.master_resume_id != edited.master_resume_id
    with pytest.raises(Exception, match="substituição"):
        service.save_master(draft)
    assert service.master().resume.sections[1].entries[0].content == "Texto revisado pela pessoa"


def _document(name: str, content: str) -> MasterResume:
    return MasterResume(
        title="Currículo",
        sections=[
            ResumeSection(
                section_type="contact", title="Contato",
                entries=[ResumeEntry(content=name, confirmed_by_user=True)],
            ),
            ResumeSection(
                section_type="experience", title="Experiência",
                entries=[
                    ResumeEntry(
                        title="Analista", subtitle="Acme", content=content,
                        start_date="01/2020", end_date="02/2024", confirmed_by_user=True,
                    )
                ],
            ),
        ],
    )  # fmt: skip


def test_the_pdf_keeps_every_letter_of_a_name_and_says_what_it_changed() -> None:
    export, payload = prepare_resume_export(
        _document("Łucja Nguyễn", "Receita → margem"), export_format="pdf"
    )
    text = "\n".join(
        page.extract_text()
        for page in PdfReader(io.BytesIO(base64.b64decode(payload["content_base64"]))).pages
    )
    assert "Łucja Nguyên" in text and "Receita -> margem" in text
    assert "ễ" in export.warnings[0] and "→" in export.warnings[0]
    assert not prepare_resume_export(_document("João", "Ação"), export_format="pdf")[0].warnings


def test_the_period_of_a_job_counts_in_the_structure_report() -> None:
    text = resume_plain_text(_document("João", "Atendimento"))
    assert "Analista — Acme | 01/2020 – 02/2024" in text
    dates = next(item for item in build_structure_report(text).checks if item.code == "dates")
    assert dates.status == "ok"

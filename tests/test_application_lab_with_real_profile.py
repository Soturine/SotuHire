"""The Lab over a resume built from the Profile, the way a person really starts.

The older fixtures put the same source reference on the resume and on each fact, so nobody noticed
that a real session selected only the document's own reference and analysed an empty resume.
"""

from __future__ import annotations

import base64
import io

import pytest
from docx import Document
from modules.application_lab.export import prepare_resume_export, resume_plain_text
from modules.application_lab.job_text import job_snapshot_text
from modules.application_lab.models import ApplicationLabSession, ResumeEntry, ResumeSection
from modules.application_lab.profile_projection import master_resume_from_profile, section_title
from modules.application_lab.service import ApplicationLabService
from modules.parsers.document_ingestion import LocalDocumentIngestionPipeline
from modules.profile import ProfileItem, UniversalCareerProfileService
from modules.storage.snapshots import JobSnapshot
from modules.tracker.job_tracker import JobTracker

AD = """{title}
Requirements
- Excel
- SAP
- Power BI
- Forklift license
Benefits
- Health plan"""


@pytest.fixture
def data(tmp_path, monkeypatch):
    monkeypatch.setenv("SOTUHIRE_DATA_DIR", str(tmp_path))
    return tmp_path


def _add(type_: str, title: str, evidence: str = "", confirmed: bool = True) -> None:
    UniversalCareerProfileService().add_item(
        ProfileItem(type=type_, title=title, evidence=evidence), confirmed_by_user=confirmed
    )


def _profile() -> None:
    _add("experience", "Logistics analyst at Acme", "Planned routes for four branches")
    _add("skill", "Excel", "Route spreadsheet")
    _add("skill", "SAP", "Two projects")
    _add("project", "Warehouse dashboard", "Power BI report used every week")
    _add("certification", "Lean Six Sigma", "Read from a resume", confirmed=False)


def _job(service: ApplicationLabService, description: str = "") -> JobSnapshot:
    return service.snapshots.create_job(
        JobSnapshot(
            snapshot_id="job-real",
            opportunity_id="opportunity-real",
            title="Supply planner",
            organization="Sample Cargo",
            description=description or AD.format(title="Supply planner"),
            source_url="https://jobs.example.com/1",
            source_refs=["https://jobs.example.com/1"],
        )
    )


def _started(data, *, refs: str = "document", description: str = ""):
    service = ApplicationLabService(data / "sotuhire.db")
    master = service.repository.save_master_resume(
        master_resume_from_profile(UniversalCareerProfileService().get_profile())
    )
    job = _job(service, description)
    session = service.create_session(
        ApplicationLabSession(
            master_resume_id=master.master_resume_id,
            job_snapshot_id=job.snapshot_id,
            selected_context_refs=master.source_refs if refs == "document" else [],
        )
    )
    return service, master, session


def _adherence(service, session_id):
    session = service.repository.get_session(session_id)
    bundle = service.repository.get_analysis_bundle(session.analysis_bundle_id)
    assert bundle is not None
    return {
        item.requirement: item.status for item in bundle.ats_result.report.adherence.items
    }, bundle


@pytest.mark.parametrize("refs", ["document", "none"])
def test_the_facts_inside_the_chosen_resume_are_read(data, refs) -> None:
    _profile()
    service, _master, session = _started(data, refs=refs)

    report, _suggestions, _snapshot = service.analyze(session.session_id)

    status, bundle = _adherence(service, session.session_id)
    assert status["Excel"] == status["SAP"] == status["Power BI"] == "met"
    assert status["Forklift license"] == "missing"
    assert bundle.match_result.score_breakdown.match_score > 0
    assert report.evidence_coverage == 1
    # the readiness report counts the same requirements as the rest of the analysis
    assert report.requirement_coverage == 0.75


def test_suggestions_answer_the_ad_and_never_repeat_the_title(data) -> None:
    _add("experience", "Logistics analyst at Acme", "Planned routes for four branches")
    _add("skill", "SAP", "Two projects")
    service, _master, session = _started(data)
    _add("skill", "Excel", "Route spreadsheet")  # confirmed after the resume was made

    _report, suggestions, _snapshot = service.analyze(session.session_id)

    offered = [item for item in suggestions if item.after]
    assert [(item.suggestion_type, item.after) for item in offered] == [
        ("profile_fact", "Excel\nRoute spreadsheet")
    ]
    missing = [item.reason for item in suggestions if not item.after]
    assert any("Forklift license" in reason for reason in missing)
    assert not any("SAP" in reason for reason in missing)

    service.review_suggestion(session.session_id, offered[0].suggestion_id, "accepted")
    variant = service.create_variant(session.session_id)
    skills = next(item for item in variant.sections if item.section_type == "skills")
    assert [entry.title for entry in skills.entries] == ["SAP", "Excel"]
    assert [change.change_type for change in variant.change_set] == ["added"]
    assert not variant.validation_warnings


def test_an_added_fact_keeps_the_words_the_person_edited(data) -> None:
    _add("skill", "SAP")
    service, _master, session = _started(data)
    _add("skill", "Excel", "Route spreadsheet")
    _report, suggestions, _snapshot = service.analyze(session.session_id)
    offered = next(item for item in suggestions if item.after)

    service.review_suggestion(
        session.session_id, offered.suggestion_id, "edited", edited_value="Excel\nPivot tables"
    )
    variant = service.create_variant(session.session_id)

    skills = next(item for item in variant.sections if item.section_type == "skills")
    assert (skills.entries[-1].title, skills.entries[-1].content) == ("Excel", "Pivot tables")


def test_the_kit_is_written_from_facts_in_the_language_of_the_ad(data) -> None:
    _profile()
    service, _master, session = _started(data)
    service.analyze(session.session_id)

    kit, _snapshot = service.create_kit(session.session_id)

    texts = {item.type: item.content for item in kit.items}
    everything = "\n".join(texts.values())
    assert "Currículo Mestre" not in everything
    assert "Experiência" not in everything
    assert "Logistics analyst at Acme" in texts["professional_summary"]
    assert "Sample Cargo" in texts["recruiter_message"]
    assert "Excel" in texts["cover_letter"] and "Route spreadsheet" in texts["cover_letter"]
    assert "Warehouse dashboard" in texts["project_highlight"]
    assert "Forklift" not in everything  # what the person does not have is never claimed
    assert "Olá" not in everything  # an ad in English is answered in English
    letter = next(item for item in kit.items if item.type == "cover_letter")
    assert any("Forklift license" in warning for warning in letter.warnings)


def test_the_kit_answers_a_portuguese_ad_in_portuguese(data) -> None:
    _profile()
    service, _master, session = _started(
        data,
        description=(
            "Buscamos uma pessoa para o planejamento de entregas.\nRequisitos\n- Excel\n- SAP\n"
            "O que oferecemos\n- Plano de saúde para você e sua família"
        ),
    )
    service.analyze(session.session_id)
    kit, _snapshot = service.create_kit(session.session_id)
    texts = {item.type: item.content for item in kit.items}
    assert texts["recruiter_message"].startswith("Olá")


def test_without_a_confirmed_fact_the_kit_stays_empty_and_says_so(data) -> None:
    _add("certification", "Lean Six Sigma", "Read from a resume", confirmed=False)
    service, _master, session = _started(data)
    service.analyze(session.session_id)
    kit, _snapshot = service.create_kit(session.session_id)
    written = [item for item in kit.items if item.content and item.type not in {"manual_checklist"}]
    assert not written
    assert all(item.warnings for item in kit.items)


def test_the_vacancy_already_in_the_tracker_gets_the_preparation(data) -> None:
    _profile()
    service, _master, session = _started(data)
    tracker = JobTracker(data)
    card = tracker.add_existing_application(
        job_title="Supply planner",
        company="Sample Cargo",
        source_url="https://jobs.example.com/1",
        notes="Falar com a Ana",
    )
    service.analyze(session.session_id)

    saved_id = service.save_to_tracker(session.session_id, privacy_acknowledged=True)

    assert saved_id == card.id
    cards = JobTracker(data).list_analyses()
    assert len(cards) == 1
    assert cards[0].status == card.status  # already applied: a preparation never steps back
    assert cards[0].notes == "Falar com a Ana"
    assert cards[0].analysis.match_score > 0
    stored = service.applications.get(card.id)
    assert stored is not None
    assert stored.application_lab_session_id == session.session_id
    assert stored.applied_at == card.applied_at


def _with_contact(master):
    contact = ResumeSection(
        section_type="contact",
        title="Contato",
        entries=[
            ResumeEntry(
                content="Marina Exemplo\nmarina@example.com\n(81) 90000-0000\nRecife, PE",
                confirmed_by_user=True,
            )
        ],
    )
    return master.model_copy(update={"sections": [contact, *master.sections]})


def test_the_exported_resume_opens_with_the_person_not_with_our_label(data) -> None:
    _profile()
    service, master, _session = _started(data)
    master = _with_contact(master)

    text = resume_plain_text(master)
    assert text.splitlines()[0] == "Marina Exemplo"
    assert "Currículo Mestre" not in text and "Contato" not in text

    _export, docx = prepare_resume_export(master, export_format="docx")
    paragraphs = [
        item.text
        for item in Document(io.BytesIO(base64.b64decode(docx["content_base64"]))).paragraphs
    ]
    assert paragraphs[0] == "Marina Exemplo"
    assert "marina@example.com" in paragraphs[1]

    _export, payload = prepare_resume_export(master, export_format="json_resume")
    assert payload["basics"]["name"] == "Marina Exemplo"
    assert payload["basics"]["email"] == "marina@example.com"


@pytest.mark.parametrize("kind", ["pdf", "docx"])
def test_what_we_export_is_read_back_whole_by_our_own_reader(data, kind) -> None:
    _profile()
    _add("experience", "Auxiliar de expedição – Galpão São João", "Separação, conferência & rota")
    _service, master, _session = _started(data)
    _export, payload = prepare_resume_export(_with_contact(master), export_format=kind)

    document = LocalDocumentIngestionPipeline().ingest(
        f"resume.{kind}", base64.b64decode(payload["content_base64"])
    )

    text = "\n".join(document.text_blocks)
    for fact in (
        "Marina Exemplo",
        "marina@example.com",
        "Logistics analyst at Acme",
        "Galpão São João",
        "Separação, conferência & rota",
        "•" if kind == "pdf" else "SAP",
        "Power BI report used every week",
        "SAP",
    ):
        assert fact in text, fact
    assert {"experiences", "projects", "skills"} <= {item.kind for item in document.sections}


def test_the_profile_name_is_already_on_a_resume_made_from_it(data) -> None:
    _profile()
    profiles = UniversalCareerProfileService()
    profile = profiles.get_profile().model_copy(update={"display_name": "Marina Exemplo"})
    assert resume_plain_text(master_resume_from_profile(profile)).startswith("Marina Exemplo")


PASTED = """Cargo: Analista de Dados
Empresa: Cooperativa
Requisitos obrigatórios:
- Power BI
- SQL
- Inglês avançado"""


def test_only_the_ad_states_requirements(data) -> None:
    """A saved vacancy keeps the ad twice and our own fields as data: neither asks for anything."""
    _profile()
    service, _master, session = _started(data)
    job = service.snapshots.create_job(
        JobSnapshot(
            snapshot_id="job-pasted",
            opportunity_id="opportunity-pasted",
            title="Analista de Dados",
            organization="Cooperativa",
            description=PASTED,
            raw_text=PASTED,
            structured_data={
                "modality": "unknown",
                "seniority": "",
                "requirements": ["SQL", "Power BI", "Inglês avançado"],
                "visible_text": "Menu\nVagas\nRequirements\n- Cookies",
            },
        )
    )
    session = service.create_session(
        session.model_copy(update={"session_id": "pasted", "job_snapshot_id": job.snapshot_id})
    )
    service.analyze(session.session_id)
    statuses, _bundle = _adherence(service, "pasted")
    assert statuses == {"Power BI": "met", "SQL": "missing", "Inglês avançado": "missing"}


def test_a_vacancy_saved_as_a_list_of_requirements_is_still_read() -> None:
    job = JobSnapshot(
        opportunity_id="o",
        title="Analista",
        structured_data={"requirements": ["Excel", "SAP"], "modality": "remoto"},
    )
    assert job_snapshot_text(job) == "Analista\nremoto\nRequisitos:\n- Excel\n- SAP"


def test_headings_follow_the_language_of_the_facts(data) -> None:
    _profile()
    english = master_resume_from_profile(UniversalCareerProfileService().get_profile())
    assert [section.title for section in english.sections][:2] == ["Experience", "Projects"]
    _add("language", "English")
    fact = UniversalCareerProfileService().get_profile().items[-1]
    assert section_title(fact, english.sections) == "Languages"


def test_portuguese_facts_keep_portuguese_headings(data) -> None:
    _add("experience", "Analista de logística na Acme", "Planejei rotas para quatro filiais")
    master = master_resume_from_profile(UniversalCareerProfileService().get_profile())
    assert [section.title for section in master.sections] == ["Experiência"]


def test_the_texts_keep_their_order_when_read_again(data) -> None:
    _profile()
    service, _master, session = _started(data)
    service.analyze(session.session_id)
    kit, _snapshot = service.create_kit(session.session_id)
    stored = service.repository.get_kit(kit.application_kit_id)
    assert stored is not None
    assert [item.type for item in stored.items] == [item.type for item in kit.items]

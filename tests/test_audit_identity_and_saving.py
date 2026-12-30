"""What must never be lost or mixed: one vacancy per card, and the person's own words.

Cases from the independent audit of 2026-12-30.
"""

from __future__ import annotations

from datetime import UTC, datetime

import pytest
from modules.core.entity_identity import normalize_entity_url
from modules.core.opportunity_identity import same_opportunity
from modules.local_api.app import LocalCompanionService
from modules.local_api.schemas import ApplicationBatchPayload, BrowserCapturePayload
from modules.opportunities.intelligence import canonical_opportunity_url
from modules.schemas.job_analysis import JobAnalysisSchema
from modules.scraping.dedupe import deduplicate_opportunities
from modules.scraping.schemas import ScrapedOpportunity
from modules.storage.models import StoredAnalysis
from modules.tracker.job_tracker import JobTracker
from modules.tracker.status import JobStatus


@pytest.fixture
def data(tmp_path, monkeypatch):
    monkeypatch.setenv("SOTUHIRE_DATA_DIR", str(tmp_path))
    return tmp_path


def _same(left: tuple[str, str, str], right: tuple[str, str, str]) -> bool:
    return same_opportunity(
        left_title=left[0],
        left_company=left[1],
        left_urls=[left[2]] if left[2] else [],
        right_title=right[0],
        right_company=right[1],
        right_url=right[2],
    )


@pytest.mark.parametrize(
    ("left", "right", "expected"),
    [
        # two addresses of one site are two vacancies, however alike the titles
        (("Python Developer Backend", "Acme", "https://acme.example/jobs/1"),
         ("Python Developer Backend Senior", "Acme", "https://acme.example/jobs/2"), False),
        (("Técnico de Enfermagem", "Hospital Alfa", "https://alfa.example/jobs/11"),
         ("Técnico de Enfermagem", "Hospital Alfa", "https://alfa.example/jobs/22"), False),
        # one address with another employer or another role is a list
        (("Enfermeira", "Hospital Alfa", "https://x.example/minhas"),
         ("Enfermeira", "Hospital Beta", "https://x.example/minhas"), False),
        (("Analista de Dados", "", "https://x.example/minhas"),
         ("Analista de Vendas", "", "https://x.example/minhas"), False),
        # the same vacancy seen again
        (("Analista", "Acme", "https://www.acme.example/jobs/1?utm_source=x"),
         ("Analista", "Acme", "http://acme.example/jobs/1/"), True),
        (("Analista", "Acme", "https://acme.example/jobs/1"),
         ("Analista de Dados", "Acme Ltda", "https://acme.example/jobs/1"), True),
        (("Pessoa Desenvolvedora Jr", "Acme", "https://portal.example/9"),
         ("Desenvolvedora Junior", "ACME", "https://acme.example/jobs/1"), True),
        (("Analista", "Acme", ""), ("Analista", "Acme", "https://acme.example/jobs/1"), True),
        (("Analista", "", ""), ("Analista", "", ""), False),
    ],
)  # fmt: skip
def test_when_two_records_are_the_same_vacancy(left, right, expected) -> None:
    assert _same(left, right) is expected
    assert _same(right, left) is expected


@pytest.mark.parametrize(
    ("one", "other", "same"),
    [
        ("https://c.example/#/job/1", "https://c.example/#/job/2", False),
        ("https://c.example/#!/job/1", "https://c.example/#!/job/2", False),
        ("https://c.example/vaga?ref=48213", "https://c.example/vaga?ref=48214", False),
        ("https://c.example/vaga?id=1", "https://c.example/vaga?id=2", False),
        ("https://c.example/vaga#requisitos", "https://c.example/vaga", True),
        ("https://c.example/vaga?ref=newsletter", "https://c.example/vaga", True),
    ],
)
def test_what_in_an_address_names_the_vacancy(one: str, other: str, same: bool) -> None:
    assert (normalize_entity_url(one) == normalize_entity_url(other)) is same
    assert (canonical_opportunity_url(one) == canonical_opportunity_url(other)) is same


def _capture(title: str, company: str, url: str) -> BrowserCapturePayload:
    return BrowserCapturePayload(
        page_title=title,
        job_title=title,
        company=company,
        url=url,
        visible_text=f"{title} {company}",
        description=f"{title} {company}",
    )


def test_a_list_without_links_keeps_every_application(data) -> None:
    service = LocalCompanionService()
    page = "https://jobs.example/minhas-candidaturas"
    rows = [
        _capture("Enfermeira", "Hospital Alfa", page),
        _capture("Recepcionista", "Clínica Beta", page),
        _capture("Vendedora", "Loja Gama", page),
    ]
    service.import_applications(ApplicationBatchPayload(applications=rows))
    # reading the same list again adds nothing
    answer = service.import_applications(ApplicationBatchPayload(applications=rows))
    assert "0 novas" in answer.message
    assert len(service.tracker.list_analyses()) == 3
    assert len(service.capture_store.list()) == 3
    assert len(service.opportunity_store.list()) == 3


def test_a_feed_whose_items_share_the_address_keeps_them_apart() -> None:
    def item(title: str, company: str) -> ScrapedOpportunity:
        return ScrapedOpportunity(
            source="feed",
            source_url="https://feed.example/rss",
            title=title,
            company=company,
            description=f"{title} em {company}",
            content_hash=f"{title}-{company}",
            collection_method="rss",
        )

    items = [item("Enfermeira", "Alfa"), item("Vendedora", "Beta"), item("Enfermeira", "Alfa")]
    unique, repeated = deduplicate_opportunities(items)
    assert [one.title for one in unique] == ["Enfermeira", "Vendedora"]
    assert repeated == 1


def _analysis() -> JobAnalysisSchema:
    return JobAnalysisSchema(
        match_score=0,
        ats_score=0,
        opportunity_fit_score=0,
        risk_score=0,
        recommendation="save_for_later",
    )


def _stored(tracker: JobTracker, card_id: str) -> StoredAnalysis:
    card = tracker.get(card_id)
    assert card is not None
    return card


def _save(tracker: JobTracker, **more):
    return tracker.add_analysis(
        _analysis(),
        job_title="Atendente",
        company="Loja Gama",
        source_url="https://gama.example/vagas/1",
        privacy_acknowledged=True,
        **more,
    )


def test_the_persons_notes_are_never_replaced(data) -> None:
    tracker = JobTracker(data)
    card = _save(tracker, notes="Falei com a gerente; retornar dia 10.")
    _save(tracker, origin_note="Fonte: Radar (Site).")
    assert _stored(tracker, card.id).notes == "Falei com a gerente; retornar dia 10."
    _save(tracker, notes="Salário combinado: 2.400")
    assert _stored(tracker, card.id).notes == (
        "Falei com a gerente; retornar dia 10.\nSalário combinado: 2.400"
    )


def test_an_edit_made_while_the_card_is_saved_again_survives(data, monkeypatch) -> None:
    tracker = JobTracker(data)
    card = _save(tracker)
    real = tracker.find_same

    def edited_right_after_reading(*args):
        found = real(*args)
        other = JobTracker(data)
        other.change_status(card.id, JobStatus.INTERVIEW)
        other.update_notes(card.id, "Entrevista terça às 10h")
        return found

    monkeypatch.setattr(tracker, "find_same", edited_right_after_reading)
    saved = _save(tracker, requirements=["Excel"])
    stored = _stored(JobTracker(data), card.id)
    assert stored.status is JobStatus.INTERVIEW
    assert stored.notes == "Entrevista terça às 10h"
    assert stored.stage_history[-1]["status"] == JobStatus.INTERVIEW.value
    assert stored.requirements == ["Excel"]
    assert saved.status is JobStatus.INTERVIEW


def test_a_card_that_shows_the_language_does_not_prove_its_level() -> None:
    from apps.api.services.tracker import _has_candidate_evidence

    now = datetime.now(UTC)
    record = StoredAnalysis(
        job_title="A",
        analysis=_analysis().model_copy(update={"matched_requirements": ["Inglês"]}),
        privacy_acknowledged=True,
        created_at=now,
        updated_at=now,
    )
    assert _has_candidate_evidence([record], "Inglês")
    assert not _has_candidate_evidence([record], "Inglês fluente")

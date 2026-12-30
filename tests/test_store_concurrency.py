"""Concurrent writers must not lose each other's confirmed edits (SH-DEC-05/06/07)."""

from __future__ import annotations

import threading
from collections.abc import Callable
from concurrent.futures import ThreadPoolExecutor
from datetime import UTC, datetime
from pathlib import Path

import pytest
from modules.profile.models import ProfileItem
from modules.profile.service import UniversalCareerProfileService
from modules.profile.store import UniversalCareerProfileStore
from modules.radar.models import JobWishlist, RadarSource
from modules.radar.service import JobRadarService, RadarStore, _scraping_source
from modules.schemas.job_analysis import JobAnalysisSchema
from modules.scraping.schemas import CollectionResult, ScrapedOpportunity
from modules.sources.imports import SourceImportService, SourceImportStore
from modules.storage.json_recovery import atomic_write_json, json_store_health, load_json
from modules.storage.local_store import LocalStore
from modules.tracker.job_tracker import JobTracker
from modules.tracker.status import JobStatus

WRITERS = 8


def _run_together(actions: list[Callable[[], object]]) -> None:
    barrier = threading.Barrier(len(actions))

    def start(action: Callable[[], object]) -> object:
        barrier.wait(timeout=10)
        return action()

    with ThreadPoolExecutor(max_workers=len(actions)) as pool:
        for future in [pool.submit(start, action) for action in actions]:
            future.result(timeout=60)


def _tracker(tmp_path: Path) -> JobTracker:
    return JobTracker(LocalStore(tmp_path / "history.json"))


def _analysis() -> JobAnalysisSchema:
    return JobAnalysisSchema(
        match_score=80,
        ats_score=80,
        opportunity_fit_score=80,
        risk_score=10,
        recommendation="apply_with_adjustments",
    )


def _radar(tmp_path: Path) -> JobRadarService:
    tracker = _tracker(tmp_path)
    return JobRadarService(
        store=RadarStore(tmp_path / "radar.json"),
        source_imports=SourceImportService(
            store=SourceImportStore(tmp_path / "imports.json"), tracker=tracker
        ),
        tracker=tracker,
    )


def test_concurrent_profile_items_are_all_kept(tmp_path: Path) -> None:
    path = tmp_path / "profiles.json"

    def add(index: int) -> Callable[[], object]:
        service = UniversalCareerProfileService(UniversalCareerProfileStore(path))
        return lambda: service.add_item(
            ProfileItem(type="skill", title=f"Fato {index}", source="manual")
        )

    _run_together([add(index) for index in range(WRITERS)])

    titles = {item.title for item in UniversalCareerProfileStore(path).load_active().items}
    assert titles == {f"Fato {index}" for index in range(WRITERS)}


def test_radar_run_keeps_edits_made_while_it_collects(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    service = _radar(tmp_path)
    running = service.create_source(
        RadarSource(name="Feed", source_type="public_feed", url="https://example.test/feed")
    )
    disabled = service.create_source(
        RadarSource(name="Outra", source_type="public_feed", url="https://example.test/2")
    )
    editor = _radar(tmp_path)

    def collect(source: RadarSource) -> CollectionResult:
        # The user edits while the network request is still in flight.
        editor.update_source(source.id, {"name": "Feed renomeado"})
        editor.delete_source(disabled.id)
        editor.create_wishlist(JobWishlist(name="Criada durante a coleta"))
        return CollectionResult(
            source=_scraping_source(source),
            opportunities=[
                ScrapedOpportunity(
                    title="Pessoa Analista",
                    company="Empresa Exemplo",
                    source="Feed",
                    source_url="https://example.test/vaga/1",
                    description="Análise de dados",
                    content_hash="hash-1",
                )
            ],
        )

    monkeypatch.setattr(service, "_collect_source", collect)
    service.run(source_ids=[running.id], keywords=["dados"])

    state = service.store.load()
    by_id = {source.id: source for source in state.sources}
    assert by_id[running.id].name == "Feed renomeado"
    assert by_id[running.id].last_checked_at is not None
    assert by_id[disabled.id].is_active is False
    assert [wishlist.name for wishlist in state.wishlists] == ["Criada durante a coleta"]
    assert len(state.results) == 1
    assert len(state.runs) == 1


def test_radar_source_recovers_after_a_transient_failure(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    service = _radar(tmp_path)
    source = service.create_source(
        RadarSource(name="Feed", source_type="public_feed", url="https://example.test/feed")
    )
    failures = [["tempo esgotado"], []]
    monkeypatch.setattr(
        service,
        "_collect_source",
        lambda item: CollectionResult(source=_scraping_source(item), failures=failures.pop(0)),
    )

    service.run(source_ids=[source.id], keywords=["dados"])
    assert service.list_sources()[0].status == "error"
    assert service.stats().source_errors == 1

    service.run(source_ids=[source.id], keywords=["dados"])
    recovered = service.list_sources()[0]
    assert recovered.status == "available"
    assert recovered.last_error == ""
    assert service.stats().source_errors == 0


def test_concurrent_notes_and_stage_change_are_both_kept(tmp_path: Path) -> None:
    record = _tracker(tmp_path).add_analysis(
        _analysis(), job_title="Analista", company="Empresa", privacy_acknowledged=True
    )
    for attempt in range(10):
        stage = JobStatus.INTERVIEW if attempt % 2 else JobStatus.APPLIED
        note = f"nota {attempt}"
        _run_together(
            [
                lambda note=note: _tracker(tmp_path).update_notes(record.id, note),
                lambda stage=stage: _tracker(tmp_path).change_status(record.id, stage),
            ]
        )
        saved = _tracker(tmp_path).list_analyses()[0]
        assert (saved.notes, saved.status) == (note, stage)


def test_reanalysis_does_not_move_an_interview_backwards(tmp_path: Path) -> None:
    tracker = _tracker(tmp_path)
    for index, status in enumerate(
        [
            JobStatus.MESSAGE_SENT,
            JobStatus.FOLLOW_UP,
            JobStatus.INTERVIEW,
            JobStatus.TECHNICAL_TEST,
            JobStatus.OFFER,
            JobStatus.REJECTED,
            JobStatus.ARCHIVED,
        ]
    ):
        title = f"Cargo {index}"
        record = tracker.add_analysis(
            _analysis(), job_title=title, company="Empresa", privacy_acknowledged=True
        )
        tracker.change_status(record.id, status)
        again = tracker.add_analysis(
            _analysis(), job_title=title, company="Empresa", privacy_acknowledged=True
        )
        assert again.id == record.id
        assert again.status == status


def test_repeating_the_same_stage_adds_no_history(tmp_path: Path) -> None:
    tracker = _tracker(tmp_path)
    record = tracker.add_analysis(
        _analysis(), job_title="Analista", company="Empresa", privacy_acknowledged=True
    )
    tracker.change_status(record.id, JobStatus.APPLIED)
    before = tracker.list_analyses()[0].stage_history
    tracker.change_status(record.id, JobStatus.APPLIED)
    assert tracker.list_analyses()[0].stage_history == before


def test_duplicate_older_than_five_hundred_records_is_found(tmp_path: Path) -> None:
    tracker = _tracker(tmp_path)
    first = tracker.add_analysis(
        _analysis(),
        job_title="Vaga antiga",
        company="Primeira",
        source_url="https://example.test/antiga",
        privacy_acknowledged=True,
    )
    template = tracker.applications.get(first.id)
    assert template is not None
    with_rows = [
        template.model_copy(
            update={
                "id": f"bulk-{index}",
                "job_title": f"Vaga {index}",
                "source_url": f"https://example.test/{index}",
                "payload": {
                    **template.payload,
                    "id": f"bulk-{index}",
                    "job_title": f"Vaga {index}",
                    "company": f"Empresa {index}",
                    "source_url": f"https://example.test/{index}",
                    "source_urls": [f"https://example.test/{index}"],
                },
                "updated_at": datetime.now(UTC),
            }
        )
        for index in range(501)
    ]
    for row in with_rows:
        tracker.applications.save(row)

    assert len(tracker.list_analyses()) == 502
    again = tracker.add_analysis(
        _analysis(),
        job_title="Vaga antiga",
        company="Primeira",
        source_url="https://example.test/antiga",
        privacy_acknowledged=True,
    )
    assert again.id == first.id


def test_transient_read_error_does_not_quarantine_a_healthy_store(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    path = tmp_path / "store.json"
    atomic_write_json(path, {"ok": True})
    real_read = Path.read_text
    calls = {"count": 0}

    def flaky(self: Path, *args: object, **kwargs: object) -> str:
        if self.name == path.name and calls["count"] == 0:
            calls["count"] += 1
            raise PermissionError(13, "sharing violation")
        return real_read(self, *args, **kwargs)  # type: ignore[arg-type]

    monkeypatch.setattr(Path, "read_text", flaky)
    assert load_json(path, validator=dict, default_factory=dict) == {"ok": True}
    assert json_store_health(path).status == "healthy"
    assert load_json(path, validator=dict, default_factory=dict) == {"ok": True}


def test_readers_and_writers_never_degrade_the_store(tmp_path: Path) -> None:
    path = tmp_path / "store.json"
    atomic_write_json(path, {"value": 0})

    def write() -> None:
        for value in range(40):
            atomic_write_json(path, {"value": value})

    def read() -> None:
        for _ in range(200):
            assert "value" in load_json(path, validator=dict, default_factory=dict)

    _run_together([write, write, read, read])
    assert json_store_health(path).status == "healthy"

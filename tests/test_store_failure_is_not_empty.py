"""An unreadable store is an error, never an empty store that the next save overwrites."""

from __future__ import annotations

from collections.abc import Callable
from pathlib import Path

import pytest
from modules.memory import CareerMemoryItem, MemoryStore
from modules.opportunities.opportunity_store import OpportunityStore
from modules.portfolio.store import ProjectAnalysisStore
from modules.public_exams.store import PublicExamStore
from modules.schemas.job_analysis import JobAnalysisSchema
from modules.sources.imports import SourceImportService, SourceImportStore
from modules.storage.applications import ApplicationRepository
from modules.storage.backup import create_backup, restore_backup
from modules.storage.json_recovery import JsonStoreError, json_store_health
from modules.storage.local_store import LocalStore
from modules.tracker.job_tracker import JobTracker
from tests.api_test_helpers import api_client, api_client_with_tracker

DAMAGED = '{"captures": [truncated'


@pytest.mark.parametrize(
    ("name", "read"),
    [
        ("imports.json", lambda path: SourceImportStore(path).load()),
        ("notices.json", lambda path: PublicExamStore(path).load_state()),
        ("memory.jsonl", lambda path: MemoryStore(path).list_memory_items()),
        ("opportunities.json", lambda path: OpportunityStore(path).list()),
        ("projects.jsonl", lambda path: ProjectAnalysisStore(path).list()),
    ],
)
def test_damaged_store_is_reported_and_kept(
    tmp_path: Path, name: str, read: Callable[[Path], object]
) -> None:
    path = tmp_path / name
    path.write_text(DAMAGED, encoding="utf-8")

    with pytest.raises(JsonStoreError):
        read(path)

    kept = [item.read_text(encoding="utf-8") for item in (tmp_path / ".quarantine").iterdir()]
    assert kept == [DAMAGED]


def test_import_does_not_replace_an_inbox_it_could_not_read(tmp_path: Path) -> None:
    path = tmp_path / "imports.json"
    path.write_text(DAMAGED, encoding="utf-8")
    service = SourceImportService(
        store=SourceImportStore(path), tracker=JobTracker(LocalStore(tmp_path / "history.json"))
    )

    with pytest.raises(JsonStoreError):
        service.import_text(text="Vaga de análise de dados na Empresa Exemplo")

    assert not path.exists()


def test_memory_add_does_not_replace_a_store_it_could_not_read(tmp_path: Path) -> None:
    path = tmp_path / "memory.jsonl"
    path.write_text(DAMAGED, encoding="utf-8")
    item = CareerMemoryItem(kind="project", title="Projeto", content="Fato", source="manual")
    with pytest.raises(JsonStoreError):
        MemoryStore(path).add_memory_item(item)
    assert not path.exists()


def test_notes_alone_can_be_edited_through_the_api(tmp_path: Path) -> None:
    client = api_client_with_tracker(tmp_path)
    response = client.post(
        "/api/v1/tracker/jobs",
        json={
            "title": "Analista de dados",
            "company": "Empresa Exemplo",
            "privacy_acknowledged": True,
        },
    )
    assert response.status_code == 200, response.text
    record_id = response.json()["data"]["job"]["id"]
    response = client.patch(f"/api/v1/tracker/jobs/{record_id}", json={"notes": "Ligar na terça"})
    assert response.status_code == 200, response.text
    assert response.json()["data"]["job"]["notes"] == "Ligar na terça"


def test_stage_change_keeps_application_lab_links(tmp_path: Path) -> None:
    tracker = JobTracker(LocalStore(tmp_path / "history.json"))
    record = tracker.add_analysis(
        JobAnalysisSchema(
            match_score=80,
            ats_score=80,
            opportunity_fit_score=80,
            risk_score=0,
            recommendation="apply_with_adjustments",
        ),
        job_title="Analista",
        company="Empresa",
        privacy_acknowledged=True,
    )
    repository = ApplicationRepository(tracker.database_path)
    saved = repository.get(record.id)
    assert saved is not None
    repository.save(
        saved.model_copy(
            update={
                "dependency_hash": "abc",
                "payload": {**saved.payload, "application_lab": {"match_score": 80}},
            }
        )
    )

    tracker.change_status(record.id, "applied")
    tracker.update_notes(record.id, "nota")

    after = repository.get(record.id)
    assert after is not None
    assert after.status == "applied"
    assert after.dependency_hash == "abc"
    assert after.payload["application_lab"] == {"match_score": 80}
    assert after.payload["notes"] == "nota"


def test_restoring_a_backup_unblocks_the_damaged_store(tmp_path: Path) -> None:
    data = tmp_path / "data"
    store = SourceImportStore(data / "sources" / "imports.json")
    service = SourceImportService(store=store, tracker=JobTracker(LocalStore(data / "h.json")))
    service.import_text(text="Vaga de análise de dados na Empresa Exemplo")
    archive = create_backup(data_dir=data).archive_path

    store.path.write_text(DAMAGED, encoding="utf-8")
    with pytest.raises(JsonStoreError):
        store.load()
    assert json_store_health(store.path).status == "degraded"
    damaged_archive = create_backup(data_dir=data).archive_path

    restore_backup(archive, destination=data, dry_run=False)
    assert json_store_health(store.path).status == "healthy"
    assert len(store.load().captures) == 1

    # A backup taken while degraded must not carry the block to another folder.
    other = tmp_path / "other"
    restore_backup(damaged_archive, destination=other, dry_run=False)
    assert json_store_health(other / "sources" / "imports.json").status == "healthy"


def test_api_reports_a_damaged_store_without_leaking_its_path(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setenv("SOTUHIRE_DATA_DIR", str(tmp_path))
    path = SourceImportStore().path
    path.parent.mkdir(parents=True)
    path.write_text(DAMAGED, encoding="utf-8")
    response = api_client().get("/api/v1/sources/imports")
    assert response.status_code == 503, response.text
    assert response.json()["error"]["code"] == "store_needs_recovery"
    assert str(tmp_path) not in response.text

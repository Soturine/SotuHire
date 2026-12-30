"""Cards saved by the first versions (one JSON file) move to SQLite once, whole and reversibly."""

from __future__ import annotations

import json
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import pytest
from modules.schemas.job_analysis import JobAnalysisSchema
from modules.storage.backup import restore_backup
from modules.storage.database import connect_database
from modules.storage.json_recovery import JsonStoreError
from modules.storage.legacy_migration import migrate_local_data
from modules.storage.models import StoredAnalysis
from modules.tracker.job_tracker import JobTracker


def _analysis() -> JobAnalysisSchema:
    return JobAnalysisSchema(
        match_score=80,
        ats_score=70,
        opportunity_fit_score=90,
        risk_score=10,
        recommendation="apply",
    )


def _legacy(data_dir: Path, count: int = 3) -> bytes:
    cards = [
        StoredAnalysis(
            id=f"card-{number}",
            job_title=f"Vaga {number}",
            company="Empresa",
            notes=f"nota {number}",
            analysis=_analysis(),
            privacy_acknowledged=True,
        ).model_dump(mode="json")
        for number in range(count)
    ]
    path = data_dir / "sotuhire-history.json"
    path.write_text(json.dumps(cards), encoding="utf-8")
    return path.read_bytes()


def _titles(tracker: JobTracker) -> set[str]:
    return {card.job_title for card in tracker.list_analyses()}


def test_editing_one_old_card_does_not_hide_the_others(tmp_path: Path) -> None:
    _legacy(tmp_path)
    tracker = JobTracker(tmp_path)

    tracker.update_notes("card-1", "liguei")

    assert _titles(tracker) == {"Vaga 0", "Vaga 1", "Vaga 2"}
    assert {card.id: card.notes for card in tracker.list_analyses()} == {
        "card-0": "nota 0",
        "card-1": "liguei",
        "card-2": "nota 2",
    }


def test_a_new_card_does_not_hide_the_old_ones(tmp_path: Path) -> None:
    _legacy(tmp_path)
    tracker = JobTracker(tmp_path)

    tracker.add_analysis(_analysis(), job_title="Nova", company="Outra", privacy_acknowledged=True)

    assert _titles(tracker) == {"Vaga 0", "Vaga 1", "Vaga 2", "Nova"}


def test_the_old_file_stays_and_is_not_imported_twice(tmp_path: Path) -> None:
    original = _legacy(tmp_path)
    JobTracker(tmp_path).update_notes("card-1", "editada depois")

    again = JobTracker(tmp_path)

    assert len(again.list_analyses()) == 3
    kept = again.get("card-1")
    assert kept is not None and kept.notes == "editada depois"
    assert (tmp_path / "sotuhire-history.json").read_bytes() == original
    assert len(list((tmp_path / "backups").glob("*.zip"))) == 1
    # the command line migration sees the same history and has nothing left to do
    assert migrate_local_data(mode="apply", data_dir=tmp_path).imported == {}


def test_the_backup_made_before_the_import_undoes_it(tmp_path: Path) -> None:
    data = tmp_path / "data"
    data.mkdir()
    original = _legacy(data)
    JobTracker(data).update_notes("card-1", "liguei")
    (archive,) = (data / "backups").glob("*.zip")

    restored = tmp_path / "restored"
    restore_backup(archive, destination=restored, dry_run=False)

    assert (restored / "sotuhire-history.json").read_bytes() == original
    before = JobTracker(restored).get("card-1")
    assert before is not None and before.notes == "nota 1"


def test_two_requests_at_once_import_each_card_once(tmp_path: Path) -> None:
    _legacy(tmp_path, 20)

    with ThreadPoolExecutor(6) as pool:
        seen = list(pool.map(lambda _: len(JobTracker(tmp_path).list_analyses()), range(6)))

    assert seen == [20] * 6
    with connect_database(tmp_path / "sotuhire.db") as connection:
        assert connection.execute("SELECT COUNT(*) FROM applications").fetchone()[0] == 20


def test_a_failure_in_the_middle_imports_nothing(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    from modules.tracker import legacy_cards

    _legacy(tmp_path)
    save = legacy_cards.save_in_transaction
    calls = []

    def fail_on_the_second(connection, record):
        calls.append(record.id)
        if len(calls) == 2:
            raise RuntimeError("disco cheio")
        return save(connection, record)

    monkeypatch.setattr(legacy_cards, "save_in_transaction", fail_on_the_second)
    with pytest.raises(RuntimeError):
        JobTracker(tmp_path).list_analyses()
    monkeypatch.undo()

    with connect_database(tmp_path / "sotuhire.db") as connection:
        assert connection.execute("SELECT COUNT(*) FROM applications").fetchone()[0] == 0
    assert len(JobTracker(tmp_path).list_analyses()) == 3


def test_a_damaged_old_file_is_never_shown_as_no_cards(tmp_path: Path) -> None:
    (tmp_path / "sotuhire-history.json").write_text("{quebrado", encoding="utf-8")
    tracker = JobTracker(tmp_path)

    for _ in range(2):  # after the quarantine too
        with pytest.raises(JsonStoreError):
            tracker.list_analyses()


def test_a_damaged_old_file_does_not_block_the_cards_already_in_sqlite(tmp_path: Path) -> None:
    tracker = JobTracker(tmp_path)
    tracker.add_existing_application(job_title="Atual", company="Empresa")
    (tmp_path / "sotuhire-history.json").write_text("{quebrado", encoding="utf-8")

    assert _titles(tracker) == {"Atual"}
    tracker.add_existing_application(job_title="Nova", company="Outra")
    assert _titles(tracker) == {"Atual", "Nova"}


def test_a_card_that_cannot_be_read_does_not_hide_the_others(tmp_path: Path) -> None:
    _legacy(tmp_path)
    path = tmp_path / "sotuhire-history.json"
    path.write_text(json.dumps([*json.loads(path.read_text()), {"id": "x"}]), encoding="utf-8")

    assert _titles(JobTracker(tmp_path)) == {"Vaga 0", "Vaga 1", "Vaga 2"}

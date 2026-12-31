"""The program is killed in the middle of a restore: the data is all old or all new, and it is said.

A child process runs the real restore and ends with ``os._exit`` right before one change to the
data folder, or inside the copy of the database. Nothing after that point runs: no ``except``, no
``finally``. This is a killed process, not a power cut: what the system had not written yet is safe.
"""

from __future__ import annotations

import json
import os
import shutil
import sqlite3
import subprocess
import sys
import zipfile
from collections.abc import Iterable
from concurrent.futures import ThreadPoolExecutor
from contextlib import closing
from datetime import UTC, datetime, timedelta
from pathlib import Path
from uuid import uuid4

import pytest
from modules.local_api.app import LocalCompanionApp, LocalCompanionService
from modules.security import LocalAuthManager
from modules.storage import backup as backup_module
from modules.storage import json_recovery
from modules.storage.backup import create_backup, restore_backup
from modules.storage.health import check_data_health
from modules.storage.json_recovery import degraded_marker_name
from modules.storage.migrations import MigrationRunner
from modules.storage.restore_journal import RestoreNotice, read_notice, write_notice
from tests.api_test_helpers import api_client

ROOT = Path(__file__).resolve().parents[1]
KILLED = 9
# argv: data folder, archive ("" only opens the data), step to die at (0: never), "files" or "pages".
CHILD = """
import os, sqlite3, sys
from pathlib import Path

data, archive, step, unit = sys.argv[1], sys.argv[2], int(sys.argv[3]), sys.argv[4]
from modules.storage import backup

done = 0

def tick():
    global done
    done += 1
    if done == step:
        os._exit(9)

def on_change(event, args):
    if event in {"os.rename", "os.remove", "os.mkdir", "os.rmdir", "sqlite3.connect"}:
        if data.casefold() in str(args[0]).casefold():
            tick()

class PageByPage(sqlite3.Connection):
    def backup(self, target, **_):
        main = target.execute("PRAGMA database_list").fetchone()[2]
        if Path(main) != Path(data, "sotuhire.db"):
            return super().backup(target)
        target.execute("PRAGMA cache_size = 1")  # unfinished pages do reach the disk
        super().backup(target, pages=1, progress=lambda *_: tick())

if unit == "pages":
    connect = sqlite3.connect
    sqlite3.connect = lambda *args, **kw: connect(*args, **{"factory": PageByPage, **kw})
else:
    sys.addaudithook(on_change)
if archive:
    backup.restore_backup(Path(archive), destination=data, dry_run=False)
else:
    backup.recover_interrupted_restore(data)
print(done)
"""


def _run(data: Path, archive: Path | str, step: int, unit: str = "files") -> int | None:
    """The number of steps when the child reached its end, or None when it was killed."""
    process = subprocess.run(
        [sys.executable, "-c", CHILD, str(data), str(archive), str(step), unit],
        cwd=ROOT,
        env={**os.environ, "PYTHONPATH": str(ROOT)},
        capture_output=True,
        text=True,
    )
    if process.returncode == KILLED:
        return None
    assert process.returncode == 0, process.stderr
    return int(process.stdout)


def _write(path: Path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")


def _fill(data: Path, value: str) -> None:
    with closing(sqlite3.connect(data / "sotuhire.db")) as database, database:
        database.execute("CREATE TABLE IF NOT EXISTS notes (value TEXT)")
        database.execute("DELETE FROM notes")
        database.executemany("INSERT INTO notes VALUES (?)", [(value * 400,)] * 40)
    for name in ("profile/profiles.json", "sources/imports.json"):
        _write(data / name, json.dumps({"v": value}))
    _write(data / "settings.yaml", f"v: {value}\n")


@pytest.fixture(scope="module")
def folder(tmp_path_factory: pytest.TempPathFactory) -> Path:
    """`backup.zip` has the state "copia"; `data` has the state "atual", with one store blocked."""
    root = tmp_path_factory.mktemp("restore")
    data = root / "data"
    MigrationRunner(data / "sotuhire.db").apply(create_backup=False)
    _fill(data, "copia")
    _write(data / "radar" / "radar.json", '{"v": "copia"}')
    create_backup(data_dir=data, destination=root / "backup.zip")
    _fill(data, "atual")
    (data / "radar" / "radar.json").unlink()
    (data / "sources" / "imports.json").unlink()
    _write(data / "sources" / degraded_marker_name("imports.json"), '{"status": "degraded"}')
    return root


def _state(data: Path) -> dict[str, str]:
    with closing(sqlite3.connect(data / "sotuhire.db")) as database:
        assert database.execute("PRAGMA integrity_check").fetchall() == [("ok",)]
        assert database.execute("PRAGMA foreign_key_check").fetchall() == []
        values = {row[0] for row in database.execute("SELECT value FROM notes")}
    assert len(values) == 1
    names = ("profile/profiles.json", "sources/imports.json", "radar/radar.json", "settings.yaml")
    names += (f"sources/{degraded_marker_name('imports.json')}",)
    return {
        "sotuhire.db": values.pop()[:5],
        **{n: (data / n).read_text("utf-8") if (data / n).exists() else "" for n in names},
    }


def _open_the_app(data: Path) -> tuple[dict[str, str], list[str]]:
    """What the person finds, and is told, when SotuHire is opened again."""
    with pytest.MonkeyPatch.context() as patch:
        patch.setenv("SOTUHIRE_DATA_DIR", str(data))
        answer = api_client().get("/api/v1/data/health")
    assert answer.status_code == 200, answer.text
    codes = [issue["code"] for issue in answer.json()["data"]["issues"]]
    return _state(data), codes


def _steps(source: Path, archive: Path | str, scratch: Path, unit: str) -> int:
    whole = scratch / f"whole-{unit}"
    shutil.copytree(source, whole)
    steps = _run(whole, archive, 0, unit)
    assert steps
    return steps


def _crash_at(
    steps: Iterable[int], source: Path, archive: Path | str, scratch: Path, unit: str = "files"
) -> list[Path]:
    """One copy of the folder for each step, each left as it was when the process died there."""

    def crash(step: int) -> Path:
        data = scratch / f"{unit}-{step:03d}"
        shutil.copytree(source, data)
        assert _run(data, archive, step, unit) is None
        return data

    with ThreadPoolExecutor(max_workers=os.cpu_count() or 2) as pool:
        return list(pool.map(crash, steps))


@pytest.fixture(scope="module")
def half_done(folder: Path) -> tuple[Path, dict[str, str]]:
    """Killed when every file was already the one of the copy; and the state to go back to."""
    data = folder / "half-done"
    shutil.copytree(folder / "data", data)
    script = CHILD.replace(
        "if archive:",
        """
install = backup.replace_json_store
def replace_json_store(source, path):
    install(source, path)
    if path.name == "imports.json":
        os._exit(9)
backup.replace_json_store = replace_json_store
if archive:""",
    )
    process = subprocess.run(
        [sys.executable, "-c", script, str(data), str(folder / "backup.zip"), "0", "files"],
        cwd=ROOT,
        env={**os.environ, "PYTHONPATH": str(ROOT)},
    )
    assert process.returncode == KILLED
    state = _state(data)
    assert state["sotuhire.db"] == "copia" and state["settings.yaml"] == "v: copia\n"
    return data, _state(folder / "data")


@pytest.fixture
def broken(
    half_done: tuple[Path, dict[str, str]], tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> tuple[Path, dict[str, str]]:
    data = tmp_path / "data"
    shutil.copytree(half_done[0], data)
    monkeypatch.setenv("SOTUHIRE_DATA_DIR", str(data))
    return data, half_done[1]


def test_a_restore_killed_at_any_step_is_never_half_done(folder: Path, tmp_path: Path) -> None:
    data, archive = folder / "data", folder / "backup.zip"
    before = _state(data)
    steps = _steps(data, archive, tmp_path, "files")
    after = _state(tmp_path / "whole-files")
    assert all(after[name] != before[name] for name in before)

    wrong, undone, finished = {}, 0, 0
    for step, crashed in enumerate(
        _crash_at(range(1, steps + 1), data, archive, tmp_path), start=1
    ):
        journal = crashed / ".restore" / "journal.json"
        interrupted = journal.exists()
        if interrupted:
            written = journal.read_text("utf-8")
            assert "copia" not in written and "atual" not in written  # names, never content
        state, codes = _open_the_app(crashed)
        expected = [before] if interrupted else [before, after]
        if state not in expected or ("restore_undone" in codes) != interrupted:
            wrong[step] = (state, codes)
        assert not (crashed / ".restore").exists()
        undone += interrupted
        finished += state == after
    assert wrong == {}
    assert undone and finished


def test_a_restore_killed_inside_the_copy_of_the_database(folder: Path, tmp_path: Path) -> None:
    data, archive = folder / "data", folder / "backup.zip"
    steps = _steps(data, archive, tmp_path, "pages")
    crashes = _crash_at([1, steps // 2, steps - 1, steps], data, archive, tmp_path, "pages")
    assert (crashes[1] / "sotuhire.db-wal").stat().st_size  # it really died with pages written
    for crashed in crashes:
        state, codes = _open_the_app(crashed)
        assert state == _state(data)
        assert "restore_undone" in codes


@pytest.mark.parametrize("unit", ["files", "pages"])
def test_the_recovery_can_be_killed_too(
    half_done: tuple[Path, dict[str, str]], tmp_path: Path, unit: str
) -> None:
    source, before = half_done
    steps = _steps(source, "", tmp_path, unit)
    assert _state(tmp_path / f"whole-{unit}") == before
    chosen = range(1, steps + 1) if unit == "files" else [1, steps // 2, steps]
    for crashed in _crash_at(chosen, source, "", tmp_path, unit):
        state, codes = _open_the_app(crashed)
        assert state == before
        assert "restore_undone" in codes


def test_after_it_was_undone_the_restore_can_be_done_again(
    broken: tuple[Path, dict[str, str]], folder: Path
) -> None:
    data, _ = broken
    restore_backup(folder / "backup.zip", destination=data, dry_run=False)

    state, codes = _open_the_app(data)
    assert state["sotuhire.db"] == "copia" and state["radar/radar.json"] == '{"v": "copia"}'
    assert not any(code.startswith("restore_") for code in codes)


def test_the_script_the_backup_and_the_extension_do_not_use_half_a_restore(
    broken: tuple[Path, dict[str, str]], tmp_path: Path
) -> None:
    data, before = broken
    assert "restore_unfinished" in {issue.code for issue in check_data_health(data_dir=data).issues}
    other = tmp_path / "other"
    shutil.copytree(data, other)

    archive = create_backup(data_dir=other).archive_path
    with zipfile.ZipFile(archive) as bundle:
        assert json.loads(bundle.read("profile/profiles.json")) == {"v": "atual"}

    extension = uuid4().hex
    auth = LocalAuthManager(installation_token=extension)
    status, _ = LocalCompanionApp(LocalCompanionService(), auth=auth).handle(
        "GET", "/capture/context-summary", token=extension
    )
    assert status == 200
    assert _state(data)["sotuhire.db"] == before["sotuhire.db"]


def test_a_restore_that_is_still_running_is_waited_for_and_not_undone(
    broken: tuple[Path, dict[str, str]], monkeypatch: pytest.MonkeyPatch
) -> None:
    data, _ = broken
    monkeypatch.setattr(json_recovery, "_LOCK_TIMEOUT_SECONDS", 0.2)

    with json_recovery.json_store_lock(data / "restore"):
        answer = api_client().get("/api/v1/profile")

    assert answer.status_code == 503
    assert answer.json()["error"]["code"] == "store_busy"
    assert _state(data)["sotuhire.db"] == "copia"


def test_while_it_cannot_be_undone_the_data_is_not_used_and_the_reason_is_said(
    broken: tuple[Path, dict[str, str]], monkeypatch: pytest.MonkeyPatch
) -> None:
    data, before = broken
    monkeypatch.setattr(backup_module, "_DATABASE_SWAP_SECONDS", 0.2)
    client = api_client()

    with closing(sqlite3.connect(data / "sotuhire.db", isolation_level=None)) as writer:
        writer.execute("BEGIN IMMEDIATE")
        answer = client.get("/api/v1/data/health")
        assert client.get("/api/v1/health").status_code == 200

    assert answer.status_code == 503
    assert "ainda não consegui desfazer" in answer.json()["error"]["message"]
    assert "sotuhire-data-backup-" in answer.json()["error"]["message"]
    assert _open_the_app(data)[0] == before


@pytest.mark.parametrize("damage", ["copy", "journal"])
def test_what_cannot_be_undone_is_never_guessed(
    broken: tuple[Path, dict[str, str]], damage: str
) -> None:
    data, before = broken
    work = data / ".restore"
    names = [item["path"] for item in json.loads((work / "journal.json").read_bytes())["entries"]]
    if damage == "copy":
        (work / f"previous-{names.index('profile/profiles.json')}").unlink()
    else:
        (work / "journal.json").write_text("{", encoding="utf-8")

    state, codes = _open_the_app(data)

    assert state["profile/profiles.json"] == '{"v": "copia"}'  # not deleted
    if damage == "copy":
        assert state["sotuhire.db"] == before["sotuhire.db"]
    assert "restore_incomplete" in codes


def test_ctrl_c_in_the_script_leaves_the_data_as_it_was(
    folder: Path, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    data = tmp_path / "data"
    shutil.copytree(folder / "data", data)
    install = backup_module._install_database

    def interrupted(source: Path, destination: Path) -> None:
        monkeypatch.undo()
        install(source, destination)
        raise KeyboardInterrupt

    monkeypatch.setattr(backup_module, "_install_database", interrupted)
    with pytest.raises(KeyboardInterrupt):
        restore_backup(folder / "backup.zip", destination=data, dry_run=False)

    assert _state(data) == _state(folder / "data")
    assert not (data / ".restore").exists()


@pytest.mark.parametrize(
    ("undone", "days", "said"),
    [(True, 6, True), (True, 8, False), (False, 8, True), (False, 400, True)],
)
def test_an_undone_restore_is_news_for_a_week_and_a_stuck_one_until_it_is_solved(
    tmp_path: Path, undone: bool, days: int, said: bool
) -> None:
    write_notice(
        tmp_path, RestoreNotice(undone=undone, at=datetime.now(UTC) - timedelta(days=days))
    )
    assert (read_notice(tmp_path) is not None) is said

"""A backup has all of the person's data, can be restored, and a restore is all or nothing."""

from __future__ import annotations

import hashlib
import json
import sqlite3
import threading
import zipfile
from contextlib import closing
from pathlib import Path

import pytest
from modules.storage import backup as backup_module
from modules.storage.backup import (
    BackupFile,
    BackupManifest,
    RestoreFailedError,
    create_backup,
    restore_backup,
)
from modules.storage.health import check_data_health
from modules.storage.json_recovery import (
    JsonStoreError,
    atomic_write_json,
    json_store_health,
    load_json,
)
from modules.storage.migrations import MigrationRunner
from tests.api_test_helpers import api_client

FAKE_KEY = (
    "sk-" + "proj-Ficticia0123456789abcdefABCDEF"
)  # split: the repository scans for real ones
TALKS_ABOUT_KEYS = "Authorization: OAuth2/OpenID; API key: guardada no cofre; api_key=obrigatoria"


def _write(path: Path, payload: object) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload, ensure_ascii=False), encoding="utf-8")


def _read(archive: Path, name: str) -> bytes:
    with zipfile.ZipFile(archive) as bundle:
        return bundle.read(name)


def _database(path: Path, value: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with closing(sqlite3.connect(path)) as connection, connection:
        connection.execute("PRAGMA journal_mode=WAL")
        connection.execute("CREATE TABLE IF NOT EXISTS notes (value TEXT)")
        connection.execute("DELETE FROM notes")
        connection.execute("INSERT INTO notes VALUES (?)", (value,))


def _value(path: Path) -> str:
    with closing(sqlite3.connect(path)) as connection:
        return str(connection.execute("SELECT value FROM notes").fetchone()[0])


@pytest.mark.parametrize("name", ["profile/profiles.json", "sources/imports.json"])
def test_text_that_talks_about_credentials_never_costs_the_whole_store(
    tmp_path: Path, name: str
) -> None:
    payload = {"items": [{"title": "Integrador", "description": TALKS_ABOUT_KEYS}]}
    _write(tmp_path / name, payload)

    result = create_backup(data_dir=tmp_path)

    assert json.loads(_read(result.archive_path, name)) == payload
    assert result.manifest.excluded_files == []
    assert result.manifest.redacted_files == []


@pytest.mark.parametrize(
    "text",
    [
        FAKE_KEY,
        f"anotei aqui\n{FAKE_KEY}\npara nao esquecer",
        "Authorization: Bearer eyJhbGciOiJIUzI1NiJ9.eyJzdWIiOiIxIn0.c2lnbmF0dXJhMTIz",
    ],
)
@pytest.mark.parametrize("suffix", [".json", ".jsonl"])
def test_a_real_key_is_taken_out_of_the_copy_only(tmp_path: Path, text: str, suffix: str) -> None:
    store = tmp_path / "memory" / f"notas{suffix}"
    _write(store, {"id": "um", "note": text, "title": "Caixa de mercado"})
    original = store.read_bytes()

    result = create_backup(data_dir=tmp_path)

    copy = json.loads(_read(result.archive_path, f"memory/notas{suffix}"))
    assert copy["title"] == "Caixa de mercado"
    assert "[REDACTED]" in copy["note"]
    assert "Ficticia0123" not in copy["note"] and "eyJ" not in copy["note"]
    assert result.manifest.redacted_files == [f"memory/notas{suffix}"]
    assert store.read_bytes() == original


def test_the_token_of_the_local_api_does_not_travel_in_an_export(tmp_path: Path) -> None:
    _write(tmp_path / "security" / "local-auth.json", {"installation_token": "t" * 48})
    _write(tmp_path / "profile" / "profiles.json", {"profiles": []})

    result = create_backup(data_dir=tmp_path, kind="export")

    assert [item.path for item in result.manifest.files] == ["profile/profiles.json"]
    assert result.manifest.excluded_files == ["security/local-auth.json"]


def test_an_older_archive_with_the_token_is_still_restored_without_it(tmp_path: Path) -> None:
    contents = {
        "security/local-auth.json": b'{"installation_token": "antigo"}',
        "profile/profiles.json": b'{"v": 1}',
    }
    manifest = BackupManifest(
        files=[
            BackupFile(path=name, size=len(data), sha256=hashlib.sha256(data).hexdigest())
            for name, data in contents.items()
        ],
        excluded_files=["profile/.profiles.json.lock", "sources/imports.json"],
    )
    archive = tmp_path / "antigo.zip"
    with zipfile.ZipFile(archive, "w") as bundle:
        for name, data in contents.items():
            bundle.writestr(name, data)
        bundle.writestr("manifest.json", manifest.to_archive_json())
    assert "redacted_files" not in _read(archive, "manifest.json").decode("utf-8")
    target = tmp_path / "data"
    _write(target / "security" / "local-auth.json", {"installation_token": "atual"})

    result = restore_backup(archive, destination=target, dry_run=False)

    assert (target / "profile" / "profiles.json").read_bytes() == b'{"v": 1}'
    assert "atual" in (target / "security" / "local-auth.json").read_text(encoding="utf-8")
    assert result.excluded_files == ["sources/imports.json"]
    assert "sources/imports.json" in result.warnings[0]


def test_the_api_and_data_health_say_what_a_backup_does_not_have(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setenv("SOTUHIRE_DATA_DIR", str(tmp_path))
    _write(tmp_path / "profile" / "profiles.json", {"profiles": [], "note": FAKE_KEY})
    _write(tmp_path / "secrets" / "ai-provider.local.json", {"api_key": "ficticia-123"})
    store = tmp_path / "sources" / "imports.json"
    store.parent.mkdir()
    store.write_text("{quebrado", encoding="utf-8")
    with pytest.raises(JsonStoreError):  # quarantined, so there is no file to copy
        load_json(store, validator=dict, default_factory=dict)
    client = api_client()

    created = client.post("/api/v1/data/backups", json={"kind": "backup"}).json()["data"]

    assert created["excluded_files"] == ["secrets/ai-provider.local.json", "sources/imports.json"]
    assert len(created["warnings"]) == 2
    assert "sources/imports.json" in created["warnings"][0]
    assert "secrets/" not in created["warnings"][0]
    assert "profile/profiles.json" in created["warnings"][1]
    listed = client.get("/api/v1/data/backups").json()["data"]["archives"][0]
    assert listed["warnings"] == created["warnings"]
    checked = client.post(
        "/api/v1/data/restore", json={"archive_name": created["archive_name"]}
    ).json()["data"]
    assert checked["excluded_files"] == created["excluded_files"]
    assert checked["warnings"] == created["warnings"]
    issues = client.get("/api/v1/data/health").json()["data"]["issues"]
    assert [item["store"] for item in issues if item["code"] == "backup_incomplete"] == [
        "sources/imports.json"
    ]


def test_a_backup_made_while_the_app_writes_can_be_restored(tmp_path: Path) -> None:
    data = tmp_path / "data"
    store = data / "profile" / "profiles.json"
    atomic_write_json(store, {"v": 0, "text": "a" * 200_000})
    for index in range(12):
        _write(data / "taxonomies" / f"catalogo-{index}.json", {"text": f"{index} " * 60_000})
    stop = threading.Event()

    def keep_writing() -> None:
        version = 0
        while not stop.is_set():
            version += 1
            atomic_write_json(store, {"v": version, "text": "a" * (200_000 + version)})

    writer = threading.Thread(target=keep_writing)
    writer.start()
    try:
        archives = [
            create_backup(data_dir=data, destination=tmp_path / f"{index}.zip").archive_path
            for index in range(6)
        ]
    finally:
        stop.set()
        writer.join()

    for archive in archives:
        assert restore_backup(archive, destination=tmp_path / "x").files_validated == 13


def _two_states(tmp_path: Path) -> tuple[Path, Path]:
    """A backup of the state "antigo" and a folder that is now in the state "novo"."""
    data = tmp_path / "data"
    _database(data / "sotuhire.db", "antigo")
    for name in ("profile/profiles.json", "sources/imports.json"):
        _write(data / name, {"v": "antigo"})
    _write(data / "radar" / "radar.json", {"v": "antigo"})
    archive = create_backup(data_dir=data, destination=tmp_path / "backup.zip").archive_path
    _database(data / "sotuhire.db", "novo")
    for name in ("profile/profiles.json", "sources/imports.json"):
        _write(data / name, {"v": "novo"})
    (data / "radar" / "radar.json").unlink()
    return data, archive


def _state(data: Path) -> dict[str, object]:
    return {
        "db": _value(data / "sotuhire.db"),
        **{
            path.relative_to(data).as_posix(): path.read_text(encoding="utf-8")
            for path in sorted(data.rglob("*.json"))
        },
    }


def test_a_reader_does_not_stop_the_restore_of_the_database(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(backup_module, "_validate_sqlite_members", lambda *_: None)
    data, archive = _two_states(tmp_path)

    with closing(sqlite3.connect(data / "sotuhire.db")) as reader:
        assert reader.execute("SELECT value FROM notes").fetchone()
        restore_backup(archive, destination=data, dry_run=False)
        assert reader.execute("SELECT value FROM notes").fetchone()[0] == "antigo"

    assert _value(data / "sotuhire.db") == "antigo"
    assert (data / "radar" / "radar.json").exists()


def test_a_database_in_use_leaves_everything_as_it_was(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(backup_module, "_validate_sqlite_members", lambda *_: None)
    monkeypatch.setattr(backup_module, "_DATABASE_SWAP_SECONDS", 0.2)
    data, archive = _two_states(tmp_path)
    before = _state(data)

    with closing(sqlite3.connect(data / "sotuhire.db", isolation_level=None)) as writer:
        writer.execute("BEGIN IMMEDIATE")
        with pytest.raises(RestoreFailedError) as failure:
            restore_backup(archive, destination=data, dry_run=False)
        writer.execute("ROLLBACK")

    assert _state(data) == before
    assert failure.value.rolled_back
    assert failure.value.safety_copy in str(failure.value)
    assert (data / "backups" / failure.value.safety_copy).is_file()
    assert not list(data.rglob("*.restore")) and not list(data.rglob("*.swap"))


def test_a_failure_in_the_last_file_undoes_the_ones_before_it(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(backup_module, "_validate_sqlite_members", lambda *_: None)
    data, archive = _two_states(tmp_path)
    before = _state(data)
    real = backup_module.replace_json_store

    def fail_on_the_last(source: Path, path: Path) -> None:
        real(source, path)
        if path.name == "imports.json":
            raise OSError("disco cheio")

    monkeypatch.setattr(backup_module, "replace_json_store", fail_on_the_last)
    with pytest.raises(RestoreFailedError, match="Tudo voltou a ser como estava"):
        restore_backup(archive, destination=data, dry_run=False)

    assert _state(data) == before


def test_a_failed_restore_keeps_a_damaged_store_blocked(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    data = tmp_path / "data"
    store = data / "profile" / "profiles.json"
    _write(store, {"v": 1})
    archive = create_backup(data_dir=data, destination=tmp_path / "backup.zip").archive_path
    store.write_text("{quebrado", encoding="utf-8")
    with pytest.raises(JsonStoreError):
        load_json(store, validator=dict, default_factory=dict)
    real = backup_module.replace_json_store

    def fail_after(source: Path, path: Path) -> None:
        real(source, path)
        raise OSError("disco cheio")

    monkeypatch.setattr(backup_module, "replace_json_store", fail_after)
    with pytest.raises(RestoreFailedError):
        restore_backup(archive, destination=data, dry_run=False)

    assert not store.exists()
    assert json_store_health(store).status == "degraded"


def test_a_damaged_database_does_not_stop_the_restore_and_is_kept(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setenv("SOTUHIRE_DATA_DIR", str(tmp_path))
    MigrationRunner(tmp_path / "sotuhire.db").apply(create_backup=False)
    client = api_client()
    name = client.post("/api/v1/data/backups", json={}).json()["data"]["archive_name"]
    (tmp_path / "sotuhire.db").write_bytes(b"isto nao e um banco" * 300)

    answer = client.post(
        "/api/v1/data/restore",
        json={"archive_name": name, "apply": True, "confirmation": "RESTAURAR"},
    )

    assert answer.status_code == 200, answer.text
    assert "sotuhire.db" in answer.json()["data"]["warnings"][0]
    assert check_data_health(data_dir=tmp_path).healthy
    assert list((tmp_path / "backups").glob("sotuhire-damaged-*.db"))


def test_the_api_explains_a_restore_that_could_not_finish(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setenv("SOTUHIRE_DATA_DIR", str(tmp_path))
    monkeypatch.setattr(backup_module, "_DATABASE_SWAP_SECONDS", 0.2)
    MigrationRunner(tmp_path / "sotuhire.db").apply(create_backup=False)
    client = api_client()
    name = client.post("/api/v1/data/backups", json={}).json()["data"]["archive_name"]

    with closing(sqlite3.connect(tmp_path / "sotuhire.db", isolation_level=None)) as writer:
        writer.execute("BEGIN IMMEDIATE")
        answer = client.post(
            "/api/v1/data/restore",
            json={"archive_name": name, "apply": True, "confirmation": "RESTAURAR"},
        )

    assert answer.status_code == 409
    message = answer.json()["error"]["message"]
    assert "Outro programa está usando os dados locais" in message
    assert "cópia de segurança feita antes é sotuhire-data-backup-" in message


def test_what_was_made_after_the_copy_stays_and_is_said(tmp_path: Path) -> None:
    data = tmp_path / "data"
    _write(data / "notes.json", {"text": "before"})
    archive = create_backup(data_dir=data).archive_path
    _write(data / "later-store.json", {"text": "after"})

    result = restore_backup(archive, destination=data, dry_run=False)

    assert (data / "later-store.json").exists()
    assert any("continuam aqui: later-store.json." in text for text in result.warnings)


def test_a_key_saved_inside_the_database_is_told_and_the_rows_stay_as_they_are(
    tmp_path: Path,
) -> None:
    source = tmp_path / "data"
    _database(source / "sotuhire.db", f"minha chave: {FAKE_KEY}")
    result = create_backup(data_dir=source)
    assert result.manifest.files_with_keys == ["sotuhire.db"]
    assert any("Apague a chave" in text for text in backup_module.archive_warnings(result.manifest))

    _database(source / "sotuhire.db", "sem segredo")
    clean = create_backup(data_dir=source)
    assert not clean.manifest.files_with_keys
    # Version 2.2.3 refuses a manifest with fields it does not know.
    assert b"files_with_keys" not in _read(clean.archive_path, "manifest.json")


def test_a_file_damaged_before_the_backup_does_not_replace_a_good_one(tmp_path: Path) -> None:
    source, target = tmp_path / "data", tmp_path / "target"
    _write(source / "good.json", {"v": 1})
    (source / "bad.json").write_text("not json {{", encoding="utf-8")
    archive = create_backup(data_dir=source).archive_path
    _write(target / "bad.json", {"mine": True})

    for dry_run in (True, False):
        result = restore_backup(archive, destination=target, dry_run=dry_run)
        assert any(
            "danificados na cópia" in text and "bad.json" in text for text in result.warnings
        )

    assert json.loads((target / "bad.json").read_bytes()) == {"mine": True}
    assert json.loads((target / "good.json").read_bytes()) == {"v": 1}

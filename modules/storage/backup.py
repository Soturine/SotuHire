"""Secret-safe local backup, export and restore operations."""

from __future__ import annotations

import hashlib
import json
import re
import shutil
import sqlite3
import tempfile
import time
import zipfile
from collections.abc import Sequence
from contextlib import closing
from datetime import UTC, datetime
from pathlib import Path
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field

from modules.core.version import APP_VERSION
from modules.security.credentials import contains_provider_secret, redact_provider_secrets
from modules.storage.database import default_data_dir
from modules.storage.json_recovery import (
    JsonStoreError,
    degraded_marker_name,
    degraded_store_name,
    is_degraded_marker,
    put_back_json_store,
    replace_json_store,
    retry_io,
)
from modules.storage.migrations import MigrationRunner, forget_verified_databases
from modules.storage.migrations.versions import LATEST_SCHEMA_VERSION
from modules.storage.restore_journal import (
    JournalEntry,
    RestoreJournal,
    RestoreNotice,
    delete_journal,
    delete_notice,
    delete_work_folder,
    flush,
    has_journal,
    previous_copy,
    read_journal,
    restore_lock,
    work_folder,
    write_journal,
    write_notice,
)
from modules.storage.safe_paths import UnsafeStorePath, ensure_within, resolve_within, safe_relative

EXCLUDED_PARTS = {
    "security",  # the token that opens this installation's local API
    "secrets",
    "secret",
    "credentials",
    "tokens",
    "cookies",
    "scraping-cache",
    "backups",
    "__pycache__",
}
# Archives made before 2.3.0 carry the installation token: it is left out when they are restored.
_SKIPPED_ON_RESTORE = {"security"}
# Working files of the app itself: nobody needs to be told that they are not in a backup.
_HOUSEKEEPING_PARTS = {"backups", "scraping-cache", "__pycache__"}
_HOUSEKEEPING_SUFFIXES = (".lock", ".tmp", ".restore", ".swap", "-wal", "-shm", "-journal")
EXCLUDED_NAME_MARKERS = ("api-key", "apikey", "credential", "secret", "token", "cookie")
SUPPORTED_SUFFIXES = {
    ".json",
    ".jsonl",
    ".db",
    ".sqlite",
    ".sqlite3",
    ".toml",
    ".yaml",
    ".yml",
}
_DATABASE_SUFFIXES = {".db", ".sqlite", ".sqlite3"}
_JSON_SUFFIXES = {".json", ".jsonl"}
REDACTED = "[REDACTED]"
_CREDENTIAL_FIELDS = {"api_key", "apikey", "authorization", "access_token", "refresh_token"}
_CREDENTIAL_ASSIGNMENT = re.compile(
    r"(?i)(?:api[ _-]?key|authorization|access[ _-]?token|refresh[ _-]?token)"
    r"[\s\"']{0,4}[:=][\s\"']{0,4}(?:bearer\s{1,4})?(?P<value>[0-9A-Za-z_.\-]{20,})"
)
# In a hand-written settings file any credential line is reason enough: it is no store of the app.
_CREDENTIAL_LINE = re.compile(
    r"(?i)(?:api[_-]?key|authorization|access[_-]?token|refresh[_-]?token)"
    r"[\s\"']{0,4}[:=][\s\"']{0,4}[^\s\"']{8,}"
)
_DATABASE_SWAP_SECONDS = 5.0


class RestoreFailedError(RuntimeError):
    """The restore stopped. The message says what happened to the data and names the safety copy."""

    def __init__(self, message: str, *, safety_copy: str = "", rolled_back: bool = True) -> None:
        self.safety_copy = safety_copy
        self.rolled_back = rolled_back
        super().__init__(message)


class UnfinishedRestoreError(JsonStoreError):
    """An interrupted restore could not be undone yet: until then the data must not be used."""


class BackupFile(BaseModel):
    model_config = ConfigDict(extra="forbid")

    path: str
    size: int
    sha256: str


class BackupManifest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    format_version: str = "1"
    kind: Literal["backup", "export"] = "backup"
    app_version: str = APP_VERSION
    schema_version: int = 0
    max_supported_schema_version: int = LATEST_SCHEMA_VERSION
    created_at: datetime = Field(default_factory=lambda: datetime.now(UTC))
    files: list[BackupFile] = Field(default_factory=list)
    excluded_categories: list[str] = Field(
        default_factory=lambda: ["API keys", "tokens", "cookies", "extension storage"]
    )
    excluded_files: list[str] = Field(default_factory=list)
    redacted_files: list[str] = Field(default_factory=list)
    # Databases copied as they are although a text in them looks like an access key.
    files_with_keys: list[str] = Field(default_factory=list)

    def to_archive_json(self) -> str:
        """Versions up to 2.2.3 refuse unknown fields, so the new ones are written only when used."""
        unused = {name for name in ("redacted_files", "files_with_keys") if not getattr(self, name)}
        return self.model_dump_json(indent=2, exclude=unused)


class BackupResult(BaseModel):
    model_config = ConfigDict(extra="forbid")

    archive_path: Path
    manifest: BackupManifest


class RestoreResult(BaseModel):
    model_config = ConfigDict(extra="forbid")

    archive_path: Path
    destination: Path
    dry_run: bool
    files_validated: int = 0
    files_restored: int = 0
    pre_restore_backup: Path | None = None
    excluded_files: list[str] = Field(default_factory=list)
    warnings: list[str] = Field(default_factory=list)


def create_backup(
    *,
    data_dir: str | Path | None = None,
    destination: str | Path | None = None,
    kind: Literal["backup", "export"] = "backup",
) -> BackupResult:
    """Create a portable, checksummed archive without local secrets."""
    source = (Path(data_dir) if data_dir is not None else default_data_dir()).resolve()
    source.mkdir(parents=True, exist_ok=True)
    recover_interrupted_restore(source)  # half a restore must not be saved as a good copy
    timestamp = datetime.now(UTC).strftime("%Y%m%d-%H%M%S")
    stem = (
        f"sotuhire-data-export-{timestamp[:8]}"
        if kind == "export"
        else f"sotuhire-data-backup-{timestamp}"
    )
    if destination is not None:
        archive = Path(destination)
        archive.parent.mkdir(parents=True, exist_ok=True)
    else:
        (source / "backups").mkdir(parents=True, exist_ok=True)
        archive = _unused_archive_path(source / "backups", stem)
    database = source / "sotuhire.db"
    try:
        schema_version = MigrationRunner(database).current_version() if database.is_file() else 0
    except sqlite3.OperationalError:
        raise
    except sqlite3.DatabaseError:  # damaged: what can still be read is worth keeping
        schema_version = 0
    manifest = BackupManifest(kind=kind, schema_version=schema_version)

    # "x": an archive is never overwritten. Names had one-second resolution, so the safety
    # backup taken by a restore in the same second as the backup being restored replaced it
    # (the restore then failed with an invalid ZIP, or restored the current state).
    bundle = zipfile.ZipFile(
        archive,
        "x" if destination is None else "w",
        compression=zipfile.ZIP_DEFLATED,
        compresslevel=9,
    )
    try:
        with (
            bundle,
            tempfile.TemporaryDirectory(prefix="sotuhire-backup-") as temporary_directory,
        ):
            for path in sorted(source.rglob("*")):
                if not path.is_file() or path.resolve() == archive.resolve():
                    continue
                _add_to_archive(bundle, manifest, source, path, Path(temporary_directory))
            manifest.excluded_files.sort()
            bundle.writestr("manifest.json", manifest.to_archive_json())
    except BaseException:
        archive.unlink(missing_ok=True)  # half an archive must not look like a backup
        raise
    return BackupResult(archive_path=archive, manifest=manifest)


def _add_to_archive(
    bundle: zipfile.ZipFile, manifest: BackupManifest, source: Path, path: Path, temporary: Path
) -> None:
    """Read a file once: what is hashed is what is stored, even while the app keeps writing."""
    relative = path.relative_to(source)
    name = relative.as_posix()
    if is_degraded_marker(relative.name):
        blocked = path.with_name(degraded_store_name(relative.name))
        if not blocked.exists():  # quarantined: the person must know this copy has no such data
            manifest.excluded_files.append(blocked.relative_to(source).as_posix())
        return
    if _is_housekeeping(relative):
        return
    try:
        trusted_path = ensure_within(source, path)
    except UnsafeStorePath:
        manifest.excluded_files.append(name)
        return
    if not _allowed(relative, path):
        manifest.excluded_files.append(name)
        return
    if path.suffix.casefold() in _DATABASE_SUFFIXES:
        copy = temporary / relative
        try:
            _sqlite_backup(trusted_path, copy)
        except sqlite3.OperationalError:
            raise
        except sqlite3.DatabaseError:
            manifest.excluded_files.append(name)
            return
        if _database_has_a_key(copy):
            manifest.files_with_keys.append(name)
        manifest.files.append(BackupFile(path=name, size=copy.stat().st_size, sha256=_sha256(copy)))
        bundle.write(copy, name)
        copy.unlink()
        return
    try:
        original = retry_io(trusted_path.read_bytes)
    except OSError:
        manifest.excluded_files.append(name)
        return
    content = _without_credentials(original, suffix=path.suffix.casefold())
    if content is None:
        manifest.excluded_files.append(name)
        return
    if content != original:
        manifest.redacted_files.append(name)
    manifest.files.append(
        BackupFile(path=name, size=len(content), sha256=hashlib.sha256(content).hexdigest())
    )
    bundle.writestr(name, content)


def _database_has_a_key(copy: Path) -> bool:
    """A key pasted in a note. It is not rewritten: rows may be sealed by a hash or a trigger."""
    with closing(sqlite3.connect(copy)) as database:
        names = [
            row[0]
            for row in database.execute("SELECT name FROM sqlite_master WHERE type = 'table'")
        ]
        for table in names:
            quoted = '"' + table.replace('"', '""') + '"'
            for row in database.execute(f"SELECT * FROM {quoted}"):  # noqa: S608 - its own name
                if any(isinstance(value, str) and _has_a_key(value) for value in row):
                    return True
    return False


def _has_a_key(text: str) -> bool:
    return contains_provider_secret(text) or bool(_CREDENTIAL_ASSIGNMENT.search(text))


def listed_exclusions(manifest: BackupManifest) -> list[str]:
    """Files left out of an archive, without the app's own working files."""
    return [item for item in manifest.excluded_files if not _is_housekeeping(Path(item))]


def archive_warnings(manifest: BackupManifest) -> list[str]:
    """What the person must know about an archive: missing data and values that were replaced."""
    warnings = []
    if missing := missing_data_files(manifest):
        warnings.append(f"Dados que ficaram fora desta cópia: {', '.join(missing)}.")
    if manifest.redacted_files:
        warnings.append(
            "Encontrei o que parece ser uma chave de acesso e troquei por [REDACTED] só na cópia: "
            f"{', '.join(manifest.redacted_files)}."
        )
    if manifest.files_with_keys:
        warnings.append(
            "Um texto que você salvou parece conter uma chave de acesso, e a cópia leva esse texto. "
            f"Apague a chave antes de entregar a cópia a alguém: {', '.join(manifest.files_with_keys)}."
        )
    return warnings


def missing_data_files(manifest: BackupManifest) -> list[str]:
    """Files that should be in the archive and are not (secrets are left out by design)."""
    return [
        item
        for item in listed_exclusions(manifest)
        if not is_degraded_marker(item) and _allowed(Path(item), Path(item))
    ]


def missing_from_latest_backup(data_dir: str | Path) -> list[str]:
    """Data files that the newest archive of this folder does not have."""
    folder = Path(data_dir) / "backups"
    archives = sorted(
        folder.glob("sotuhire-data-*.zip"), key=lambda path: path.stat().st_mtime, reverse=True
    )
    for archive in archives:
        try:
            with zipfile.ZipFile(archive) as bundle:
                manifest = _read_manifest(bundle)
        except (OSError, ValueError, zipfile.BadZipFile):
            continue
        return missing_data_files(manifest)
    return []


def _unused_archive_path(directory: Path, stem: str) -> Path:
    """`stem.zip`, or `stem-2.zip`, `stem-3.zip`… when taken: names never collide."""
    candidate = directory / f"{stem}.zip"
    counter = 2
    while candidate.exists():
        candidate = directory / f"{stem}-{counter}.zip"
        counter += 1
    return candidate


def backup_database_file(database_path: str | Path) -> Path:
    """Create a consistent pre-migration copy of one SQLite database."""
    source = Path(database_path)
    timestamp = datetime.now(UTC).strftime("%Y%m%d-%H%M%S-%f")
    destination = source.parent / "backups" / f"{source.stem}-pre-migration-{timestamp}.db"
    destination.parent.mkdir(parents=True, exist_ok=True)
    _sqlite_backup(source, destination)
    return destination


def recover_interrupted_restore(data_dir: str | Path | None = None) -> None:
    """Undo a restore that was killed halfway. Call it before the data is used.

    It costs one look at the folder when there is nothing to do, waits for a restore that is still
    running, and can itself be killed: the journal stays until everything is back.
    """
    target = Path(data_dir) if data_dir is not None else default_data_dir()
    if not work_folder(target).exists():
        return
    target = target.resolve()
    with restore_lock(target):
        _undo_interrupted(target)


def _undo_interrupted(target: Path) -> None:
    if not has_journal(target):  # it stopped before the first change, or after the last one
        delete_work_folder(target)
        return
    safety_copy, undone = "", False
    try:
        journal = read_journal(target)
        safety_copy = journal.safety_copy
        found = [
            (resolve_within(target, safe_relative(entry.path)), copy)
            for index, entry in enumerate(journal.entries)
            if (copy := previous_copy(target, index)).exists() or not entry.existed
        ]
        if not _roll_back(found):
            raise UnfinishedRestoreError(_still_unfinished(safety_copy))
        undone = len(found) == len(journal.entries)
    except OSError as exc:
        raise UnfinishedRestoreError(_still_unfinished(safety_copy)) from exc
    except ValueError:  # somebody changed the journal: only the safety copy can help
        pass
    finally:
        forget_verified_databases()
    try:
        write_notice(target, RestoreNotice(undone=undone, safety_copy=safety_copy))
        delete_journal(target)
    except OSError as exc:
        raise UnfinishedRestoreError(_still_unfinished(safety_copy)) from exc
    delete_work_folder(target)


def _still_unfinished(safety_copy: str) -> str:
    return (
        "Uma restauração foi interrompida e ainda não consegui desfazer o que ela mudou. Feche "
        "outros programas que usam os dados do SotuHire, confira se há espaço no disco e tente de "
        f"novo. A cópia de segurança feita antes é {safety_copy or 'a mais recente'}."
    )


def restore_backup(
    archive_path: Path,
    *,
    destination: str | Path | None = None,
    dry_run: bool = True,
) -> RestoreResult:
    """Validate and optionally restore a backup after creating a safety copy."""
    archive = archive_path.resolve()
    target = (Path(destination) if destination is not None else default_data_dir()).resolve()
    if not archive.is_file():
        raise FileNotFoundError(f"Backup não encontrado: {archive}")
    with zipfile.ZipFile(archive) as bundle:
        manifest = _read_manifest(bundle)
        _validate_manifest_compatibility(manifest)
        if manifest.schema_version > LATEST_SCHEMA_VERSION:
            raise ValueError(
                f"Schema {manifest.schema_version} é mais novo que o suportado "
                f"({LATEST_SCHEMA_VERSION})."
            )
        members = {item.filename: item for item in bundle.infolist()}
        declared_paths = [item.path for item in manifest.files]
        if len(declared_paths) != len(set(declared_paths)):
            raise ValueError("Backup contém caminhos duplicados no manifesto.")
        safe_paths = {item.path: _safe_relative_path(item.path) for item in manifest.files}
        for item in manifest.files:
            relative = safe_paths[item.path]
            if not _allowed(relative, relative) and not _skipped_on_restore(relative):
                raise ValueError(f"Backup contém caminho proibido: {item.path}")
            member = members.get(item.path)
            if member is None:
                raise ValueError(f"Arquivo declarado ausente no backup: {item.path}")
            if member.file_size != item.size:
                raise ValueError(f"Tamanho divergente: {item.path}")
            digest = hashlib.sha256(bundle.read(member)).hexdigest()
            if digest != item.sha256:
                raise ValueError(f"Checksum inválido: {item.path}")
        _validate_sqlite_members(bundle, manifest)
        damaged = _damaged_json(bundle, manifest)

        result = RestoreResult(
            archive_path=archive,
            destination=target,
            dry_run=dry_run,
            files_validated=len(manifest.files),
            excluded_files=listed_exclusions(manifest),
            warnings=archive_warnings(manifest),
        )
        if damaged:
            result.warnings.append(
                f"Estão danificados na cópia e não serão restaurados: {', '.join(damaged)}."
            )
        if dry_run:
            return result

        with restore_lock(target):
            _undo_interrupted(target)
            safety: BackupResult | None = None
            if any(not item.name.startswith(".") for item in target.iterdir()):
                safety = create_backup(data_dir=target)
                result.pre_restore_backup = safety.archive_path
                if missing := missing_data_files(safety.manifest):
                    result.warnings.append(
                        f"A cópia de segurança feita antes ficou sem: {', '.join(missing)}."
                    )
            kept = {name: path for name, path in safe_paths.items() if name not in damaged}
            result.files_restored = _install(bundle, manifest, kept, target, result)
            if safety is not None and (
                later := sorted(
                    {item.path for item in safety.manifest.files}
                    - {item.path for item in manifest.files}
                )
            ):
                # Deleting what the archive does not know would lose work made after it.
                result.warnings.append(
                    f"Não estavam na cópia e continuam aqui: {', '.join(later)}."
                )
        return result


def _damaged_json(bundle: zipfile.ZipFile, manifest: BackupManifest) -> list[str]:
    """Files whose bytes are the ones backed up and still are not JSON: they would block the app."""
    damaged = []
    for item in manifest.files:
        if Path(item.path).suffix.casefold() != ".json":
            continue
        try:
            json.loads(bundle.read(item.path))
        except (ValueError, RecursionError):
            damaged.append(item.path)
    return damaged


def _install(
    bundle: zipfile.ZipFile,
    manifest: BackupManifest,
    safe_paths: dict[str, Path],
    target: Path,
    result: RestoreResult,
) -> int:
    """Put every file in place, or none: on any failure the previous files come back."""
    names = [
        item.path
        for item in manifest.files
        # Archives made before 2.2 may carry the marker of a store that was blocked.
        if item.path in safe_paths
        and not is_degraded_marker(safe_paths[item.path].name)
        and not _skipped_on_restore(safe_paths[item.path])
    ]
    # Databases first: they are the ones another program is likely to be holding.
    names.sort(key=lambda name: safe_paths[name].suffix.casefold() not in _DATABASE_SUFFIXES)
    destinations = {name: resolve_within(target, safe_paths[name]) for name in names}
    incoming = {name: work_folder(target) / f"incoming-{i}" for i, name in enumerate(names)}
    safety = result.pre_restore_backup.name if result.pre_restore_backup else ""
    installed: list[tuple[Path, Path]] = []
    try:
        # Not in the system's temporary folder: a killed restore would leave the data there.
        work_folder(target).mkdir(mode=0o700)
        entries = []
        for index, name in enumerate(names):
            incoming[name].write_bytes(bundle.read(name))
            entries.append(JournalEntry(path=name, existed=destinations[name].exists()))
            _keep_previous(destinations[name], previous_copy(target, index))
        write_journal(target, RestoreJournal(safety_copy=safety, entries=entries))
        for index, name in enumerate(names):
            destination, copy = destinations[name], previous_copy(target, index)
            destination.parent.mkdir(parents=True, exist_ok=True)
            if destination.suffix.casefold() in _DATABASE_SUFFIXES:
                # One transaction: when it fails, the database has not changed.
                _install_database(incoming[name], destination)
                installed.append((destination, copy))
            else:
                installed.append((destination, copy))
                _put_in_place(incoming[name], destination)
        delete_notice(target)
        delete_journal(target)  # the restore is done here, and not before
    except Exception as exc:
        rolled_back = _roll_back(installed)
        if rolled_back:  # otherwise the journal stays, and the next access tries again
            delete_journal(target)
        raise RestoreFailedError(
            _failure_message(exc, safety=safety, rolled_back=rolled_back),
            safety_copy=safety,
            rolled_back=rolled_back,
        ) from exc
    except BaseException:  # Ctrl+C on the command line: it may come between any two lines above
        _undo_interrupted(target)
        raise
    finally:
        # The restored database is new content: never trust an earlier verification of it.
        forget_verified_databases()
        if not has_journal(target):
            delete_work_folder(target)
    return len(names)


def _failure_message(exc: Exception, *, safety: str, rolled_back: bool) -> str:
    if not safety:  # nothing was there before
        return "A restauração parou por um erro. A pasta continua vazia, como estava."
    if not rolled_back:
        return (
            "A restauração parou no meio e parte dos dados pode estar misturada. "
            f"Restaure a cópia de segurança feita antes: {safety}."
        )
    if isinstance(exc, PermissionError | TimeoutError | sqlite3.OperationalError):
        return (
            "Outro programa está usando os dados locais e a restauração parou. Tudo voltou a ser "
            f"como estava. A cópia de segurança feita antes é {safety}."
        )
    return (
        "A restauração parou por um erro. Tudo voltou a ser como estava. "
        f"A cópia de segurança feita antes é {safety}."
    )


def _keep_previous(destination: Path, copy: Path) -> None:
    marker = destination.with_name(degraded_marker_name(destination.name))
    if marker.exists():  # a store that was blocked goes back to being blocked
        retry_io(lambda: shutil.copyfile(marker, copy.with_suffix(".marker")))
    if not destination.exists():
        return
    if destination.suffix.casefold() in _DATABASE_SUFFIXES:
        try:
            _sqlite_backup(destination, copy)
        except sqlite3.DatabaseError:  # damaged: keep its bytes as they are
            shutil.copy2(destination, copy)
        return
    retry_io(lambda: shutil.copyfile(destination, copy))


def _put_in_place(source: Path, destination: Path) -> None:
    if destination.suffix.casefold() in _JSON_SUFFIXES:
        replace_json_store(source, destination)
    else:
        retry_io(lambda: source.replace(destination))


def _roll_back(installed: Sequence[tuple[Path, Path]]) -> bool:
    """Undo in reverse order. A file that did not exist before is removed again."""
    complete = True
    for destination, copy in reversed(installed):
        try:
            if destination.suffix.casefold() in _JSON_SUFFIXES:
                marker = copy.with_suffix(".marker")
                put_back_json_store(
                    destination,
                    copy.read_bytes() if copy.exists() else None,
                    marker=marker.read_bytes() if marker.exists() else None,
                )
            elif not copy.exists():
                retry_io(lambda path=destination: path.unlink(missing_ok=True))
                _delete_wal(destination)
            elif destination.suffix.casefold() in _DATABASE_SUFFIXES:
                _install_database(copy, destination)
            else:
                retry_io(lambda origin=copy, path=destination: shutil.copyfile(origin, path))
                flush(destination)
        except (OSError, RuntimeError, sqlite3.Error):
            complete = False
    return complete


def _install_database(source: Path, destination: Path) -> None:
    """Copy the pages in one SQLite transaction.

    Replacing the file fails on Windows while anything has it open, and leaves behind a `-wal` that
    belongs to the old content. A database that SQLite cannot open is replaced as a file.
    """
    if destination.exists():
        deadline = time.monotonic() + _DATABASE_SWAP_SECONDS

        def give_up(status: int, _remaining: int, _total: int) -> None:
            # Connection.backup repeats for as long as the database is busy: this is its only exit.
            if status != sqlite3.SQLITE_DONE and time.monotonic() >= deadline:
                raise TimeoutError("database is locked")

        try:
            with (
                closing(sqlite3.connect(source)) as origin,
                closing(sqlite3.connect(destination, timeout=1.0)) as live,
            ):
                origin.backup(live, progress=give_up, sleep=0.05)
            return
        except sqlite3.OperationalError:
            raise
        except sqlite3.DatabaseError:
            pass
        _keep_damaged(destination)
    swap = source.with_name(f"{source.name}.swap")
    shutil.copyfile(source, swap)
    flush(swap)
    # First, or a crash here would leave the old `-wal` to be applied to the new content.
    _delete_wal(destination)
    retry_io(lambda: swap.replace(destination))


def _delete_wal(database: Path) -> None:
    for suffix in ("-wal", "-shm"):
        sidecar = database.with_name(f"{database.name}{suffix}")
        retry_io(lambda path=sidecar: path.unlink(missing_ok=True))


def _read_manifest(bundle: zipfile.ZipFile) -> BackupManifest:
    try:
        payload = bundle.read("manifest.json")
    except KeyError as exc:
        raise ValueError("Backup sem manifest.json.") from exc
    return BackupManifest.model_validate_json(payload)


def _validate_manifest_compatibility(manifest: BackupManifest) -> None:
    if manifest.format_version != "1":
        raise ValueError(f"Formato de backup incompatível: {manifest.format_version}")
    current_major = _version_major(APP_VERSION)
    archive_major = _version_major(manifest.app_version)
    if archive_major > current_major:
        raise ValueError(
            f"Backup criado por versão incompatível do aplicativo: {manifest.app_version}"
        )


def _validate_sqlite_members(bundle: zipfile.ZipFile, manifest: BackupManifest) -> None:
    for item in manifest.files:
        relative = _safe_relative_path(item.path)
        if relative.suffix.casefold() not in {".db", ".sqlite", ".sqlite3"}:
            continue
        with tempfile.TemporaryDirectory(prefix="sotuhire-validate-db-") as directory:
            database = Path(directory) / "archive.db"
            database.write_bytes(bundle.read(item.path))
            try:
                with closing(
                    sqlite3.connect(f"file:{database.as_posix()}?mode=ro", uri=True)
                ) as connection:
                    integrity = connection.execute("PRAGMA integrity_check").fetchone()
                    if integrity is None or str(integrity[0]).casefold() != "ok":
                        raise ValueError(f"Banco SQLite corrompido no backup: {item.path}")
                    if connection.execute("PRAGMA foreign_key_check").fetchall():
                        raise ValueError(f"Banco SQLite contém referências inválidas: {item.path}")
                    if relative.name == "sotuhire.db":
                        actual_schema = _archived_schema_version(connection)
                        if actual_schema != manifest.schema_version:
                            raise ValueError(
                                "Schema do banco diverge do manifesto: "
                                f"{actual_schema} != {manifest.schema_version}"
                            )
            except sqlite3.DatabaseError as exc:
                raise ValueError(f"Banco SQLite inválido no backup: {item.path}") from exc


def _archived_schema_version(connection: sqlite3.Connection) -> int:
    history_exists = connection.execute(
        "SELECT 1 FROM sqlite_master WHERE type='table' AND name='migration_history'"
    ).fetchone()
    if history_exists is None:
        return 0
    history = connection.execute(
        "SELECT COALESCE(MAX(version), 0) FROM migration_history WHERE success = 1"
    ).fetchone()
    history_version = int(history[0]) if history is not None else 0
    metadata_exists = connection.execute(
        "SELECT 1 FROM sqlite_master WHERE type='table' AND name='schema_metadata'"
    ).fetchone()
    if metadata_exists is None:
        raise ValueError("Banco versionado sem schema_metadata.")
    metadata = connection.execute(
        "SELECT value FROM schema_metadata WHERE key='schema_version'"
    ).fetchone()
    try:
        metadata_version = int(metadata[0]) if metadata is not None else -1
    except (TypeError, ValueError):
        metadata_version = -1
    if metadata_version != history_version:
        raise ValueError("Schema divergente dentro do banco arquivado.")
    return history_version


def _version_major(value: str) -> int:
    try:
        return int(value.split(".", 1)[0])
    except (TypeError, ValueError) as exc:
        raise ValueError(f"Versão de aplicativo inválida no backup: {value}") from exc


def _safe_relative_path(value: str) -> Path:
    try:
        return safe_relative(value)
    except UnsafeStorePath as exc:
        raise ValueError(f"Caminho inseguro no backup: {value}") from exc


def _allowed(relative: Path, source: Path) -> bool:
    parts = {part.casefold() for part in relative.parts}
    name = relative.name.casefold()
    if parts & EXCLUDED_PARTS:
        return False
    if any(marker in name for marker in EXCLUDED_NAME_MARKERS):
        return False
    if ".local." in name or name.startswith("."):
        return False
    return source.suffix.casefold() in SUPPORTED_SUFFIXES


def _keep_damaged(database: Path) -> None:
    """The file SQLite could not open is about to be replaced: leave a copy among the backups."""
    timestamp = datetime.now(UTC).strftime("%Y%m%d-%H%M%S-%f")
    copy = database.parent / "backups" / f"{database.stem}-damaged-{timestamp}{database.suffix}"
    copy.parent.mkdir(parents=True, exist_ok=True)
    shutil.copy2(database, copy)


def _is_housekeeping(relative: Path) -> bool:
    name = relative.name.casefold()
    return (
        any(part.startswith(".") for part in relative.parts)
        or bool({part.casefold() for part in relative.parts} & _HOUSEKEEPING_PARTS)
        or name.endswith(_HOUSEKEEPING_SUFFIXES)
    )


def _skipped_on_restore(relative: Path) -> bool:
    return bool({part.casefold() for part in relative.parts} & _SKIPPED_ON_RESTORE)


def _without_credentials(content: bytes, *, suffix: str) -> bytes | None:
    """The content without real keys, or None when a key cannot be taken out safely.

    Text that only talks about credentials ("Authorization: OAuth2/OpenID" in a project or in a
    vacancy) is the person's data: it stays, and never costs them the whole store.
    """
    try:
        text = content.decode("utf-8")
    except UnicodeDecodeError:
        return None
    if suffix not in _JSON_SUFFIXES:
        return None if _CREDENTIAL_LINE.search(text) or contains_provider_secret(text) else content
    result = text
    try:
        if suffix == ".jsonl":
            records = [json.loads(line) if line.strip() else None for line in text.split("\n")]
            clean = [_redact_value(item) for item in records]
            if clean != records:
                result = "\n".join(
                    "" if item is None else json.dumps(item, ensure_ascii=False) for item in clean
                )
        else:
            payload = json.loads(text)
            redacted = _redact_value(payload)
            if redacted != payload:
                result = json.dumps(redacted, ensure_ascii=False, indent=2) + "\n"
    except (ValueError, RecursionError):  # already damaged: there is no structure to protect
        result = _redact_text(text)
    if contains_provider_secret(result):  # recognized only by what is written around it
        result = redact_provider_secrets(result)
    return content if result == text else result.encode("utf-8")


def _redact_value(value: object) -> object:
    if isinstance(value, dict):
        return {
            key: REDACTED
            if _is_credential_field(str(key)) and isinstance(item, str) and len(item.strip()) >= 8
            else _redact_value(item)
            for key, item in value.items()
        }
    if isinstance(value, list):
        return [_redact_value(item) for item in value]
    return _redact_text(value) if isinstance(value, str) else value


def _is_credential_field(name: str) -> bool:
    return name.casefold().replace("-", "_") in _CREDENTIAL_FIELDS


def _redact_text(text: str) -> str:
    if contains_provider_secret(text):
        text = redact_provider_secrets(text)
    return _CREDENTIAL_ASSIGNMENT.sub(_redact_assignment, text)


def _redact_assignment(match: re.Match[str]) -> str:
    value = match["value"]
    if not (any(char.isdigit() for char in value) and any(char.isalpha() for char in value)):
        return match[0]
    return f"{match[0][: -len(value)]}{REDACTED}"


def _sqlite_backup(source: Path, destination: Path) -> None:
    destination.parent.mkdir(parents=True, exist_ok=True)
    with (
        closing(sqlite3.connect(source)) as source_connection,
        closing(sqlite3.connect(destination)) as destination_connection,
    ):
        source_connection.backup(destination_connection)


def _sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()

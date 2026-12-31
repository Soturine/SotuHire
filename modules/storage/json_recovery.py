"""Recoverable JSON/JSONL persistence with explicit degraded state.

Three guarantees every file-backed store relies on:

* content that does not parse is quarantined and blocks writes; it is never read as "empty";
* an I/O error (another process holding the file) is retried and then reported, not quarantined;
* ``serialized_write`` / ``json_store_lock`` make read-modify-write exclusive across threads and
  local processes, so two edits never silently drop one another.
"""

from __future__ import annotations

import json
import os
import shutil
import sys
import threading
import time
from collections.abc import Callable, Iterator, Sequence
from contextlib import contextmanager
from datetime import UTC, datetime
from functools import wraps
from pathlib import Path
from typing import Any, Concatenate, ParamSpec, TypeVar
from uuid import uuid4

from pydantic import BaseModel, ConfigDict, Field

from modules.storage.safe_paths import UnsafeStorePath, ensure_within, resolved, safe_component

if sys.platform == "win32":
    import msvcrt
else:
    import fcntl

T = TypeVar("T")
S = TypeVar("S")
P = ParamSpec("P")
R = TypeVar("R")

# Windows refuses to open or replace a file while another handle is open; both clear in
# milliseconds. The budget is bounded so a real permission problem still surfaces.
_IO_RETRY_SECONDS = 2.0
_LOCK_TIMEOUT_SECONDS = 15.0
_MARKER_SUFFIX = ".degraded.json"

_LOCKS_GUARD = threading.Lock()
_LOCKS: dict[Path, _StoreLock] = {}


def _trusted_target(path: str | Path) -> Path:
    """Normalize an application-owned store path and reject special basenames."""
    raw = Path(path)
    safe_component(raw.name, label="arquivo")
    return ensure_within(raw.parent, raw)


class JsonStoreError(RuntimeError):
    """Base error for a JSON store that cannot safely continue."""


class JsonStoreCorruptionError(JsonStoreError):
    """Raised after invalid data has been quarantined."""

    def __init__(self, path: Path, quarantine_path: Path | None) -> None:
        self.path = path
        self.quarantine_path = quarantine_path
        super().__init__(f"Store JSON corrompido e bloqueado: {path}")


class JsonStoreWriteBlockedError(JsonStoreError):
    """Raised when degraded data would otherwise be overwritten."""


class JsonStoreUnavailableError(JsonStoreError):
    """Raised when a store cannot be read or locked right now; its content is untouched."""


class _StoreLock:
    """Reentrant per-thread lock paired with one OS lock for other local processes."""

    def __init__(self) -> None:
        self.thread_lock = threading.RLock()
        self.depth = 0
        self.descriptor = -1


class JsonStoreHealth(BaseModel):
    model_config = ConfigDict(extra="forbid")

    path: str
    status: str
    degraded_at: str = ""
    error_type: str = ""
    quarantine_path: str = ""
    backups: list[str] = Field(default_factory=list)


def load_json(
    path: str | Path,
    *,
    validator: Callable[[Any], T],
    default_factory: Callable[[], T],
) -> T:
    target = _trusted_target(path)
    _raise_if_degraded(target)
    if not target.exists():
        return default_factory()
    try:
        content = _read_text(target)
        return default_factory() if content is None else validator(json.loads(content))
    except (ValueError, TypeError) as exc:
        raise _quarantine(target, exc) from exc


def load_jsonl(
    path: str | Path,
    *,
    validator: Callable[[Any], T],
) -> list[T]:
    target = _trusted_target(path)
    _raise_if_degraded(target)
    if not target.exists():
        return []
    try:
        records: list[T] = []
        for line_number, line in enumerate((_read_text(target) or "").splitlines(), start=1):
            if not line.strip():
                continue
            try:
                records.append(validator(json.loads(line)))
            except (ValueError, TypeError) as exc:
                raise ValueError(f"Linha JSONL inválida: {line_number}") from exc
        return records
    except (ValueError, TypeError) as exc:
        raise _quarantine(target, exc) from exc


@contextmanager
def json_store_lock(path: str | Path) -> Iterator[None]:
    """Hold the store exclusively across threads and local processes (reentrant)."""
    target = _trusted_target(path)
    with _LOCKS_GUARD:
        lock = _LOCKS.setdefault(target, _StoreLock())
    if not lock.thread_lock.acquire(timeout=_LOCK_TIMEOUT_SECONDS):
        raise JsonStoreUnavailableError(f"Store JSON ocupado: {target.name}")
    try:
        if lock.depth == 0:
            lock.descriptor = _acquire_file_lock(target)
        lock.depth += 1
        try:
            yield
        finally:
            lock.depth -= 1
            if lock.depth == 0:
                _release_file_lock(lock.descriptor)
                lock.descriptor = -1
    finally:
        lock.thread_lock.release()


def serialized_write(
    method: Callable[Concatenate[S, P], R],
) -> Callable[Concatenate[S, P], R]:
    """Run a read-modify-write method while holding the lock of its store.

    Works on a store (``self.path``) and on a service that owns one (``self.store.path``). Never
    decorate a method that waits on the network: the lock is for local work only.
    """

    @wraps(method)
    def locked(self: S, /, *args: P.args, **kwargs: P.kwargs) -> R:
        store: Any = getattr(self, "store", self)
        with json_store_lock(store.path):
            return method(self, *args, **kwargs)

    return locked


def atomic_write_json(path: str | Path, payload: object, *, backups: int = 3) -> Path:
    return atomic_write_text(
        path,
        json.dumps(payload, ensure_ascii=False, indent=2, default=str) + "\n",
        backups=backups,
    )


def atomic_write_jsonl(path: str | Path, payloads: Sequence[object], *, backups: int = 3) -> Path:
    content = "\n".join(json.dumps(item, ensure_ascii=False, default=str) for item in payloads)
    return atomic_write_text(path, content + ("\n" if content else ""), backups=backups)


def atomic_write_text(
    path: str | Path,
    content: str,
    *,
    backups: int = 3,
    allow_degraded: bool = False,
    private: bool = False,
) -> Path:
    """Replace a file in one step. ``backups=0`` keeps no copy, for caches and secrets."""
    target = _trusted_target(path)
    with json_store_lock(target):
        if not allow_degraded:
            _raise_if_degraded(target)
        if backups > 0 and target.exists():
            retry_io(lambda: _create_backup(target, keep=backups))
        temporary = target.with_name(f".{target.name}.{uuid4().hex}.tmp")
        try:
            if private:  # readable by the owner only from its first byte
                os.close(os.open(temporary, os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o600))
            with temporary.open("w", encoding="utf-8", newline="\n") as stream:
                stream.write(content)
                stream.flush()
                os.fsync(stream.fileno())
            retry_io(lambda: os.replace(temporary, target))
        finally:
            temporary.unlink(missing_ok=True)
    return target


def replace_json_store(source: Path, path: str | Path) -> None:
    """Install an already validated copy of a store and lift its degraded block."""
    target = _trusted_target(path)
    with json_store_lock(target):
        retry_io(lambda: os.replace(source, target))
        _marker_path(target).unlink(missing_ok=True)


def put_back_json_store(
    path: str | Path, content: bytes | None, *, marker: bytes | None = None
) -> None:
    """Undo ``replace_json_store``: the previous bytes and block, or no file when there was none."""
    target = _trusted_target(path)
    with json_store_lock(target):
        for item, previous in ((_marker_path(target), marker), (target, content)):
            if previous is None:
                retry_io(lambda item=item: item.unlink(missing_ok=True))
                continue
            temporary = item.with_name(f".{item.name}.{uuid4().hex}.tmp")
            try:
                with temporary.open("wb") as stream:
                    stream.write(previous)
                    stream.flush()
                    os.fsync(stream.fileno())
                retry_io(lambda item=item, source=temporary: os.replace(source, item))
            finally:
                temporary.unlink(missing_ok=True)


def degraded_marker_name(store_name: str) -> str:
    """The file that blocks a store after its content was quarantined."""
    return f"{store_name}{_MARKER_SUFFIX}"


def degraded_store_name(marker_name: str) -> str:
    """The store a degraded marker belongs to."""
    return marker_name[: -len(_MARKER_SUFFIX)]


def is_degraded_marker(name: str) -> bool:
    """Tell the block marker apart from user data (it must not travel in a backup)."""
    return name.casefold().endswith(_MARKER_SUFFIX)


def json_store_health(path: str | Path) -> JsonStoreHealth:
    target = _trusted_target(path)
    marker = _marker_path(target)
    metadata: dict[str, Any] = {}
    if marker.exists():
        try:
            loaded = json.loads(marker.read_text(encoding="utf-8"))
            metadata = loaded if isinstance(loaded, dict) else {}
        except (OSError, ValueError):
            metadata = {"error_type": "UnreadableDegradedMarker"}
    return JsonStoreHealth(
        path=str(target),
        status="degraded" if marker.exists() else "healthy",
        degraded_at=str(metadata.get("degraded_at", "")),
        error_type=str(metadata.get("error_type", "")),
        quarantine_path=str(metadata.get("quarantine_path", "")),
        backups=[str(item) for item in _backup_files(target)],
    )


def restore_json_store(
    path: str | Path,
    source: str | Path,
    *,
    json_lines: bool = False,
    store_root: str | Path | None = None,
) -> Path:
    """Explicitly restore a valid backup and clear the degraded marker."""
    target = _trusted_target(path)
    root = Path(store_root).resolve() if store_root is not None else target.parent.resolve()
    target = ensure_within(root, target)
    source_path = ensure_within(root, source)
    allowed_source_roots = (
        (target.parent / ".backups").resolve(),
        (target.parent / ".quarantine").resolve(),
    )
    if not any(_is_within(candidate_root, source_path) for candidate_root in allowed_source_roots):
        raise UnsafeStorePath("Restore permitido somente de backup ou quarantine do store.")
    content = source_path.read_text(encoding="utf-8")
    if json_lines:
        for line in content.splitlines():
            if line.strip():
                json.loads(line)
    else:
        json.loads(content)
    atomic_write_text(target, content, allow_degraded=True)
    _marker_path(target).unlink(missing_ok=True)
    return target


def retry_io(action: Callable[[], T]) -> T:
    """Repeat an action refused by a short-lived handle; other errors pass through."""
    deadline = time.monotonic() + _IO_RETRY_SECONDS
    delay = 0.002
    while True:
        try:
            return action()
        except PermissionError:
            if time.monotonic() >= deadline:
                raise
            time.sleep(delay)
            delay = min(delay * 2, 0.05)


def _read_text(path: Path) -> str | None:
    """Return the content, ``None`` when it vanished, or report it as unavailable."""
    try:
        return retry_io(lambda: path.read_text(encoding="utf-8"))
    except FileNotFoundError:
        return None
    except OSError as exc:
        raise JsonStoreUnavailableError(
            f"Store JSON indisponível para leitura: {path.name}"
        ) from exc


def _acquire_file_lock(target: Path) -> int:
    target.parent.mkdir(parents=True, exist_ok=True)
    # Dot-prefixed, so backups and exports skip it. It stays on disk: removing it would let two
    # processes lock different inodes.
    descriptor = os.open(target.with_name(f".{target.name}.lock"), os.O_RDWR | os.O_CREAT, 0o600)
    deadline = time.monotonic() + _LOCK_TIMEOUT_SECONDS
    try:
        while not _try_lock(descriptor):
            if time.monotonic() >= deadline:
                raise JsonStoreUnavailableError(
                    f"Store JSON em uso por outro processo: {target.name}"
                )
            time.sleep(0.01)
    except BaseException:
        os.close(descriptor)
        raise
    return descriptor


def _try_lock(descriptor: int) -> bool:
    try:
        if sys.platform == "win32":
            os.lseek(descriptor, 0, os.SEEK_SET)
            msvcrt.locking(descriptor, msvcrt.LK_NBLCK, 1)
        else:
            fcntl.flock(descriptor, fcntl.LOCK_EX | fcntl.LOCK_NB)
    except OSError:
        return False
    return True


def _release_file_lock(descriptor: int) -> None:
    try:
        if sys.platform == "win32":
            os.lseek(descriptor, 0, os.SEEK_SET)
            msvcrt.locking(descriptor, msvcrt.LK_UNLCK, 1)
        else:
            fcntl.flock(descriptor, fcntl.LOCK_UN)
    finally:
        os.close(descriptor)


def _quarantine(path: Path, error: BaseException) -> JsonStoreCorruptionError:
    quarantine_path: Path | None = None
    path.parent.mkdir(parents=True, exist_ok=True)
    if path.exists():
        quarantine_dir = path.parent / ".quarantine"
        quarantine_dir.mkdir(parents=True, exist_ok=True)
        quarantine_path = quarantine_dir / (f"{path.name}.{_timestamp()}.{uuid4().hex}.corrupt")
        try:
            os.replace(path, quarantine_path)
        except OSError:
            quarantine_path = None
    marker_payload = {
        "status": "degraded",
        "degraded_at": datetime.now(UTC).isoformat(),
        "error_type": type(error).__name__,
        "quarantine_path": str(quarantine_path or ""),
    }
    _write_marker(_marker_path(path), marker_payload)
    return JsonStoreCorruptionError(path, quarantine_path)


def _raise_if_degraded(path: Path) -> None:
    if _marker_path(path).exists():
        raise JsonStoreWriteBlockedError(
            f"Store em estado degraded; execute restore explícito antes de gravar: {path}"
        )


def _marker_path(path: Path) -> Path:
    return path.with_name(degraded_marker_name(path.name))


def _create_backup(path: Path, *, keep: int) -> None:
    backup_dir = path.parent / ".backups"
    backup_dir.mkdir(parents=True, exist_ok=True)
    destination = backup_dir / f"{path.name}.{_timestamp()}.{uuid4().hex}.bak"
    shutil.copy2(path, destination)
    for expired in _backup_files(path)[keep:]:
        expired.unlink(missing_ok=True)


def _backup_files(path: Path) -> list[Path]:
    backup_dir = path.parent / ".backups"
    if not backup_dir.exists():
        return []
    prefix = f"{path.name}."
    return sorted(
        (
            candidate
            for candidate in backup_dir.iterdir()
            if candidate.is_file()
            and candidate.name.startswith(prefix)
            and candidate.name.endswith(".bak")
            and ensure_within(backup_dir, candidate) == resolved(candidate)
        ),
        reverse=True,
    )


def _is_within(root: Path, candidate: Path) -> bool:
    try:
        candidate.relative_to(root)
    except ValueError:
        return False
    return True


def _write_marker(path: Path, payload: dict[str, str]) -> None:
    temporary = path.with_name(f".{path.name}.{uuid4().hex}.tmp")
    try:
        with temporary.open("w", encoding="utf-8", newline="\n") as stream:
            json.dump(payload, stream, ensure_ascii=False, indent=2)
            stream.write("\n")
            stream.flush()
            os.fsync(stream.fileno())
        os.replace(temporary, path)
    finally:
        temporary.unlink(missing_ok=True)


def _timestamp() -> str:
    return datetime.now(UTC).strftime("%Y%m%dT%H%M%S%fZ")


__all__ = [
    "JsonStoreCorruptionError",
    "JsonStoreError",
    "JsonStoreHealth",
    "JsonStoreUnavailableError",
    "JsonStoreWriteBlockedError",
    "atomic_write_json",
    "atomic_write_jsonl",
    "atomic_write_text",
    "degraded_marker_name",
    "degraded_store_name",
    "is_degraded_marker",
    "json_store_health",
    "json_store_lock",
    "load_json",
    "load_jsonl",
    "put_back_json_store",
    "replace_json_store",
    "restore_json_store",
    "retry_io",
    "serialized_write",
]

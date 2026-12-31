"""What a restore writes down before it changes the data, so that a killed one can be undone.

While a restore runs, ``<data>/.restore`` holds the incoming files, a copy of every file about to be
replaced and, once all of them are on the disk, ``journal.json``. Deleting the journal is what makes
a restore count as done. The journal has file names only: never content, never keys.
"""

from __future__ import annotations

import os
import shutil
from contextlib import AbstractContextManager, suppress
from datetime import UTC, datetime, timedelta
from pathlib import Path

from pydantic import BaseModel, ConfigDict, Field

from modules.storage.json_recovery import json_store_lock, retry_io

_WORK_FOLDER = ".restore"
_JOURNAL = "journal.json"
_NOTICE = ".restore-notice.json"
_NOTICE_DAYS = 7


class JournalEntry(BaseModel):
    model_config = ConfigDict(extra="forbid")

    path: str
    existed: bool  # without it, a copy that got lost would read as "there was no such file"


class RestoreJournal(BaseModel):
    model_config = ConfigDict(extra="forbid")

    safety_copy: str = ""
    entries: list[JournalEntry] = Field(default_factory=list)


class RestoreNotice(BaseModel):
    """An interrupted restore that was dealt with and that the person still has to hear about."""

    model_config = ConfigDict(extra="forbid")

    at: datetime = Field(default_factory=lambda: datetime.now(UTC))
    undone: bool
    safety_copy: str = ""


def restore_lock(target: Path) -> AbstractContextManager[None]:
    """Held for a whole restore. The system frees it when the process dies: that is how a restore
    in progress is told apart from an interrupted one."""
    return json_store_lock(target / "restore")


def work_folder(target: Path) -> Path:
    return target / _WORK_FOLDER


def previous_copy(target: Path, index: int) -> Path:
    return work_folder(target) / f"previous-{index}"


def has_journal(target: Path) -> bool:
    return (work_folder(target) / _JOURNAL).exists()


def write_journal(target: Path, journal: RestoreJournal) -> None:
    """From here on the restore may be half done: everything needed to undo it is on the disk."""
    folder = work_folder(target)
    for path in folder.iterdir():
        flush(path)
    _write(folder / _JOURNAL, journal)


def read_journal(target: Path) -> RestoreJournal:
    content = retry_io((work_folder(target) / _JOURNAL).read_bytes)
    return RestoreJournal.model_validate_json(content)


def delete_journal(target: Path) -> None:
    if not has_journal(target):
        return
    retry_io((work_folder(target) / _JOURNAL).unlink)
    _flush_folder(work_folder(target))


def delete_work_folder(target: Path) -> None:
    """Without a journal nothing depends on it. What cannot go now goes at the next access."""
    shutil.rmtree(work_folder(target), ignore_errors=True)


def write_notice(target: Path, notice: RestoreNotice) -> None:
    _write(target / _NOTICE, notice)


def read_notice(target: Path) -> RestoreNotice | None:
    """What was undone is news for some days; what could not be undone stays until a restore."""
    try:
        notice = RestoreNotice.model_validate_json((target / _NOTICE).read_bytes())
    except (OSError, ValueError):
        return None
    recent = datetime.now(UTC) - notice.at < timedelta(days=_NOTICE_DAYS)
    return notice if recent or not notice.undone else None


def delete_notice(target: Path) -> None:
    with suppress(OSError):  # an old notice is no reason to stop a restore
        (target / _NOTICE).unlink(missing_ok=True)


def _write(path: Path, payload: BaseModel) -> None:
    temporary = path.with_name(f"{path.name}.tmp")
    temporary.write_text(payload.model_dump_json(indent=2), encoding="utf-8")
    flush(temporary)
    retry_io(lambda: os.replace(temporary, path))
    _flush_folder(path.parent)


def flush(path: Path) -> None:
    with path.open("rb+") as stream:
        os.fsync(stream.fileno())


def _flush_folder(folder: Path) -> None:
    if os.name == "nt":  # Windows has no way to ask this of a folder
        return
    descriptor = os.open(folder, os.O_RDONLY)
    try:
        os.fsync(descriptor)
    finally:
        os.close(descriptor)

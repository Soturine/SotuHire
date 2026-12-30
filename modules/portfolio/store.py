"""Atomic local store for project analysis reports."""

from __future__ import annotations

from pathlib import Path

from modules.core.entity_identity import project_identity
from modules.portfolio.schemas import ProjectAnalysisRecord
from modules.storage.database import default_data_dir
from modules.storage.json_recovery import atomic_write_jsonl, load_jsonl, serialized_write


class ProjectAnalysisStore:
    """Persist one latest analysis per normalized public project URL."""

    def __init__(self, path: str | Path | None = None) -> None:
        self.path = (
            Path(path)
            if path is not None
            else default_data_dir() / "portfolio/project-analyses.jsonl"
        )

    def list(self) -> list[ProjectAnalysisRecord]:
        return load_jsonl(self.path, validator=ProjectAnalysisRecord.model_validate)

    @serialized_write
    def save(self, record: ProjectAnalysisRecord) -> ProjectAnalysisRecord:
        records = self.list()
        identity = project_identity(
            url=record.payload.url,
            owner=record.payload.owner,
            repo=record.payload.repo,
            title=record.payload.title,
        )
        for index, current in enumerate(records):
            current_identity = project_identity(
                url=current.payload.url,
                owner=current.payload.owner,
                repo=current.payload.repo,
                title=current.payload.title,
            )
            if current_identity == identity:
                records[index] = record
                break
        else:
            records.append(record)
        atomic_write_jsonl(self.path, [item.model_dump(mode="json") for item in records])
        return record

"""Resume ingestion adapter from secure document extraction to canonical review drafts."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Literal, cast

from modules.application_lab.models import MasterResume, ResumeEntry, ResumeSection, utc_now
from modules.core.text_utils import text_language
from modules.parsers.document_ingestion import (
    DocumentSection,
    IngestedDocument,
    LocalDocumentIngestionPipeline,
)
from modules.parsers.resume_parser import names_a_period, split_header
from modules.storage.database import connect_database, default_database_path
from modules.storage.migrations import ensure_database

# Section kinds of the document parser, as the sections the editor and the templates know.
_SECTION_TYPES = {
    "header": "contact",
    "contact": "contact",
    "summary": "summary",
    "experiences": "experience",
    "education": "education",
    "projects": "projects",
    "courses": "certifications",
    "certifications": "certifications",
    "skills": "skills",
    "soft_skills": "skills",
    "languages": "languages",
    "links": "contact",
    "publications": "publications",
    "awards": "awards",
    "volunteer": "volunteer",
    "interests": "interests",
    "references": "references",
}


_Part = tuple[str, str, list[tuple[str, list[int]]]]  # type, title and (text, pages) of entries


def _parts(section: DocumentSection, all_pages: list[int]) -> list[_Part]:
    """The draft sections of one document section: only the contact of the header is contact."""
    section_type = _SECTION_TYPES.get(section.kind, "imported")
    entries = [(entry.content, entry.pages) for entry in section.entries] or [
        (section.content, all_pages)
    ]
    if section.kind != "header":
        return [(section_type, section.title, [entry for entry in entries if entry[0]])]
    lines = section.content.splitlines()
    contact, rest = split_header(lines)
    pages = entries[0][1]
    parts: list[_Part] = [(section_type, section.title, [("\n".join(contact), pages)])]
    if rest:
        text = "\n".join(rest)
        if any(names_a_period(line) for line in rest):
            parts.append(("imported", "Conteúdo", [(text, pages)]))
        else:
            title = "Summary" if text_language(text) == "en" else "Apresentação"
            parts.append(("summary", title, [(text, pages)]))
    return [part for part in parts if part[2][0][0]]


class ResumeIngestionService:
    def __init__(self, database_path: str | Path | None = None) -> None:
        self.database_path = (
            Path(database_path) if database_path is not None else default_database_path()
        )
        self.pipeline = LocalDocumentIngestionPipeline()

    def ingest(self, filename: str, content: bytes) -> tuple[IngestedDocument, MasterResume]:
        """Extract locally, persist provenance and return an unconfirmed editor draft."""
        document = self.pipeline.ingest(filename, content)
        refs = {item.location["page"]: item.source_ref for item in document.provenance}
        source_refs = list(refs.values())
        sections = [
            ResumeSection(
                section_type=section_type,
                title=title,
                position=position,
                entries=[
                    ResumeEntry(
                        entry_type="imported_block",
                        content=text,
                        position=index,
                        source_refs=[refs[page] for page in pages if page in refs],
                        confirmed_by_user=False,
                    )
                    for index, (text, pages) in enumerate(entries)
                ],
            )
            for position, (section_type, title, entries) in enumerate(
                part
                for section in document.sections
                for part in _parts(section, [page.number for page in document.pages])
            )
        ]
        source_type = cast(
            Literal["manual", "profile", "pdf", "docx", "txt", "json_resume"],
            {"json": "json_resume", "html": "txt"}.get(
                document.document_type, document.document_type
            ),
        )
        draft = MasterResume(
            title=Path(filename).stem or "Currículo importado",
            raw_text="\n\n".join(document.text_blocks),
            source_type=source_type,
            source_refs=source_refs,
            sections=sections,
            validation_warnings=[
                *document.warnings,
                "Conteúdo importado permanece sourced até confirmação explícita no editor.",
            ],
        )
        self._save_ingestion(document)
        return document, draft

    def _save_ingestion(self, document: IngestedDocument) -> None:
        ensure_database(self.database_path)
        now = utc_now().isoformat()
        with connect_database(self.database_path) as connection:
            connection.execute(
                """INSERT INTO document_ingestions
                (ingestion_id, document_id, file_name, media_type, byte_size, content_hash,
                 status, provenance, extraction_result, warnings, created_at)
                VALUES (?, NULL, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                ON CONFLICT(ingestion_id) DO UPDATE SET
                    status = excluded.status, provenance = excluded.provenance,
                    extraction_result = excluded.extraction_result, warnings = excluded.warnings""",
                (
                    document.document_id,
                    str(document.provenance[0].location.get("file_name", ""))
                    if document.provenance
                    else "",
                    document.media_type,
                    document.byte_size,
                    document.source_hash,
                    document.status,
                    json.dumps(
                        [item.model_dump(mode="json") for item in document.provenance],
                        ensure_ascii=False,
                        sort_keys=True,
                    ),
                    json.dumps(
                        document.model_dump(mode="json"),
                        ensure_ascii=False,
                        sort_keys=True,
                    ),
                    json.dumps(document.warnings, ensure_ascii=False),
                    now,
                ),
            )


__all__ = ["ResumeIngestionService"]

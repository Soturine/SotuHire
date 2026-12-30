"""Local deduplicated store for collected public opportunities."""

from __future__ import annotations

from pathlib import Path

from pydantic import BaseModel, ConfigDict

from modules.core.opportunity_identity import same_opportunity
from modules.scraping.dedupe import find_duplicate, opportunity_identity
from modules.scraping.schemas import ScrapedOpportunity
from modules.storage.database import default_data_dir
from modules.storage.json_recovery import atomic_write_json, load_json, serialized_write


class StoreSummary(BaseModel):
    model_config = ConfigDict(extra="forbid")

    new_count: int = 0
    duplicate_count: int = 0
    updated_count: int = 0


class OpportunityStore:
    """Persist collected opportunities and update changed duplicates."""

    def __init__(self, path: str | Path | None = None) -> None:
        self.path = (
            Path(path) if path is not None else default_data_dir() / "sotuhire-opportunities.json"
        )

    def list(self) -> list[ScrapedOpportunity]:
        return load_json(self.path, validator=_opportunities, default_factory=lambda: [])

    @serialized_write
    def save_many(self, incoming: list[ScrapedOpportunity]) -> StoreSummary:
        current = self.list()
        summary = StoreSummary()
        seen: dict[str, list[ScrapedOpportunity]] = {}
        for item in current:
            _index(item, seen)
        for opportunity in incoming:
            duplicate = find_duplicate(opportunity, seen)
            existing_index = next(
                (
                    index
                    for index, known in enumerate(current)
                    if known is duplicate
                    or (
                        duplicate is None
                        and same_opportunity(
                            left_title=known.title,
                            left_company=known.company or "",
                            left_urls=[known.source_url],
                            right_title=opportunity.title,
                            right_company=opportunity.company or "",
                            right_url=opportunity.source_url,
                        )
                    )
                ),
                None,
            )
            if existing_index is None:
                current.append(opportunity)
                _index(opportunity, seen)
                summary.new_count += 1
            elif current[existing_index].content_hash != opportunity.content_hash:
                current[existing_index] = opportunity
                _index(opportunity, seen)
                summary.updated_count += 1
            else:
                summary.duplicate_count += 1
        self._write(current)
        return summary

    def _write(self, opportunities: list[ScrapedOpportunity]) -> None:
        atomic_write_json(self.path, [item.model_dump(mode="json") for item in opportunities])


def _index(item: ScrapedOpportunity, seen: dict[str, list[ScrapedOpportunity]]) -> None:
    for identity in opportunity_identity(item):
        seen.setdefault(identity, []).append(item)


def _opportunities(payload: object) -> list[ScrapedOpportunity]:
    if not isinstance(payload, list):
        raise ValueError("Oportunidades locais devem conter uma lista JSON.")
    return [ScrapedOpportunity.model_validate(item) for item in payload]

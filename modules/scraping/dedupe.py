"""Opportunity identity and deduplication helpers."""

from __future__ import annotations

import hashlib

from modules.core.entity_identity import normalize_entity_url
from modules.core.opportunity_identity import same_opportunity
from modules.scraping.schemas import ScrapedOpportunity


def normalize_url(url: str) -> str:
    """Remove fragments and common tracking parameters from a source URL."""
    return normalize_entity_url(url)


def opportunity_identity(opportunity: ScrapedOpportunity) -> tuple[str, str, str]:
    """Return URL, semantic, and content identities."""
    semantic = "\0".join(
        [
            opportunity.title.strip().lower(),
            (opportunity.company or "").strip().lower(),
            opportunity.description.strip().lower(),
        ]
    )
    return (
        normalize_url(opportunity.source_url),
        hashlib.sha256(semantic.encode("utf-8")).hexdigest(),
        opportunity.content_hash,
    )


def deduplicate_opportunities(
    opportunities: list[ScrapedOpportunity],
) -> tuple[list[ScrapedOpportunity], int]:
    """Remove duplicates while preserving source order."""
    unique: list[ScrapedOpportunity] = []
    seen: dict[str, list[ScrapedOpportunity]] = {}
    duplicate_count = 0
    for opportunity in opportunities:
        if find_duplicate(opportunity, seen) is not None:
            duplicate_count += 1
            continue
        unique.append(opportunity)
        for identity in opportunity_identity(opportunity):
            seen.setdefault(identity, []).append(opportunity)
    return unique, duplicate_count


def find_duplicate(
    opportunity: ScrapedOpportunity, seen: dict[str, list[ScrapedOpportunity]]
) -> ScrapedOpportunity | None:
    """The same text, or the same address with the same role and employer, seen before."""
    url, semantic, content = opportunity_identity(opportunity)
    same_text = [*seen.get(semantic, []), *seen.get(content, [])]
    if same_text:
        return same_text[0]
    return next(
        (
            known
            for known in seen.get(url, [])
            if same_opportunity(
                left_title=known.title,
                left_company=known.company or "",
                left_urls=[known.source_url],
                right_title=opportunity.title,
                right_company=opportunity.company or "",
                right_url=opportunity.source_url,
            )
        ),
        None,
    )

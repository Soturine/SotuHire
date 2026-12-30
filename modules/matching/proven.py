"""Which requirements the confirmed facts of the Profile answer, without any vacancy text."""

from __future__ import annotations

from collections.abc import Iterable

from modules.ai.schemas.job_extraction import JobExtractionOutput, JobRequirement
from modules.ai.schemas.resume_extraction import ResumeExtractionOutput
from modules.matching.engine import analyze_match_v2
from modules.profile.models import UniversalCareerProfile


def proven_requirements(names: Iterable[str], profile: UniversalCareerProfile) -> set[str]:
    """The ``names`` that a confirmed fact meets; sensitive facts are never used."""
    facts = [
        f"{item.title}: {item.description or item.evidence}".rstrip(": ")
        for item in profile.items
        if item.confirmed_by_user and not item.sensitive
    ]
    wanted = list(dict.fromkeys(names))
    if not facts or not wanted:
        return set()
    result = analyze_match_v2(
        resume=ResumeExtractionOutput(),
        job=JobExtractionOutput(
            requirements=[JobRequirement(text=name, importance="required") for name in wanted]
        ),
        profile_items=facts,
    )
    met = {
        match.requirement.requirement_text
        for match in result.requirement_matches
        if match.match_status == "met"
    }
    return met.intersection(wanted)


__all__ = ["proven_requirements"]

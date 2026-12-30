"""Eligibility and diversity filters for calibrated career evidence."""

from __future__ import annotations

from collections import Counter
from typing import TypeVar

from modules.memory.feedback_calibration import NOT_USEFUL_TAG, USEFUL_TAG
from modules.memory.schemas import CareerEvidence, CareerMemoryItem

DEFAULT_LIMITS_BY_KIND = {
    "project": 2,
    "project_evidence": 2,
    "github_repo": 2,
    "github_profile": 1,
    "portfolio": 2,
    "commit_analysis": 1,
    "readme_analysis": 1,
    "experience": 2,
    "skill": 2,
    "job_analysis": 2,
    "opportunity": 1,
    "preference": 1,
    "education": 1,
    "resume": 1,
    "feedback": 1,
    "tracker_event": 1,
}
ScoreT = TypeVar("ScoreT")


# What SotuHire remembers about vacancies, results and wishes. None of it says what the person can do.
NOT_ABOUT_THE_PERSON = frozenset(
    {"opportunity", "job_analysis", "tracker_event", "feedback", "preference"}
)
# Kept from any public page someone opened, which may be another person's work.
NEEDS_CONFIRMATION = frozenset(
    {
        "github_profile",
        "github_repo",
        "portfolio",
        "project_evidence",
        "commit_analysis",
        "readme_analysis",
    }
)


def proves_the_person(item: CareerEvidence) -> bool:
    """Whether a remembered item may count towards a score.

    A saved vacancy used to come back as evidence and prove its own requirements: a cook's resume
    scored ATS 100 for a Python job as soon as that job was in the Tracker.
    """
    if item.kind in NOT_ABOUT_THE_PERSON:
        return False
    return item.confirmed_by_user or item.kind not in NEEDS_CONFIRMATION


def is_evidence_candidate(item: CareerMemoryItem) -> bool:
    """Exclude calibration-only feedback from evidence cards."""
    return not (
        item.kind == "feedback"
        and ({USEFUL_TAG, NOT_USEFUL_TAG} & {tag.casefold() for tag in item.tags})
    )


def limit_by_kind(
    ranked: list[tuple[CareerMemoryItem, ScoreT]],
    *,
    top_k: int,
    limits: dict[str, int] | None = None,
) -> list[tuple[CareerMemoryItem, ScoreT]]:
    """Keep results diverse by limiting evidence of each memory kind."""
    kind_limits = {**DEFAULT_LIMITS_BY_KIND, **(limits or {})}
    counts: Counter[str] = Counter()
    output: list[tuple[CareerMemoryItem, ScoreT]] = []
    for item, score in ranked:
        if counts[item.kind] >= kind_limits.get(item.kind, top_k):
            continue
        counts[item.kind] += 1
        output.append((item, score))
        if len(output) >= top_k:
            break
    return output

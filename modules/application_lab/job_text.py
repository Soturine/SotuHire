"""What a saved vacancy says, once, in the words of the ad."""

from __future__ import annotations

import re

from modules.storage.snapshots import JobSnapshot


def job_snapshot_text(job: JobSnapshot) -> str:
    """The vacancy as text for the local readers.

    The readers look for lines under "Requirements", so nothing else may look like one. Snapshots
    keep the ad twice (description and raw text) and our own fields as JSON; pasted together, the
    second copy's header and pieces such as ``{"modality": "unknown"`` were counted as
    requirements nobody asked for.
    """
    ad = [job.raw_text.strip(), job.description.strip()]
    if ad[1] in ad[0]:
        ad.pop()
    elif ad[0] in ad[1]:
        ad.pop(0)
    said = "\n".join(ad)
    known = said.casefold()
    lines = [
        value.strip()
        for value in (job.title, job.organization, job.location, *_labels(job))
        if value.strip()
    ]
    missing = [item for item in stated_requirements(job) if item.casefold() not in known]
    if missing:
        lines += ["Requisitos:", *(f"- {item}" for item in missing), ""]
    return "\n".join([*lines, said]).strip()


def stated_requirements(job: JobSnapshot) -> list[str]:
    """The requirements a vacancy carries as a list, apart from its text."""
    values: list[str] = []
    for key in (
        "requirements",
        "required_skills",
        "mandatory_requirements",
        "qualifications",
        "preferred_requirements",
    ):
        nested = job.structured_data.get(key)
        if isinstance(nested, list):
            values.extend(_requirement_text(item) for item in nested)
        elif isinstance(nested, str):
            values.extend(re.split(r"[\n;•]+", nested))
    return list(dict.fromkeys(value.strip() for value in values if value and value.strip()))


def _labels(job: JobSnapshot) -> list[str]:
    values = (job.structured_data.get(key) for key in ("modality", "seniority"))
    return [value for value in values if isinstance(value, str) and value != "unknown"]


def _requirement_text(value: object) -> str:
    if isinstance(value, str):
        return value
    if isinstance(value, dict):
        for key in ("name", "requirement", "description", "skill"):
            nested = value.get(key)
            if isinstance(nested, str) and nested.strip():
                return nested
    return ""


__all__ = ["job_snapshot_text", "stated_requirements"]

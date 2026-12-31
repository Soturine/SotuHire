"""How one resume answers one vacancy, by the single requirement reader and match engine."""

from __future__ import annotations

from modules.ai.requirement_review import ProviderMeaningReader
from modules.ai.structured_job_extractor import extract_structured_job_local
from modules.ai.structured_resume_extractor import extract_structured_resume_local
from modules.ats.report import AdherenceReport, MeaningUse, build_adherence_report
from modules.matching.engine import analyze_match_v2


def review_adherence(
    resume_text: str,
    job_text: str,
    confirmed: list[str],
    reader: ProviderMeaningReader | None = None,
) -> AdherenceReport:
    """Tell what the resume shows from what only the ``confirmed`` profile facts show.

    ``reader`` sees the resume only: the facts of the Profile are never part of what is sent.
    """
    resume = extract_structured_resume_local(resume_text).output
    job = extract_structured_job_local(job_text).output
    in_resume = analyze_match_v2(resume=resume, job=job, resume_text=resume_text, reader=reader)
    with_profile = (
        analyze_match_v2(resume=resume, job=job, resume_text=resume_text, profile_items=confirmed)
        if confirmed
        else in_resume
    )
    return build_adherence_report(
        in_resume, with_profile, job_text=job_text, meaning=meaning_use(reader)
    )


def meaning_use(reader: ProviderMeaningReader | None) -> MeaningUse | None:
    """What the model read; nothing to say when there was nothing to ask."""
    if reader is None or not reader.asked:
        return None
    return MeaningUse(
        provider=reader.provider.name,
        model=str(getattr(reader.provider, "model", "")),
        asked=reader.asked,
        answered=reader.answered,
        note=reader.failure or reader.coverage,
    )


__all__ = ["meaning_use", "review_adherence"]

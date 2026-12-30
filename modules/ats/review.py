"""How one resume answers one vacancy, by the single requirement reader and match engine."""

from __future__ import annotations

from modules.ai.structured_job_extractor import extract_structured_job_local
from modules.ai.structured_resume_extractor import extract_structured_resume_local
from modules.ats.report import AdherenceReport, build_adherence_report
from modules.matching.engine import analyze_match_v2


def review_adherence(resume_text: str, job_text: str, confirmed: list[str]) -> AdherenceReport:
    """Tell what the resume shows from what only the ``confirmed`` profile facts show."""
    resume = extract_structured_resume_local(resume_text).output
    job = extract_structured_job_local(job_text).output
    in_resume = analyze_match_v2(resume=resume, job=job, resume_text=resume_text)
    with_profile = (
        analyze_match_v2(resume=resume, job=job, resume_text=resume_text, profile_items=confirmed)
        if confirmed
        else in_resume
    )
    return build_adherence_report(in_resume, with_profile, job_text=job_text)

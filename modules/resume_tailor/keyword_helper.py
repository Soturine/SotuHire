"""Evidence-backed keyword suggestions for safe resume tailoring."""

from __future__ import annotations

from modules.core.terms import contains_term
from modules.core.text_utils import extract_keywords


def suggest_safe_keywords(job_text_or_keywords: str | list[str], evidence_text: str) -> list[str]:
    """Suggest only job keywords that already exist in supplied evidence."""
    if isinstance(job_text_or_keywords, str):
        job_keywords = extract_keywords(job_text_or_keywords)
    else:
        job_keywords = job_text_or_keywords

    return [
        keyword for keyword in dict.fromkeys(job_keywords) if contains_term(evidence_text, keyword)
    ]

"""Unified career context for local-first SotuHire workflows."""

from .engine import CareerContextEngine
from .formatters import (
    context_brief,
    context_to_memory_evidence,
    facts_that_fit,
    format_context_for_prompt,
    profile_context_from_career_context,
    profile_evidence_candidates_from_github_report,
)
from .models import (
    CareerContext,
    CareerContextEvidence,
    CareerContextPurpose,
    EvidenceReviewStatus,
    EvidenceScope,
    EvidenceSourceLocation,
)

__all__ = [
    "CareerContext",
    "CareerContextEngine",
    "CareerContextEvidence",
    "CareerContextPurpose",
    "EvidenceReviewStatus",
    "EvidenceScope",
    "EvidenceSourceLocation",
    "context_brief",
    "context_to_memory_evidence",
    "facts_that_fit",
    "format_context_for_prompt",
    "profile_context_from_career_context",
    "profile_evidence_candidates_from_github_report",
]

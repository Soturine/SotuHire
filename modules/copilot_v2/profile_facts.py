"""The person's Profile, read as evidence.

Facts are typed, imported and confirmed in the Profile. They are not copied to the evidence table:
the career state and the evidence page read them from the Profile every time, so there is one
place where a fact is true. The table keeps what does not belong to the Profile.
"""

from __future__ import annotations

from collections.abc import Iterable
from pathlib import Path

from modules.evidence.models import EvidenceReviewStatus
from modules.profile.models import ProfileItem, UniversalCareerProfile
from modules.profile.store import UniversalCareerProfileStore

from .models import EvidenceNode, EvidenceNodeType, ReviewStatus
from .search import fold

PREFIX = "profile:"

_TYPES = {
    "skill": ("skills", "technical_skill"),
    "knowledge": ("language", "research_area", "cnpq_area"),
    "experience": ("internship", "clinical_practice", "field_work", "professional_bio"),
    "education": (
        "higher_education",
        "technical_education",
        "postgraduate_education",
        "specialization",
        "mba",
        "master_degree",
        "doctorate",
        "postdoc",
    ),
    "course": ("short_course",),
    "certification": ("certificate",),
    "professional_registration": ("professional_registry", "license"),
    "publication": (
        "journal_article",
        "conference_paper",
        "book",
        "book_chapter",
        "technical_report",
        "technical_production",
        "patent",
        "software_registration",
        "dataset",
        "presentation",
        "lecture",
    ),
    "research": ("research_project", "scientific_initiation", "laboratory_practice"),
    "award": ("grant", "scholarship"),
    "volunteering": ("volunteer", "volunteer_work"),
    "extension_activity": ("extension_project",),
    "teaching": (
        "teaching_experience",
        "teaching_assistant",
        "teaching_project",
        "course_taught",
        "monitoring",
        "academic_advising",
        "exam_board",
    ),
    "portfolio_item": ("portfolio", "portfolio_academic"),
    "career_goal": ("target_role",),
}
_NODE_TYPE = {alias: kind for kind, aliases in _TYPES.items() for alias in aliases}
_KNOWN = {kind.value for kind in EvidenceNodeType}
_CONFIDENCE = {"high": 0.9, "medium": 0.6, "low": 0.3}
# A source says where a fact came from; only the person confirms it.
_REVIEW = {
    EvidenceReviewStatus.CANDIDATE: ReviewStatus.CANDIDATE,
    EvidenceReviewStatus.SOURCED: ReviewStatus.CANDIDATE,
    EvidenceReviewStatus.CONFIRMED: ReviewStatus.CONFIRMED,
    EvidenceReviewStatus.REJECTED: ReviewStatus.REJECTED,
    EvidenceReviewStatus.STALE: ReviewStatus.STALE,
}


def node_type_for(item_type: str) -> str:
    return _NODE_TYPE.get(item_type) or (item_type if item_type in _KNOWN else "profile")


def as_node(item: ProfileItem) -> EvidenceNode:
    return EvidenceNode(
        node_id=f"{PREFIX}{item.item_id}",
        node_type=EvidenceNodeType(node_type_for(item.type)),
        title=item.title,
        summary=item.description or item.evidence or "",
        payload={"profile_type": item.type},
        source_refs=[item.source_ref or item.source],
        review_status=_REVIEW[EvidenceReviewStatus(item.review_status)],
        confidence=_CONFIDENCE.get(item.confidence, 0.6),
        sensitive=item.sensitive,
        created_at=item.created_at,
        updated_at=item.updated_at,
    )


def load_profile(data_dir: str | Path) -> UniversalCareerProfile:
    """The active Profile kept beside the database, without creating one."""
    path = Path(data_dir) / "profile" / "profiles.json"
    if not path.exists():
        return UniversalCareerProfile(profile_id="default")
    state = UniversalCareerProfileStore(path).load_state()
    return next(
        (item for item in state.profiles if item.profile_id == state.active_profile_id),
        state.profiles[0],
    )


def profile_nodes(profile: UniversalCareerProfile) -> list[EvidenceNode]:
    return [as_node(item) for item in (*profile.items, *profile.constraints)]


def unproven_skills(profile: UniversalCareerProfile) -> list[EvidenceNode]:
    """Confirmed skills that no other confirmed fact mentions."""
    confirmed = [item for item in profile.items if item.confirmed_by_user]
    skills = [item for item in confirmed if node_type_for(item.type) == "skill"]
    shown = {
        fold(name).strip()
        for item in confirmed
        if node_type_for(item.type) != "skill"
        for name in (*item.skills, *item.tags)
    }
    return [as_node(item) for item in skills if fold(item.title).strip() not in shown]


def filter_nodes(
    nodes: Iterable[EvidenceNode],
    *,
    review_status: str | None = None,
    node_type: str | None = None,
    query: str = "",
) -> list[EvidenceNode]:
    words = fold(query).split()
    return [
        node
        for node in nodes
        if (not review_status or node.review_status == review_status)
        and (not node_type or node.node_type == node_type)
        and all(word in fold(f"{node.title} {node.summary}") for word in words)
    ]


__all__ = [
    "PREFIX",
    "as_node",
    "filter_nodes",
    "load_profile",
    "node_type_for",
    "profile_nodes",
    "unproven_skills",
]

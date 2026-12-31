"""Project the Universal Profile into the Master Resume without retyping and without write-back.

Authority: the Universal Profile owns professional facts and their confirmation; the Master Resume is
an editable document derived from it; job variants derive from the Master Resume. Data only flows
downstream here, and only facts the user confirmed (and did not mark sensitive) are projected. An
entry keeps the profile item id in ``source_profile_item_ids`` so a later projection can tell
which confirmed facts the resume does not contain yet. Nothing in this module writes the profile.
"""

from __future__ import annotations

from datetime import UTC, datetime

from modules.application_lab.models import MasterResume, ResumeEntry, ResumeSection
from modules.core.text_utils import counted, text_language
from modules.profile.json_resume import is_professional_registration, section_for_item
from modules.profile.models import ProfileItem, UniversalCareerProfile

# JSON Resume section -> (resume section_type, title). Order is the resume order. References are
# not projected: they name third parties.
SECTION_LAYOUT: tuple[tuple[str, str, str], ...] = (
    ("work", "experience", "Experiência"),
    ("education", "education", "Formação"),
    ("projects", "projects", "Projetos"),
    ("certificates", "certifications", "Certificações e registros"),
    ("skills", "skills", "Competências"),
    ("languages", "languages", "Idiomas"),
    ("publications", "publications", "Publicações"),
    ("awards", "awards", "Prêmios"),
    ("volunteer", "volunteer", "Voluntariado"),
    ("interests", "interests", "Interesses"),
)
_LAYOUT = {source: (section_type, title) for source, section_type, title in SECTION_LAYOUT}
# a resume whose facts are in English reads wrong under Portuguese headings
_ENGLISH_TITLE = {
    "contact": "Contact",
    "experience": "Experience",
    "education": "Education",
    "projects": "Projects",
    "certifications": "Certifications and licenses",
    "skills": "Skills",
    "languages": "Languages",
    "publications": "Publications",
    "awards": "Awards",
    "volunteer": "Volunteering",
    "interests": "Interests",
}


# What a person plans, prefers or keeps as reference is not something a resume states.
_NOT_FOR_A_RESUME = frozenset(
    [
        "target_role",
        "career_goal",
        "constraint",
        "preference",
        "opportunity",
        "requirement",
        "person",
        "interview",
        "reference",
        "references",
        "document",
        "curriculum_lattes",
        "lattes_identifier",
        "orcid",
        "exam_board",
        "academic_advising",
        "reviewer_activity",
        "event_participation",
        "other",
    ]
)


def _section_of(item: ProfileItem) -> str:
    return "certificates" if is_professional_registration(item) else section_for_item(item)


def projectable_items(profile: UniversalCareerProfile) -> list[ProfileItem]:
    """Confirmed, non-sensitive profile items that have a resume section."""
    return [
        item
        for item in profile.items
        if item.confirmed_by_user and not item.sensitive and _section_of(item) in _LAYOUT
    ]


def master_resume_from_profile(profile: UniversalCareerProfile) -> MasterResume:
    """Build a new Master Resume from the confirmed facts of the profile."""
    items = projectable_items(profile)
    english = _in_english(" ".join(fact_text(item) for item in items))
    sections = [*_contact(profile), *_sections(items)]
    if english:
        for section in sections:
            section.title = _ENGLISH_TITLE[section.section_type]
    for position, section in enumerate(sections):
        section.position = position
    skipped = [item for item in profile.items if not item.confirmed_by_user and not item.sensitive]
    warnings = (
        [
            counted(
                f"{len(skipped)} [item do Perfil ainda não confirmado ficou|itens do Perfil ainda não confirmados ficaram] de fora; "
                "confirme no Perfil para trazê-los."
            )
        ]
        if skipped
        else []
    )
    homeless = [
        item.title
        for item in profile.items
        if item.confirmed_by_user
        and not item.sensitive
        and _section_of(item) not in _LAYOUT
        and item.type not in _NOT_FOR_A_RESUME
    ]
    if homeless:
        warnings.append(
            f"Confirmado no Perfil, mas sem seção própria no currículo: {'; '.join(homeless[:8])}. "
            "Se quiser mostrar, escreva no Estúdio."
        )
    return MasterResume(
        profile_id=profile.profile_id,
        title="Currículo Mestre",
        target_role=(profile.target_roles[0] if profile.target_roles else profile.headline or ""),
        summary=profile.summary or "",
        source_type="profile",
        source_refs=[f"profile:{profile.profile_id}"],
        source_profile_item_ids=[item.item_id for item in items],
        sections=sections,
        validation_warnings=warnings,
    )


def _contact(profile: UniversalCareerProfile) -> list[ResumeSection]:
    """The name and the contact the Profile knows, as the block that opens the resume."""
    basics = profile.interoperability.json_resume_basics
    lines = [
        profile.display_name or "",
        *(str(basics.get(key) or "") for key in ("email", "phone", "url")),
    ]
    content = "\n".join(line.strip() for line in lines if line.strip())
    if not content:
        return []
    return [
        ResumeSection(
            section_type="contact",
            title="Contato",
            entries=[ResumeEntry(entry_type="contact", content=content, confirmed_by_user=True)],
        )
    ]


def _projected_item_ids(master: MasterResume) -> set[str]:
    return {
        item_id
        for section in master.sections
        for entry in section.entries
        for item_id in entry.source_profile_item_ids
    }


def profile_updates(profile: UniversalCareerProfile, master: MasterResume) -> list[ProfileItem]:
    """Confirmed profile facts that no entry of the Master Resume was built from yet."""
    present = _projected_item_ids(master)
    return [item for item in projectable_items(profile) if item.item_id not in present]


REFRESHABLE_FIELDS = ("title", "subtitle", "content", "start_date", "end_date")


def profile_changes(
    profile: UniversalCareerProfile, master: MasterResume
) -> list[tuple[ProfileItem, str, dict[str, tuple[str, str]]]]:
    """Projected facts whose Profile version no longer matches the Master Resume entry.

    Only entries built from exactly one profile item are compared (an entry the person merged
    from several facts is theirs). Returns (item, section title, {field: (in master, in
    profile)}). The difference may be an edit in the Profile or in the Master; the person
    decides, and nothing is ever written back to the Profile.
    """
    eligible = {item.item_id: item for item in projectable_items(profile)}
    changes: list[tuple[ProfileItem, str, dict[str, tuple[str, str]]]] = []
    for section in master.sections:
        for entry in section.entries:
            if len(entry.source_profile_item_ids) != 1:
                continue
            item = eligible.get(entry.source_profile_item_ids[0])
            if item is None:
                continue
            fresh = _entry(item, position=entry.position)
            diff = {
                field: (getattr(entry, field), getattr(fresh, field))
                for field in REFRESHABLE_FIELDS
                if getattr(entry, field) != getattr(fresh, field)
            }
            if diff:
                changes.append((item, section.title, diff))
    return changes


def refresh_profile_facts(
    master: MasterResume, profile: UniversalCareerProfile, item_ids: list[str]
) -> MasterResume:
    """Overwrite the Master entries of the chosen facts with their current Profile text.

    Keeps the entry id, position and enabled flag. Idempotent: ids whose entry already matches
    are no-ops and, when nothing changes, the very same object is returned. Ids that are not a
    changed, projected, confirmed fact are refused as a whole.
    """
    chosen = list(dict.fromkeys(item_ids))
    pending = {item.item_id: item for item, _title, _diff in profile_changes(profile, master)}
    present = _projected_item_ids(master)
    eligible = {item.item_id for item in projectable_items(profile)} & present
    unknown = [item_id for item_id in chosen if item_id not in eligible]
    if unknown:
        raise ValueError(
            "Itens que não estão no Currículo Mestre ou não estão confirmados no Perfil: "
            + ", ".join(sorted(unknown))
        )
    targets = {item_id: pending[item_id] for item_id in chosen if item_id in pending}
    if not targets:
        return master
    now = datetime.now(UTC)
    sections = [section.model_copy(deep=True) for section in master.sections]
    for section in sections:
        for entry in section.entries:
            if len(entry.source_profile_item_ids) != 1:
                continue
            item = targets.get(entry.source_profile_item_ids[0])
            if item is None:
                continue
            fresh = _entry(item, position=entry.position)
            for field in REFRESHABLE_FIELDS:
                setattr(entry, field, getattr(fresh, field))
            entry.updated_at = now
            section.updated_at = now
    return master.model_copy(update={"sections": sections, "updated_at": now})


def apply_profile_updates(
    master: MasterResume, profile: UniversalCareerProfile, item_ids: list[str]
) -> MasterResume:
    """Append the chosen confirmed profile facts to the Master Resume; existing entries are kept.

    Idempotent: a repeated id counts once, and an id the resume already has an entry for is a
    no-op, so a retried request returns the same resume (the very same object when nothing is
    added, which tells the caller there is nothing to save). Ids that are not confirmed,
    sensitive or unknown are refused as a whole.
    """
    chosen = list(dict.fromkeys(item_ids))
    eligible = {item.item_id: item for item in projectable_items(profile)}
    unknown = [item_id for item_id in chosen if item_id not in eligible]
    if unknown:
        raise ValueError(
            "Itens não disponíveis para o Currículo Mestre (não confirmados, sensíveis ou "
            "inexistentes): " + ", ".join(sorted(unknown))
        )
    present = _projected_item_ids(master)
    to_add = [eligible[item_id] for item_id in chosen if item_id not in present]
    if not to_add:
        return master
    sections = [section.model_copy(deep=True) for section in master.sections]
    now = datetime.now(UTC)
    for item in to_add:
        add_fact(sections, item)
    return master.model_copy(
        update={
            "sections": sections,
            "source_profile_item_ids": list(
                dict.fromkeys([*master.source_profile_item_ids, *(item.item_id for item in to_add)])
            ),
            "updated_at": now,
        }
    )


def add_fact(sections: list[ResumeSection], item: ProfileItem, text: str = "") -> ResumeSection:
    """Add one Profile fact to its section, creating it when absent.

    ``text`` is what the person approved: the title on the first line, the description below it.
    """
    section_type = _LAYOUT[_section_of(item)][0]
    section = next((item for item in sections if item.section_type == section_type), None)
    if section is None:
        section = ResumeSection(
            section_type=section_type,
            title=section_title(item, sections),
            position=len(sections),
        )
        sections.append(section)
    entry = _entry(item, position=len(section.entries))
    if text.strip():
        head, _, body = text.strip().partition("\n")
        entry.title, entry.content = head.strip(), body.strip()
    section.entries.append(entry)
    section.updated_at = datetime.now(UTC)
    return section


def fact_text(item: ProfileItem) -> str:
    """The text ``add_fact`` takes back after the person reviews it."""
    entry = _entry(item, position=0)
    return "\n".join(value for value in (entry.title, entry.content) if value)


def section_title(item: ProfileItem, sections: list[ResumeSection]) -> str:
    """The heading a fact goes under in this resume, in the language the resume is written in."""
    section_type, title = _LAYOUT[_section_of(item)]
    current = next((one.title for one in sections if one.section_type == section_type), "")
    if current:
        return current
    written = " ".join(
        text
        for section in sections
        for entry in section.entries
        for text in (entry.title, entry.content)
    )
    return _ENGLISH_TITLE[section_type] if _in_english(written) else title


def _in_english(text: str) -> bool:
    return text_language(text) == "en"


def _sections(items: list[ProfileItem]) -> list[ResumeSection]:
    grouped: dict[str, list[ProfileItem]] = {}
    for item in items:
        grouped.setdefault(_section_of(item), []).append(item)
    sections: list[ResumeSection] = []
    for source, section_type, title in SECTION_LAYOUT:
        members = grouped.get(source, [])
        if not members:
            continue
        sections.append(
            ResumeSection(
                section_type=section_type,
                title=title,
                position=len(sections),
                entries=[_entry(item, position=index) for index, item in enumerate(members)],
            )
        )
    return sections


def _entry(item: ProfileItem, *, position: int) -> ResumeEntry:
    # "Bacharelado" and "Inglês" say little without the area and the level the person confirmed.
    area = str(item.structured_data.get("area") or "") if item.type == "education" else ""
    level = (item.status or "") if _section_of(item) == "languages" else ""
    named = area.casefold() in item.title.casefold()
    undescribed = item.description is None and item.source != "json_resume"
    return ResumeEntry(
        entry_type=item.type,
        title=item.title if named else f"{item.title}, {area}",
        subtitle=item.organization or item.institution or level,
        # The evidence stands in for a description nobody wrote, not for one left empty. That of an
        # imported JSON is the JSON itself; nobody writes that in a resume.
        content=(item.evidence if undescribed else item.description) or "",
        start_date=item.start_date or "",
        end_date=item.end_date or "",
        position=position,
        source_profile_item_ids=[item.item_id],
        source_refs=[item.source_ref] if item.source_ref else [],
        confirmed_by_user=True,
    )


__all__ = [
    "SECTION_LAYOUT",
    "add_fact",
    "apply_profile_updates",
    "fact_text",
    "master_resume_from_profile",
    "profile_changes",
    "profile_updates",
    "projectable_items",
    "refresh_profile_facts",
    "section_title",
]

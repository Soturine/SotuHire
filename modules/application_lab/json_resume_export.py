"""The canonical document as JSON Resume, and what the format has no place for."""

from __future__ import annotations

import re
from typing import Any

from modules.application_lab.canonical_document import (
    CanonicalDocumentEntry,
    CanonicalDocumentSection,
    CanonicalProfessionalDocument,
)
from modules.parsers.resume_parser import CITY_PATTERN, without_marker
from modules.schemas.json_resume import (
    CareerEvidence,
    JSONResume,
    SotuHireJSONResumeExtension,
)

_EMAIL = re.compile(r"[\w.+-]+@[\w-]+(?:\.[\w-]+)+")
_PHONE = re.compile(r"\+?\(?\d[\d ().-]{7,}\d")
_URL = re.compile(r"(?:https?://|www\.)\S+|(?:[a-z0-9-]+\.)+[a-z]{2,}(?:/\S*)?", re.IGNORECASE)
_NETWORKS = {"linkedin.com": "LinkedIn", "github.com": "GitHub"}
_BUCKETS = {
    "experience": "work",
    "work_experience": "work",
    "volunteer": "volunteer",
    "volunteer_work": "volunteer",
    "education": "education",
    "awards": "awards",
    "award": "awards",
    "skills": "skills",
    "projects": "projects",
    "portfolio": "projects",
    "certifications": "certificates",
    "certificates": "certificates",
    "publications": "publications",
    "publication": "publications",
    "professional_registry": "professional_registrations",
    "professional_registration": "professional_registrations",
    "professional_registrations": "professional_registrations",
    "languages": "languages",
    "interests": "interests",
    "references": "references",
}
# Where each part of an entry goes: title, subtitle, content, and the date of what has only one.
_FIELDS: dict[str, tuple[str, str, str, str]] = {
    "work": ("position", "name", "summary", ""),
    "volunteer": ("position", "organization", "summary", ""),
    "education": ("studyType", "institution", "area", ""),
    "awards": ("title", "awarder", "summary", "date"),
    "certificates": ("name", "issuer", "summary", "date"),
    "publications": ("name", "publisher", "summary", "releaseDate"),
    "skills": ("name", "level", "summary", ""),
    "languages": ("language", "fluency", "summary", ""),
    "interests": ("name", "", "summary", ""),
    "references": ("name", "", "reference", ""),
    "projects": ("name", "entity", "description", ""),
    "professional_registrations": ("name", "authority", "summary", "date"),
}
_JOBS = frozenset({"work", "volunteer", "education"})  # their text says more than a name


def json_resume(document: CanonicalProfessionalDocument) -> tuple[JSONResume, list[str]]:
    """Every confirmed fact in its standard field, and one warning per kind of text left out."""
    basics, homeless = _basics(document)
    buckets: dict[str, list[dict[str, Any]]] = {name: [] for name in _FIELDS}
    evidence: list[CareerEvidence] = []
    unconfirmed: list[str] = []
    unplaced: list[str] = []
    summaries = [document.summary]
    for section in document.body:
        bucket = _bucket(section)
        summary = section.section_type == "summary"
        if section.content and bucket:
            buckets[bucket] += _items(section.content, bucket)
        elif section.content and summary:
            summaries.append(section.content)
        if not (bucket or summary) and (section.content or section.entries):
            unplaced.append(section.title or section.section_type)
        for entry in section.entries:
            if not entry.confirmed_by_user:
                unconfirmed.append(_name(entry))
                continue
            if summary:
                summaries.append("\n".join(part for part in (entry.heading, entry.content) if part))
            elif bucket and (entry.title or bucket in _JOBS):
                buckets[bucket].append(_payload(entry, bucket))
            elif bucket:
                buckets[bucket] += _items(entry.content, bucket, entry)
            evidence += _evidence(entry)
    if summary_text := "\n\n".join(dict.fromkeys(text for text in summaries if text)):
        basics["summary"] = summary_text
    registrations = buckets.pop("professional_registrations")
    extension = SotuHireJSONResumeExtension(professional_registrations=registrations)
    resume = JSONResume.model_validate(
        {"basics": basics, "sotuhire": extension, "evidence": evidence, **buckets}
    )
    warnings = []
    if unconfirmed:
        warnings.append(
            f"Sem confirmação, ficaram fora do JSON Resume: {_listed(unconfirmed)}. "
            "Confirme no editor e exporte de novo."
        )
    if unplaced:
        warnings.append(
            f"O JSON Resume não tem lugar para estas seções: {_listed(unplaced)}. "
            "Baixe também em PDF ou DOCX."
        )
    if homeless:
        warnings.append(f"O JSON Resume não tem lugar para este contato: {_listed(homeless)}.")
    return resume, warnings


def _basics(document: CanonicalProfessionalDocument) -> tuple[dict[str, Any], list[str]]:
    name, *lines = document.contact or [""]
    basics: dict[str, Any] = {"name": name} if name else {}
    if document.target_role:
        basics["label"] = document.target_role
    profiles: list[dict[str, str]] = []
    homeless: list[str] = []
    for part in (part.strip() for line in lines for part in line.split(" | ")):
        # "E-mail: ana@example.com" says one thing; the label is not lost, it is the field.
        if (email := _EMAIL.search(part)) and "email" not in basics:
            basics["email"] = email[0]
            rest = part.replace(email[0], " ")
        elif url := _URL.search(_EMAIL.sub(lambda match: "@" * len(match[0]), part)):
            _place_url(url[0].rstrip(".,;)"), basics, profiles)
            rest = part.replace(url[0], " ")
        elif (phone := _PHONE.search(part)) and "phone" not in basics:
            basics["phone"] = phone[0].strip()
            rest = part.replace(phone[0], " ")
        elif (place := CITY_PATTERN.search(part)) and "location" not in basics:
            basics["location"] = {"city": place[1].strip(" -"), "region": place[2]}
            if place[0] != part:
                basics["location"]["address"] = part
            continue
        elif "label" not in basics and not re.search(r"[\d@]", part):
            basics["label"] = part
            continue
        else:
            homeless.append(part)
            continue
        said = re.sub(r"\([^\w]*\)", " ", rest).strip(" :-–—•,;|()")
        # What is left beside the address is its label, unless it says more than a label does.
        if len(said.split()) > 2 or any(char.isdigit() for char in said):
            homeless.append(part)
    if profiles:
        basics["profiles"] = profiles
    return basics, homeless


def _place_url(url: str, basics: dict[str, Any], profiles: list[dict[str, str]]) -> None:
    host, _, path = re.sub(r"^https?://", "", url).partition("/")
    host = host.casefold().removeprefix("www.")
    network = next(
        (name for site, name in _NETWORKS.items() if host == site or host.endswith(f".{site}")), ""
    )
    if network or "url" in basics:
        username = path.removeprefix("in/").strip("/")
        profile = {"network": network or host, "username": username, "url": url}
        profiles.append({key: value for key, value in profile.items() if value})
    else:
        basics["url"] = url


def _bucket(section: CanonicalDocumentSection) -> str:
    return _BUCKETS.get(re.sub(r"[^a-z_]", "", section.section_type.casefold()), "")


def _items(
    text: str, bucket: str, entry: CanonicalDocumentEntry | None = None
) -> list[dict[str, Any]]:
    """Text with no title of its own: the first line names it, or each line does in a list."""
    lines = [line for line in map(without_marker, text.splitlines()) if line]
    if bucket in _JOBS:
        return [{_FIELDS[bucket][2] if bucket != "education" else "summary": text}]
    dated = entry is not None and bool(entry.subtitle or entry.start_date or entry.end_date)
    if bucket in {"skills", "languages", "interests"} and not dated:
        items: list[dict[str, Any]] = [{_FIELDS[bucket][0]: line} for line in lines]
        if bucket == "skills":
            for item in items:
                parts = [part.strip(" .") for part in re.split(r"[,;]", item["name"])]
                item["keywords"] = [part for part in parts if part]
        return items
    if not lines:
        return []
    named = _payload(entry, bucket) if entry else {}
    head, content = _FIELDS[bucket][0], _FIELDS[bucket][2]
    named.pop(content, None)
    body = {content: "\n".join(lines[1:])} if len(lines) > 1 else {}
    return [{head: lines[0], **named, **body}]


def _payload(entry: CanonicalDocumentEntry, bucket: str) -> dict[str, Any]:
    head, owner, content, date = _FIELDS[bucket]
    if bucket == "education" and ("\n" in entry.content or len(entry.content) > 80):
        content = "summary"  # what was studied is a name, not the text about it
    if bucket == "languages" and not entry.subtitle:
        content = "fluency"
    values: dict[str, Any] = {head: entry.title, content: entry.content}
    if owner:
        values[owner] = entry.subtitle or values.get(owner, "")
    elif entry.subtitle:
        values["summary"] = "\n".join(
            part for part in (entry.subtitle, values.get("summary", "")) if part
        )
    if bucket in {"skills", "projects"}:
        values["keywords"] = [entry.title] if entry.title else []
    if bucket == "interests":
        values["keywords"] = [text] if (text := values.pop(content, "")) else []
    if date and not (entry.start_date and entry.end_date):
        values[date] = entry.end_date or entry.start_date
    elif date:
        values |= {date: entry.end_date, "startDate": entry.start_date}
    else:
        values |= {"startDate": entry.start_date, "endDate": entry.end_date}
    if bucket == "professional_registrations":
        values["sourceRefs"] = entry.source_refs
    return {key: value for key, value in values.items() if value not in (None, "", [], ())}


def _evidence(entry: CanonicalDocumentEntry) -> list[CareerEvidence]:
    items = entry.source_profile_item_ids
    return [
        CareerEvidence(
            fact=entry.title or entry.content[:120],
            source="sotuhire",
            source_ref=source_ref,
            profile_item_id=items[0] if items else None,
            evidence=entry.content or entry.title,
            confidence=1.0,
            can_use_in_resume=True,
        )
        for source_ref in entry.source_refs[:5]
    ]


def _name(entry: CanonicalDocumentEntry) -> str:
    return entry.title or next(iter(entry.content.splitlines()), "") or entry.subtitle or "—"


def _listed(names: list[str]) -> str:
    shown = "; ".join(name if len(name) <= 60 else f"{name[:59]}…" for name in names[:8])
    return shown + (f" e mais {len(names) - 8}" if len(names) > 8 else "")


__all__ = ["json_resume"]

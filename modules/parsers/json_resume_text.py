"""A JSON Resume as the sections a person would review, and the fields that fit none of them."""

from __future__ import annotations

from typing import Any

from modules.core.text_utils import text_language
from modules.schemas.json_resume import JSONResume

# JSON Resume section -> (kind, Portuguese title, English title, fields that open the entry)
_SECTIONS: tuple[tuple[str, str, str, str, tuple[str, ...]], ...] = (
    ("work", "experiences", "Experiência", "Experience", ("position", "name", "company")),
    ("education", "education", "Formação", "Education", ("studyType", "area", "institution")),
    ("projects", "projects", "Projetos", "Projects", ("name", "entity")),
    (
        "certificates",
        "certifications",
        "Certificações",
        "Certifications",
        ("name", "authority", "issuer"),
    ),
    ("skills", "skills", "Competências", "Skills", ("name", "level")),
    ("languages", "languages", "Idiomas", "Languages", ("language", "name", "fluency")),
    ("publications", "publications", "Publicações", "Publications", ("name", "publisher")),
    ("awards", "awards", "Prêmios", "Awards", ("title", "awarder")),
    ("volunteer", "volunteer", "Voluntariado", "Volunteering", ("position", "organization")),
    ("interests", "interests", "Interesses", "Interests", ("name",)),
    ("references", "references", "Referências", "References", ("name",)),
)
_DATES = ("startDate", "endDate", "date", "releaseDate")
_TEXTS = (
    "status",
    "type",
    "location",
    "summary",
    "description",
    "reference",
    "highlights",
    "courses",
    "score",
    "keywords",
    "roles",
    "url",
    "website",
)
_BULLETS = frozenset({"highlights", "courses"})
_BASICS = ("name", "label", "email", "phone", "url", "website", "location", "profiles", "summary")
_PLACE = ("address", "city", "region", "postalCode", "countryCode")
# About the file, not about the person. A photo is not text, and our references are not for a page.
_METADATA = frozenset({"$schema", "schema_url", "meta", "evidence", "image", "picture"})
_INTERNAL = frozenset({"sourceRefs"})

Section = tuple[str, str, list[str]]  # kind, title, entries


def json_resume_sections(resume: JSONResume) -> tuple[list[Section], list[str]]:
    """The sections in the order a resume has, and the names of the fields left out."""
    left_out: list[str] = []
    basics = {key: value for key, value in resume.basics.items() if _leaves(value)}
    left_out += [f"basics.{key}" for key in basics if key not in {*_BASICS, *_METADATA}]
    sections: list[Section] = []
    if contact := _contact(basics, left_out):
        sections.append(("header", "", ["\n".join(contact)]))
    if summary := "\n".join(_leaves(basics.get("summary"))):
        sections.append(("summary", "Resumo", [summary]))
    english = {"Resumo": "Summary"}
    for name, kind, title, english[title], heads in _SECTIONS:
        found: list[tuple[str, dict[str, Any]]] = [(name, item) for item in getattr(resume, name)]
        if name == "certificates":
            registrations = resume.sotuhire.professional_registrations
            found += [("x-sotuhire.professionalRegistrations", item) for item in registrations]
        entries = [_entry(item, heads, where, left_out) for where, item in found]
        if entries := [entry for entry in entries if entry]:
            sections.append((kind, title, entries))
    unknown = {
        **{f"x-sotuhire.{key}": value for key, value in _extra(resume.sotuhire).items()},
        **{key: value for key, value in _extra(resume).items() if key not in _METADATA},
    }
    left_out += [key for key, value in unknown.items() if _leaves(value)]
    if text_language(" ".join(entry for *_, entries in sections for entry in entries)) == "en":
        sections = [(kind, english.get(title, title), entries) for kind, title, entries in sections]
    return sections, list(dict.fromkeys(left_out))


def _extra(model: Any) -> dict[str, Any]:
    return dict(model.__pydantic_extra__ or {})


def _contact(basics: dict[str, Any], left_out: list[str]) -> list[str]:
    lines = [
        line for key in ("name", "label", "email", "phone") for line in _leaves(basics.get(key))
    ]
    place = basics.get("location")
    if isinstance(place, dict):
        known = [value for key in _PLACE for value in _leaves(place.get(key))]
        lines.append(", ".join(known))
        left_out += [
            f"basics.location.{key}"
            for key, value in place.items()
            if key not in _PLACE and _leaves(value)
        ]
    else:
        lines += _leaves(place)
    lines += [*_leaves(basics.get("url")), *_leaves(basics.get("website"))]
    profiles = basics.get("profiles")
    for profile in profiles if isinstance(profiles, list) else [profiles]:
        if isinstance(profile, dict):
            url = "".join(_leaves(profile.get("url")))
            named = [*_leaves(profile.get("network")), *_leaves(profile.get("username"))]
            lines.append(url or ": ".join(named))
        else:
            lines += _leaves(profile)
    return list(dict.fromkeys(line for line in lines if line))


def _entry(item: dict[str, Any], heads: tuple[str, ...], where: str, left_out: list[str]) -> str:
    """The entry as the app writes it: what, where and when, and what it says below."""
    head = list(dict.fromkeys(value for key in heads for value in _leaves(item.get(key))))
    dates = [value for key in _DATES for value in _leaves(item.get(key))]
    lines = [" | ".join(part for part in (" — ".join(head), " – ".join(dates)) if part)]
    for key in _TEXTS:
        values = [value for value in _leaves(item.get(key)) if value not in head]
        if key in _BULLETS:
            lines += [f"• {value}" for value in values]
        elif isinstance(item.get(key), str):
            lines += values
        elif values:
            lines.append(", ".join(values))
    placed = {*heads, *_DATES, *_TEXTS, *_INTERNAL}
    left_out += [
        f"{where}.{key}" for key, value in item.items() if key not in placed and _leaves(value)
    ]
    return "\n".join(line for line in lines if line)


def _leaves(value: Any) -> list[str]:
    if isinstance(value, dict):
        return [text for item in value.values() for text in _leaves(item)]
    if isinstance(value, list):
        return [text for item in value for text in _leaves(item)]
    if value is None or isinstance(value, bool):
        return []
    text = str(value).strip()
    return [text] if text else []


__all__ = ["json_resume_sections"]

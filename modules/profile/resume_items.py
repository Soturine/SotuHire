"""A resume pasted into the Profile, read by its own sections: one item per job, course and skill."""

from __future__ import annotations

import re
from dataclasses import dataclass, field

from modules.core.text_utils import normalize_text
from modules.parsers.resume_parser import (
    SKILL_CATEGORY_PREFIX_PATTERN,
    names_a_period,
    split_entries,
    split_header,
    split_sections,
    without_marker,
)

_MONTH = (
    r"(?:jan|fev|feb|mar|abr|apr|mai|may|jun|jul|ago|aug|set|sep|out|oct|nov|dez|dec)[a-zç]{0,7}"
)
_DATE = rf"(?:\d{{1,2}}/|\b{_MONTH}\.?(?: de |[ /-]))?(?:19|20)\d{{2}}"
_NOW = r"atual(?:mente)?|presente?|hoje|o momento|current|now|today"
_PERIOD = re.compile(
    rf"(?P<start>{_DATE})\s*(?:-|–|—|\ba\b|\baté\b|\bto\b|\buntil\b)\s*(?P<end>{_DATE}|(?:{_NOW})\b)",
    re.IGNORECASE,
)
_ONE_DATE = re.compile(rf"(?:\b(?:conclu[ií]d[ao] em|completed in|desde|since)\s+)?({_DATE})", re.I)
_BETWEEN = re.compile(r"\s+[—–|-]\s+|\s*\|\s*")
_LISTED = re.compile(r"[,;|•·]\s*(?![^()]*\))")  # not inside "Tasy (prontuário, prescrição)"
_SCHOOL = re.compile(
    r"\b(?:faculdades?|universidades?|university|college|institut[eo]|escolas?|school|colegio|"
    r"academy|academia|centro|fundacao|senai|senac|fatec|etec|uni[a-z]{2,}|(?:u?f|ue|puc|if)[a-z]{0,4})\b"
)
_ROLE = re.compile(
    r"\b(?:[a-z]+(?:ista|eir[oa]|or|dora|sora|tora|nte|ogo|oga|ico|ica|ari[oa])|garcom|engineer|manager|clerk|"
    r"nurse|teacher|driver|developer|designer|assistant|analyst|technician|intern|cook|chef|"
    r"estagi[a-z]+|auxiliar|jovem aprendiz|lider|chefe|gari|porteir[oa])\b"
)
_PLACE = re.compile(
    r"\b(?:hospital|clinica|clinic|escola|school|loja|store|mercado|supermercado|restaurante|hotel|"
    r"empresa|company|grupo|group|industrias?|construtora|escritorio|prefeitura|banco|bank|ltda|inc|"
    r"llc|s/?a|me|eireli|cooperativa|associacao|instituto|universidade|university|padaria|livraria|papelaria|"
    r"farmacia|drogaria|transportes|transportadora|laboratorio)\b"
)
LANGUAGES = re.compile(
    r"^(?:lingua |idioma )?(?:(?:basic|intermediate|advanced|fluent|native) )?(?:ingles|english|"
    r"espanhol|spanish|frances|french|alemao|german|italiano|italian|portugues|portuguese|libras|"
    r"japones|japanese|mandarim|mandarin|chines|chinese|coreano|korean|arabe|arabic|russo|russian)\b"
)
_HEADING_LINES = 4  # company, role, period and place


@dataclass
class Fact:
    """What one entry of the resume states, in the person's words."""

    type: str
    title: str
    evidence: str
    description: str = ""
    organization: str | None = None
    institution: str | None = None
    start: str | None = None
    end: str | None = None


@dataclass
class ResumeFacts:
    facts: list[Fact] = field(default_factory=list)
    loose: list[str] = field(default_factory=list)  # lines for the reader of single lines
    has_contact: bool = False


def read_resume(text: str) -> ResumeFacts | None:
    """The facts of a resume with headings, or ``None`` when the text is not written as one."""
    sections = split_sections([line for line in text.splitlines() if line.strip()])
    headings = {section.name for section in sections} - {"header"}
    if len(headings) < 2 and not headings & {"experiences", "education"}:
        return None
    found = ResumeFacts()
    for section in sections:
        if section.name == "header":
            contact, rest = split_header(section.lines)
            found.has_contact = bool(contact)
            found.loose += rest
            continue
        reader = _READERS.get(section.name)
        if reader is None:
            # A heading alone says nothing; what is under it is named to the person.
            found.loose += section.lines if section.name not in {"contact", "links"} else []
            continue
        for entry in split_entries(section):
            lines = [section.lines[position].strip() for position in entry]
            facts, loose = reader(lines, section)
            found.facts += facts
            found.loose += loose
    return found if found.facts else None


def _job(kind: str, lines: list[str]) -> tuple[list[Fact], list[str]]:
    heading: list[str] = []
    for line in lines[:_HEADING_LINES]:
        if without_marker(line) != line and heading:
            break
        if heading and not names_a_period(line) and (len(line) > 80 or line.endswith((".", ";"))):
            break
        heading.append(line)
    done = [without_marker(line) for line in lines[len(heading) :]]
    start, end = _dates("\n".join(heading))
    said = [part for line in heading if (part := _without_dates(without_marker(line)))]
    if len(said) == 1:
        # Without a period, a comma is only a comma: "Manutenção preventiva, leitura de diagramas".
        parts = _parts(said[0]) if start or end or _BETWEEN.search(said[0]) else said
        said = parts if len(parts) > 1 and parts[1][0].isupper() else said
    if not said:
        return [], lines
    title, company = said[0], said[1] if len(said) > 1 else None
    if company and _company_comes_first(normalize_text(title), normalize_text(company)):
        title, company = company, title
    done = [*said[2:], *done]
    if kind == "experience" and re.search(
        r"\b(?:estagi\w+|intern(?:ship)?)\b", normalize_text(title)
    ):
        kind = "internship"
    fact = Fact(
        kind, title, "\n".join(lines), "\n".join(done), organization=company, start=start, end=end
    )
    return [fact], []


def _company_comes_first(first: str, second: str) -> bool:
    if _PLACE.search(second) or not _ROLE.search(second):
        return False
    return bool(_PLACE.search(first)) or not _ROLE.search(first)


def _studies(lines: list[str]) -> tuple[list[Fact], list[str]]:
    whole = "\n".join(lines)
    start, end = _dates(whole)
    first = without_marker(lines[0])
    parts = [part for part in _parts(_without_dates(first)) if part]
    below = [without_marker(line) for line in lines[1:]]
    school = next((part for part in parts if _SCHOOL.search(normalize_text(part))), None)
    if school is None and below and _SCHOOL.search(normalize_text(below[0])):
        school = _without_dates(below[0]) or None
    named = [part for part in parts if part != school] or parts
    if not named:
        return [], lines
    kind = _kind_of_studies(normalize_text(named[0]))
    rest = "\n".join([*named[1:], *below])
    return [
        Fact(kind, named[0], whole, rest, institution=school, start=start if end else None, end=end)
    ], []


def _kind_of_studies(title: str) -> str:
    if re.search(r"\b(?:pos-?graduacao|mba|mestrado|doutorado|master|phd|especializacao)\b", title):
        return "postgraduate_education"
    if re.search(r"\b(?:curso tecnico|tecnic[oa] em|ensino medio tecnico)\b", title):
        return "technical_education"
    return "education"


def _listed(kind: str, lines: list[str]) -> tuple[list[Fact], list[str]]:
    facts = []
    for line in lines:
        said = SKILL_CATEGORY_PREFIX_PATTERN.sub("", without_marker(line))
        for part in _LISTED.split(said):
            name = part.strip(" .")
            if not any(char.isalnum() for char in name):
                continue
            spoken = LANGUAGES.search(normalize_text(name)) and len(name.split()) <= 5
            facts.append(Fact("language" if spoken else kind, name, name))
    return facts, []


def _project(lines: list[str]) -> tuple[list[Fact], list[str]]:
    start, end = _dates(lines[0])
    title = _without_dates(without_marker(lines[0])) or without_marker(lines[0])
    about = "\n".join(without_marker(line) for line in lines[1:])
    return [
        Fact("project", title, "\n".join(lines), about, start=start if end else None, end=end)
    ], []


def _each(kind: str, lines: list[str]) -> tuple[list[Fact], list[str]]:
    said = [without_marker(line) for line in lines]
    return [Fact(kind, line, line) for line in said if any(map(str.isalnum, line))], []


_READERS = {
    "summary": lambda lines, _: (
        [Fact("professional_bio", without_marker(lines[0]), " ".join(lines), " ".join(lines[1:]))],
        [],
    ),
    "experiences": lambda lines, _: _job("experience", lines),
    "volunteer": lambda lines, _: _job("volunteer_work", lines),
    "education": lambda lines, _: _studies(lines),
    "projects": lambda lines, _: _project(lines),
    "skills": lambda lines, _: _listed("skill", lines),
    "soft_skills": lambda lines, _: _listed("soft_skill", lines),
    "languages": lambda lines, _: _listed("language", lines),
    "courses": lambda lines, _: _each("course", lines),
    "certifications": lambda lines, _: _each("certification", lines),
    "publications": lambda lines, _: _each("publication", lines),
    "awards": lambda lines, _: _each("award", lines),
}


def _parts(line: str) -> list[str]:
    """ "Enfermeira — Clínica Beta" or "Enfermeira, Clínica Beta": what, then where."""
    parts = [part.strip(" ,") for part in _BETWEEN.split(line)]
    if len(parts) == 1:
        parts = [part.strip() for part in line.split(",", 1)]
    return [part for part in parts if part]


def _dates(text: str) -> tuple[str | None, str | None]:
    if period := _PERIOD.search(text):
        return period["start"].strip(), period["end"].strip()
    one = _ONE_DATE.search(text)
    return (None, one[1]) if one else (None, None)


def _without_dates(line: str) -> str:
    return _ONE_DATE.sub("", _PERIOD.sub("", line)).strip(" ,;|()–—-")

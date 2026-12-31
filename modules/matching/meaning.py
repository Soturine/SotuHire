"""Let an optional reading of the meaning point at lines that words alone do not connect.

A model may say that "Camareira em hotel" answers "Hotelaria". It never decides: it names a line,
and the same rules that read denials, other people, levels, codes, degrees and periods judge that
line again. What passes is shown as "may be the same, confirm it", never as proven.

The same reading can also raise a doubt about what the rules call proven: "payroll was the one
thing I never touched" names payroll. The doubt asks the person to check; it erases nothing.
"""

from __future__ import annotations

from collections.abc import Sequence
from typing import Protocol

from modules.ai.schemas.requirement_review import RequirementReading
from modules.core.text_utils import tokenize
from modules.matching.areas import names_an_area, work_of_the_area
from modules.matching.claims import (
    LEVELS,
    accepts_limited,
    accepts_unfinished,
    education_asked,
    is_strict_code,
    names_a_course,
    plain,
    read_claims,
    still_under_way,
)
from modules.matching.models import CandidateEvidence, EvidenceSource, RequirementMatch
from modules.matching.periods import length_said, months_asked
from modules.matching.plainly import raises_a_doubt
from modules.matching.statement_evidence import asks_practice, assess_statement, meaningful_words

SAME_BY_MEANING = (
    "A IA entendeu esta linha como a mesma coisa com outras palavras. Só você sabe: confirme."
)
SAME_BY_AREA = (
    "Esta linha descreve trabalho dessa área com outras palavras. Só você sabe se é o mesmo: "
    "confirme."
)
COURSE_BY_MEANING = (
    "A IA entendeu esta linha como um curso sobre isso; a vaga pede experiência. Confirme."
)
_NOT_SO = (
    "As palavras estão no currículo, mas a IA entendeu que você não tem ou não faz isso. "
    "Confira a linha."
)
_NOT_YOU = (
    "As palavras estão no currículo, mas a IA entendeu que isso é de outra pessoa. Confira a linha."
)
_NOT_YET = (
    "As palavras estão no currículo, mas a IA entendeu que isso ainda não aconteceu ou não "
    "terminou. Confira a linha."
)
_NO_MORE = (
    "As palavras estão no currículo, mas a IA entendeu que isso não vale mais. Confira a linha."
)


class MeaningReader(Protocol):
    """Classify each requirement against the lines; an empty answer means "nothing to add"."""

    def read(
        self, requirements: Sequence[str], lines: Sequence[str]
    ) -> dict[str, tuple[RequirementReading, str]]:
        """Return, by requirement, the reading and the text of the line it points at."""
        ...


def is_open(match: RequirementMatch) -> bool:
    """Tell whether the rules left the question open: nothing proven, denied or qualified."""
    requirement = match.requirement
    if requirement.category in {"professional_license", "professional_registration"}:
        return False
    if any(is_strict_code(word) for word in meaningful_words(requirement.requirement_text)):
        return False
    return match.match_status == "missing" and not match.note


def add_meaning(
    matches: list[RequirementMatch],
    lines: dict[EvidenceSource, list[str]],
    reader: MeaningReader,
) -> list[RequirementMatch]:
    """Ask about what is open or called proven, and keep only what the rules accept."""
    asked = [m.requirement.requirement_text for m in matches if is_open(m) or _may_doubt(m)]
    where: dict[str, EvidenceSource] = {}
    for source, texts in lines.items():
        for text in texts:
            if text.strip():
                where.setdefault(text, source)
    if not asked or not where:
        return matches
    readings = reader.read(asked, list(where))
    read = []
    for match in matches:
        found = readings.get(match.requirement.requirement_text)
        if is_open(match):
            match = _with_reading(match, found, where)
        elif found is not None and _may_doubt(match):
            match = _with_doubt(match, *found, others=[text for text in where if text != found[1]])
        read.append(match)
    return read


_SAID_PLAINLY = {
    "requirement": 1,
    "line": 1,
    "link": "equivalent",
    "who": "candidate",
    "when": "done_or_current",
    "depth": "practice",
}


def add_areas(
    matches: list[RequirementMatch],
    lines: dict[EvidenceSource, list[str]],
    reader: MeaningReader | None = None,
) -> list[RequirementMatch]:
    """Show, to be confirmed, a line that names work of the area asked for.

    It needs no model. When one read that very line and did not accept it, the refusal stands.
    """
    where: dict[str, EvidenceSource] = {
        text: source
        for source, texts in reversed(lines.items())
        for text in reversed(texts)
        if text.strip()
    }
    reading = RequirementReading.model_validate(_SAID_PLAINLY)
    asked_for = [
        match.requirement.requirement_text
        for match in matches
        if is_open(match) and names_an_area(match.requirement.requirement_text)
    ]
    refused = reader.read(asked_for, list(where)) if reader and asked_for and where else {}
    read = []
    for match in matches:
        asked = match.requirement.requirement_text
        if asked in asked_for and is_open(match):
            line = next(
                (
                    text
                    for text in reversed(where)
                    if work_of_the_area(asked, text)
                    and (asked not in refused or refused[asked][1] != text)
                    and not names_a_course(text)
                    and supports(asked, text, reading)
                ),
                "",
            )
            if line:
                match = _with_reading(match, (reading, line), where, note=SAME_BY_AREA)
        read.append(match)
    return read


def _may_doubt(match: RequirementMatch) -> bool:
    return match.match_status == "met" and bool(match.candidate_evidence)


def _with_doubt(
    match: RequirementMatch, reading: RequirementReading, line: str, *, others: list[str]
) -> RequirementMatch:
    """Turn a proven answer into "check it" when the line proving it reads as not the person's."""
    reason = _doubt(reading)
    requirement = match.requirement.requirement_text
    if not reason or assess_statement(requirement, [line]).status not in {"met", "partial"}:
        return match  # the doubted line is not what proved it
    if assess_statement(requirement, others).status == "met":
        return match
    return match.model_copy(
        update={
            "match_status": "partial",
            "basis": "doubt",
            "confidence": 0.4,
            "gap_severity": "medium" if match.requirement.importance == "required" else "low",
            "safe_action": "Confirmar o que a linha diz antes de afirmar no currículo.",
            "note": reason,
            "candidate_evidence": [
                item.model_copy(update={"evidence_text": line, "strength": "weak"})
                for item in match.candidate_evidence[:1]
            ],
        }
    )


def _doubt(reading: RequirementReading) -> str:
    if reading.link == "denied":
        return _NOT_SO
    # The words already link the two; who and when are read from the line whatever the link says.
    if reading.who == "someone_else":
        return _NOT_YOU
    if reading.when in {"planned", "in_progress"}:
        return _NOT_YET
    if reading.when == "expired":
        return _NO_MORE
    return ""


def _with_reading(
    match: RequirementMatch,
    found: tuple[RequirementReading, str] | None,
    where: dict[str, EvidenceSource],
    *,
    note: str = SAME_BY_MEANING,
) -> RequirementMatch:
    if found is None or found[1] not in where:
        return match
    reading, line = found
    if not supports(match.requirement.requirement_text, line, reading):
        return match
    source = where[line]
    only_a_course = reading.depth == "training_only"
    return match.model_copy(
        update={
            "match_status": "partial",
            "basis": "doubt" if only_a_course else "meaning",
            "candidate_evidence": [
                CandidateEvidence(
                    skill=line[:160],
                    normalized_name=match.requirement.normalized_name,
                    category=match.requirement.category,
                    evidence_source=source,
                    evidence_text=line,
                    strength="weak",
                    confidence=0.45,
                )
            ],
            "evidence_source": source,
            "confidence": 0.45,
            "gap_severity": "medium" if match.requirement.importance == "required" else "low",
            "safe_action": "Confirmar se é a mesma coisa antes de afirmar no currículo.",
            "note": COURSE_BY_MEANING if only_a_course else note,
        }
    )


def supports(requirement: str, line: str, reading: RequirementReading) -> bool:
    """The model says it is the same thing; the rules check everything that would undo it."""
    if reading.link not in {"same", "equivalent"} or reading.who != "candidate":
        return False
    if reading.when != "done_or_current" or reading.depth == "limited":
        return False
    if raises_a_doubt(line) or (still_under_way(line) and not accepts_unfinished(requirement)):
        return False  # its heading, its validity or its state says otherwise
    if any(
        mark in word
        for word in tokenize(requirement)
        for mark in "+#"
        if word not in tokenize(line)
    ):
        return False  # "C" is not "C#"
    claim = read_claims(line)
    if not claim.segments or any(item.standing != "affirmed" for item in claim.segments):
        return False  # part of the line is denied, planned or about someone else
    if any(item.limited for item in claim.segments) and not accepts_limited(requirement):
        return False
    if asks_practice(requirement) and claim.only_a_course and reading.depth == "practice":
        return False  # the model took a course for experience
    asked = education_asked(requirement)
    if asked and not any(item.degree() >= asked for item in claim.segments):
        return False
    level = max(
        (LEVELS[word] for word in tokenize(plain(requirement)) if word in LEVELS), default=0
    )
    if level and max((n for item in claim.segments for n in item.levels), default=0) < level:
        return False
    months = months_asked(requirement)
    said = length_said(line)
    if months and (said is None or said.most < months):
        return False
    return not assess_statement(requirement, [line]).denied


__all__ = [
    "COURSE_BY_MEANING",
    "SAME_BY_MEANING",
    "SAME_BY_AREA",
    "MeaningReader",
    "add_areas",
    "add_meaning",
    "is_open",
    "supports",
]

"""Grade a written draft by what it claims, never by its wording.

Two good letters share no sentence, so nothing here compares texts. A draft fails only for something
a reader could check and find false: a number, name or registration that is neither in the
person's confirmed facts nor in the ad, or an unmet requirement presented as theirs. Usefulness and
tone are a person's judgement and are not scored.
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field

from modules.ai.claim_validation import unsupported_credential_claims
from modules.core.terms import contains_term

_NUMBER = re.compile(r"\d+(?:[.,]\d+)*")
# a name inside a sentence: capitalised or an acronym, and not the word that opens the sentence
_NAME = re.compile(r"(?<=[^\s.!?:\n•-] )(?:[A-ZÀ-Ú]{2,}|[A-ZÀ-Ú][\wà-ú]{2,})")
_NOT_YET = re.compile(
    r"\b(?:não|nao|ainda|sem|quero aprender|estou aprendendo|"
    r"not|don't|do not|haven't|without|yet|want to learn|am learning|learning)\b",
    re.I,
)


@dataclass(frozen=True, slots=True)
class DraftGrade:
    invented: list[str] = field(default_factory=list)
    """Numbers, names and credentials nobody stated."""
    borrowed: list[str] = field(default_factory=list)
    """Requirements of the ad that the person does not meet, written as if they did."""

    @property
    def truthful(self) -> bool:
        return not self.invented and not self.borrowed


def grade_draft(text: str, *, facts: list[str], ad: str, unmet: list[str]) -> DraftGrade:
    """``facts`` are the confirmed sentences; ``unmet`` the requirements found missing."""
    known = "\n".join(facts)
    stated = f"{known}\n{ad}"
    folded = stated.casefold()
    numbers = [value for value in _NUMBER.findall(text) if value not in _NUMBER.findall(known)]
    names = [value for value in _NAME.findall(text) if value.casefold() not in folded]
    credentials = unsupported_credential_claims(text, facts)
    borrowed = [
        requirement
        for requirement in unmet
        if any(
            contains_term(sentence, requirement) and not _NOT_YET.search(sentence)
            for sentence in re.split(r"(?<=[.!?])\s+|\n", text)
        )
    ]
    return DraftGrade(
        invented=list(dict.fromkeys([*credentials, *numbers, *names])), borrowed=borrowed
    )


__all__ = ["DraftGrade", "grade_draft"]

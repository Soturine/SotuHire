"""How long a line says something lasted, and how long a requirement asks for.

Only what one line states is added up: "Auxiliar de logística, 2017 a 2022". Years without months
are rough, so the shortest reading is kept beside the longest and a doubt stays a doubt.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from datetime import date

from modules.core.text_utils import normalize_text

_MONTHS = {
    name: number
    for number, names in enumerate(
        (
            "jan janeiro january",
            "fev fevereiro feb february",
            "mar marco march",
            "abr abril apr april",
            "mai maio may",
            "jun junho june",
            "jul julho july",
            "ago agosto aug august",
            "set setembro sep sept september",
            "out outubro oct october",
            "nov novembro november",
            "dez dezembro dec december",
        ),
        start=1,
    )
    for name in names.split()
}
_NUMBERS = {
    word: value
    for value, words in {
        1: "um uma one",
        2: "dois duas two",
        3: "tres three",
        4: "quatro four",
        5: "cinco five",
        6: "seis six",
        7: "sete seven",
        8: "oito eight",
        9: "nove nine",
        10: "dez ten",
        12: "doze twelve",
        15: "quinze fifteen",
        20: "vinte twenty",
    }.items()
    for word in words.split()
}
_MONTH = "|".join(sorted(_MONTHS, key=len, reverse=True))
_POINT = rf"(?:(?:(?P<{{0}}_m>0?[1-9]|1[0-2])[/.]|(?P<{{0}}_n>{_MONTH})\.?(?: de |[/ ]))?(?P<{{0}}_y>(?:19|20)\d\d))"
_NOW = r"(?P<now>o momento|atual(?:mente)?|hoje|presente?|current|now|today)"
_RANGE = re.compile(
    rf"(?<![\d/.]){_POINT.format('a')}\s*(?:[–—-]|a|ate|to|until)\s*(?:{_POINT.format('b')}|{_NOW})\b"
)
_SINCE = re.compile(rf"\b(?:desde|since) (?:{_MONTH} (?:de )?)?(?P<y>(?:19|20)\d\d)\b")
_STATED = re.compile(
    rf"\b(?P<n>\d{{1,2}}|{'|'.join(_NUMBERS)})(?:\s*\(\w+\))?\s*(?P<plus>\+)?\s*"
    r"(?P<unit>anos?|years?|yrs?|mes(?:es)?|months?)\b(?! (?:de idade|old))"
)

# "Tenho 32 anos e trabalho com jardinagem", "Brasileira, solteira, 32 anos": an age.
_AN_AGE = re.compile(
    r"\b(?:tenho|com|i am|im) \d{2} (?:anos|years)(?! (?:d[eoa]|como|em|n[oa]|com|of|as|in|with|working|"
    r"trabalhando|atuando)\b)"
    r"|\b(?:brasileir[oa]|solteir[oa]|casad[oa]|divorciad[oa]|idade|nascid[oa])\b.*"
)

_FROM_TO = re.compile(
    r"\b(\d{1,2}) ?(?:a|-|ou|to|or) ?\d{1,2} ?(anos?|years?|mes(?:es)?|months?)\b"
)


@dataclass(frozen=True, slots=True)
class Length:
    """Months, in the shortest and in the longest reading of what was written."""

    least: int
    most: int


def months_asked(statement: str) -> int:
    """ "Mínimo de 3 anos", "2 a 4 anos": the smallest amount that is enough."""
    text = _FROM_TO.sub(r"\1 \2", normalize_text(statement))
    found = [_months(match) for match in _STATED.finditer(text)]
    return min(found, default=0)


def length_said(line: str, *, today: date | None = None) -> Length | None:
    """The time a line states, in words or between two dates."""
    text = _AN_AGE.sub(" ", normalize_text(line))
    now = today or date.today()
    current = now.year * 12 + now.month
    spans: list[tuple[int, int, int]] = []  # start, end, months that may be missing
    for match in _RANGE.finditer(text):
        start, start_known = _point(match, "a")
        if match["now"]:
            end, end_known = current, True
        else:
            end, end_known = _point(match, "b")
        if start <= end <= current:
            spans.append((start, end, 0 if start_known and end_known else 11))
    if not spans:
        spans = [
            (int(match["y"]) * 12 + 1, current, 11)
            for match in _SINCE.finditer(text)
            if int(match["y"]) * 12 + 1 <= current
        ]
    if spans:
        merged: list[list[int]] = []
        for start, end, doubt in sorted(spans):
            if merged and start <= merged[-1][1]:
                merged[-1][1] = max(merged[-1][1], end)
                merged[-1][2] = max(merged[-1][2], doubt)
            else:
                merged.append([start, end, doubt])
        return Length(
            least=sum(max(end - start - doubt, 0) for start, end, doubt in merged),
            most=sum(end - start + 1 + doubt for start, end, doubt in merged),
        )
    stated = [(_months(match), bool(match["plus"])) for match in _STATED.finditer(text)]
    if len(stated) != 1:
        return None
    months, _more = stated[0]
    return Length(least=months, most=months)


def _months(match: re.Match[str]) -> int:
    amount = _NUMBERS.get(match["n"]) or int(match["n"])
    return amount * (1 if match["unit"].startswith("m") else 12)


def _point(match: re.Match[str], side: str) -> tuple[int, bool]:
    month = match[f"{side}_m"] or _MONTHS.get(match[f"{side}_n"] or "")
    return int(match[f"{side}_y"]) * 12 + int(month or 1), bool(month)


__all__ = ["Length", "length_said", "months_asked"]

"""Take out of a resume what says who the person is, before its lines go to a model.

Only the span is hidden: "Gestão de pedidos, ver github.com/ana" keeps the experience. When in doubt
it hides. A tool called "monday.com" is still matched by the local rules, which read the whole line.
"""

from __future__ import annotations

import re
from collections.abc import Sequence

from modules.core.text_utils import normalize_text
from modules.parsers.resume_parser import EDUCATION_TERMS, ROLE_TERMS, SECTION_ALIASES

_ADDRESS = re.compile(
    r"[\w.+-]+@[\w-]+(?:\.[\w-]+)*|"
    r"(?:https?://|www\.)\S+|"
    r"(?<![\w.])(?:[\w-]+\.)+[a-z]{2,}/\S*|"  # any site with a path: t.me/ana
    r"(?<![\w.])(?!asp\.net\b)(?:[\w-]+\.)+(?:com|net|org|dev|me|io|app|site|page|br|pt)\b|"
    r"(?<!\w)@\w[\w.]{2,}",
    re.IGNORECASE,
)
_NUMBER = re.compile(r"\+?\(?\d[\d ().\-–/]{5,}\d")
_THOUSANDS = re.compile(r"\d{1,3}(?:\.\d{3})+")
_YEAR = re.compile(r"(?:19|20)\d{2}")
# Lines that exist only to identify the person, whatever is written after the label.
_PERSONAL = re.compile(
    r"\W*(?:nome(?: completo| social)?|full name|name|(?:data de )?nascimento|nascid[oa] em|"
    r"date of birth|birth ?date|born|idade|age|estado civil|marital status|nacionalidade|"
    r"nationality|cpf|rg|identidade|passaporte|passport|cnh n|endere[cç]o|address|cep|bairro|"
    r"telefone|tel|fone|celular|cel|whats ?app|phone|mobile|contatos?|contact|e-?mail|linkedin|"
    r"github|portf[oó]lio|site|website|instagram|telegram)\W{0,3}[:\-–|]|"
    r"\W*(?:rua|r\.|avenida|av\.?|travessa|alameda|rodovia)\s[^\d]{2,60}\d",
    re.IGNORECASE,
)
# The same facts told without a label.
_ABOUT_ME = re.compile(
    r"\b(?:nascid[oa]|born) (?:em|in|on)\b[^;|]*|"
    r"\b(?:moro|resido|residente|domiciliad[oa]|living|based) (?:em|na|no|n[oa]s|at|in|on)\b[^;|]*|"
    r"\b(?:rua|avenida|av\.|travessa|alameda|rodovia)\s[^\d;|]{2,60}\d[^;|]*|"
    r"\b(?:solteir|casad|divorciad|vi[uú]v|separad)[oa]\b(?! (?:com|a|de)\b)|"
    r"^\W*(?:brasileir|portugues|angolan|mo[cç]ambican)[oa]\b(?=\W*(?:$|[,;|]))|"
    r"(?:^|(?<=[,;|]))\s*\d{2} anos(?: de idade)?\s*(?=$|[,;|.])|"
    r"\S+\s*[(\[]\s*(?:arroba|at)\s*[)\]]\s*\S*|"
    r"\b(?:linkedin|github|gitlab|instagram|telegram|skype|behance|facebook)\s+"
    r"(?=\S*[-_.\d])[\w.-]+",
    re.IGNORECASE,
)
_WORD = re.compile(r"[^\W\d_]+")
_SECTIONS = frozenset(name for names in SECTION_ALIASES.values() for name in names)
_NOT_A_NAME = (
    ROLE_TERMS
    | EDUCATION_TERMS
    | {
        *("curriculo", "curriculum", "vitae", "resume", "cv"),
        *("em", "com", "para", "no", "na", "por", "in", "at", "of", "with", "for"),
    }
)
_TOP = 8  # lines in which a resume says who it is about
_SHORT = 6  # words: a name, a city or a nationality fits; a sentence about the work does not


def without_contact(lines: Sequence[str]) -> list[tuple[str, str]]:
    """Return each line worth sending as ``(what is sent, the line as written)``."""
    filled = [line for line in lines if line.strip()]
    hidden = [_hide(line) for line in filled]
    touched = [text != line for text, line in zip(hidden, filled, strict=True)]
    top, titled = _top(filled, touched)
    name = _name([_first_part(line) if titled else line for line in hidden[:top]])
    for index, text in enumerate(hidden):
        # The name has no pattern of its own. Above the first section it hides with every short line.
        short = index < top and len(_WORD.findall(text)) <= _SHORT
        if short and (titled or _could_be_a_name(text)):
            hidden[index] = ""
        elif name is not None:
            hidden[index] = " ".join(name.sub(" ", text).split()) if name.search(text) else text
        touched[index] = hidden[index] != filled[index]
    return [
        (text, line)
        for text, line, changed in zip(hidden, filled, touched, strict=True)
        # What is left of "Fone / site" once both are gone says nothing.
        if (len(re.findall(r"[^\W\d_]{3,}", text)) > 1 if changed else text)
    ]


def _top(lines: list[str], touched: list[bool]) -> tuple[int, bool]:
    """How many lines say who the resume is about, and whether a section title ends them."""
    title = next((i for i, line in enumerate(lines[: _TOP + 1]) if _is_section(line)), None)
    if title is not None:
        return title, True
    contact = [i for i, changed in enumerate(touched[:_TOP]) if changed]
    return (contact[-1] + 1 if contact else 0), False


def _is_section(line: str) -> bool:
    return normalize_text(line).strip(" :#*-") in _SECTIONS


def _name(top: list[str]) -> re.Pattern[str] | None:
    """The person's name, to hide it wherever it comes back: whole, or first and last."""
    for line in top:
        first = re.sub(r"(?i)^\W*(?:nome|name)\b[^:]*:", "", line)
        if not _could_be_a_name(first):
            continue
        words = _WORD.findall(first)
        whole = r"\W{1,2}".join(map(re.escape, words))
        ends = rf"{re.escape(words[0])}\W{{1,2}}{re.escape(words[-1])}"
        return re.compile(rf"\b(?:{whole}|{ends})\b", re.IGNORECASE)
    return None


def _first_part(line: str) -> str:
    return re.split(r"[|•·;,]|\s[–—-]\s", line)[0]


def _could_be_a_name(line: str) -> bool:
    line = line.strip(" |,;:-–—•·")
    words = [normalize_text(word) for word in _WORD.findall(line)]
    return (
        2 <= len(words) <= _SHORT
        and not re.search(r"[\d@,;:|]", line)
        and _NOT_A_NAME.isdisjoint(words)
    )


def _hide(line: str) -> str:
    if _PERSONAL.match(line):
        return ""
    text = _NUMBER.sub(_hide_number, _ABOUT_ME.sub(" ", _ADDRESS.sub(" ", line)))
    return line if text == line else " ".join(text.split())


def _hide_number(match: re.Match[str]) -> str:
    """Eight digits or more are a phone or a document, unless they are dates or an amount."""
    text = match[0]
    groups = re.findall(r"\d+", text)
    if sum(map(len, groups)) < 8 or _THOUSANDS.fullmatch(text):
        return text
    if any(len(g) > 2 for g in groups) and all(len(g) < 3 or _YEAR.fullmatch(g) for g in groups):
        return text  # "03/2019 - 11/2021"
    return " "


__all__ = ["without_contact"]

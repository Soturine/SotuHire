"""Take out of a resume what says who the person is, before its lines go to a model.

Only the span is hidden: "Gestão de pedidos, ver github.com/ana" keeps the experience. When in doubt
it hides. A tool called "monday.com" is still matched by the local rules, which read the whole line.
"""

from __future__ import annotations

import re
from collections.abc import Sequence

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
_NAME_WORD = r"(?:[^\W\d_a-z][^\W\d_]*\.?|d[aeo]s?|e)"
# Two to six capitalised words and nothing else, as a name is written at the top of a resume.
_NAME = re.compile(rf"{_NAME_WORD}(?: {_NAME_WORD}){{1,5}}")


def without_contact(lines: Sequence[str]) -> list[tuple[str, str]]:
    """Return each line worth sending as ``(what is sent, the line as written)``."""
    filled = [line for line in lines if line.strip()]
    hidden = [_hide(line) for line in filled]
    touched = [text != line for text, line in zip(hidden, filled, strict=True)]
    # The name has no pattern of its own: it is the first line, right above the contact ones.
    if any(touched[1:6]) and _NAME.fullmatch(filled[0].strip()):
        hidden[0] = ""
    return [
        (text, line)
        for text, line, changed in zip(hidden, filled, touched, strict=True)
        # What is left of "Fone / site" once both are gone says nothing.
        if (len(re.findall(r"[^\W\d_]{3,}", text)) > 1 if changed else text)
    ]


def _hide(line: str) -> str:
    if _PERSONAL.match(line):
        return ""
    text = _NUMBER.sub(_hide_number, _ADDRESS.sub(" ", line))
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

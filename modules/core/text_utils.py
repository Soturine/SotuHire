"""Small text helpers shared by deterministic MVP rules."""

from __future__ import annotations

import re
import unicodedata
from collections.abc import Iterable

TOKEN_PATTERN = re.compile(r"[a-z0-9]+(?:[+#]+|\.[a-z0-9]+)?")
STOPWORDS = {
    "a",
    "ao",
    "aos",
    "as",
    "com",
    "como",
    "da",
    "das",
    "de",
    "do",
    "dos",
    "e",
    "em",
    "empresa",
    "esta",
    "este",
    "experiencia",
    "para",
    "por",
    "que",
    "requisitos",
    "ser",
    "sera",
    "sobre",
    "sua",
    "suas",
    "tem",
    "ter",
    "the",
    "uma",
    "vaga",
    "voce",
    # Function words only: they matched every text and inflated coverage, mostly for English ads.
    "and",
    "are",
    "but",
    "can",
    "for",
    "from",
    "has",
    "have",
    "into",
    "its",
    "more",
    "not",
    "our",
    "that",
    "their",
    "them",
    "these",
    "this",
    "those",
    "was",
    "were",
    "who",
    "will",
    "with",
    "you",
    "your",
    "cada",
    # What the employer does to the vacancy, never what it asks for.
    "nao",
    "necessario",
    "necessaria",
    "precisamos",
    "buscamos",
    "procuramos",
    "exigimos",
    "oferecemos",
    "contratamos",
    "desejamos",
    "entre",
    "essa",
    "esse",
    "foi",
    "isso",
    "mais",
    "nas",
    "nos",
    "nossa",
    "nosso",
    "ou",
    "pela",
    "pelo",
    "sao",
    "sem",
    "seu",
    "seus",
    "umas",
    "uns",
}

# Short names that are unambiguous in any casing once isolated by boundaries.
_SHORT_TERMS = frozenset(
    {"bi", "c#", "cd", "ci", "dp", "f#", "js", "k8s", "ml", "qa", "rh", "ti", "ts", "ui", "ux"}
)
# Short names that are also ordinary words or letters: accepted only as written by a professional.
_CASED_TERMS = {"Go": "go", "R": "r", "C": "c", "IA": "ia", "AI": "ai", "IT": "it", "HR": "hr"}
_CASED_PATTERN = re.compile(r"(?<![\w+#&.$/-])(?:Go|R|C|IA|AI|IT|HR)(?![\w+#&$-])(?!\.\w)")
_SLASHED_PATTERN = re.compile(r"(?<=[\w+#]/)(?:Go|R|C)(?![\w+#&$-])|(?<![\w/])(?:Go|R|C)(?=/[A-Z])")
# "categoria C", "vitamina C", "classe R": the letter names a grade, not a language.
_GRADED_BY = frozenset(
    {
        "categoria",
        "category",
        "class",
        "classe",
        "cnh",
        "curva",
        "grade",
        "grupo",
        "hepatite",
        "letra",
        "nivel",
        "plano",
        "tipo",
        "turma",
        "type",
        "vitamin",
        "vitamina",
    }
)


_ENGLISH = frozenset(
    [
        "the",
        "and",
        "with",
        "for",
        "you",
        "your",
        "our",
        "we",
        "are",
        "will",
        "of",
        "to",
        "in",
        "at",
        "from",
        "by",
        "on",
        "requirements",
        "experience",
        "skills",
    ]
)
_PORTUGUESE = frozenset(
    [
        "de",
        "e",
        "com",
        "para",
        "você",
        "sua",
        "nossa",
        "que",
        "uma",
        "um",
        "em",
        "requisitos",
        "experiência",
        "não",
        "os",
        "as",
    ]
)


def normalize_text(text: str | None) -> str:
    """Return lowercase, accent-free text with normalized whitespace."""
    decomposed = unicodedata.normalize("NFKD", text or "")
    ascii_text = "".join(char for char in decomposed if not unicodedata.combining(char))
    lowered = ascii_text.lower()
    return " ".join(lowered.split())


def tokenize(text: str | None) -> list[str]:
    """Extract normalized word-like tokens while preserving their order."""
    return TOKEN_PATTERN.findall(normalize_text(text))


def extract_keywords(text: str | None, limit: int = 40) -> list[str]:
    """Extract unique, meaningful keyword candidates from text."""
    keywords: list[str] = []
    seen: set[str] = set()
    short = short_technical_terms(text)
    for token in tokenize(text):
        if token in seen or (token not in short and (token in STOPWORDS or len(token) < 3)):
            continue
        seen.add(token)
        keywords.append(token)
        if len(keywords) >= limit:
            break
    return keywords


def short_technical_terms(text: str | None) -> set[str]:
    """Return names shorter than three letters that the original ``text`` uses as skills.

    Casing and context matter: lowercase ``go`` or the ``C`` of "CNH categoria C" is not a language.
    """
    source = text or ""
    found: set[str] = set()
    for match in re.finditer(r"(?<![\w+#&$])[A-Za-z][A-Za-z0-9]?[#s]?(?![\w+#&$])", source):
        if match.group().casefold() in _SHORT_TERMS:
            found.add(match.group().casefold())
    for match in _CASED_PATTERN.finditer(source):
        if _reads_as_skill(source, match):
            found.add(_CASED_TERMS[match.group()])
    for match in _SLASHED_PATTERN.finditer(source):
        if not _names_a_grade(source, match):
            found.add(_CASED_TERMS[match.group()])
    return found


def _reads_as_skill(source: str, match: re.Match[str]) -> bool:
    if _names_a_grade(source, match):
        return False
    before = source[max(0, match.start() - 40) : match.start()].rstrip(" \t")
    after = source[match.end() : match.end() + 40]
    if len(match.group()) == 1 and re.match(r"\.\s{0,9}[A-ZÀ-Ý]", after) and before[-1:].isalpha():
        return False  # middle initial: "Ana C. Souza"
    if match.group() != "Go":
        return True
    if re.match(r"\s{1,9}to\b", after):
        return False
    starts_sentence = not before or before[-1] in ".!?\n"
    return not (starts_sentence and re.match(r"\s{1,9}(?!(?:e|ou|and|or)\b)[a-zà-ÿ]", after))


def _names_a_grade(source: str, match: re.Match[str]) -> bool:
    if len(match.group()) != 1:
        return False
    before = normalize_text(source[max(0, match.start() - 40) : match.start()])
    words = re.findall(r"\w+", before)
    letters = re.compile(r"[abde]")
    while words and (letters.fullmatch(words[-1]) or words[-1] in {"ou", "and", "or"}):
        words.pop()
    if words and words[-1] in _GRADED_BY:
        return True
    # A run of single letters ("B, C, D") is a list of grades.
    after = source[match.end() : match.end() + 40]
    return bool(re.match(r"\s{0,9}(?:,|/|e|ou)\s{0,9}[ABDE](?!\w)", after))


def unique_texts(values: Iterable[object]) -> list[str]:
    """Trimmed texts in their first order, one per normalized form; empty ones are left out."""
    result: list[str] = []
    seen: set[str] = set()
    for value in values:
        cleaned = str(value or "").strip()
        key = normalize_text(cleaned)
        if key and key not in seen:
            seen.add(key)
            result.append(cleaned)
    return result


def text_language(text: str) -> str:
    """``en`` when the text reads as English; Portuguese otherwise."""
    words = re.findall(r"[a-zà-ú]+", text.casefold())
    english = sum(word in _ENGLISH for word in words)
    return "en" if english > sum(word in _PORTUGUESE for word in words) else "pt"


_ONE_OR_MANY = re.compile(r"(\d+)|\[([^\[\]|]*)\|([^\[\]|]*)\]")


def counted(text: str) -> str:
    """ "1 [vaga|vagas]" is "1 vaga": the form follows the last number before it.

    What comes after a quotation mark was written by the person and stays as it is.
    """
    ours, quote, theirs = text.partition("“")
    last = 0

    def choose(match: re.Match[str]) -> str:
        nonlocal last
        if match[1]:
            last = int(match[1])
            return match[1]
        return match[2] if last == 1 else match[3]

    return _ONE_OR_MANY.sub(choose, ours) + quote + theirs


def first_sentences(text: str | None, limit: int = 2) -> list[str]:
    """Return the first non-empty sentences from user-provided text."""
    sentences = re.split(r"(?<=[.!?])\s+|\n+", (text or "").strip())
    return [sentence.strip() for sentence in sentences if sentence.strip()][:limit]

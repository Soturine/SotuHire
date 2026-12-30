"""Stable identity helpers shared by captures, opportunities, and tracker records."""

from __future__ import annotations

import hashlib
from urllib.parse import urlsplit

from modules.core.entity_identity import normalize_entity_url
from modules.core.text_utils import normalize_text, tokenize

TITLE_STOPWORDS = {
    "a",
    "da",
    "de",
    "do",
    "e",
    "em",
    "para",
    "pessoa",
    "vaga",
}
TITLE_ALIASES = {
    "jr": "junior",
    "sr": "senior",
}


def normalize_opportunity_url(url: str) -> str:
    """Remove volatile URL parts while preserving a stable job path."""
    if not url.strip():
        return ""
    return normalize_entity_url(url)


def opportunity_identity(title: str, company: str = "", source_url: str = "") -> str:
    """Return a stable identity, preferring a normalized source URL."""
    normalized_url = normalize_opportunity_url(source_url)
    if normalized_url:
        return f"url:{normalized_url}"
    return f"job:{normalize_text(title)}|{normalize_text(company)}"


def opportunity_identity_hash(title: str, company: str = "", source_url: str = "") -> str:
    """Return a compact deterministic id for a captured opportunity."""
    value = opportunity_identity(title, company, source_url)
    return hashlib.sha256(value.encode("utf-8")).hexdigest()


def source_domain(url: str) -> str:
    """Return the source hostname without a leading www."""
    domain = urlsplit(url.strip()).netloc.casefold()
    return domain.removeprefix("www.")


def same_opportunity(
    *,
    left_title: str,
    left_company: str = "",
    left_urls: list[str] | None = None,
    right_title: str,
    right_company: str = "",
    right_url: str = "",
) -> bool:
    """Match the same vacancy across tracking URLs and different job portals.

    Taking two vacancies for one loses the first; keeping two copies only costs a click. So two
    addresses of one site are two vacancies, and one address with another employer or another
    role is a list, not a vacancy.
    """
    right = _comparable_url(right_url)
    lefts = [url for url in (_comparable_url(item) for item in left_urls or []) if url]
    left_name = (_title_tokens(left_title), normalize_text(left_company))
    right_name = (_title_tokens(right_title), normalize_text(right_company))
    if right and right in lefts:
        return not _clearly_different(left_name, right_name)
    if right and any(url.partition("/")[0] == right.partition("/")[0] for url in lefts):
        return False
    return bool(left_name[1]) and bool(left_name[0]) and left_name == right_name


def _clearly_different(left: tuple[set[str], str], right: tuple[set[str], str]) -> bool:
    """Tell a list of vacancies from one vacancy whose text was completed ("Analista" → "… Jr")."""
    pairs = [(left[0], right[0]), (set(left[1].split()), set(right[1].split()))]
    return any(one and other and not (one <= other or other <= one) for one, other in pairs)


def _comparable_url(url: str) -> str:
    """The address without the scheme and ``www.``, which do not change the page."""
    return normalize_opportunity_url(url).partition("://")[2].removeprefix("www.")


def _title_tokens(title: str) -> set[str]:
    return {
        TITLE_ALIASES.get(token, token) for token in tokenize(title) if token not in TITLE_STOPWORDS
    }

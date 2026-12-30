"""Whole-term comparison shared by ATS, matching, Radar and Tracker.

``"java" in "javascript"`` is true for Python and false for a recruiter. Everything that asks
"does this text mention that term?" goes through here, so the rule has one owner:

* a term only matches between boundaries (``Java`` is not ``JavaScript``, ``C`` is not ``C#``);
* a specific product may imply the generic skill it is built on, only when listed in
  ``IMPLIED_TERMS`` (``PostgreSQL`` shows ``SQL``; ``NoSQL`` does not), and never the reverse;
* very short names (``Go``, ``R``, ``C``) are found by ``short_technical_terms`` in ``text_utils``,
  which needs the original casing and context.

This is a lexical layer. It never decides that a skill is proven or that two careers are
equivalent; those judgements stay in Match evidence and in reviewable AI suggestions.
"""

from __future__ import annotations

import re
from functools import lru_cache

from modules.core.text_utils import normalize_text

# specific → generic. Keep it factual: using X necessarily means using Y.
IMPLIED_TERMS: dict[str, tuple[str, ...]] = {
    "mariadb": ("sql",),
    "mysql": ("sql",),
    "oracle database": ("sql",),
    "pl/sql": ("sql",),
    "postgres": ("sql", "postgresql"),
    "postgresql": ("sql",),
    "sql server": ("sql",),
    "sqlite": ("sql",),
    "t-sql": ("sql",),
    "js": ("javascript",),
    "next.js": ("react", "javascript"),
    "node.js": ("javascript",),
    "react": ("javascript",),
    "reactjs": ("react", "javascript"),
    "django": ("python",),
    "fastapi": ("python",),
    "flask": ("python",),
    "spring boot": ("java",),
}


def contains_term(text: str, term: str) -> bool:
    """Tell whether ``text`` mentions ``term`` as a whole term, or a term that implies it."""
    wanted = normalize_text(term)
    haystack = normalize_text(text)
    if not wanted or not haystack:
        return False
    if _pattern(wanted).search(haystack):
        return True
    return any(
        wanted in generic and _pattern(specific).search(haystack)
        for specific, generic in IMPLIED_TERMS.items()
    )


def terms_overlap(left: str, right: str) -> bool:
    """Tell whether one phrase contains the other as whole terms ("API REST" and "REST")."""
    return contains_term(left, right) or contains_term(right, left)


def first_contained(terms: list[str], text: str) -> str:
    """Return the first term mentioned by ``text``, or an empty string."""
    return next((term for term in terms if contains_term(text, term)), "")


@lru_cache(maxsize=4096)
def _pattern(normalized: str) -> re.Pattern[str]:
    body = re.escape(normalized).replace(r"\ ", r"[\s_-]+")
    if len(normalized) <= 2:
        # Hyphen, dot, "&" and "$" build other words around a letter: go-live, P&D, R$, r.h.
        return re.compile(rf"(?<![\w+#&$.-]){body}(?![\w+#&$-])(?!\.\w)")
    return re.compile(rf"(?<![\w+#]){body}(?![\w+#])")


def split_by_mention(terms: list[str], text: str) -> tuple[list[str], list[str]]:
    """Split terms into (mentioned, not mentioned) by ``text``, read in full."""
    mentioned = [term for term in terms if contains_term(text, term)]
    return mentioned, [term for term in terms if term not in mentioned]


__all__ = [
    "IMPLIED_TERMS",
    "contains_term",
    "first_contained",
    "split_by_mention",
    "terms_overlap",
]

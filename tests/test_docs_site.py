"""The public site shows the same extension guide as the repository and calls no third party."""

from __future__ import annotations

import importlib.util
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def _guide() -> str:
    spec = importlib.util.spec_from_file_location(
        "extension_guide", ROOT / "docs" / "hooks" / "extension_guide.py"
    )
    assert spec and spec.loader
    hook = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(hook)
    return hook.page_from(hook.SOURCE.read_text(encoding="utf-8"))


def test_the_extension_guide_links_work_from_the_site() -> None:
    guide = _guide()
    links = re.findall(r"\]\(([^)#]+)", guide)

    assert "# SotuHire Companion" in guide
    for link in links:
        if link.startswith("https://github.com/Soturine/SotuHire/blob/main/"):
            assert (ROOT / link.partition("/blob/main/")[2]).exists(), link
        elif not link.startswith("http"):
            assert (ROOT / "docs" / "05-user-guide" / link).resolve().exists(), link


def test_reading_the_docs_loads_nothing_from_elsewhere() -> None:
    config = (ROOT / "mkdocs.yml").read_text(encoding="utf-8")
    theme = "\n".join(p.read_text(encoding="utf-8") for p in (ROOT / "overrides").rglob("*.html"))
    style = (ROOT / "docs/stylesheets/sotuhire-site.css").read_text(encoding="utf-8")

    assert "font: false" in config  # the theme's default asks Google for its fonts
    assert 'data-md-component="source"' not in theme  # and GitHub for the stars
    assert "http" not in style


def test_both_home_pages_tell_the_same_story() -> None:
    portuguese, english = (
        (ROOT / page).read_text(encoding="utf-8") for page in ("docs/index.md", "docs/en/index.md")
    )

    for mark in ('data-kind="proven"', 'data-kind="pending"', 'data-kind="missing"', "<video"):
        assert portuguese.count(mark) == english.count(mark), mark
    assert "\nlang: en\n" in english

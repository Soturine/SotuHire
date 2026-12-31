"""The public site shows the same extension guide as the repository and calls no third party."""

from __future__ import annotations

import hashlib
import importlib.util
import json
import re
import urllib.request
from io import BytesIO
from pathlib import Path

import pytest
from modules.core.version import APP_VERSION
from scripts import fetch_mermaid

ROOT = Path(__file__).resolve().parents[1]
MERMAID = json.loads(fetch_mermaid.MANIFEST.read_text("utf-8"))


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


def test_diagrams_come_from_the_site_itself() -> None:
    """The theme asks unpkg.com for Mermaid unless one is there before the theme's own script."""
    template = (ROOT / "overrides/main.html").read_text(encoding="utf-8")
    scripts = template.partition("{% block scripts %}")[2].partition("{% endblock %}")[0]
    loader = (ROOT / "docs/javascripts/diagrams.js").read_text(encoding="utf-8")
    publishing = (ROOT / ".github/workflows/docs.yml").read_text(encoding="utf-8")

    assert "'class=\"mermaid\"' in page.content" in scripts
    assert 0 < scripts.index("javascripts/diagrams.js") < scripts.index("{{ super() }}")
    assert "window.mermaid = {" in loader and "http" not in loader
    assert f'"../assets/mermaid/{MERMAID["name"]}"' in loader
    assert "python scripts/fetch_mermaid.py site/assets/mermaid" in publishing
    assert (ROOT / "docs/assets/mermaid/LICENSE.txt").read_text("utf-8").startswith("The MIT")


def test_a_diagram_library_that_is_not_the_chosen_one_is_refused(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(urllib.request, "urlopen", lambda *_a, **_k: BytesIO(b"library"))
    right = hashlib.sha256(b"library").hexdigest()

    good = fetch_mermaid.fetch({**MERMAID, "sha256": right}, tmp_path)
    assert good.read_bytes() == b"library"
    with pytest.raises(ValueError, match="manifesto"):
        fetch_mermaid.fetch(MERMAID, tmp_path)
    for address in (
        "https://example.com/mermaid.min.js",
        "https://unpkg.com/mermaid@11/dist/mermaid.min.js",
    ):
        with pytest.raises(ValueError, match="versão fixada"):
            fetch_mermaid.fetch({**MERMAID, "url": address, "sha256": right}, tmp_path)


HOMES = ("docs/index.md", "docs/en/index.md")


def _home(page: str) -> str:
    return (ROOT / page).read_text(encoding="utf-8")


def test_both_home_pages_tell_the_same_story() -> None:
    portuguese, english = map(_home, HOMES)

    for mark in (
        *('data-kind="proven"', 'data-kind="pending"', 'data-kind="missing"', "<!-- tour -->"),
        *("<section", "data-sotu-story", "data-sotu-screens", 'type="radio"', "data-4=", "<h3>"),
    ):
        assert portuguese.count(mark) == english.count(mark) > 0, mark
    assert "\nlang: en\n" in english


@pytest.mark.parametrize("page", HOMES)
def test_every_part_of_the_home_menu_and_every_picture_exists(page: str) -> None:
    home = _home(page)
    sections = re.findall(r"^  - \[([\w-]+), ", home.split("---")[1], re.MULTILINE)

    assert len(sections) == 6
    for section in sections:
        assert f'id="{section}"' in home, section
    pictures = re.findall(r'(?:src|srcset|poster)="([^"]+)"', home)
    assert len(pictures) > 6
    for picture in pictures:
        assert (ROOT / page).parent.joinpath(picture).resolve().exists(), picture


@pytest.mark.parametrize("page", HOMES)
def test_the_home_page_repeats_the_numbers_of_the_readme(page: str) -> None:
    """What was checked is written once, in the README; the home page may not drift from it."""
    readme = (ROOT / "README.md").read_text(encoding="utf-8")
    home = _home(page)

    tests, runs, checks, journeys = (
        re.search(pattern, readme)
        for pattern in (
            r"\*\*([\d.]+) testes\*\* de Python",
            r"\*\*(\d+) execuções",
            r"\*\*(\d+) verificações",
            r"e (\d+) jornadas",
        )
    )
    assert tests and runs and checks and journeys
    number = tests[1] if page == HOMES[0] else tests[1].replace(".", ",")
    for wanted in (number, runs[1], checks[1], journeys[1]):
        assert f"**{wanted} " in home, wanted
    assert APP_VERSION in home


@pytest.mark.parametrize("page", HOMES)
def test_the_drawing_of_the_measurement_has_as_many_squares_as_it_says(page: str) -> None:
    home = _home(page)
    drawing = re.search(r"<svg.*?</svg>", home, re.DOTALL)
    said = re.search(r"\*\*(\d+) \w+ (?:em|in) (\d+)", home)
    assert drawing and said
    width, height = map(float, re.findall(r'viewBox="0 0 (\d+) (\d+)"', drawing[0])[0])
    side = float(re.findall(r'<pattern id="caso" width="([\d.]+)"', drawing[0])[0])
    wrong = drawing[0].partition("sotu-measure__wrong")[2].count("<rect")

    assert round(width / side) * round(height / side) == int(said[2])
    assert wrong == int(said[1])


def test_the_gallery_shows_the_screens_of_today() -> None:
    """The gallery once kept the pictures of an old version; the README always has the current ones."""
    gallery = (ROOT / "docs/01-product/visual-preview.md").read_text(encoding="utf-8")
    pictures = re.findall(r"!\[([^\]]*)\]\(([^)]+)\)", gallery)

    assert len(pictures) > 6
    for words, picture in pictures:
        assert words, picture
        assert (ROOT / "docs/01-product" / picture).resolve().exists(), picture
        assert "v2.0" not in picture


def test_who_asked_for_less_motion_gets_none() -> None:
    """Outside the block for who accepts motion, the site only declares; it does not play."""
    style = (ROOT / "docs/stylesheets/sotuhire-site.css").read_text(encoding="utf-8")
    script = (ROOT / "docs/javascripts/sotuhire-site.js").read_text(encoding="utf-8")
    allowed = style.index("/* Motion:")

    assert not re.search(r"\banimation(?:-name)?:", style[:allowed])
    assert "(prefers-reduced-motion: no-preference)" in style[allowed : allowed + 200]
    assert " scroll-behavior:" not in style[:allowed]
    assert 'matchMedia("(prefers-reduced-motion: reduce)")' in script

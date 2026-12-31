import re
from pathlib import Path

from modules.core.version import APP_VERSION


def _readme() -> str:
    return Path("README.md").read_text(encoding="utf-8")


def test_readme_references_only_current_product_visuals() -> None:
    """Every picture is one that the capture scripts make from the current build."""
    readme = _readme()
    current = ("docs/assets/screenshots/app/", "docs/assets/screenshots/extension/")
    pictures = re.findall(r"!\[([^\]]*)\]\((docs/[^)]+)\)", readme)
    for tag in re.findall(r"<img [^>]+>", readme):
        source, words = re.search(r'src="([^"]+)"', tag), re.search(r'alt="([^"]*)"', tag)
        assert source and words, tag
        pictures.append((words[1], source[1]))
    other = [
        ("another size of the same picture", p) for p in re.findall(r'srcset="([^"]+)"', readme)
    ]

    assert len(pictures) >= 9
    for words, picture in pictures + other:
        assert words, f"{picture} says nothing to who cannot see it"
        assert Path(picture).exists(), picture
        if picture in ("docs/assets/logo.svg", "docs/assets/logo-dark.svg"):
            continue
        assert picture.startswith((*current, "docs/assets/demo/", "docs/assets/tour/")), picture
        assert "sotuhire-v" not in picture, picture
        assert 10_000 < Path(picture).stat().st_size < 3_000_000, picture
    demo = Path("docs/assets/demo/sotuhire-demo.gif")
    assert demo.as_posix() in readme
    assert 100_000 < demo.stat().st_size < 3_000_000  # readable, still light for a README
    assert Path("docs/assets/demo/sotuhire-demo.webm").exists()


def test_readme_pictures_can_be_read_on_a_phone() -> None:
    """A phone gets its own capture of the main screens; a table would show them 120 px wide."""
    for screen in ("application-lab", "cockpit", "resume-studio"):
        assert (
            '<source media="(max-width: 600px)" '
            f'srcset="docs/assets/screenshots/app/mobile-{screen}.png">'
        ) in _readme()
    assert not [line for line in _readme().splitlines() if line.startswith("|") and "![" in line]


def test_readme_serves_who_installs_and_who_evaluates() -> None:
    readme = _readme()
    before_title, title = readme.split("\n# ", 1)

    assert "docs/assets/logo.svg" in before_title
    assert "docs/assets/logo-dark.svg" in before_title
    assert title.startswith("Candidate-se com o que você pode provar\n")
    for section in [
        "## Como funciona",
        "## Veja por dentro",
        "## Instalar",
        "## Seus dados e seus limites",
        "## Para recrutadores",
        "## Contribuir",
        "## Licença",
    ]:
        assert section in readme
    # Never a file that is not there yet: until a version is out, the button gives the one before it.
    released = re.findall(r"^## \[([\d.]+)\]", Path("CHANGELOG.md").read_text("utf-8-sig"), re.M)
    assert released[0] == APP_VERSION
    ways = [f"/archive/refs/tags/v{version}.zip" for version in released[:2]]
    assert any(way in readme for way in [*ways, "/releases/latest/download/SotuHire.zip"])
    assert "copie a pasta `data`" in readme


def test_readme_links_lead_to_files_that_exist() -> None:
    readme = _readme()
    links = re.findall(r"\]\((?!https?:|#)([^)#]+)(?:#[^)]*)?\)", readme)

    assert not [link for link in links if not Path(link).exists()]
    for link in [
        "docs/09-portfolio/portfolio-case-study.md",
        "docs/documentation-index.md",
        "docs/01-product/roadmap.md",
        "docs/02-architecture/evidence-graph.md",
        "docs/02-architecture/human-approved-copilot.md",
        "docs/06-engineering/v2-security-threat-model.md",
        "docs/06-engineering/v2-migration-and-recovery.md",
        "CHANGELOG.md",
        "browser-extension/README.md",
    ]:
        assert link in links

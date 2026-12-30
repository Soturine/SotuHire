from __future__ import annotations

from modules.portfolio.analyzer import analyze_project
from modules.portfolio.schemas import ProjectAnalysisPayload


def _stack(files: list[str], text: str = "") -> set[str]:
    payload = ProjectAnalysisPayload(
        url="https://github.com/example/demo", files_sampled=files, readme_text=text
    )
    return set(analyze_project(payload).stack)


def test_a_data_file_or_a_similar_word_is_not_a_technology() -> None:
    assert _stack(["data.json", "notes.tsv"], "Uses NoSQL and a reactive design") == set()


def test_real_files_and_names_are_recognized() -> None:
    stack = _stack(
        ["src/app.tsx", "index.js", "tests/test_a.py", ".github/workflows/ci.yml", "Dockerfile"],
        "PostgreSQL and React",
    )
    assert {
        "TypeScript",
        "JavaScript",
        "Tests",
        "GitHub Actions",
        "Docker",
        "SQL",
        "React",
    } <= stack

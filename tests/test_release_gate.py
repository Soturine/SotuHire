"""The release gate has to refuse: each way of being not ready is simulated here."""

from __future__ import annotations

import json
import shutil
from pathlib import Path
from typing import Any

import pytest
from scripts import release as gate

VERSION = "9.9.9"
SHA = "a" * 40
JOB = {"name": "Python", "conclusion": "success"}


def _run_of(workflow: str, **changes: str) -> dict[str, str]:
    return {
        "workflowName": workflow,
        "status": "completed",
        "conclusion": "success",
        "event": "push",
        "createdAt": "2026-12-30T10:00:00Z",
        **changes,
    }


class Fake:
    """Git and GitHub answering for a commit that is ready; each test spoils one answer."""

    def __init__(self) -> None:
        self.calls: list[str] = []
        self.answers: dict[str, Any] = {
            "git status": "",
            "git fetch": "",
            "git rev-parse HEAD": SHA,
            "git rev-parse origin/main": SHA,
            f"git tag --list v{VERSION}": "",
            "git tag --list v*": "v1.0.0",
            "git ls-remote": "",
            "gh release list": [{"tagName": "v1.0.0"}],
            "gh run list": [_run_of(name) for name in gate.WORKFLOWS],
            f"gh api repos/{gate.REPOSITORY}/commits": {"total_count": 1, "check_runs": [JOB]},
            f"gh api repos/{gate.REPOSITORY}/code-scanning": [],
        }

    def __call__(self, *command: str) -> str:
        line = " ".join(command)
        self.calls.append(line)
        for start in sorted(self.answers, key=len, reverse=True):
            if line.startswith(start):
                answer = self.answers[start]
                if isinstance(answer, Exception):
                    raise answer
                return answer if isinstance(answer, str) else json.dumps(answer)
        return ""


@pytest.fixture
def fake() -> Fake:
    return Fake()


@pytest.fixture
def folder(tmp_path: Path) -> Path:
    def write(path: str, text: str) -> None:
        (tmp_path / path).parent.mkdir(parents=True, exist_ok=True)
        (tmp_path / path).write_text(text, encoding="utf-8")

    write("pyproject.toml", f'[project]\nversion = "{VERSION}"\n')
    write("uv.lock", f'[[package]]\nname = "sotuhire"\nversion = "{VERSION}"\n')
    write("modules/core/version.py", f'APP_VERSION = "{VERSION}"\n')
    write("apps/web/package.json", json.dumps({"version": VERSION}))
    lock = {"version": VERSION, "packages": {"": {"version": VERSION}}}
    write("apps/web/package-lock.json", json.dumps(lock))
    write("browser-extension/manifest.json", json.dumps({"version": "0.0.1"}))
    write(f"docs/releases/v{VERSION}.md", "# Release de teste\n" + "Texto das notas. " * 40)
    write("CHANGELOG.md", f"## [{VERSION}] - 2026-12-30\n")
    write("mkdocs.yml", f"releases/v{VERSION}.md\n")
    write("README.md", "archive/refs/tags/v1.0.0.zip\n")
    return tmp_path


# Building the files runs the project's own scripts, which have tests of their own.
CHECKS = {k: v for k, v in gate.CHECKS.items() if v is not gate.files_are_rebuilt}


def _ready(fake: Fake, folder: Path) -> bool:
    return gate.check(gate.Release(VERSION, run=fake, root=folder), CHECKS)


def test_a_commit_that_is_ready_passes(fake: Fake, folder: Path) -> None:
    assert _ready(fake, folder)


@pytest.mark.parametrize(
    ("question", "answer"),
    [
        ("git status", " M README.md"),
        ("git rev-parse origin/main", "b" * 40),
        (f"git tag --list v{VERSION}", f"v{VERSION}"),
        ("git ls-remote", f"{SHA}\trefs/tags/v{VERSION}"),
        ("gh release list", [{"tagName": f"v{VERSION}"}]),
        ("gh run list", []),
        ("gh run list", [_run_of("CI"), _run_of("CodeQL")]),
        ("gh run list", [*map(_run_of, ["CI", "CodeQL"]), _run_of("Docs", conclusion="failure")]),
        ("gh run list", [*map(_run_of, ["CI", "Docs"]), _run_of("CodeQL", status="in_progress")]),
        ("gh run list", [*map(_run_of, ["CI", "Docs"]), _run_of("CodeQL", event="schedule")]),
        ("gh run list", gate.NotReady("sem rede")),
        (f"gh api repos/{gate.REPOSITORY}/commits", {"total_count": 0, "check_runs": []}),
        (f"gh api repos/{gate.REPOSITORY}/commits", {"total_count": 2, "check_runs": [JOB]}),
        (
            f"gh api repos/{gate.REPOSITORY}/commits",
            {"total_count": 1, "check_runs": [{**JOB, "conclusion": "cancelled"}]},
        ),
        (
            f"gh api repos/{gate.REPOSITORY}/commits",
            {"total_count": 1, "check_runs": [{**JOB, "conclusion": None}]},
        ),
        (f"gh api repos/{gate.REPOSITORY}/code-scanning", [{"number": 1}]),
        (f"gh api repos/{gate.REPOSITORY}/code-scanning", "not json"),
    ],
)
def test_git_or_github_saying_otherwise_stops_it(
    fake: Fake, folder: Path, question: str, answer: Any
) -> None:
    assert question in fake.answers
    fake.answers[question] = answer
    assert not _ready(fake, folder)


@pytest.mark.parametrize(
    ("path", "text"),
    [
        ("pyproject.toml", '[project]\nversion = "9.9.8"\n'),
        ("modules/core/version.py", ""),
        ("apps/web/package.json", '{"version": "9.9.8"}'),
        (f"docs/releases/v{VERSION}.md", "# Curta\n"),
        (f"docs/releases/v{VERSION}.md", "TODO " * 200),
        ("CHANGELOG.md", "## [9.9.8]\n"),
        ("mkdocs.yml", ""),
        ("README.md", f"archive/refs/tags/v{VERSION}.zip"),
        ("uv.lock", ""),
    ],
)
def test_a_file_that_was_forgotten_stops_it(fake: Fake, folder: Path, path: str, text: str) -> None:
    (folder / path).write_text(text, encoding="utf-8")
    assert not _ready(fake, folder)


def test_a_refused_release_publishes_nothing(
    fake: Fake, folder: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    fake.answers["git status"] = " M start.py"
    release = gate.Release(VERSION, run=fake, root=folder)
    monkeypatch.setattr(gate, "Release", lambda _: release)
    assert gate.main([VERSION, "--publish"]) == 1
    assert "Nada foi publicado" in capsys.readouterr().out
    assert not [call for call in fake.calls if " push " in call or " create " in call]


@pytest.mark.parametrize("damaged", [False, True])
def test_the_draft_is_shown_only_when_the_upload_is_intact(
    fake: Fake, folder: Path, damaged: bool
) -> None:
    release = gate.Release(VERSION, run=fake, root=folder)
    dist = folder / "dist"
    dist.mkdir()
    for path in release.assets:
        path.write_bytes(path.name.encode())
    lines = [f"{gate._sha256(path)}  {path.name}\n" for path in release.assets]
    (dist / "SHA256SUMS").write_text("".join(lines), encoding="utf-8")
    if damaged:
        release.assets[1].write_bytes(b"other")

    def answer(*command: str) -> str:
        if command[:3] == ("gh", "release", "download"):
            shutil.copytree(dist, command[command.index("--dir") + 1], dirs_exist_ok=True)
        return fake(*command)

    release.run = answer
    if damaged:
        with pytest.raises(gate.NotReady, match="publicado diferente"):
            gate.publish(release)
    else:
        gate.publish(release)
    assert any("--draft=false" in call for call in fake.calls) is not damaged


def test_a_job_that_was_skipped_did_not_approve_anything(fake: Fake, folder: Path) -> None:
    skipped = {**JOB, "conclusion": "skipped"}
    fake.answers[f"gh api repos/{gate.REPOSITORY}/commits"] = {
        "total_count": 1,
        "check_runs": [skipped],
    }
    assert not _ready(fake, folder)


def test_files_and_sums_replaced_together_are_still_noticed(fake: Fake, folder: Path) -> None:
    release = gate.Release(VERSION, run=fake, root=folder)
    published = folder / "published"
    for place, content in ((folder / "dist", b"mine"), (published, b"theirs")):
        place.mkdir()
        for path in release.assets:
            (place / path.name).write_bytes(content)
        sums = [f"{gate._sha256(place / path.name)}  {path.name}\n" for path in release.assets]
        (place / "SHA256SUMS").write_text("".join(sums), encoding="utf-8")

    def answer(*command: str) -> str:
        if command[:3] == ("gh", "release", "download"):
            shutil.copytree(published, command[command.index("--dir") + 1], dirs_exist_ok=True)
        return fake(*command)

    release.run = answer
    with pytest.raises(gate.NotReady, match="deste computador|neste computador"):
        gate.verify_published(release)

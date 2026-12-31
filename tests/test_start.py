"""``python start.py`` is the first thing a person runs, before anything is installed."""

from __future__ import annotations

import ast
import os
import socket
import subprocess
import sys
from collections.abc import Iterator
from pathlib import Path

import pytest
import start


def test_it_needs_nothing_that_is_not_in_python_itself() -> None:
    tree = ast.parse(Path(start.__file__).read_text(encoding="utf-8"))
    modules = {
        name.partition(".")[0]
        for node in ast.walk(tree)
        for name in (
            [alias.name for alias in node.names]
            if isinstance(node, ast.Import)
            else [node.module or ""]
            if isinstance(node, ast.ImportFrom)
            else []
        )
    }

    assert modules <= set(sys.stdlib_module_names)


def test_every_service_stays_on_this_computer() -> None:
    services = {name: command for name, _, command, _ in start._services(start._options([]))}

    assert set(services) == {"API", "Extensão", "Páginas"}
    assert services["Páginas"][-5:] == ["--host", "127.0.0.1", "--port", "5173", "--strictPort"]


def test_the_extension_bridge_can_be_left_out() -> None:
    names = [name for name, *_ in start._services(start._options(["--no-companion"]))]

    assert names == ["API", "Páginas"]


def test_a_busy_port_is_said_before_anything_is_installed(
    monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    def refuse(**_: object) -> Path:
        raise AssertionError("nothing may be installed")

    with socket.create_server(("127.0.0.1", 0)) as taken:
        port = taken.getsockname()[1]
        monkeypatch.setattr(start, "_check_tools", lambda **_: None)
        monkeypatch.setattr(start, "_prepare_python", refuse)
        monkeypatch.setattr(start, "_services", lambda _: [("API", port, [], start.ROOT)])

        assert start.main(["--no-browser"]) == 1
    assert f"porta {port}" in capsys.readouterr().err


def test_a_missing_node_says_what_to_install(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(start.shutil, "which", lambda _: None)

    with pytest.raises(start.CannotStart, match=r"Node\.js 22"):
        start._check_tools(web=True)


@pytest.fixture
def pages(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Iterator[tuple[Path, list[str]]]:
    """A small web folder and the npm steps that ran on it."""
    for name in ("src/app.tsx", "index.html", "package-lock.json", "public/logo.svg"):
        path = tmp_path / name
        path.parent.mkdir(exist_ok=True)
        path.write_text(name, encoding="utf-8")
    steps: list[str] = []

    def run(command: list[str], folder: Path, _purpose: str) -> None:
        steps.append(command[1])
        target = folder / ("node_modules" if command[1] == "ci" else "dist")
        target.mkdir(exist_ok=True)

    monkeypatch.setattr(start, "WEB", tmp_path)
    monkeypatch.setattr(start, "_run", run)
    yield tmp_path, steps


def _prepare(steps: list[str]) -> list[str]:
    steps.clear()
    start._prepare_web(install=True, build=True)
    return list(steps)


def test_pages_are_prepared_again_only_when_something_changed(
    pages: tuple[Path, list[str]],
) -> None:
    web, steps = pages
    assert _prepare(steps) == ["ci", "run"]
    assert _prepare(steps) == []

    (web / "src" / "app.tsx").write_text("changed", encoding="utf-8")
    assert _prepare(steps) == ["run"]
    (web / "public" / "logo.svg").unlink()
    assert _prepare(steps) == ["run"]
    (web / "package-lock.json").write_text("other versions", encoding="utf-8")
    assert _prepare(steps) == ["ci", "run"]


def test_a_new_release_from_a_zip_is_shown_even_with_older_dates(
    pages: tuple[Path, list[str]],
) -> None:
    # The bug: files of a ZIP carry the date of the release, before the pages were built here, so
    # the comparison by date kept serving the previous version.
    web, steps = pages
    _prepare(steps)
    for name in ("src/app.tsx", "package-lock.json"):
        (web / name).write_text("version 2", encoding="utf-8")
        os.utime(web / name, (100, 100))
    assert _prepare(steps) == ["ci", "run"]


def test_a_step_that_failed_runs_again(
    pages: tuple[Path, list[str]], monkeypatch: pytest.MonkeyPatch
) -> None:
    _, steps = pages
    _prepare(steps)
    works = start._run

    def fail(*_: object) -> None:
        raise start.CannotStart("interrompido")

    (start.WEB / "src" / "app.tsx").write_text("changed", encoding="utf-8")
    monkeypatch.setattr(start, "_run", fail)
    with pytest.raises(start.CannotStart):
        _prepare(steps)
    monkeypatch.setattr(start, "_run", works)
    assert _prepare(steps) == ["run"]


def test_the_image_reader_is_installed_only_when_asked_and_then_kept(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    installed: list[str] = []
    for name in ("pyproject.toml", "uv.lock"):
        (tmp_path / name).write_text("package = []\n", encoding="utf-8")
    venv = tmp_path / ".venv"
    python = venv / ("Scripts/python.exe" if os.name == "nt" else "bin/python")
    python.parent.mkdir(parents=True)
    python.touch()
    monkeypatch.setattr(start, "ROOT", tmp_path)
    monkeypatch.setattr(start, "VENV", venv)
    monkeypatch.setattr(start, "_run", lambda command, *_: installed.append(command[-1]))
    monkeypatch.setattr(start, "_has_pip", lambda _: True)

    start._prepare_python(install=True)
    start._prepare_python(install=True, ocr=True)
    start._prepare_python(install=True)
    (tmp_path / "uv.lock").write_text("package = []\n# newer\n", encoding="utf-8")
    start._prepare_python(install=True)

    assert installed == [".[ai]", ".[ai,ocr]", ".[ai,ocr]"]


def test_an_environment_left_half_made_is_made_again(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    for name in ("pyproject.toml", "uv.lock"):
        (tmp_path / name).write_text("package = []\n", encoding="utf-8")
    monkeypatch.setattr(start, "ROOT", tmp_path)
    monkeypatch.setattr(start, "VENV", tmp_path / ".venv")
    subprocess.run([sys.executable, "-m", "venv", "--without-pip", str(start.VENV)], check=True)
    ran: list[list[str]] = []
    monkeypatch.setattr(start, "_run", lambda command, *_: ran.append(command))

    start._prepare_python(install=True)

    # Before: "No module named pip", on every start, until the folder was deleted by hand.
    assert ran[0][1:4] == ["-m", "venv", "--clear"]
    assert ran[1][1:4] == ["-m", "pip", "install"]


def test_a_service_that_dies_points_to_its_log() -> None:
    with pytest.raises(start.CannotStart, match=r"api\.log"):
        dead = start.subprocess.Popen([sys.executable, "-c", "raise SystemExit(3)"])
        start._wait("API", 1, dead, seconds=20)


@pytest.mark.parametrize("value", ["0", "1"])
def test_a_pip_setting_of_the_computer_does_not_stop_the_installation(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, value: str
) -> None:
    """With this one, whatever its value, pip expects tools that the new .venv does not have."""
    monkeypatch.setattr(start, "LOGS", tmp_path)
    monkeypatch.setenv("PIP_NO_BUILD_ISOLATION", value)
    monkeypatch.setenv("PIP_INDEX_URL", "https://pip.example/simple")
    show = "import os; print([os.getenv(f'PIP_{n}') for n in ('NO_BUILD_ISOLATION', 'INDEX_URL')])"

    start._run([sys.executable, "-c", show], tmp_path, "mostrar")

    said = start._log("instalação").read_text(encoding="utf-8")
    assert said.strip() == "[None, 'https://pip.example/simple']"

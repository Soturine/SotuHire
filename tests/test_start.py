"""``python start.py`` is the first thing a person runs, before anything is installed."""

from __future__ import annotations

import ast
import os
import socket
import sys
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


def test_pages_are_prepared_again_only_when_something_changed(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(start, "WEB", tmp_path)
    source, page = tmp_path / "src" / "app.tsx", tmp_path / "dist" / "index.html"
    for path in (source, page, tmp_path / "index.html", tmp_path / "package-lock.json"):
        path.parent.mkdir(exist_ok=True)
        path.write_text("", encoding="utf-8")
        os.utime(path, (100, 100))
    os.utime(page, (200, 200))

    assert not start._older_than_sources(page)
    os.utime(source, (300, 300))
    assert start._older_than_sources(page)


def test_a_service_that_dies_points_to_its_log() -> None:
    with pytest.raises(start.CannotStart, match=r"api\.log"):
        dead = start.subprocess.Popen([sys.executable, "-c", "raise SystemExit(3)"])
        start._wait("API", 1, dead, seconds=20)

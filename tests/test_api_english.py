"""The English catalog of API messages follows what the API really writes (#65)."""

from __future__ import annotations

import ast
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
CATALOG = ROOT / "apps" / "web" / "src" / "lib" / "i18n" / "en-server.ts"
ENTRY = re.compile(r'^\s*(?P<key>"(?:[^"\\]|\\.)*"):\s*(?P<value>"(?:[^"\\]|\\.)*"),?$', re.M)


def _catalog() -> dict[str, str]:
    text = re.sub(r":\n\s+\"", ': "', CATALOG.read_text(encoding="utf-8"))
    return {json.loads(m["key"]): json.loads(m["value"]) for m in ENTRY.finditer(text)}


def _template(node: ast.expr) -> str | None:
    if isinstance(node, ast.Call) and getattr(node.func, "id", "") == "counted":
        return _template(node.args[0])
    if isinstance(node, ast.Constant) and isinstance(node.value, str):
        return node.value.strip()
    if isinstance(node, ast.JoinedStr):
        parts = [part.value if isinstance(part, ast.Constant) else "\0" for part in node.values]
        text = "".join(str(part) for part in parts).strip()
        pieces = text.split("\0")
        return pieces[0] + "".join(f"{{{i}}}{piece}" for i, piece in enumerate(pieces[1:]))
    return None


def _sources() -> dict[Path, ast.Module]:
    paths = [*(ROOT / "apps" / "api").rglob("*.py"), *(ROOT / "modules").rglob("*.py")]
    return {path: ast.parse(path.read_text(encoding="utf-8")) for path in paths}


def test_every_translated_message_still_exists_in_the_api() -> None:
    written = {
        re.sub(r"\{limit\}", "{0}", text)
        for tree in _sources().values()
        for node in ast.walk(tree)
        if isinstance(node, (ast.Constant, ast.JoinedStr)) and (text := _template(node))
    }
    catalog = _catalog()
    assert len(catalog) > 600
    assert sorted(set(catalog) - written) == []


def test_every_message_and_error_of_the_api_has_an_english_version() -> None:
    catalog = _catalog()
    missing: list[str] = []
    for path, tree in _sources().items():
        if "apps" not in path.relative_to(ROOT).parts[:1]:
            continue
        for node in ast.walk(tree):
            if not isinstance(node, ast.Call):
                continue
            for keyword in node.keywords:
                text = _template(keyword.value) if keyword.arg in {"detail", "message"} else None
                # a detail that only repeats another message has nothing of its own to translate
                words = re.search(r"[^\W\d_]{3,} ", re.sub(r"\{\d+\}", "", text or ""))
                if words and text not in catalog:
                    missing.append(f"{path.name}:{node.lineno}: {text}")
    assert missing == []


def test_every_reason_the_engine_gives_has_an_english_version() -> None:
    """The reasons are constants: the test above, which reads calls, does not see them."""
    catalog = _catalog()
    missing = [
        f"{path.name}: {text}"
        for path, tree in _sources().items()
        if path.parent.name == "matching"
        for node in tree.body
        if isinstance(node, ast.Assign)
        and (text := _template(node.value))
        and re.match(r"[A-ZÀ-Ý][^\\|]*[a-z] [^\\|]*\.$", text)
        and text not in catalog
    ]
    assert missing == []


def test_every_reason_of_the_next_actions_has_an_english_version() -> None:
    """They are plain values in a tuple, which the test above does not see."""
    tree = ast.parse((ROOT / "modules/copilot_v2/career_state.py").read_text(encoding="utf-8"))
    actions = next(n for n in ast.walk(tree) if getattr(n, "name", "") == "candidates")
    said = {
        text
        for item in ast.walk(actions)
        if isinstance(item, ast.Tuple)
        for value in item.elts
        if (text := _template(value)) and text.endswith(".")
    }
    assert len(said) > 6
    assert sorted(said - set(_catalog())) == []

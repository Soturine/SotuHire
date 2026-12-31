"""One is singular, and what the person wrote is not touched."""

import ast
import re
from pathlib import Path

from modules.core.text_utils import counted

ROOT = Path(__file__).resolve().parents[1]


def test_the_word_follows_the_last_number() -> None:
    assert counted("1 [vaga|vagas], 0 [alerta|alertas]") == "1 vaga, 0 alertas"
    assert counted("12 [evidência aguarda|evidências aguardam]") == "12 evidências aguardam"
    assert counted("1 [trecho|trechos]: “Uso [a|b] 2”") == "1 trecho: “Uso [a|b] 2”"


def test_every_message_with_two_forms_chooses_one() -> None:
    """ "[vaga|vagas]" only reaches the person as one word when ``counted`` reads it."""
    two_forms = re.compile(r"\[[\w/ ]+\|[\w/ ]+\]|\w\((?:s|es|ns|ões|oes)\)")
    left = []
    for path in [*(ROOT / "modules").rglob("*.py"), *(ROOT / "apps" / "api").rglob("*.py")]:
        tree = ast.parse(path.read_text(encoding="utf-8"))
        read = {
            id(node.args[0])
            for node in ast.walk(tree)
            if isinstance(node, ast.Call) and getattr(node.func, "id", "") == "counted"
        }
        for node in ast.walk(tree):
            if isinstance(node, ast.JoinedStr) and id(node) not in read and "ui" not in path.parts:
                text = "".join(str(getattr(part, "value", "")) for part in node.values)
                if two_forms.search(text):
                    left.append(f"{path.name}:{node.lineno}: {text}")
    assert left == []

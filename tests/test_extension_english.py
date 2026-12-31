"""Everything the extension can show has an English text, and no English text is left over."""

import ast
import json
import re
import subprocess
from html.parser import HTMLParser
from pathlib import Path

EXTENSION = Path("browser-extension")
SCRIPTS = (
    "popup.js",
    "github_injected.js",
    "background.js",
    "queue_runtime.js",
    "project_analysis.js",
)
# Where the texts that the Companion answers with are written.
COMPANION = [
    *sorted(Path("modules/local_api").glob("*.py")),
    Path("modules/portfolio/ai_analysis.py"),
    Path("modules/portfolio/analyzer.py"),
]
# Written for the AI provider, stored in the project's data, or a name.
NOT_SHOWN = re.compile(
    r"^(Analise este perfil|Use SOMENTE|Os scores locais|Responda em|EVIDÊNCIAS PÚBLICAS|ANÁLISE LOCAL"
    r"|Você é um revisor|Seguidores:|Repositórios públicos:|Bearer )"
)
SAME_IN_BOTH = {"SotuHire", "SotuHire Insight", "Segoe UI", "Google Gemini", "OpenAI"}


def _catalog() -> dict[str, str]:
    script = (
        "globalThis.matchMedia = () => ({ matches: false });"
        "require('./browser-extension/i18n.js');"
        "process.stdout.write(JSON.stringify(SotuHireI18n.EN))"
    )
    run = subprocess.run(["node", "-e", script], check=True, capture_output=True, encoding="utf-8")
    return json.loads(run.stdout)


class _Texts(HTMLParser):
    def __init__(self) -> None:
        super().__init__()
        self.found: set[str] = set()
        self.skip: list[bool] = [False]

    def handle_starttag(self, tag, attrs):
        given = dict(attrs)
        for name in ("aria-label", "placeholder"):
            if text := given.get(name):
                self.found.add(text)
        if tag not in {"meta", "link", "input", "rect", "br"}:
            hidden = tag in {"title", "code"} or "data-live" in given or "translate" in given
            self.skip.append(self.skip[-1] or hidden)

    def handle_startendtag(self, tag, attrs):
        given = dict(attrs)
        self.found.update(filter(None, map(given.get, ("aria-label", "placeholder"))))

    def handle_endtag(self, tag):
        if tag not in {"rect", "input"}:
            self.skip.pop()

    def handle_data(self, data):
        text = " ".join(data.split())
        if re.search(r"[A-Za-zÀ-ú]{2}", text) and not self.skip[-1]:
            self.found.add(text)


def _shown_by_scripts() -> set[str]:
    literal = re.compile(r'"((?:[^"\\\n]|\\.)*)"|`((?:[^`\\]|\\.)*)`')
    shown = set()
    for name in SCRIPTS:
        source = (EXTENSION / name).read_text(encoding="utf-8")
        source = re.sub(r"const styles = `.*?`;", "", source, flags=re.S)
        source = re.sub(r"/\*.*?\*/", "", source, flags=re.S)
        source = re.sub(r"^\s*//.*$", "", source, flags=re.M)
        for match in literal.finditer(source):
            text = match[1] if match[1] is not None else match[2]
            index = iter(range(10))
            text = re.sub(
                r"\$\{(?:[^{}]|\{[^{}]*\})*\}", lambda _m, i=index: f"{{{next(i)}}}", text
            )
            sentence = re.match(r"(?:\{\d\} )?[A-ZÀ-Ú\d][a-zà-ú]*,? \S|\{\d\} [a-zà-ú]{3}", text)
            if sentence and "\\n" not in text and not NOT_SHOWN.match(text) and "<" not in text:
                shown.add(text)
        shown.update(re.findall(r'\bt\(\s*"((?:[^"\\]|\\.)*)"', source))
        shown.update(re.findall(r'\bsection\(\s*"([^"]+)"', source))
        shown.update(re.findall(r'\b(?:title|label): "([^"]+)"', source))
    return shown


def _said_by_the_companion() -> set[str]:
    texts = set()
    for path in COMPANION:
        for node in ast.walk(ast.parse(path.read_text(encoding="utf-8"))):
            if isinstance(node, ast.FunctionDef | ast.ClassDef | ast.Module) and ast.get_docstring(
                node
            ):
                node.body[0].value.value = ""  # type: ignore[attr-defined]
            if isinstance(node, ast.JoinedStr):
                index = iter(range(10))
                texts.add(
                    "".join(
                        str(part.value) if isinstance(part, ast.Constant) else f"{{{next(index)}}}"
                        for part in node.values
                    )
                )
                for part in node.values:
                    if isinstance(part, ast.Constant):
                        part.value = ""
            elif isinstance(node, ast.Constant) and isinstance(node.value, str):
                texts.add(node.value)
    return {
        text
        for text in texts
        if re.match(r"(?:\{\d\} )?[A-ZÀ-Úa-z][\w/-]* \S.*\.$", text, re.S)
        and not re.match(r"(Capturada pela|Importada de uma)", text)
    }


def test_every_text_of_the_extension_has_an_english_one() -> None:
    catalog = _catalog()
    page = _Texts()
    page.feed((EXTENSION / "popup.html").read_text(encoding="utf-8"))
    shown = page.found | _shown_by_scripts() | _said_by_the_companion()
    missing = sorted(shown - catalog.keys() - SAME_IN_BOTH)
    assert not missing, "\n".join(missing)


def test_english_has_no_leftover_and_keeps_the_values() -> None:
    catalog = _catalog()
    sources = "\n".join(
        path.read_text(encoding="utf-8")
        for path in [
            EXTENSION / "popup.html",
            *(EXTENSION / name for name in SCRIPTS),
            *COMPANION,
        ]
    )
    # Values are `{0}` here and `${…}` or f-strings there: compare by the fixed words.
    flat = re.sub(r'["`]\s*(?:f?")?|\s+', " ", sources)
    for text, english in catalog.items():
        parts = [part.strip() for part in re.split(r"\{\d\}", text) if len(part.strip()) > 3]
        assert all(" ".join(part.split()) in " ".join(flat.split()) for part in parts), text
        assert sorted(re.findall(r"\{\d\}", text)) == sorted(re.findall(r"\{\d\}", english)), text


def test_a_filled_message_is_translated_with_what_it_quotes() -> None:
    script = (
        "globalThis.matchMedia = () => ({ matches: false });"
        "require('./browser-extension/i18n.js');"
        "const { translate } = SotuHireI18n;"
        "process.stdout.write(JSON.stringify(["
        "translate('Feita por regras no navegador, sem IA. O SotuHire está fechado.', 'en-US'),"
        "translate('3 capturas enviadas.', 'en-US'),"
        "translate('Texto que ninguém traduziu', 'en-US'),"
        "translate('{0} capturas enviadas.', 'pt-BR', [3])]))"
    )
    run = subprocess.run(["node", "-e", script], check=True, capture_output=True, encoding="utf-8")
    assert json.loads(run.stdout) == [
        "Made by rules in the browser, without AI. SotuHire is closed.",
        "3 captures sent.",
        "Texto que ninguém traduziu",
        "3 capturas enviadas.",
    ]

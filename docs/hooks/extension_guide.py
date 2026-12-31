"""The extension guide on the site is ``browser-extension/README.md``, with its links adjusted.

One text for the repository, the ZIP and the site: a copy would be out of date at the next change.
"""

from __future__ import annotations

import re
from pathlib import Path

from mkdocs.config.defaults import MkDocsConfig
from mkdocs.structure.files import File, Files

ROOT = Path(__file__).resolve().parents[2]
SOURCE = ROOT / "browser-extension" / "README.md"
PAGE = "05-user-guide/extension.md"
REPOSITORY = "https://github.com/Soturine/SotuHire/blob/main/browser-extension/"


def on_files(files: Files, config: MkDocsConfig) -> Files:
    files.append(File.generated(config, PAGE, content=page_from(SOURCE.read_text("utf-8"))))
    return files


def page_from(readme: str) -> str:
    text = readme.replace("](../docs/", "](../")
    text = re.sub(r"\]\((?!https?:|\.\./|#)", f"]({REPOSITORY}", text)
    front = "other: en/extension/\nlook: guide\ndescription: Salve a vaga que você está lendo com um clique."
    return f"---\n{front}\n---\n\n{text}"

"""Puts the diagram library in the published site: python scripts/fetch_mermaid.py site/assets/mermaid

Readers get it from the site itself, never from someone else's. A file that is not exactly the one
in ``docs/assets/mermaid/manifest.json`` stops the publication. To update: change the version, the
address and the SHA-256 of the file in the npm package.
"""

from __future__ import annotations

import hashlib
import json
import sys
import urllib.request
from pathlib import Path

MANIFEST = Path(__file__).resolve().parents[1] / "docs" / "assets" / "mermaid" / "manifest.json"
SOURCE = "https://unpkg.com/mermaid@"


def fetch(library: dict[str, str], folder: Path) -> Path:
    if not library["url"].startswith(f"{SOURCE}{library['version']}/"):
        raise ValueError(f"endereço que não é o da versão fixada: {library['url']}")
    with urllib.request.urlopen(library["url"], timeout=120) as answer:  # noqa: S310 (checked above)
        content = answer.read()
    if hashlib.sha256(content).hexdigest() != library["sha256"]:
        raise ValueError(f"{library['name']} não é o arquivo do manifesto")
    target = folder / library["name"]
    target.write_bytes(content)
    return target


def main() -> None:
    folder = Path(sys.argv[1])
    folder.mkdir(parents=True, exist_ok=True)
    print(f"{fetch(json.loads(MANIFEST.read_text('utf-8')), folder)}: confere com o manifesto")


if __name__ == "__main__":
    main()

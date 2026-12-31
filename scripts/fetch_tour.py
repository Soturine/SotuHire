"""Puts the tour videos in the published site: python scripts/fetch_tour.py site/assets/tour

They live in a GitHub release because Git is a bad place for them. A file that is not exactly the
one in ``docs/assets/tour/manifest.json`` stops the publication.
"""

from __future__ import annotations

import hashlib
import json
import sys
import urllib.request
from pathlib import Path

MANIFEST = Path(__file__).resolve().parents[1] / "docs" / "assets" / "tour" / "manifest.json"
RELEASES = "https://github.com/Soturine/SotuHire/releases/download/"


def fetch(video: dict[str, str], folder: Path) -> Path:
    if not video["url"].startswith(RELEASES):
        raise ValueError(f"fora das releases do projeto: {video['url']}")
    # GitHub keeps a "not found" for a while, one for each kind of request; ask as browsers do.
    request = urllib.request.Request(video["url"], headers={"Accept": "*/*"})  # noqa: S310
    with urllib.request.urlopen(request, timeout=120) as answer:  # noqa: S310 (checked above)
        content = answer.read()
    if hashlib.sha256(content).hexdigest() != video["sha256"]:
        raise ValueError(f"{video['name']} não é o arquivo do manifesto")
    target = folder / video["name"]
    target.write_bytes(content)
    return target


def main() -> None:
    folder = Path(sys.argv[1])
    folder.mkdir(parents=True, exist_ok=True)
    for video in json.loads(MANIFEST.read_text("utf-8"))["videos"]:
        print(f"{fetch(video, folder)}: confere com o manifesto")


if __name__ == "__main__":
    main()

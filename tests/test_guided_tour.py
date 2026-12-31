"""The guided tour on the site: both languages complete, in step with the films, and checked."""

from __future__ import annotations

import hashlib
import importlib.util
import json
import re
import urllib.request
from io import BytesIO
from pathlib import Path
from types import ModuleType, SimpleNamespace
from typing import Any

import pytest
from scripts import fetch_tour

ROOT = Path(__file__).resolve().parents[1]
FOLDER = ROOT / "docs" / "assets" / "tour"
MANIFEST: dict[str, Any] = json.loads((FOLDER / "manifest.json").read_text("utf-8"))
FILMS = [(kind, lang) for kind in ("tour", "short") for lang in ("pt-BR", "en")]


def _hook() -> ModuleType:
    spec = importlib.util.spec_from_file_location("tour", ROOT / "docs" / "hooks" / "tour.py")
    assert spec and spec.loader
    hook = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(hook)
    return hook


def _cues(file: Path) -> list[tuple[float, float, str]]:
    def seconds(clock: str) -> float:
        hours, minutes, rest = clock.split(":")
        return int(hours) * 3600 + int(minutes) * 60 + float(rest)

    blocks = file.read_text("utf-8").strip().split("\n\n")[1:]
    parted = [block.split("\n", 1) for block in blocks]
    return [(*map(seconds, when.split(" --> ")), said.strip()) for when, said in parted]  # type: ignore[misc]


@pytest.mark.parametrize(("kind", "lang"), FILMS)
def test_every_film_has_its_texts_in_step(kind: str, lang: str) -> None:
    video = next(v for v in MANIFEST["videos"] if (v["kind"], v["lang"]) == (kind, lang))
    script = json.loads((FOLDER / f"{kind}.{lang}.json").read_text("utf-8"))
    captions = _cues(FOLDER / f"{kind}.{lang}.vtt")
    chapters = _cues(FOLDER / f"{kind}.{lang}.chapters.vtt")

    assert (video["width"], video["height"]) == (1920, 1080)
    assert video["video"].startswith("h264") and video["video"].endswith("yuv420p")
    assert video["audio"].startswith("aac")
    assert abs(video["seconds"] - script["seconds"]) < 0.2
    assert -17 <= video["lufs"] <= -15 and video["true_peak_dbtp"] <= -1
    assert video["black_frames"] == 0
    assert captions[-1][1] <= video["seconds"] + 0.1
    for (start, end, said), (following, _, _) in zip(captions, captions[1:], strict=False):
        assert start < end <= following
        assert len(said.split("\n")) <= 2 and max(map(len, said.split("\n"))) <= 46, said
    # What is read in the captions is what the transcript says, word for word.
    spoken = " ".join(text for chapter in script["chapters"] for text in chapter["text"])
    assert " ".join(said for *_, said in captions).split() == spoken.split()
    assert [title for *_, title in chapters] == [c["title"] for c in script["chapters"]]
    assert (FOLDER / f"{kind}.{lang}.jpg").stat().st_size < 300_000


@pytest.mark.parametrize("lang", ["pt-BR", "en"])
def test_the_page_plays_from_the_site_and_does_not_start_by_itself(lang: str) -> None:
    page = _hook().page_for(lang, MANIFEST)
    tags = re.findall(r"<(?:video|source|track)[^>]+>", page)

    assert len(re.findall(r"<video", page)) == 2
    assert not [tag for tag in tags if "http" in tag or "autoplay" in tag]
    assert all(" controls " in tag for tag in tags if tag.startswith("<video"))
    assert page.count('kind="captions"') == page.count('kind="chapters"') == 2
    chapters = [
        chapter
        for kind in ("tour", "short")
        for chapter in _cues(FOLDER / f"{kind}.{lang}.chapters.vtt")
    ]
    assert page.count("data-sotu-seek") == len(chapters) > 14
    for name in re.findall(r"assets/tour/([^\"#]+)", page):
        assert (FOLDER / name).exists() or name in {v["name"] for v in MANIFEST["videos"]}, name


@pytest.mark.parametrize(("page", "lang"), [("index.md", "pt-BR"), ("en/index.md", "en")])
def test_the_home_page_shows_both_films_in_its_own_language(page: str, lang: str) -> None:
    hook = _hook()
    home = (ROOT / "docs" / page).read_text("utf-8")
    where = SimpleNamespace(file=SimpleNamespace(src_uri=page))
    shown = hook.on_page_markdown(home, page=where, config={}, files=None)
    tags = re.findall(r"<(?:video|source|track)[^>]+>", shown)

    assert hook.MARK not in shown
    assert set(re.findall(r'[^/"]+\.mp4', shown)) == {
        f"sotuhire-{k}-{lang}.mp4" for k in ("tour", "short")
    }
    assert set(re.findall(r'srclang="([^"]+)"', shown)) == {lang}
    assert not [tag for tag in tags if "http" in tag or "autoplay" in tag]
    # without JavaScript the browser's own bar is the only way to play
    assert all(" controls " in tag for tag in tags if tag.startswith("<video"))


def test_a_video_that_is_not_the_one_in_the_manifest_is_refused(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    video = {"name": "x.mp4", "url": fetch_tour.RELEASES + "tour-v1/x.mp4"}
    monkeypatch.setattr(urllib.request, "urlopen", lambda *_a, **_k: BytesIO(b"film"))

    good = fetch_tour.fetch({**video, "sha256": hashlib.sha256(b"film").hexdigest()}, tmp_path)
    assert good.read_bytes() == b"film"
    with pytest.raises(ValueError, match="manifesto"):
        fetch_tour.fetch({**video, "sha256": "0" * 64}, tmp_path)
    with pytest.raises(ValueError, match="fora das releases"):
        fetch_tour.fetch({**video, "url": "https://example.com/x.mp4", "sha256": ""}, tmp_path)

"""The guided tour pages, written from the same files the films were made from.

The home pages show the same films: a line ``<!-- tour -->`` in them becomes the player.

Captions, chapters and transcripts come from ``tools/media``; the videos are too big for the
repository and are fetched when the site is published (``scripts/fetch_tour.py``).
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from mkdocs.config.defaults import MkDocsConfig
from mkdocs.structure.files import File, Files
from mkdocs.structure.pages import Page

FOLDER = Path(__file__).resolve().parents[1] / "assets" / "tour"
PAGES = {"pt-BR": "tour.md", "en": "en/tour.md"}
HOMES = {"index.md": ("pt-BR", "assets/tour/"), "en/index.md": ("en", "../assets/tour/")}
MARK = "<!-- tour -->"
TEXT = {
    "pt-BR": {
        "front": "title: Tour guiado\nother: en/tour/\nlook: tour\nhide: [navigation, toc]\n"
        "description: O SotuHire do começo ao fim, com narração, legendas e transcrição.",
        "title": "Tour guiado",
        "intro": "A Marina, uma pessoa fictícia que trabalha com logística, sai do currículo solto até a "
        "candidatura acompanhada. O tour mostra cada parte do aplicativo, o que ele não faz e, no fim, "
        "como foi construído e testado.",
        "label": "Tour do SotuHire em português, com narração e legendas",
        "captions": "Português",
        "chapters_track": "Capítulos",
        "about": "Gravado no aplicativo real, versão {version}. As pessoas e as vagas são fictícias. A voz é "
        "gerada por computador.",
        "download": "Baixar o vídeo ({size} MB)",
        "subtitles": "Legendas",
        "chapters": "Capítulos",
        "watch": "Assistir",
        "choose": "Qual versão?",
        "tour": "Tour completo",
        "short": "Versão curta",
        "short_note": "Dois minutos, para quem está recrutando ou quer só a ideia: o que o programa responde, "
        "o que ele não aceita e como foi testado. Para se aprofundar, leia o "
        "[estudo de caso](09-portfolio/portfolio-case-study.md).",
        "short_label": "Versão curta do tour, com narração e legendas",
        "next_text": "[Experimentar no navegador](https://soturine.github.io/SotuHire/demo/dashboard/)"
        "{ .sotu-button .sotu-button--main }\n"
        "[Instalar](05-user-guide/getting-started.md){ .sotu-button }",
        "transcript": "Transcrição",
        "transcript_note": "Todo o texto falado no tour completo.",
        "assets": "../assets/tour/",
    },
    "en": {
        "front": "title: Guided tour\nother: tour/\nlang: en\nlook: tour\nhide: [navigation, toc]\n"
        "description: SotuHire from start to finish, with narration, captions and transcript.",
        "title": "Guided tour",
        "intro": "Marina, a fictional person who works in logistics, goes from a loose resume to applications "
        "she can keep track of. The tour shows each part of the app, what it does not do and, at the end, "
        "how it was built and tested.",
        "label": "Tour of SotuHire in English, with narration and captions",
        "captions": "English",
        "chapters_track": "Chapters",
        "about": "Recorded in the real app, version {version}. The people and the jobs are fictional. The "
        "voice is computer generated.",
        "download": "Download the video ({size} MB)",
        "subtitles": "Captions",
        "chapters": "Chapters",
        "watch": "Watch",
        "choose": "Which version?",
        "tour": "Full tour",
        "short": "Short version",
        "short_note": "Two minutes, for those who are hiring or just want the idea: what the program answers, "
        "what it refuses and how it was tested. To go deeper, read the "
        "[case study](../09-portfolio/portfolio-case-study.md) (in Portuguese).",
        "short_label": "Short version of the tour, with narration and captions",
        "next_text": "[Try it in the browser](https://soturine.github.io/SotuHire/demo/dashboard/)"
        "{ .sotu-button .sotu-button--main }\n"
        "[Install](getting-started.md){ .sotu-button }",
        "transcript": "Transcript",
        "transcript_note": "Everything said in the full tour.",
        "assets": "../../assets/tour/",
    },
}


def on_files(files: Files, config: MkDocsConfig) -> Files:
    manifest = json.loads((FOLDER / "manifest.json").read_text("utf-8"))
    for lang, page in PAGES.items():
        files.append(File.generated(config, page, content=page_for(lang, manifest)))
    return files


def clock(seconds: float) -> str:
    minutes, rest = divmod(int(seconds), 60)
    return f"{minutes}:{rest:02d}"


def _script(kind: str, lang: str) -> dict[str, Any]:
    return json.loads((FOLDER / f"{kind}.{lang}.json").read_text("utf-8"))


def on_page_markdown(markdown: str, page: Page, config: MkDocsConfig, files: Files) -> str:
    if page.file.src_uri not in HOMES:
        return markdown
    lang, assets = HOMES[page.file.src_uri]
    if markdown.count(MARK) != 1:
        raise ValueError(f"{page.file.src_uri} precisa de uma linha {MARK}")
    manifest = json.loads((FOLDER / "manifest.json").read_text("utf-8"))
    return markdown.replace(MARK, home_player(lang, manifest, assets))


def _video(manifest: dict[str, Any], kind: str, lang: str) -> dict[str, Any]:
    return next(v for v in manifest["videos"] if (v["kind"], v["lang"]) == (kind, lang))


def _film(video: dict[str, Any], text: dict[str, str], assets: str) -> str:
    """The film beside its chapters. The covers have their own play mark: the script makes it work."""
    kind, lang = video["kind"], video["lang"]
    source = f"{assets}{video['name']}"
    name = f"{kind}-film"
    label = text["label"] if kind == "tour" else text["short_label"]
    chapters = "\n".join(
        f'<li><a href="{source}#t={chapter["start"]:.0f}" data-sotu-seek="{name}" '
        f'data-at="{chapter["start"]}"><b>{clock(chapter["start"])}</b> {chapter["title"]}</a></li>'
        for chapter in _script(kind, lang)["chapters"]
    )
    return f"""<div class="sotu-reel" data-film="{kind}">
<div class="sotu-stage" data-watch="{text["watch"]}: {label}">
<video class="sotu-film" id="{name}" controls playsinline preload="none" \
poster="{assets}{kind}.{lang}.jpg" aria-label="{label}">
<source src="{source}" type="video/mp4">
<track kind="captions" src="{assets}{kind}.{lang}.vtt" srclang="{lang}" label="{text["captions"]}" default>
<track kind="chapters" src="{assets}{kind}.{lang}.chapters.vtt" srclang="{lang}" label="{text["chapters_track"]}">
</video>
</div>
<ol class="sotu-chapters" aria-label="{text["chapters"]}" tabindex="0">
{chapters}
</ol>
</div>"""


def home_player(lang: str, manifest: dict[str, Any], assets: str) -> str:
    """Both films, one at a time. The choice is a radio, so it also works without the script."""
    text = TEXT[lang]
    films = {kind: _video(manifest, kind, lang) for kind in ("tour", "short")}
    choices = "\n".join(
        f'<label><input type="radio" name="film" value="{kind}"{" checked" if kind == "tour" else ""}> '
        f"{text[kind]}, {clock(round(video['seconds']))}</label>"
        for kind, video in films.items()
    )
    reels = "\n".join(_film(video, text, assets) for video in films.values())
    return f"""<div class="sotu-theatre">
<fieldset class="sotu-choice"><legend>{text["choose"]}</legend>
{choices}
</fieldset>
{reels}
</div>"""


def page_for(lang: str, manifest: dict[str, Any]) -> str:
    text = TEXT[lang]
    full, short = (_video(manifest, kind, lang) for kind in ("tour", "short"))
    spoken = "\n\n".join(
        f"### {chapter['title']} <small>{clock(chapter['start'])}</small>\n\n"
        + "\n\n".join(chapter["text"])
        for chapter in _script("tour", lang)["chapters"]
    )
    return f"""---
{text["front"]}
---

# {text["title"]}

<div class="sotu-screening" markdown>

{_film(full, text, text["assets"])}

{_details(full, text)}

</div>

{text["intro"]}

{text["about"].format(version=manifest["app"]["version"])}
{{ .sotu-caption }}

{text["next_text"]}
{{ .sotu-actions }}

## {text["short"]} {{ #short }}

{text["short_note"]}

<div class="sotu-screening" markdown>

{_film(short, text, text["assets"])}

{_details(short, text)}

</div>

## {text["transcript"]}

{text["transcript_note"]}

<div class="sotu-transcript" markdown>

{spoken}

</div>
"""


def _details(video: dict[str, Any], text: dict[str, str]) -> str:
    captions = f"{text['assets']}{video['kind']}.{video['lang']}"
    size = f"{video['bytes'] / 1_000_000:.0f}"
    return f"""{clock(round(video["seconds"]))} · [{text["download"].format(size=size)}]({video["url"]}) · \
{text["subtitles"]}: <a href="{captions}.vtt" download>VTT</a>, <a href="{captions}.srt" download>SRT</a>
{{ .sotu-caption }}"""

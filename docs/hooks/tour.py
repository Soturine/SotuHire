"""The guided tour pages, written from the same files the films were made from.

Captions, chapters and transcripts come from ``tools/media``; the videos are too big for the
repository and are fetched when the site is published (``scripts/fetch_tour.py``).
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from mkdocs.config.defaults import MkDocsConfig
from mkdocs.structure.files import File, Files

FOLDER = Path(__file__).resolve().parents[1] / "assets" / "tour"
PAGES = {"pt-BR": "tour.md", "en": "en/tour.md"}
TEXT = {
    "pt-BR": {
        "front": "title: Tour guiado\nother: en/tour/\n"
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
        "chapters_note": "Clique num tempo para ir direto àquela parte.",
        "short": "Versão curta",
        "short_note": "Dois minutos, para quem está recrutando ou quer só a ideia: o que o programa responde, "
        "o que ele não aceita e como foi testado. Para se aprofundar, leia o "
        "[estudo de caso](09-portfolio/portfolio-case-study.md).",
        "short_label": "Versão curta do tour, com narração e legendas",
        "next": "Agora é com você",
        "next_text": "[Experimentar no navegador](https://soturine.github.io/SotuHire/demo/dashboard/)"
        "{ .sotu-button .sotu-button--main }\n"
        "[Instalar](05-user-guide/getting-started.md){ .sotu-button }",
        "transcript": "Transcrição",
        "transcript_note": "Todo o texto falado no tour completo.",
        "assets": "../assets/tour/",
    },
    "en": {
        "front": "title: Guided tour\nother: tour/\nlang: en\n"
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
        "chapters_note": "Choose a time to go straight to that part.",
        "short": "Short version",
        "short_note": "Two minutes, for those who are hiring or just want the idea: what the program answers, "
        "what it refuses and how it was tested. To go deeper, read the "
        "[case study](../09-portfolio/portfolio-case-study.md) (in Portuguese).",
        "short_label": "Short version of the tour, with narration and captions",
        "next": "Your turn",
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


def _film(video: dict[str, Any], label: str, text: dict[str, str]) -> str:
    kind, lang, assets = video["kind"], video["lang"], text["assets"]
    size = f"{video['bytes'] / 1_000_000:.0f}"
    # Only the full tour asks for its length before it is played.
    return f"""<video class="sotu-film sotu-film--tour" id="{kind}" controls playsinline \
preload="{"metadata" if kind == "tour" else "none"}" poster="{assets}{kind}.{lang}.jpg" aria-label="{label}">
<source src="{assets}{video["name"]}" type="video/mp4">
<track kind="captions" src="{assets}{kind}.{lang}.vtt" srclang="{lang}" label="{text["captions"]}" default>
<track kind="chapters" src="{assets}{kind}.{lang}.chapters.vtt" srclang="{lang}" label="{text["chapters_track"]}">
</video>

{clock(round(video["seconds"]))} · [{text["download"].format(size=size)}]({video["url"]}) · {text["subtitles"]}: \
<a href="{assets}{kind}.{lang}.vtt" download>VTT</a>, <a href="{assets}{kind}.{lang}.srt" download>SRT</a>
{{ .sotu-caption }}
"""


def page_for(lang: str, manifest: dict[str, Any]) -> str:
    text = TEXT[lang]
    full, short = (
        next(v for v in manifest["videos"] if (v["kind"], v["lang"]) == (kind, lang))
        for kind in ("tour", "short")
    )
    chapters = _script("tour", lang)["chapters"]
    times = "\n".join(
        f'<li><a href="{text["assets"]}{full["name"]}#t={chapter["start"]:.0f}" '
        f'data-sotu-seek="tour" data-at="{chapter["start"]}">{clock(chapter["start"])}</a> '
        f"{chapter['title']}</li>"
        for chapter in chapters
    )
    spoken = "\n\n".join(
        f"**{chapter['title']}** ({clock(chapter['start'])})\n\n" + "\n\n".join(chapter["text"])
        for chapter in chapters
    )
    return f"""---
{text["front"]}
---

# {text["title"]}

{text["intro"]}

{_film(full, text["label"], text)}
{text["about"].format(version=manifest["app"]["version"])}
{{ .sotu-caption }}

## {text["chapters"]}

{text["chapters_note"]}

<ol class="sotu-chapters">
{times}
</ol>

## {text["short"]} {{ #short }}

{text["short_note"]}

{_film(short, text["short_label"], text).replace('id="short"', 'id="short-film"')}
## {text["next"]}

{text["next_text"]}
{{ .sotu-actions }}

## {text["transcript"]}

{text["transcript_note"]}

{spoken}
"""

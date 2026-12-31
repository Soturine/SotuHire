"""Films the two scenes of the browser extension: python capture/extension.py <pt|en> <voice> <out>

The popup is the one the browser itself opens over the page of a fictional vacancy. Chromium
cannot take a page and its popup in one picture, so each is taken and put back where it was.
"""

import json
import sys
import tempfile
import unicodedata
import zipfile
from html import escape
from io import BytesIO
from pathlib import Path

from PIL import Image, ImageDraw, ImageFilter
from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT))

from scripts import verify_extension_modes as real  # noqa: E402
from scripts.package_extension import package_extension  # noqa: E402

LANG, VOICE, OUT = sys.argv[1], Path(sys.argv[2]), Path(sys.argv[3])
WORDS = json.loads((VOICE / "words.json").read_text("utf-8"))
SECONDS = json.loads((VOICE / "seconds.json").read_text("utf-8"))
SCALE = 2
POPUP = (1280 - 400 - 18, 10)  # below the toolbar, at the right, as the browser puts it
STYLE = """body{margin:0;background:#fff;color:#22272e;font:17px/1.6 system-ui}
header{height:58px;background:#f0f2f5;border-bottom:1px solid #d9dee4;padding:0 56px;
line-height:58px;font-weight:600;color:#5a6572}main{max-width:720px;padding:22px 56px}
h1{font-size:32px;margin:8px 0}h2{font-size:20px;margin:22px 0 4px}ul{margin:0;padding-left:22px}"""


def job_page() -> str:
    persona = json.loads((ROOT / "tools/media/script/persona.json").read_text("utf-8"))[LANG]
    title, company, place, _, *rest = persona["job"].split("\n")
    body, open_list = "", False
    for line in filter(None, rest):
        item = line.startswith("- ")
        if item != open_list:
            body += "<ul>" if item else "</ul>"
            open_list = item
        body += f"<li>{escape(line[2:])}</li>" if item else f"<h2>{escape(line)}</h2>"
    body += "</ul>"
    data = {
        "@context": "https://schema.org",
        "@type": "JobPosting",
        "title": title,
        "hiringOrganization": {"@type": "Organization", "name": company},
        "jobLocation": {"@type": "Place", "address": {"addressLocality": place.split(" - ")[0]}},
        "description": body,
    }
    site = "Site de vagas fictício" if LANG == "pt" else "Fictional job site"
    code = "pt-BR" if LANG == "pt" else "en"
    return f"""<!doctype html><html lang="{code}"><head><meta charset="utf-8"><title>{escape(title)}</title>
<script type="application/ld+json">{json.dumps(data)}</script><style>{STYLE}</style></head><body>
<header>{site}</header><main><h1>{escape(title)}</h1><p>{escape(company)}<br>{escape(place)}</p>{body}</main></body></html>"""


def when(beat: str, word: str, before: float = 0.2) -> int:
    def bare(text: str) -> str:
        plain = unicodedata.normalize("NFD", text.lower())
        return "".join(c for c in plain if c.isascii() and c.isalnum())

    wanted = [bare(w) for w in word.split()]
    said = [bare(w[0]) for w in WORDS[beat]]
    for i in range(len(said)):
        if all(s.startswith(w) for s, w in zip(said[i:], wanted, strict=False)):
            return max(0, round((WORDS[beat][i][1] - before) * 1000))
    raise SystemExit(f'"{word}" is not said in {beat}')


def put_together(page: bytes, popup: bytes | None) -> Image.Image:
    whole = Image.open(BytesIO(page)).convert("RGB").crop((0, 0, 1280 * SCALE, 720 * SCALE))
    if popup is None:
        return whole
    card = Image.open(BytesIO(popup)).convert("RGB")
    card = card.crop((0, 0, min(card.width, 400 * SCALE), min(card.height, 600 * SCALE)))
    x, y = POPUP[0] * SCALE, POPUP[1] * SCALE
    shade = Image.new("L", whole.size, 0)
    box = (x, y, x + card.width, y + card.height)
    ImageDraw.Draw(shade).rounded_rectangle((x, y + 14, box[2], box[3] + 14), 24, fill=120)
    whole.paste((20, 33, 58), mask=shade.filter(ImageFilter.GaussianBlur(26)))
    ImageDraw.Draw(whole).rounded_rectangle(
        (x - 2, y - 2, box[2] + 1, box[3] + 1), 18, fill="#8fa3ab"
    )
    corners = Image.new("L", card.size, 0)
    ImageDraw.Draw(corners).rounded_rectangle((0, 0, card.width - 1, card.height - 1), 16, fill=255)
    whole.paste(card, (x, y), corners)
    return whole


def save(
    shot: str, beat: str, pictures: list[tuple[int, Image.Image]], pointer: list, clicks: list
) -> None:
    folder = OUT / shot
    folder.mkdir(parents=True, exist_ok=True)
    frames = []
    for i, (at, picture) in enumerate(pictures):
        picture.save(folder / f"{i:04}.jpg", quality=93)
        frames.append([at, f"{i:04}.jpg"])
    log = {
        "frames": frames,
        "pointer": pointer,
        "clicks": clicks,
        "zoom": [],
        "seconds": SECONDS[beat],
    }
    (folder / "shot.json").write_text(json.dumps(log), "utf-8")
    print(shot, f"{len(frames)} pictures")


def main() -> None:
    real.JOB_PAGE = job_page()
    with (
        tempfile.TemporaryDirectory(prefix="sotuhire-tour-", ignore_cleanup_errors=True) as tmp,
        sync_playwright() as playwright,
    ):
        work = Path(tmp)
        with zipfile.ZipFile(package_extension(output=work / "extension.zip")) as bundle:
            bundle.extractall(work / "unpacked")
        (work / "data").mkdir()
        port = 9361 if LANG == "pt" else 9362
        context = real.launch(playwright, work / "profile", work / "unpacked", port, scale=SCALE)
        real.install_fixtures(context, real.Recorder(), {"value": False})
        popup = real.Popup(playwright, context, port, None)
        try:
            locale = "pt-BR" if LANG == "pt" else "en-US"
            real.worker_of(context).evaluate(
                f"chrome.storage.local.set({{uiPreferences: {{locale: '{locale}', theme: 'light'}}}})"
            )
            job = context.new_page()
            job.goto(real.JOB_URL)
            page = job.screenshot()

            def picture(settle: int = 700) -> Image.Image:
                popup.page.wait_for_timeout(settle)
                return put_together(page, popup.page.screenshot())

            popup.open(job)
            popup.page.wait_for_selector(
                "#page-sheet:not([data-state='reading'])", state="attached"
            )
            read = picture()
            save_button = popup.page.locator(
                "button[data-action='capture']:not([hidden])"
            ).first.bounding_box()
            popup.act("capture")
            kept = picture()
            env = real.service_env(work / "data")
            with real.service(
                real.COMPANION, env, ROOT, real.COMPANION_HEALTH, work / "companion.log"
            ):
                popup.open(job)
                popup.page.wait_for_selector("#pair-now", state="visible")
                offer = picture()
                pair = popup.page.locator(
                    "button[data-action='pair-companion']:not([hidden])"
                ).first.bounding_box()
                popup.act("pair-companion")
                sent = picture()
                waiting = popup.storage().get("offlineQueue") or popup.storage().get("queue")
                print("still waiting in the browser:", waiting)
        finally:
            popup.close()
            context.close()

    def on(box: dict) -> list[float]:
        return [POPUP[0] + box["x"] + box["width"] / 2, POPUP[1] + box["y"] + box["height"] / 2]

    alone = put_together(page, None)
    opened = when("j1", "Ela" if LANG == "pt" else "It")
    save(
        "ext",
        "j1",
        [(0, alone), (opened, read)],
        [[max(0, opened - 900), opened - 150, 1240, 8]],
        [opened - 60],
    )
    click = when("j2", "a captura" if LANG == "pt" else "the capture")
    later = when("j2", "quando" if LANG == "pt" else "when")
    save(
        "ext_queue",
        "j2",
        [(0, read), (click, kept), (max(click + 900, later - 700), offer), (later + 500, sent)],
        [
            [max(0, click - 700), click - 80, *on(save_button)],
            [later - 100, later + 400, *on(pair)],
        ],
        [click - 60, later + 440],
    )


if __name__ == "__main__":
    main()

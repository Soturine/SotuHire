"""Photograph the packaged extension in a real Chromium, over fictitious pages and data.

The popup is the browser's own (chrome.action.openPopup), the Companion is the real one on a
throwaway data directory, and no provider key is ever typed.
"""

from __future__ import annotations

import base64
import shutil
import subprocess
import sys
import tempfile
import zipfile
from pathlib import Path

from playwright.sync_api import BrowserContext, Page, sync_playwright

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from scripts import verify_extension_modes as real  # noqa: E402
from scripts.package_extension import package_extension  # noqa: E402

OUTPUT = ROOT / "docs" / "assets" / "screenshots" / "extension"


MEDIA = ROOT / "docs" / "assets" / "media"


def main() -> int:
    OUTPUT.mkdir(parents=True, exist_ok=True)
    with (
        tempfile.TemporaryDirectory(
            prefix="sotuhire-ext-shots-", ignore_cleanup_errors=True
        ) as tmp,
        sync_playwright() as playwright,
    ):
        work = Path(tmp)
        unpacked = work / "unpacked"
        with zipfile.ZipFile(package_extension(output=work / "extension.zip")) as bundle:
            bundle.extractall(unpacked)
        data = work / "data"
        data.mkdir()
        context = real.launch(playwright, work / "profile", unpacked, 9351, scale=2)
        real.install_fixtures(context, real.Recorder(), {"value": False})
        popup = real.Popup(playwright, context, 9351, OUTPUT)
        real.worker_of(context)

        def photograph(name: str, target: Page | None = None) -> None:
            if target:
                popup.open(target)
                popup.page.wait_for_selector(
                    "#page-sheet:not([data-state='reading'])", state="attached"
                )
            popup.page.wait_for_timeout(700)  # the strip has grown
            popup.shot(name)

        try:
            job = context.new_page()
            job.goto(real.JOB_URL)
            photograph("popup-main", job)
            popup.act("capture")
            photograph("capture-offline")

            plain = context.new_page()
            plain.goto(real.PLAIN_JOB_URL)
            popup.open(plain)
            popup.tab("capture-panel")
            photograph("capture-visible-text")
            popup.act("capture")
            popup.page.evaluate("document.getElementById('queue').open = true")
            popup.page.evaluate("document.getElementById('queue').scrollIntoView()")
            photograph("queue-offline")

            popup.open(job)
            popup.tab("ai-panel")
            popup.page.select_option("#ai-provider", "gemini")
            photograph("ai-provider-setup")
            popup.page.select_option("#ai-provider", "local")

            environment = real.service_env(data)
            with real.service(
                real.COMPANION, environment, ROOT, real.COMPANION_HEALTH, work / "companion.log"
            ):
                popup.open(job)
                popup.page.wait_for_selector("#pair-now", state="visible")
                photograph("pairing-offer")
                popup.act("pair-companion")
                photograph("status-connected")
                for skill in ("Python", "pytest"):
                    real.confirm_skill(environment, skill)
                popup.act("analyze", timeout=40)
                photograph("tracker-scores")

            repository = context.new_page()
            repository.goto(real.REPO_URL)
            photograph("popup-project", repository)
            popup.page.close()
            repository.evaluate("(html) => (document.body.innerHTML = html)", REPOSITORY)
            repository.get_by_test_id("sotuhire-github-button").click()
            repository.get_by_role("button", name="Analisar este repositório").click()
            repository.locator("#sotuhire-github-companion .score").wait_for(timeout=30_000)
            repository.screenshot(path=str(OUTPUT / "github-analysis-modal.png"))
            real.worker_of(context).evaluate(
                "chrome.storage.local.set({uiPreferences: {locale: 'en-US', theme: 'dark'}})"
            )
            photograph("popup-dark-english", job)
            popup.page.close()
            film(context, work)
        finally:
            popup.close()
            context.close()
    return 0


# The same photographs in the order a person meets them, with what is happening said in words.
SCENES = [
    ("popup-main", "Abra a extensão na página da vaga. Ela mostra o que leu e de onde veio."),
    ("capture-offline", "SotuHire fechado? A vaga fica guardada no navegador."),
    ("pairing-offer", "Abra o SotuHire no computador. Falta um clique para parear."),
    ("status-connected", "Pareada. O que estava guardado é enviado na hora."),
    ("tracker-scores", "Compare a vaga com o que você confirmou no seu Perfil."),
]
SCENE = """
<style>
  @font-face{font-family:A;src:url(data:font/woff2;base64,%s)}
  *{box-sizing:border-box}body{margin:0;width:1200px;height:750px;background:#d6e6e8;color:#12213a;
  font:18px/1.5 A;display:grid;grid-template-columns:1fr 430px;gap:56px;padding:56px 64px;align-items:center}
  p{font-size:34px;line-height:1.3;margin:0;max-width:15em;text-wrap:balance}
  img{width:430px;border-radius:12px;box-shadow:0 18px 50px #12213a40;max-height:638px}
  i{display:block;height:4px;background:#008577;margin-bottom:28px;width:%d%%}
</style><div><i></i><p>%s</p></div><img src="data:image/png;base64,%s">
"""


def film(context: BrowserContext, work: Path) -> None:
    """A short film of the flow, when ffmpeg is installed."""
    ffmpeg = shutil.which("ffmpeg")
    if not ffmpeg:
        print("ffmpeg not found: film not made")
        return

    def base64_of(path: Path) -> str:
        return base64.b64encode(path.read_bytes()).decode()

    font = base64_of(ROOT / "browser-extension/assets/fonts/atkinson-hyperlegible-next.woff2")
    stage = context.new_page()
    stage.set_viewport_size({"width": 1200, "height": 750})
    listing = []
    for number, (name, words) in enumerate(SCENES, 1):
        done = round(100 * number / len(SCENES))
        stage.set_content(SCENE % (font, done, words, base64_of(OUTPUT / f"{name}.png")))
        stage.evaluate("document.fonts.ready")
        frame = work / f"scene-{number}.png"
        stage.screenshot(path=str(frame), scale="css")
        listing += [f"file '{frame.as_posix()}'", "duration 4"]
    listing.append(listing[-2])  # concat ignores the last duration without a repeat
    (work / "scenes.txt").write_text("\n".join(listing), encoding="utf-8")
    MEDIA.mkdir(parents=True, exist_ok=True)
    source = [ffmpeg, "-y", "-loglevel", "error", "-f", "concat", "-safe", "0"]
    source += ["-i", str(work / "scenes.txt")]
    palette = "fps=2,scale=1000:-1:flags=lanczos,split[a][b];[a]palettegen=96[p];[b][p]paletteuse=dither=none"
    for options in (
        ["-vf", palette, str(MEDIA / "extension-flow.gif")],
        ["-r", "10", "-c:v", "libvpx-vp9", "-crf", "34", "-b:v", "0", "-pix_fmt", "yuv420p"]
        + [str(MEDIA / "extension-flow.webm")],
    ):
        subprocess.run([*source, *options], check=True)


# A repository page with GitHub's proportions, so the panel is seen beside something real-sized.
REPOSITORY = """
<style>
  body{margin:0;background:#fff;color:#1f2328;font:14px/1.5 system-ui}
  header{height:64px;background:#f6f8fa;border-bottom:1px solid #d1d9e0}
  main{max-width:720px;padding:28px 32px}h1{font-size:20px;font-weight:600}
  .files,article{border:1px solid #d1d9e0;border-radius:6px;margin-top:20px}
  .files a{display:block;padding:9px 16px;border-top:1px solid #d1d9e0;color:#1f2328;text-decoration:none}
  .files a:first-child{border:0}article{padding:20px 28px}
</style>
<header></header><main><h1>projeto-ficticio</h1>
<div class="files">
  <a title="app/main.py" href="#">app/main.py</a><a title="tests/test_api.py" href="#">tests/test_api.py</a>
  <a title="docs/adr/001.md" href="#">docs/adr/001.md</a><a title="pyproject.toml" href="#">pyproject.toml</a>
</div>
<article id="readme"><h2>Projeto fictício</h2>
<p>API de exemplo em Python com FastAPI, testes automatizados com pytest e integração contínua.</p>
</article></main>
"""


if __name__ == "__main__":
    raise SystemExit(main())

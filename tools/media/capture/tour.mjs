/**
 * Films every scene of the tour in the running app: node capture/tour.mjs <pt|en> <voice folder> <out> [scene,scene]
 * Marina, her resume and both jobs are fictional. Scenes run in order, because each one leaves the
 * data the next one needs; a list of scenes keeps the pictures of those only.
 */
import fs from "node:fs";
import { createRequire } from "node:module";
import path from "node:path";
import { ROOT, start } from "./app.mjs";
import { Recorder, VIEW } from "./recorder.mjs";
import { scenes } from "./scenes.mjs";
import { screenWords } from "./words.mjs";

const { chromium } = createRequire(path.join(ROOT, "apps/web/package.json"))("@playwright/test");
const [lang, voice, out, only] = process.argv.slice(2);
const here = path.dirname(new URL(import.meta.url).pathname.replace(/^\/([A-Z]:)/i, "$1"));
const read = (file) => JSON.parse(fs.readFileSync(file, "utf8"));
const beats = Object.fromEntries(
  read(path.join(here, "../script/tour.json")).flatMap((c) => c.beats).map((b) => [b.shot, b]),
);
const words = read(path.join(voice, "words.json"));
const seconds = read(path.join(voice, "seconds.json"));
const wanted = only?.split(",");
const offset = lang === "pt" ? 0 : 1;
const app = await start(path.resolve(out, `../data-${lang}`), {
  api: 48787 + offset,
  web: 45173 + offset,
});
const browser = await chromium.launch();
try {
  const context = await browser.newContext({
    viewport: VIEW,
    deviceScaleFactor: 2,
    locale: lang === "pt" ? "pt-BR" : "en-US",
    timezoneId: lang === "pt" ? "America/Sao_Paulo" : "America/Chicago",
    acceptDownloads: true,
  });
  const t = {
    lang,
    app,
    context,
    browser,
    out,
    L: (pt, en) => (lang === "pt" ? pt : en),
    T: screenWords(lang),
    persona: read(path.join(here, "../script/persona.json"))[lang],
  };
  const page = (t.page = await context.newPage());
  page.setDefaultTimeout(15_000);
  page.on("pageerror", (problem) => console.log("PAGE ERROR", problem.message));
  for (const [shot, film, other = "page"] of scenes) {
    const from = Date.now();
    const took = () => `took ${Math.round((Date.now() - from) / 1000)} s`;
    const failed = async (name, problem) => {
      await t.page.screenshot({ path: path.join(out, `error-${name}.png`) });
      throw new Error(`${name}: ${problem.message}`);
    };
    if (!shot) {
      await film(null, t).catch((problem) => failed("between", problem));
      continue;
    }
    const beat = beats[shot];
    if (!beat) throw new Error(`no such scene in the script: ${shot}`);
    const kept = !wanted || wanted.includes(shot);
    const folder = path.join(out, kept ? shot : "_skipped");
    const r = await new Recorder(t[other], folder, words[beat.id], seconds[beat.id]).open();
    await film(r, t).catch((problem) => failed(shot, problem));
    const log = await r.close();
    if (kept)
      console.log(shot, `${log.frames.length} pictures, ${log.seconds.toFixed(1)} s (voice ${seconds[beat.id]}), ${took()}`);
    if (wanted?.at(-1) === shot) break;
  }
} finally {
  await browser.close();
  await app.stop();
}

/**
 * Films the demonstration of the public site: node capture/site.mjs <pt|en> <voice> <out> <built site>
 * The folder is what the Docs workflow publishes. It answers at the public address, with no network.
 */
import fs from "node:fs";
import { createRequire } from "node:module";
import path from "node:path";
import { ROOT } from "./app.mjs";
import { Recorder, VIEW } from "./recorder.mjs";

const { chromium } = createRequire(path.join(ROOT, "apps/web/package.json"))("@playwright/test");
const [lang, voice, out, site] = process.argv.slice(2);
const L = (pt, en) => (lang === "pt" ? pt : en);
const read = (name) => JSON.parse(fs.readFileSync(path.join(voice, name), "utf8")).c1;
const HOME = "https://soturine.github.io/SotuHire/";
const TYPES = { ".html": "text/html", ".js": "text/javascript", ".css": "text/css", ".svg": "image/svg+xml", ".json": "application/json", ".woff2": "font/woff2", ".png": "image/png" };

const browser = await chromium.launch();
const context = await browser.newContext({
  viewport: VIEW,
  deviceScaleFactor: 2,
  locale: L("pt-BR", "en-US"),
});
await context.route("**", async (route) => {
  const url = route.request().url().split(/[?#]/)[0];
  if (!url.startsWith(HOME)) return route.abort();
  let file = path.join(site, decodeURIComponent(url.slice(HOME.length)));
  if (fs.existsSync(file) && fs.statSync(file).isDirectory()) file = path.join(file, "index.html");
  if (!fs.existsSync(file)) return route.fulfill({ status: 404, body: "" });
  return route.fulfill({
    body: fs.readFileSync(file),
    contentType: TYPES[path.extname(file)] ?? "application/octet-stream",
  });
});
const page = await context.newPage();
page.setDefaultTimeout(15_000);
await page.goto(HOME + L("", "en/"));
await page.waitForTimeout(1200);
const r = await new Recorder(page, path.join(out, "site"), read("words.json"), read("seconds.json")).open();
const button = page.locator("a.sotu-button--main").first();
await r.at(L("demonstração", "demo"), 600);
await r.click(button);
await page.waitForURL("**/demo/**");
await r.wait(page.getByTestId("online-demo"), 300);
await page.waitForTimeout(600);
await r.settle();
await r.at(L("fictícias", "made"), 200);
await r.mark(page.getByTestId("online-demo"), 2600);
await r.at(L("resultados", "results"), 200);
await r.scroll(300, { ms: 1400 });
await r.rest();
const log = await r.close();
await browser.close();
console.log("site", `${log.frames.length} pictures, ${log.seconds.toFixed(1)} s`);

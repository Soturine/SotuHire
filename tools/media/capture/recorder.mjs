/**
 * Films a page by its own clock. Every picture is a real screenshot of the running app; the clock
 * only decides how long each one stays, so a cue falls on the word that names it and the wait for
 * a slow computer is not shown. The pointer is drawn later, from the positions kept here.
 */
import fs from "node:fs";
import path from "node:path";

export const VIEW = { width: 1280, height: 720 };
const FRAME = 1000 / 30;
const ease = (x) => (x < 0.5 ? 4 * x ** 3 : 1 - (-2 * x + 2) ** 3 / 2);
const bare = (text) =>
  text.normalize("NFD").replace(/[\u0300-\u036f]/g, "").toLowerCase().replace(/[^a-z0-9]/g, "");

export class Recorder {
  constructor(page, folder, words, seconds) {
    Object.assign(this, { page, folder, words, seconds });
    fs.rmSync(folder, { recursive: true, force: true });
    fs.mkdirSync(folder, { recursive: true });
    this.t = 0;
    this.log = { frames: [], pointer: [], clicks: [], zoom: [] };
    this.last = null;
    this.from = 0;
  }
  async open() {
    this.cdp = await this.page.context().newCDPSession(this.page);
    await this.cdp.send("Animation.enable");
    await this.cdp.send("Animation.setPlaybackRate", { playbackRate: 0.25 });
    return this;
  }
  async close() {
    await this.cdp.send("Animation.setPlaybackRate", { playbackRate: 1 });
    await this.cdp.detach();
    this.log.seconds = Math.max(this.t / 1000, this.seconds);
    fs.writeFileSync(path.join(this.folder, "shot.json"), JSON.stringify(this.log));
    return this.log;
  }
  async snap() {
    const { data } = await this.cdp.send("Page.captureScreenshot", {
      format: "jpeg",
      quality: 93,
      optimizeForSpeed: true,
    });
    if (data === this.last) return false;
    this.last = data;
    const file = `${String(this.log.frames.length).padStart(4, "0")}.jpg`;
    fs.writeFileSync(path.join(this.folder, file), Buffer.from(data, "base64"));
    this.log.frames.push([Math.round(this.t), file, ...(this.small ? [1] : [])]);
    return true;
  }
  async hold(ms) {
    await this.snap();
    this.t += ms;
  }
  /** Wait on the clock until the voice says this word (the next time it is said). */
  async at(word, before = 150) {
    const wanted = word.split(" ").map(bare);
    const spoken = this.words.map(([text]) => bare(text));
    const i = spoken.findIndex(
      (_, k) => k >= this.from && wanted.every((w, j) => (spoken[k + j] ?? "").startsWith(w)),
    );
    if (i < 0) throw new Error(`"${word}" is not said in this scene: ${spoken.join(" ")}`);
    this.from = i + 1;
    const due = this.words[i][1] * 1000 - before;
    if (due > this.t) await this.hold(due - this.t);
    else if (this.t - due > 700) console.log(`   late ${Math.round(this.t - due)} ms at "${word}"`);
  }
  async rest() {
    await this.hold(Math.max(0, this.seconds * 1000 - this.t));
  }
  /** Pictures while the page moves, until it stops. */
  async settle(most = 12) {
    for (let i = 0, still = 0; i < 40 && still < 3; i++) {
      const moved = await this.snap();
      still = moved ? 0 : still + 1;
      if (moved && i < most) this.t += FRAME;
      await this.page.waitForTimeout(25);
    }
  }
  /** Something slow: show that it is working, then the answer. */
  async wait(locator, shown = 500) {
    await this.settle(4);
    const start = this.t;
    await locator.waitFor({ timeout: 90_000 });
    this.t = Math.max(this.t, start + shown);
    await this.settle();
  }
  async box(locator) {
    const box = await locator.first().boundingBox();
    if (!box) throw new Error(`not on screen: ${locator}`);
    return box;
  }
  async move(locator, { ms = 550, dx = 0.5, dy = 0.5 } = {}) {
    const b = await this.box(locator);
    const [x, y] = [b.x + b.width * dx, b.y + b.height * dy];
    if (y < 0 || y > VIEW.height) throw new Error(`below the fold (${Math.round(y)}): ${locator}`);
    this.log.pointer.push([Math.round(this.t), Math.round(this.t + ms), x, y]);
    await this.hold(ms);
    await this.page.mouse.move(x, y);
    await this.settle(4);
  }
  async click(locator, options = {}) {
    await this.move(locator, options);
    this.log.clicks.push(Math.round(this.t));
    await this.hold(90);
    await locator.first().click(options.position ? { position: options.position } : {});
    await this.settle();
  }
  async paste(locator, text) {
    await this.click(locator);
    await locator.first().fill(text);
    await locator.first().evaluate((el) => (el.scrollTop = 0));
    await this.settle();
  }
  async type(locator, text, ms = 38) {
    await this.click(locator);
    for (const letter of text) {
      await this.page.keyboard.type(letter);
      await this.snap();
      this.t += ms;
    }
  }
  /** Bring an element to a height of the window, the way a wheel does. */
  async scroll(target, { top = 110, ms = 800 } = {}) {
    const by =
      typeof target === "number" ? target : (await this.box(target)).y - top;
    const handle = await this.page.evaluateHandle(() => {
      const main = document.querySelector("main");
      for (let el = main; el; el = el.parentElement)
        if (el.scrollHeight > el.clientHeight + 4 && /auto|scroll/.test(getComputedStyle(el).overflowY))
          return el;
      return document.scrollingElement;
    });
    const start = await handle.evaluate((el) => el.scrollTop);
    const steps = Math.max(1, Math.round(ms / FRAME));
    for (let i = 1; i <= steps; i++) {
      await handle.evaluate((el, y) => el.scrollTo({ top: y, behavior: "instant" }), start + by * ease(i / steps));
      await this.snap();
      this.t += FRAME;
    }
    await this.settle(2);
  }
  /** The same, inside a panel that scrolls by itself. */
  async scrollInside(target, top) {
    const by = (await this.box(target)).y - top;
    const panel = await target.first().evaluateHandle((el) => {
      while (el.parentElement && !(el.scrollHeight > el.clientHeight + 4 && /auto|scroll/.test(getComputedStyle(el).overflowY)))
        el = el.parentElement;
      return el;
    });
    const start = await panel.evaluate((el) => el.scrollTop);
    for (let i = 1; i <= 20; i++) {
      await panel.evaluate((el, y) => el.scrollTo({ top: y, behavior: "instant" }), start + by * ease(i / 20));
      await this.snap();
      this.t += FRAME;
    }
  }
  /** The same page in a phone's window, and back. */
  async phone(on) {
    this.small = on;
    await this.page.setViewportSize(on ? { width: 390, height: 844 } : VIEW);
    await this.page.waitForTimeout(600);
    this.last = null;
    await this.settle();
  }
  /** Get closer to one or more elements, or step back with null. */
  async zoom(locators, { pad = 28, most = 1.7 } = {}) {
    if (!locators) return void this.log.zoom.push([Math.round(this.t), 640, 360, 1]);
    const boxes = await Promise.all([locators].flat().map((l) => this.box(l)));
    const x0 = Math.min(...boxes.map((b) => b.x)) - pad;
    const y0 = Math.max(0, Math.min(...boxes.map((b) => b.y)) - pad);
    const x1 = Math.max(...boxes.map((b) => b.x + b.width)) + pad;
    const y1 = Math.min(VIEW.height, Math.max(...boxes.map((b) => b.y + b.height)) + pad);
    const scale = Math.max(1, Math.min(most, VIEW.width / (x1 - x0), VIEW.height / (y1 - y0)));
    const keep = (c, size) => Math.min(size - size / scale / 2, Math.max(size / scale / 2, c));
    this.log.zoom.push([
      Math.round(this.t),
      keep((x0 + x1) / 2, VIEW.width),
      keep((y0 + y1) / 2, VIEW.height),
      Number(scale.toFixed(3)),
    ]);
  }
  /** A rectangle around what the voice is talking about. */
  async mark(locator, ms = 2600) {
    const b = await this.box(locator);
    (this.log.marks ??= []).push([Math.round(this.t), Math.round(this.t + ms), b.x, b.y, b.width, b.height]);
  }
}

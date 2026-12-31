import { mkdirSync, readFileSync, readdirSync, writeFileSync } from "node:fs";
import { resolve } from "node:path";
import type { Plugin } from "vite";

/** Nothing leaves the page: whatever a visitor types cannot be sent, not even to their own API. */
const POLICY = [
  "default-src 'none'",
  "script-src 'self'",
  "style-src 'self' 'unsafe-inline'",
  "img-src 'self' data: blob:",
  "font-src 'self' data:",
  "frame-src blob:",
  "connect-src 'none'",
  "base-uri 'none'",
  "form-action 'none'",
].join("; ");

/**
 * GitHub Pages has no server to send every address to the app, so each screen gets its own copy of
 * the page. Without it, reloading or sharing a screen would answer "404".
 */
export function onlineDemo(): Plugin {
  let out = "";
  let root = "";
  return {
    name: "sotuhire-online-demo",
    apply: "build",
    configResolved(config) {
      root = config.root;
      out = resolve(config.root, config.build.outDir);
    },
    transformIndexHtml: () => [
      {
        tag: "meta",
        attrs: { "http-equiv": "Content-Security-Policy", content: POLICY },
        injectTo: "head-prepend",
      },
    ],
    closeBundle() {
      const page = readFileSync(resolve(out, "index.html"));
      for (const file of readdirSync(resolve(root, "src/routes"))) {
        const screen = /^([a-z][a-z-]*)\.tsx$/.exec(file)?.[1];
        if (!screen || screen === "index") continue;
        mkdirSync(resolve(out, screen), { recursive: true });
        writeFileSync(resolve(out, screen, "index.html"), page);
      }
    },
  };
}

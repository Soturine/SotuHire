// The real SotuHire on an empty folder and ports of its own: nothing of the person's is read.
import { spawn } from "node:child_process";
import crypto from "node:crypto";
import fs from "node:fs";
import path from "node:path";
import { fileURLToPath } from "node:url";

export const ROOT = path.resolve(path.dirname(fileURLToPath(import.meta.url)), "../../..");
const python = path.join(
  ROOT,
  process.platform === "win32" ? ".venv/Scripts/python.exe" : ".venv/bin/python",
);

async function answers(url, log) {
  for (let i = 0; i < 120; i++) {
    try {
      if ((await fetch(url)).status < 500) return;
    } catch {}
    await new Promise((done) => setTimeout(done, 500));
  }
  throw new Error(`${url} did not answer\n${fs.readFileSync(log, "utf8").slice(-800)}`);
}

export async function start(data, { api = 48787, web = 45173, env = {} } = {}) {
  fs.rmSync(data, { recursive: true, force: true });
  fs.mkdirSync(data, { recursive: true });
  const boot = crypto.randomBytes(24).toString("base64url");
  const log = `${data}.log`;
  const out = fs.openSync(log, "w");
  const running = [
    spawn(python, [path.join(ROOT, "scripts/run_api.py")], {
      cwd: ROOT,
      stdio: ["ignore", out, out],
      env: {
        ...process.env,
        PYTHONUTF8: "1",
        SOTUHIRE_DATA_DIR: data,
        SOTUHIRE_API_PORT: String(api),
        SOTUHIRE_PAIRING_BOOTSTRAP: boot,
        SOTUHIRE_API_ALLOWED_ORIGINS: `http://127.0.0.1:${web}`,
        ...env,
      },
    }),
    spawn(
      process.execPath,
      ["node_modules/vite/bin/vite.js", "preview", "--host", "127.0.0.1", "--port", String(web),
       "--strictPort", "--bypass-lock"],
      { cwd: path.join(ROOT, "apps/web"), stdio: ["ignore", out, out] },
    ),
  ];
  const stop = async () => {
    for (const { pid } of running) {
      if (process.platform === "win32") spawn("taskkill", ["/PID", String(pid), "/T", "/F"]);
      else process.kill(pid);
    }
    await new Promise((done) => setTimeout(done, 1500));
  };
  try {
    await answers(`http://127.0.0.1:${api}/api/v1/health`, log);
    await answers(`http://127.0.0.1:${web}/`, log);
  } catch (problem) {
    await stop();
    throw problem;
  }
  return { boot, api: `http://127.0.0.1:${api}/api/v1`, web: `http://127.0.0.1:${web}`, stop };
}

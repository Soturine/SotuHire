/* 'IA configurada no SotuHire' through the paired Companion: answered, refused, not paired. */
const path = require("node:path");

const extensionRoot = path.resolve(process.argv[2]);
const stores = {
  local: {},
  session: {
    companionSessionToken: "synthetic-session-token",
    companionSessionExpiresAt: Date.now() + 60_000,
  },
};
const calls = [];
let listener;

const storageArea = (name) => ({
  async get(keys) {
    const selected = Array.isArray(keys) ? keys : Object.keys(stores[name]);
    return Object.fromEntries(selected.map((key) => [key, stores[name][key]]));
  },
  async set(payload) {
    Object.assign(stores[name], payload);
  },
  async remove(keys) {
    for (const key of keys) delete stores[name][key];
  },
});

global.chrome = {
  storage: { local: storageArea("local"), session: storageArea("session") },
  runtime: {
    id: "test-extension-id",
    getURL: (file = "") => `chrome-extension://test-extension-id/${file}`,
    onInstalled: { addListener() {} },
    onMessage: {
      addListener(callback) {
        listener = callback;
      },
    },
  },
};
global.importScripts = (...files) =>
  files.forEach((file) => require(path.join(extensionRoot, file)));
/* GitHub answers for the public repository only; for anything else it says it does not exist. */
const github = (pathname) => {
  const known = pathname.startsWith("/repos/example/atlas");
  const body = pathname.endsWith("/commits") ? [] : {};
  return { ok: known, status: known ? 200 : 404, json: async () => body, text: async () => "" };
};
let companion = () => ({ status: 200, body: { ok: true } });
global.fetch = async (url, options = {}) => {
  if (String(url).startsWith("https://api.github.com/")) return github(new URL(url).pathname);
  if (!String(url).startsWith("http://127.0.0.1:8765/")) throw new Error("offline");
  const body = options.body ? JSON.parse(options.body) : null;
  calls.push({
    path: new URL(url).pathname,
    token: options.headers?.["X-SotuHire-Token"] || "",
    keys: Object.keys(body || {}).sort(),
  });
  const { status, body: payload } = companion();
  return { ok: status < 400, status, json: async () => payload, text: async () => "" };
};
const POPUP = { id: "test-extension-id", url: "chrome-extension://test-extension-id/popup.html" };
const send = (message) => new Promise((resolve) => listener(message, POPUP, resolve));
const analyze = () =>
  send({
    type: "SOTUHIRE_AI_ANALYZE",
    project: {
      url: "https://github.com/example/atlas",
      owner: "example",
      repo: "atlas",
      page_type: "github_repo",
    },
    options: { provider: "sotuhire" },
  });

async function main() {
  require(path.join(extensionRoot, "background.js"));
  const results = {};
  companion = () => ({
    status: 200,
    body: {
      ok: true,
      result: {
        report: { overall_score: 71, summary: "ok" },
        run_id: "run-1",
        task_id: "github_repo_analysis",
        provider_used: "anthropic",
        model_used: "model-1",
        analysis_mode: "ai",
        fallback_used: false,
      },
    },
  });
  results.answered = (await analyze()).report;
  companion = () => ({ status: 200, body: { ok: true, feedback_id: "feedback-1" } });
  results.feedback = await send({
    type: "SOTUHIRE_AI_FEEDBACK",
    feedback: {
      run_id: "run-1",
      task_id: "github_repo_analysis",
      rating: "useful",
      decision: "accepted",
      page_text: "never sent",
    },
  });
  companion = () => ({ status: 503, body: { ok: false, message: "dados ocupados" } });
  results.refused = (await analyze()).report;
  stores.session = {};
  companion = () => ({ status: 200, body: { ok: true } });
  const before = calls.length;
  results.unpaired = (await analyze()).report;
  results.unpairedCalls = calls.length - before;
  results.calls = calls;
  console.log(JSON.stringify(results));
}

main().catch((error) => {
  console.error(error.message);
  process.exitCode = 1;
});

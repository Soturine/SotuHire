/* What leaves the browser for an AI provider when the page is, or may be, private. */
const path = require("node:path");

const extensionRoot = path.resolve(process.argv[2]);
const SECRET = "texto-que-so-a-dona-ve";
const stores = {
  local: {},
  session: {
    companionSessionToken: "synthetic-session-token",
    companionSessionExpiresAt: Date.now() + 60_000,
  },
};
const sent = [];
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
    for (const key of [keys].flat()) delete stores[name][key];
  },
});
global.chrome = {
  storage: { local: storageArea("local"), session: storageArea("session") },
  runtime: {
    id: "test-extension-id",
    getURL: (file = "") => `chrome-extension://test-extension-id/${file}`,
    onInstalled: { addListener() {} },
    onMessage: { addListener: (callback) => (listener = callback) },
  },
};
global.importScripts = (...files) =>
  files.forEach((file) => require(path.join(extensionRoot, file)));

const reply = (status, body) => ({
  ok: status < 400,
  status,
  json: async () => body,
  text: async () => (typeof body === "string" ? body : JSON.stringify(body)),
});
global.fetch = async (url, options = {}) => {
  const { hostname, pathname } = new URL(url);
  if (hostname === "api.github.com") {
    if (!/^\/(repos\/ana\/aberto|users\/ana)(\/|$)/.test(pathname)) return reply(404, {});
    if (pathname.endsWith("/readme")) return reply(200, "README aberto");
    if (/commits|repos$/.test(pathname)) return reply(200, []);
    if (pathname.includes("/git/trees/")) return reply(200, { tree: [] });
    return reply(200, { full_name: "ana/aberto", name: "Ana", description: "público" });
  }
  if (!options.body && hostname !== "127.0.0.1") {
    const models = [{ name: "models/m", supportedGenerationMethods: ["generateContent"] }];
    return reply(200, { models, data: [{ id: "gpt-4.1-mini" }] });
  }
  sent.push({ hostname, leaked: String(options.body || "").includes(SECRET) });
  const text = JSON.stringify({ summary: "ok" });
  return hostname === "127.0.0.1"
    ? reply(200, { ok: true, report: {}, result: { report: { overall_score: 1 } } })
    : reply(200, { candidates: [{ content: { parts: [{ text }] } }], output_text: text });
};
const POPUP = { id: "test-extension-id", url: "chrome-extension://test-extension-id/popup.html" };
const send = (message) => new Promise((resolve) => listener(message, POPUP, resolve));

async function main() {
  require(path.join(extensionRoot, "background.js"));
  for (const provider of ["gemini", "openai"]) {
    await send({ type: "SOTUHIRE_AI_SAVE_KEY", provider, apiKey: `fake-${provider}-key-for-test`, remember: false });
  }
  const pages = {
    private: { url: "https://github.com/ana/fechado", owner: "ana", repo: "fechado", page_type: "github_repo" },
    settings: { url: "https://github.com/settings/tokens", owner: "settings", repo: "tokens", page_type: "github_repo" },
    public: { url: "https://github.com/ana/aberto", owner: "ana", repo: "aberto", page_type: "github_repo" },
    profile: { url: "https://github.com/ana", owner: "ana", repo: "", page_type: "github_profile" },
  };
  const results = {};
  for (const [name, page] of Object.entries(pages)) {
    for (const provider of ["gemini", "openai", "sotuhire"]) {
      sent.length = 0;
      const { report, error } = await send({
        type: "SOTUHIRE_AI_ANALYZE",
        project: {
          ...page,
          visible_text: SECRET,
          readme_text: SECRET,
          files_sampled: [SECRET],
          commit_messages: [SECRET],
          languages: [SECRET],
          topics: [SECRET],
          analysis_result: { github_enrichment: "public-rest" },
        },
        options: { provider, model: "m", deep: false },
      });
      if (!report) throw new Error(`${name}/${provider}: ${error}`);
      results[`${name}/${provider}`] = {
        sent: sent.length,
        leaked: sent.some((call) => call.leaked),
        fallback: report.fallback_used,
        reason: report.fallback_reason,
      };
    }
  }
  const { githubKind } = globalThis.SotuHireProjectAnalyzer;
  results.kinds = Object.fromEntries(
    ["settings/tokens", "notifications", "ana", "ana/aberto", "ana/aberto/issues/1", "orgs/acme/people"].map(
      (address) => [address, githubKind(`https://github.com/${address}`)],
    ),
  );
  console.log(JSON.stringify(results));
}

main().catch((error) => {
  console.error(error.stack);
  process.exitCode = 1;
});

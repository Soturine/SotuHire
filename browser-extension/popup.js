const API = "http://127.0.0.1:8765";
const APP = "http://127.0.0.1:5173";
const queueRuntime = globalThis.SotuHireQueue;
const i18n = globalThis.SotuHireI18n;
const byId = (id) => document.getElementById(id);
const result = byId("result");
const aiProvider = byId("ai-provider");
const aiModel = byId("ai-model");
const aiApiKey = byId("ai-api-key");
const rememberKey = byId("remember-key");
const deepProjectAnalysis = byId("deep-project-analysis");
const compatibilityStatus = byId("compatibility-status");
const queueImportFile = byId("queue-import-file");
const uiLocale = byId("ui-locale");
const uiTheme = byId("ui-theme");

let uiPreferences = { locale: "system", theme: "system" };
let providerConfiguration = {};
let connection = { state: "checking" };
let page = { state: "reading" };
let outcome = null;
let pendingItems = [];
let batchSize = 0;
let catalog = null;

/* ---------------------------------------------------------------- language and theme */

const locale = () => i18n.resolveLocale(uiPreferences.locale);
// Portuguese is the source text; i18n.js holds the English one.
const t = (source, ...values) => i18n.translate(source, locale(), values);
const count = (number, one, many) => t(number === 1 ? one : many, number);

const staticTexts = [];
(function collectStaticTexts() {
  const walker = document.createTreeWalker(document.body, NodeFilter.SHOW_TEXT);
  while (walker.nextNode()) {
    const node = walker.currentNode;
    const source = node.data.replace(/\s+/g, " ").trim();
    if (!source || node.parentElement.closest("[data-live], [translate='no'], script, code")) continue;
    const [before] = node.data.match(/^\s*/);
    const [after] = node.data.match(/\s*$/);
    staticTexts.push(() => {
      node.data = `${before && " "}${t(source)}${after && " "}`;
    });
  }
  for (const attribute of ["aria-label", "placeholder"]) {
    document.querySelectorAll(`[${attribute}]`).forEach((element) => {
      const source = element.getAttribute(attribute);
      staticTexts.push(() => element.setAttribute(attribute, t(source)));
    });
  }
})();

function applyUiPreferences() {
  document.documentElement.lang = locale();
  document.documentElement.dataset.theme = i18n.resolveTheme(uiPreferences.theme);
  uiLocale.value = uiPreferences.locale;
  uiTheme.value = uiPreferences.theme;
  staticTexts.forEach((paint) => paint());
  paintConnection();
  paintPage();
  paintQueue();
  paintProvider();
  paintOutcome();
}

for (const [control, name] of [
  [uiLocale, "locale"],
  [uiTheme, "theme"],
]) {
  control.addEventListener("change", async () => {
    uiPreferences = { ...uiPreferences, [name]: control.value };
    applyUiPreferences();
    await chrome.storage.local.set({ uiPreferences });
  });
}
matchMedia("(prefers-color-scheme: dark)").addEventListener("change", applyUiPreferences);

const element = (tag, properties = {}, ...children) => {
  const node = Object.assign(document.createElement(tag), properties);
  node.append(...children.filter((child) => child != null));
  return node;
};

/* ---------------------------------------------------------------- tabs */

const tabs = [...document.querySelectorAll("[role='tab']")];
function selectTab(selected) {
  for (const tab of tabs) {
    const active = tab === selected;
    tab.setAttribute("aria-selected", String(active));
    tab.tabIndex = active ? 0 : -1;
    byId(tab.dataset.tab).hidden = !active;
  }
}
tabs.forEach((tab, index) => {
  tab.addEventListener("click", () => selectTab(tab));
  tab.addEventListener("keydown", (event) => {
    const step = { ArrowRight: 1, ArrowLeft: -1 }[event.key];
    if (!step) return;
    const next = tabs[(index + step + tabs.length) % tabs.length];
    selectTab(next);
    next.focus();
  });
});
byId("change-provider").addEventListener("click", () => {
  selectTab(byId("tab-ai"));
  aiProvider.focus();
});
byId("show-queue").addEventListener("click", () => {
  selectTab(byId("tab-capture"));
  byId("queue").open = true;
  byId("queue").scrollIntoView();
});

/* ---------------------------------------------------------------- talking to the worker */

const backgroundRequest = async (message) => {
  const response = await chrome.runtime.sendMessage(message);
  if (!response?.ok) {
    throw Object.assign(
      new Error(response?.error || "A extensão parou de responder. Feche e abra este painel."),
      { code: response?.code || "" },
    );
  }
  return response;
};

const request = async (path, body) => {
  try {
    return await backgroundRequest({
      type: "SOTUHIRE_COMPANION_REQUEST",
      path,
      body,
      idempotencyKey: body === undefined ? "" : queueRuntime.idempotencyKey(path, body),
    });
  } catch (error) {
    // The connection changed under us: say it where the connection is shown, with its way out.
    if (["offline", "unpaired"].includes(error.code)) await checkCompanion();
    throw error;
  }
};

/* ---------------------------------------------------------------- connection */

async function checkCompanion() {
  connection = await readConnection();
  paintConnection();
}

async function readConnection() {
  try {
    const response = await fetch(`${API}/health`, {
      credentials: "omit",
      signal: AbortSignal.timeout(4000),
    });
    const health = await response.json();
    if (!response.ok || health.ok !== true) throw new Error();
  } catch (_error) {
    return { state: "offline" };
  }
  try {
    const { paired } = await backgroundRequest({ type: "SOTUHIRE_COMPANION_STATUS" });
    if (!paired) return { state: "unpaired" };
    const handshake = await backgroundRequest({
      type: "SOTUHIRE_COMPANION_REQUEST",
      path: "/handshake",
      body: { extension_version: chrome.runtime.getManifest().version },
    });
    return { state: "connected", handshake };
  } catch (error) {
    if (["offline", "unpaired"].includes(error.code)) return { state: error.code };
    return { state: "connected", handshake: null }; // a Companion from before the handshake
  }
}

function paintConnection() {
  const { state, handshake } = connection;
  const [status, hint] = {
    checking: [t("Verificando…"), ""],
    offline: [
      t("Modo independente"),
      t("O SotuHire está fechado. O que você salvar fica guardado aqui e é enviado depois."),
    ],
    unpaired: [
      t("SotuHire aberto, falta o pareamento"),
      t("Um clique, e vale até você fechar o navegador."),
    ],
    connected: [
      handshake?.compatible === false ? t("Atualização necessária") : t("SotuHire conectado"),
      handshake?.compatible === false
        ? handshake.warnings.map((warning) => t(warning)).join(" ")
        : t("O que você salvar vai direto para o seu computador."),
    ],
  }[state];
  byId("connection").dataset.state = state;
  byId("companion-status").textContent = status;
  byId("companion-hint").textContent = hint;
  byId("pair-now").hidden = state !== "unpaired";
  byId("check-again").hidden = state !== "offline";
  byId("send-waiting").hidden = state !== "connected";
  compatibilityStatus.textContent = handshake
    ? [
        t("Extensão {0}, SotuHire {1}, API {2}: {3}.", handshake.extension_version, handshake.companion_version, handshake.api_version, handshake.compatible ? t("compatível") : t("incompatível")),
        ...handshake.warnings.map((warning) => t(warning)),
      ].join(" ")
    : t("As versões aparecem aqui quando o SotuHire está conectado.");
}

async function pairLocalCompanion() {
  await backgroundRequest({ type: "SOTUHIRE_COMPANION_PAIR" });
  await checkCompanion();
  const delivered = await retryPending();
  return {
    title: "Extensão pareada",
    message: delivered || "Vale até você fechar o navegador.",
  };
}

/* ---------------------------------------------------------------- the page in view */

const currentTab = async () =>
  (await chrome.tabs.query({ active: true, currentWindow: true }))[0];

const extract = async (type = "SOTUHIRE_CAPTURE") => {
  const tab = await currentTab();
  try {
    await chrome.scripting.executeScript({ target: { tabId: tab.id }, files: ["content.js"] });
  } catch (_error) {
    throw new Error(
      "O navegador não deixa extensões lerem esta página. Abra o anúncio em uma aba comum.",
    );
  }
  const answer = await chrome.tabs.sendMessage(tab.id, {
    type,
    deep: deepProjectAnalysis.checked,
  });
  if (!answer) throw new Error("A página não respondeu. Recarregue a aba e tente de novo.");
  return answer;
};

const { githubKind } = globalThis.SotuHireProjectAnalyzer;

// Opening this panel is the person's gesture: the page is read once, here, and goes nowhere.
async function readPage() {
  const tab = await currentTab();
  page = { state: "reading", title: tab?.title || "", github: githubKind(tab?.url) };
  selectTab(byId(page.github ? "tab-projects" : "tab-capture"));
  paintPage();
  try {
    page = { ...page, ...(await extract()), state: "read" };
  } catch (error) {
    page = { ...page, state: "blocked", error: error.message };
  }
  paintPage();
}

const FIELDS = [
  ["job_title", "Cargo"],
  ["company", "Empresa"],
  ["location", "Local"],
  ["description", "Descrição"],
];
const ORIGINS = { published: "do site", visible: "a conferir", missing: "não achei" };

function paintPage() {
  const { capture, reading, state } = page;
  byId("page-sheet").dataset.state = state;
  byId("page-title").textContent =
    state === "reading" ? t("Lendo a página…") : capture?.job_title || page.title || t("Página sem título");
  byId("page-place").textContent = [capture?.company, capture?.location].filter(Boolean).join(", ");
  byId("page-fields").replaceChildren(
    ...(reading
      ? FIELDS.map(([name, label]) => {
          const item = element(
            "li",
            {},
            element("i"),
            element("span", {}, t(label), element("small", { textContent: t(ORIGINS[reading[name]]) })),
          );
          item.dataset.origin = reading[name];
          return item;
        })
      : []),
  );
  byId("page-origin").textContent = !reading
    ? page.error
      ? t(page.error)
      : ""
    : reading.frame_host
      ? t("O anúncio parece estar dentro de um quadro de {0}. Abra-o em uma aba própria para ler tudo.", reading.frame_host)
      : reading.job_title === "published"
        ? t("Lido dos dados que o próprio site publica sobre a vaga.")
        : t("O site não publica os dados da vaga. Li o texto da tela: confira cargo e empresa no SotuHire.");
  document
    .querySelectorAll("#capture-panel :is(.actions, .rows) button")
    .forEach((button) => (button.disabled = state !== "read"));

  byId("project-title").textContent = page.title || t("Página sem título");
  byId("project-kind").textContent = {
    repository: t("Repositório do GitHub"),
    profile: t("Perfil do GitHub"),
  }[page.github] || t("Não é um repositório nem perfil do GitHub: será lida como portfólio.");
}

/* ---------------------------------------------------------------- outcome of an action */

function show(next) {
  outcome = next;
  paintOutcome();
}

function paintOutcome() {
  result.hidden = !outcome;
  if (!outcome) return;
  result.className = `result ${outcome.kind || ""}`.trim();
  const close = element("button", { className: "link", textContent: t("Fechar") });
  close.addEventListener("click", () => show(null));
  result.replaceChildren(
    element(
      "div",
      { className: "head" },
      element("strong", { textContent: t(outcome.title) }),
      outcome.kind === "busy" ? null : close,
    ),
    ...(outcome.scores
      ? [
          element(
            "dl",
            { className: "numbers" },
            ...outcome.scores.map(([label, value]) =>
              element("div", {}, element("dt", { textContent: t(label) }), element("dd", { textContent: value })),
            ),
          ),
        ]
      : []),
    ...[outcome.message]
      .flat()
      .filter(Boolean)
      .map((message) => element("p", { textContent: t(message) })),
    ...(outcome.link
      ? [
          element("a", {
            href: new URL(outcome.link.path, outcome.link.base || APP).toString(),
            target: "_blank",
            rel: "noreferrer",
            textContent: t(outcome.link.label),
          }),
        ]
      : []),
  );
}

// An outcome keeps the source text, so it can be painted again when the language changes.
const say = (source, ...values) => i18n.fill(source, values);

const reportOutcome = ({ report }) => ({
  title: say("Nota {0}/100", report.overall_score),
  message: [
    report.summary,
    ...globalThis.SotuHireProjectAnalyzer.notes(report),
    page.github ? "O relatório completo abre no botão SotuHire Insight, na própria página." : "",
  ],
});

const savedOutcome = (saved, link) => ({
  title: saved.message || "Pronto",
  scores:
    saved.match_score == null
      ? null
      : [
          ["Match", saved.match_score],
          ["ATS", saved.ats_score],
        ],
  message: saved.artifact_status === "stale" ? saved.stale_reason : "",
  link: { ...link, base: saved.app_url },
});

/* ---------------------------------------------------------------- captures waiting to be sent */

const storedQueue = async () =>
  (await chrome.storage.local.get(["pendingCompanionActions"])).pendingCompanionActions || [];

// Read, change and write as one step, even with this panel open in two windows.
const changeQueue = (change) =>
  navigator.locks.request("sotuhire-queue", async () => {
    const items = change(await storedQueue());
    await chrome.storage.local.set({ pendingCompanionActions: items });
    pendingItems = items;
    paintQueue();
  });

// Being sent by this panel right now: stored already, but not "waiting".
const sending = new Set();

const queuePendingAction = async (path, body, label) => {
  let identity;
  let previous;
  await changeQueue((items) => {
    const kept = queueRuntime.upsert(items, { path, body, label });
    identity = kept.at(-1).identity;
    previous = items.filter((item) => item.identity === identity);
    sending.add(identity);
    return kept;
  });
  // What goes is what was stored: storage reorders the fields, and the idempotency key sees order.
  const stored = (await storedQueue()).filter((item) => item.identity === identity);
  return { identity, previous, stored };
};

const WAITS = {
  offline: "O SotuHire está fechado. Assim que você abrir e parear, ela é enviada.",
  unpaired: "Falta parear a extensão. Use o botão Parear, no topo.",
  timeout: "O SotuHire demorou demais para responder.",
  busy: "O SotuHire está ocupado agora.",
};

/* Stored before it is sent: the browser closes this panel on any click outside it, and then nobody
   is left here to store what could not be delivered. */
const sendOrQueue = async (path, body, label) => {
  const { identity, previous, stored } = await queuePendingAction(path, body, label);
  const settle = (left) => changeQueue((items) => queueRuntime.settle(items, stored, left));
  try {
    const saved = await request(path, stored[0]?.body ?? body);
    await settle([]);
    return saved;
  } catch (error) {
    // Refused for what it contains: sending the same again would be refused again.
    if (!(error.code in WAITS)) {
      await settle(previous);
      throw error;
    }
    throw Object.assign(new Error(WAITS[error.code]), { kept: true });
  } finally {
    sending.delete(identity);
    paintQueue();
  }
};

const retryPending = async (restart = false) => {
  const pending = (await storedQueue()).filter((item) => !sending.has(item.identity));
  if (!pending.length) return "";
  const { remaining, sent, unreachable } = await queueRuntime.retry(pending, request, {
    force: restart,
    restart,
  });
  await changeQueue((items) => queueRuntime.settle(items, pending, remaining));
  if (unreachable) return WAITS[unreachable];
  const delivered = sent === 1 ? "1 captura enviada." : say("{0} capturas enviadas.", sent);
  if (!remaining.length) return delivered;
  return sent
    ? say("{0} capturas enviadas; {1} ainda esperam.", sent, remaining.length)
    : say("Nada foi enviado: {0}", remaining[0].last_error || "tente de novo em instantes.");
};

function paintQueue() {
  const waiting = pendingItems.filter((item) => !sending.has(item.identity));
  byId("waiting-bar").hidden = !waiting.length;
  byId("waiting-count").textContent = count(
    waiting.length,
    "{0} captura esperando envio",
    "{0} capturas esperando envio",
  );
  byId("queue-empty").hidden = waiting.length > 0;
  document.querySelector("[data-action='export-queue']").disabled = !waiting.length;
  byId("queue-items").replaceChildren(
    ...waiting.map((item) => {
      const capture = item.body?.capture || item.body || {};
      const remove = element("button", { className: "link", textContent: t("Descartar") });
      remove.setAttribute("aria-label", t("Descartar {0}", capture.job_title || t(item.label)));
      remove.addEventListener("click", async () => {
        await changeQueue((items) => items.filter((other) => other.identity !== item.identity));
        byId("queue").querySelector("summary").focus();
      });
      return element(
        "li",
        {},
        element("strong", { textContent: capture.job_title || capture.title || t(item.label) }),
        remove,
        element("small", {
          textContent: [
            t(item.label),
            new Date(item.queued_at).toLocaleString(locale(), { dateStyle: "short", timeStyle: "short" }),
            item.last_error && t(item.last_error),
          ]
            .filter(Boolean)
            .join(", "),
        }),
      );
    }),
  );
  const send = byId("send-batch");
  send.disabled = !batchSize;
  send.textContent = batchSize
    ? count(batchSize, "Enviar o lote ({0} candidatura)", "Enviar o lote ({0} candidaturas)")
    : t("Enviar o lote");
}

async function exportPendingQueue() {
  const payload = queueRuntime.exportPayload(await storedQueue());
  const link = element("a", {
    href: URL.createObjectURL(new Blob([JSON.stringify(payload, null, 2)], { type: "application/json" })),
    download: "sotuhire-extension-queue.json",
  });
  link.click();
  URL.revokeObjectURL(link.href);
  return { title: "Cópia baixada", message: "O arquivo não leva nenhuma chave." };
}

queueImportFile.addEventListener("change", async () => {
  const file = queueImportFile.files?.[0];
  if (!file) return;
  try {
    const saved = JSON.parse(await file.text());
    await changeQueue((items) => queueRuntime.importPayload(saved, items));
    show({ title: "Cópia trazida", message: "Repetidas foram juntadas." });
  } catch (_error) {
    show({
      kind: "error",
      title: "Não foi possível ler o arquivo",
      message: "Escolha uma cópia baixada por esta extensão.",
    });
  } finally {
    queueImportFile.value = "";
  }
});

/* ---------------------------------------------------------------- who analyzes projects */

const PROVIDER_HELP = {
  sotuhire: "Usa a IA e as permissões que você escolheu no SotuHire. Com ele fechado, a análise sai por regras.",
  local: "Sempre o mesmo resultado para a mesma página. Não usa chave nem serviço externo.",
  gemini: "Os dados públicos do projeto vão para o Google, com a sua chave.",
  openai: "Os dados públicos do projeto vão para a OpenAI, com a sua chave.",
};
const isExternal = () => ["gemini", "openai"].includes(aiProvider.value);

async function refreshAiStatus() {
  const status = await backgroundRequest({ type: "SOTUHIRE_AI_STATUS" });
  providerConfiguration = status.providers || {};
  aiProvider.value = status.provider || aiProvider.value;
  rememberKey.checked = Boolean(providerConfiguration[aiProvider.value]?.persistent);
  paintProvider();
}

function paintProvider() {
  const key = providerConfiguration[aiProvider.value] || {};
  byId("external-key-settings").hidden = !isExternal();
  byId("model-field").hidden = !isExternal();
  byId("provider-help").textContent = t(PROVIDER_HELP[aiProvider.value]);
  if (key.keyUrl) byId("provider-key-link").href = key.keyUrl;
  byId("remove-key").disabled = !key.configured;
  byId("key-state").textContent = !key.configured
    ? t("Nenhuma chave salva.")
    : key.persistent
      ? t("Chave guardada neste navegador.")
      : t("Chave ativa até o navegador fechar.");
  byId("provider-status").textContent = t(
    "Análise por: {0}",
    aiProvider.selectedOptions[0].textContent.trim() + (isExternal() && aiModel.value ? ` (${aiModel.value})` : ""),
  );
  byId("catalog-status").textContent = !catalog
    ? ""
    : catalog.warning
      ? t(catalog.warning)
      : catalog.refreshedAt
        ? t("Lista oficial de {0}.", new Date(catalog.refreshedAt).toLocaleString(locale(), { dateStyle: "short", timeStyle: "short" }))
        : "";
  byId("version").textContent = t("Extensão {0}", chrome.runtime.getManifest().version);
}

async function loadModels(force) {
  catalog = await backgroundRequest({
    type: "SOTUHIRE_AI_LIST_MODELS",
    provider: aiProvider.value,
    force,
  });
  const { aiModels = {} } = await chrome.storage.local.get(["aiModels"]);
  const selected = aiModels[aiProvider.value] || catalog.models?.[0] || "";
  const models = [...new Set([selected, ...(catalog.models || [])].filter(Boolean))];
  aiModel.replaceChildren(...models.map((model) => new Option(model, model)));
  aiModel.value = selected;
  await chrome.storage.local.set({ aiModels: { ...aiModels, [aiProvider.value]: selected } });
  paintProvider();
  return catalog;
}

aiProvider.addEventListener("change", async () => {
  await chrome.storage.local.set({ aiProvider: aiProvider.value });
  aiApiKey.value = "";
  rememberKey.checked = Boolean(providerConfiguration[aiProvider.value]?.persistent);
  paintProvider();
  await loadModels(false).catch(showError);
});
aiModel.addEventListener("change", async () => {
  const { aiModels = {} } = await chrome.storage.local.get(["aiModels"]);
  await chrome.storage.local.set({
    aiModels: { ...aiModels, [aiProvider.value]: aiModel.value },
  });
  paintProvider();
});
deepProjectAnalysis.addEventListener("change", () => {
  chrome.storage.local.set({ deepProjectAnalysis: deepProjectAnalysis.checked });
});
byId("toggle-secret").addEventListener("click", ({ currentTarget }) => {
  const shown = aiApiKey.type === "password";
  aiApiKey.type = shown ? "text" : "password";
  currentTarget.setAttribute("aria-pressed", String(shown));
});

/* ---------------------------------------------------------------- actions */

const applicationIdentity = (item) =>
  [queueRuntime.normalizeUrl(item.url), item.job_title.trim().toLowerCase(), item.company.trim().toLowerCase()].join("|");

const storedBatch = async () =>
  (await chrome.storage.local.get(["applicationBatch"])).applicationBatch || [];

// The popup of another window may be collecting while this one sends.
const changeBatch = (change) =>
  navigator.locks.request("sotuhire-batch", async () => {
    const batch = change(await storedBatch());
    await chrome.storage.local.set({ applicationBatch: batch });
    batchSize = batch.length;
    paintQueue();
    return batch;
  });

async function visibleApplications() {
  const payload = await extract("SOTUHIRE_APPLICATIONS");
  if (!payload.applications.length) {
    throw new Error("Não encontrei uma lista de candidaturas nesta página.");
  }
  return payload;
}

async function collectPage() {
  const { applications } = await visibleApplications();
  let before = 0;
  const all = await changeBatch((batch) => {
    before = batch.length;
    const known = new Set(batch.map(applicationIdentity));
    return batch.concat(
      applications.filter((item) => {
        const identity = applicationIdentity(item);
        return !known.has(identity) && known.add(identity);
      }),
    );
  });
  return {
    title: say("{0} novas no lote", all.length - before),
    message: say("O lote tem {0} candidaturas. Passe para a próxima página ou envie.", all.length),
  };
}

const BATCH = 50;
async function sendBatch() {
  let waiting = await storedBatch();
  const total = waiting.length;
  let response;
  // In parts, and each part leaves the batch once saved: a failure in the middle repeats nothing.
  while (waiting.length || !response) {
    const part = waiting.slice(0, BATCH);
    response = await request("/capture/applications", { applications: part });
    const saved = new Set(part.map(applicationIdentity));
    await changeBatch((batch) => batch.filter((item) => !saved.has(applicationIdentity(item))));
    waiting = waiting.slice(BATCH);
  }
  return savedOutcome(
    total > BATCH ? { ...response, message: say("{0} candidaturas enviadas.", total) } : response,
    { path: "/tracker", label: "Ver no Tracker" },
  );
}

async function analyzeCurrentProject() {
  const { project } = await extract("SOTUHIRE_PROJECT");
  const payload = await backgroundRequest({
    type: "SOTUHIRE_AI_ANALYZE",
    project,
    options: {
      provider: aiProvider.value,
      model: aiModel.value,
      deep: deepProjectAnalysis.checked,
      locale: locale(),
    },
  });
  await chrome.storage.local.set({
    lastProjectAnalysis: {
      url: project.url,
      report: payload.report,
      savedAt: new Date().toISOString(),
    },
  });
  return reportOutcome(payload);
}

async function saveProject() {
  const { project } = await extract("SOTUHIRE_PROJECT");
  const { lastProjectAnalysis } = await chrome.storage.local.get(["lastProjectAnalysis"]);
  project.provider_used = "local";
  project.analysis_result = {
    ...(project.analysis_result || {}),
    // Only the report of this very page: the last one may be about another project.
    extension_ai_report:
      lastProjectAnalysis?.url === project.url ? lastProjectAnalysis.report : null,
  };
  const saved = await sendOrQueue("/capture/repo-analysis", project, "Projeto público");
  return savedOutcome(saved, { path: "/sources#extensao", label: "Ver em Fontes e Captura" });
}

// The app gets identifiers only: what was read never travels in the address.
async function openVacancyIn(path, options = {}) {
  const { capture } = await extract();
  const saved = await sendOrQueue("/capture/job", capture, "Vaga");
  if (!saved.capture_id || !saved.snapshot_id) {
    throw new Error("O SotuHire não confirmou que salvou a vaga.");
  }
  const target = new URL(path, saved.app_url || APP);
  target.search = new URLSearchParams({
    ...options,
    capture_id: saved.capture_id,
    job_snapshot_id: saved.snapshot_id,
  });
  await chrome.tabs.create({ url: target.toString() });
  return { title: "Vaga aberta no SotuHire", message: saved.stale_reason };
}

async function saveKey() {
  const payload = await backgroundRequest({
    type: "SOTUHIRE_AI_SAVE_KEY",
    provider: aiProvider.value,
    apiKey: aiApiKey.value,
    remember: rememberKey.checked,
  });
  aiApiKey.value = "";
  await refreshAiStatus();
  await loadModels(false);
  return { title: "A chave funciona", message: say("{0} modelos disponíveis.", payload.models.length) };
}

async function removeKey() {
  await backgroundRequest({ type: "SOTUHIRE_AI_REMOVE_KEY", provider: aiProvider.value });
  aiApiKey.value = "";
  await refreshAiStatus();
  return { title: "Chave removida", message: "Ela não está mais neste navegador." };
}

async function contextSummary() {
  const summary = await request("/capture/context-summary");
  return {
    title: summary.profile_available ? "Um resumo do seu Perfil" : "Nada do seu Perfil",
    message: [
      summary.profile_summary || "Preencha o Perfil no SotuHire para comparar vagas.",
      "Currículo, contatos e dados sensíveis nunca vêm para a extensão.",
    ],
  };
}

const saveVacancy = async (path, body, link) => {
  const { capture } = await extract();
  return savedOutcome(await sendOrQueue(path, body(capture), "Vaga"), link);
};
const asCapture = (capture) => ({ capture });

const ACTIONS = {
  "pair-companion": pairLocalCompanion,
  "context-summary": contextSummary,
  "refresh-models": async () => {
    const { warning, models } = await loadModels(true);
    if (warning) throw new Error(warning);
    return { title: "Lista atualizada", message: say("{0} modelos disponíveis.", models.length) };
  },
  "save-key": saveKey,
  "remove-key": removeKey,
  "retry-pending": async () => ({
    title: "Capturas esperando envio",
    message: (await retryPending(true)) || "Não há nada esperando.",
  }),
  "export-queue": exportPendingQueue,
  applications: async () =>
    savedOutcome(
      await sendOrQueue("/capture/applications", await visibleApplications(), "Lista de candidaturas"),
      { path: "/tracker", label: "Ver no Tracker" },
    ),
  "collect-page": collectPage,
  "send-batch": sendBatch,
  "project-standalone": analyzeCurrentProject,
  "project-connected": saveProject,
  "prepare-application": () => openVacancyIn("/application-lab", { novo: "1" }),
  "resume-studio": () => openVacancyIn("/resume-studio"),
  capture: () =>
    saveVacancy("/capture/job", (capture) => capture, {
      path: "/sources#extensao",
      label: "Ver em Fontes e Captura",
    }),
  analyze: () =>
    saveVacancy("/capture/analyze", asCapture, { path: "/sources#extensao", label: "Ver em Fontes e Captura" }),
  tracker: () =>
    saveVacancy("/capture/tracker", asCapture, { path: "/tracker", label: "Ver no Tracker" }),
  "capture-public-exam": async () => {
    const { capture } = await extract();
    const exam = { ...capture, kind: "public_exam", job_title: "", company: "" };
    return savedOutcome(await sendOrQueue("/capture/public-exam", exam, "Edital"), {
      path: "/sources#extensao",
      label: "Revisar e importar",
    });
  },
  copy: async () => {
    const { capture } = await extract();
    await navigator.clipboard.writeText(capture.visible_text);
    return { title: "Texto copiado", message: "Cole em Oportunidades, Vaga, no SotuHire ou onde quiser." };
  },
};

function showError(error) {
  show(
    error.kept
      ? { kind: "waiting", title: "Guardada neste navegador", message: error.message }
      : { kind: "error", title: "Não foi possível concluir", message: error.message },
  );
}

async function act(action, button) {
  if (action === "import-queue") return queueImportFile.click();
  if (action === "health") return checkCompanion();
  // Not `disabled`: that would drop the keyboard focus.
  if (button.ariaBusy === "true") return;
  button.ariaBusy = "true";
  show({ kind: "busy", title: "Processando…" });
  try {
    show(await ACTIONS[action]());
  } catch (error) {
    showError(error);
  } finally {
    button.ariaBusy = null;
    paintQueue();
    paintProvider();
  }
}

document.querySelectorAll("button[data-action]").forEach((button) => {
  button.addEventListener("click", () => act(button.dataset.action, button));
});

/* ---------------------------------------------------------------- start */

async function initialize() {
  const saved = await chrome.storage.local.get([
    "aiProvider",
    "deepProjectAnalysis",
    "uiPreferences",
  ]);
  uiPreferences = { ...uiPreferences, ...(saved.uiPreferences || {}) };
  deepProjectAnalysis.checked = Boolean(saved.deepProjectAnalysis);
  aiProvider.value = saved.aiProvider || "sotuhire";
  pendingItems = await storedQueue();
  batchSize = (await storedBatch()).length;
  applyUiPreferences();
  await Promise.all([
    readPage(),
    refreshAiStatus().then(() => loadModels(false)),
    checkCompanion().then(async () => {
      if (connection.state === "connected") await retryPending();
    }),
  ]);
}

initialize().catch(showError);

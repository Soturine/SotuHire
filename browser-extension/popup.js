const API = "http://127.0.0.1:8765";
const result = document.querySelector("#result");
const deepProjectAnalysis = document.querySelector("#deep-project-analysis");
const aiProvider = document.querySelector("#ai-provider");
const aiModel = document.querySelector("#ai-model");
const aiApiKey = document.querySelector("#ai-api-key");
const rememberKey = document.querySelector("#remember-key");
const externalKeySettings = document.querySelector("#external-key-settings");
const providerKeyLink = document.querySelector("#provider-key-link");
const providerHelp = document.querySelector("#provider-help");
const providerStatus = document.querySelector("#provider-status");
const catalogStatus = document.querySelector("#catalog-status");
const keyState = document.querySelector("#key-state");
const compatibilityStatus = document.querySelector("#compatibility-status");
const queueImportFile = document.querySelector("#queue-import-file");
const queueRuntime = globalThis.SotuHireQueue;
const uiLocale = document.querySelector("#ui-locale");
const themeToggle = document.querySelector("#theme-toggle");
let providerConfiguration = {};
let uiPreferences = { locale: "system", theme: "system" };

const UI_MESSAGES = {
  "pt-BR": {
    currentPage: "Página atual",
    captureTitle: "Capturar e analisar",
    heroDescription: "Transforme sinais públicos em evidências revisáveis, sem auto-apply.",
    analyzeProject: "✦ Analisar GitHub/portfólio",
    saveJob: "Salvar vaga",
    pairNow: "Parear",
    captureTab: "Capturar",
    projectsTab: "Projetos",
    aiTab: "IA",
    helpTitle: "Ajuda e privacidade",
    helpWhat: "O que esta extensão faz?",
    helpBody:
      "Captura apenas conteúdo público visível e cria dados revisáveis. Nunca envia candidatura, preenche formulário ou contorna login.",
    helpAi: "Como a IA funciona?",
    helpAiBody:
      "O provider é opcional. Revise toda sugestão e confirme fatos, requisitos e fontes no SotuHire.",
    theme: "Tema",
  },
  "en-US": {
    currentPage: "Current page",
    captureTitle: "Capture and analyze",
    heroDescription: "Turn public signals into reviewable evidence, without auto-apply.",
    analyzeProject: "✦ Analyze GitHub/portfolio",
    saveJob: "Save job",
    pairNow: "Pair",
    captureTab: "Capture",
    projectsTab: "Projects",
    aiTab: "AI",
    helpTitle: "Help and privacy",
    helpWhat: "What does this extension do?",
    helpBody:
      "It captures only visible public content and creates reviewable data. It never submits applications, fills forms, or bypasses login.",
    helpAi: "How does AI work?",
    helpAiBody:
      "The provider is optional. Review every suggestion and confirm facts, requirements, and sources in SotuHire.",
    theme: "Theme",
  },
};

function resolvedLocale() {
  if (uiPreferences.locale !== "system") return uiPreferences.locale;
  return navigator.language?.toLowerCase().startsWith("pt") ? "pt-BR" : "en-US";
}

function resolvedTheme() {
  if (uiPreferences.theme !== "system") return uiPreferences.theme;
  return matchMedia("(prefers-color-scheme: dark)").matches ? "dark" : "light";
}

function applyUiPreferences() {
  const locale = resolvedLocale();
  const theme = resolvedTheme();
  const messages = UI_MESSAGES[locale];
  document.documentElement.lang = locale;
  document.documentElement.dataset.theme = theme;
  document.querySelectorAll("[data-i18n]").forEach((element) => {
    const value = messages[element.dataset.i18n];
    if (value) element.textContent = value;
  });
  uiLocale.value = uiPreferences.locale;
  themeToggle.textContent = theme === "dark" ? "☾" : "☀";
  themeToggle.title = `${messages.theme}: ${theme}`;
  themeToggle.setAttribute("aria-label", themeToggle.title);
}

applyUiPreferences();

initialize().catch((error) => showError(error.message));

async function initialize() {
  const saved = await chrome.storage.local.get([
    "aiProvider",
    "aiModels",
    "deepProjectAnalysis",
    "uiPreferences",
  ]);
  uiPreferences = { ...uiPreferences, ...(saved.uiPreferences || {}) };
  applyUiPreferences();
  deepProjectAnalysis.checked = Boolean(saved.deepProjectAnalysis);
  aiProvider.value = saved.aiProvider || "sotuhire";
  const tab = await currentTab();
  document.querySelector("#page-title").textContent =
    tab?.title || "Capturar e analisar";
  await refreshAiStatus();
  await loadModels(false, saved.aiModels?.[aiProvider.value]);
  await checkCompanion();
  await retryPending(false);
}

uiLocale.addEventListener("change", async () => {
  uiPreferences.locale = uiLocale.value;
  await chrome.storage.local.set({ uiPreferences });
  applyUiPreferences();
});

themeToggle.addEventListener("click", async () => {
  const order = ["system", "light", "dark"];
  uiPreferences.theme = order[(order.indexOf(uiPreferences.theme) + 1) % order.length];
  await chrome.storage.local.set({ uiPreferences });
  applyUiPreferences();
});

matchMedia("(prefers-color-scheme: dark)").addEventListener("change", () => {
  if (uiPreferences.theme === "system") applyUiPreferences();
});

document.querySelectorAll(".tab").forEach((tab) => {
  tab.addEventListener("click", () => {
    document.querySelectorAll(".tab").forEach((item) => {
      const active = item === tab;
      item.classList.toggle("active", active);
      item.setAttribute("aria-selected", String(active));
    });
    document.querySelectorAll(".tab-panel").forEach((panel) => {
      const active = panel.id === tab.dataset.tab;
      panel.classList.toggle("active", active);
      panel.hidden = !active;
    });
  });
});

deepProjectAnalysis.addEventListener("change", () => {
  chrome.storage.local.set({
    deepProjectAnalysis: deepProjectAnalysis.checked,
  });
});
aiProvider.addEventListener("change", async () => {
  await chrome.storage.local.set({ aiProvider: aiProvider.value });
  updateProviderUi();
  await loadModels(false);
});
aiModel.addEventListener("change", async () => {
  const saved = await chrome.storage.local.get(["aiModels"]);
  await chrome.storage.local.set({
    aiModels: { ...(saved.aiModels || {}), [aiProvider.value]: aiModel.value },
  });
  updateProviderSummary();
});
document.querySelector("#toggle-secret").addEventListener("click", () => {
  aiApiKey.type = aiApiKey.type === "password" ? "text" : "password";
});

const currentTab = async () =>
  (await chrome.tabs.query({ active: true, currentWindow: true }))[0];

const extract = async (type = "SOTUHIRE_CAPTURE") => {
  const tab = await currentTab();
  await chrome.scripting.executeScript({
    target: { tabId: tab.id },
    files: ["content.js"],
  });
  return chrome.tabs.sendMessage(tab.id, {
    type,
    deep: deepProjectAnalysis.checked,
  });
};

const backgroundRequest = async (message) => {
  const response = await chrome.runtime.sendMessage(message);
  if (!response?.ok)
    throw new Error(
      response?.error || "O service worker da extensão não respondeu.",
    );
  return response;
};

const request = async (path, body) => {
  try {
    return await backgroundRequest({
      type: "SOTUHIRE_COMPANION_REQUEST",
      path,
      body,
      idempotencyKey:
        body === undefined ? "" : queueRuntime.idempotencyKey(path, body),
    });
  } catch (error) {
    // The session ended: offer to pair again right where the status is shown.
    if (/pare(?:ie|amento)/i.test(error.message)) {
      const companion = await checkCompanion();
      if (companion.ok === false) {
        throw new Error(
          "Local Companion offline. Inicie o SotuHire local e pareie a extensão.",
        );
      }
    }
    throw error;
  }
};

async function checkCompanion() {
  try {
    const healthResponse = await fetch(`${API}/health`, { credentials: "omit" });
    const payload = await healthResponse.json();
    if (!healthResponse.ok) throw new Error(payload.message || `HTTP ${healthResponse.status}`);
    const pairing = await backgroundRequest({ type: "SOTUHIRE_COMPANION_STATUS" });
    if (!pairing.paired) {
      compatibilityStatus.textContent =
        "Companion online. Autorize uma sessão com o botão Parear.";
      setCompanionState(false, "Companion online · pareamento necessário", true);
      return { ...payload, paired: false };
    }
    let handshake;
    try {
      handshake = await request("/handshake", {
        extension_version: chrome.runtime.getManifest().version,
      });
    } catch (error) {
      compatibilityStatus.textContent =
        "Companion antigo: atualize para habilitar o handshake.";
      setCompanionState(true, payload.message || "SotuHire conectado");
      return { ...payload, warnings: [error.message] };
    }
    compatibilityStatus.textContent = [
      `Extensão ${handshake.extension_version}`,
      `Companion ${handshake.companion_version}`,
      `API ${handshake.api_version}`,
      handshake.compatible ? "compatível" : "incompatível",
      ...(handshake.warnings || []),
    ].join(" · ");
    setCompanionState(
      handshake.compatible,
      handshake.compatible ? "SotuHire conectado e compatível" : "Atualização necessária",
    );
    return { ...payload, ...handshake };
  } catch (error) {
    setCompanionState(false, "SotuHire offline · modo independente ativo");
    return { ok: false, message: error.message };
  }
}

async function pairLocalCompanion() {
  const pairing = await backgroundRequest({ type: "SOTUHIRE_COMPANION_PAIR" });
  await checkCompanion();
  return {
    message: pairing.paired
      ? "Extensão pareada somente para esta sessão do navegador."
      : "Não foi possível confirmar o pareamento.",
  };
}

function setCompanionState(online, label, needsPairing = false) {
  document.querySelector("#pair-now").hidden = !needsPairing;
  document.querySelector("#companion-dot").className =
    `status-dot ${online ? "online" : "offline"}`;
  document.querySelector("#companion-status").textContent = label;
}

function showResult(title, message, icon = "✓") {
  result.className = "result-card";
  result.innerHTML = `<span class="result-icon">${icon}</span><div><strong></strong><p></p></div>`;
  result.querySelector("strong").textContent = title;
  result.querySelector("p").textContent = message;
}

function showError(message) {
  result.className = "result-card error";
  result.innerHTML =
    '<span class="result-icon">!</span><div><strong>Não foi possível concluir</strong><p></p></div>';
  result.querySelector("p").textContent =
    `${message}\nVocê ainda pode copiar o texto ou acumular um lote offline.`;
}

const display = (payload) => {
  if (payload.profile_summary || payload.enabled_flows) {
    showResult(
      `SotuHire ${payload.app_version || ""}`.trim(),
      [
        payload.profile_available
          ? "Perfil: resumo seguro disponível"
          : "Perfil: sem resumo seguro",
        `IA: ${payload.ai_provider_status || "local"}`,
        `Fluxos: ${(payload.enabled_flows || []).join(", ")}`,
        ...(payload.warnings || []),
      ]
        .filter(Boolean)
        .join("\n"),
      "⌁",
    );
    return;
  }
  if (payload.report) {
    const report = payload.report;
    const trace = report.provider_used
      ? `\n${report.provider_used} · ${report.model_used || report.provider_used}${report.fallback_used ? " · fallback local" : ""}`
      : "";
    showResult(
      `${report.overall_score}/100 · Grade ${report.grade}`,
      `${report.summary || payload.message || "Relatório concluído."}${trace}`,
      "✦",
    );
    return;
  }
  const scores =
    payload.match_score == null
      ? ""
      : `\nMatch: ${payload.match_score} · ATS: ${payload.ats_score}`;
  const stale =
    payload.artifact_status === "stale"
      ? `\nArtefato desatualizado: ${payload.stale_reason || "recalcule antes de reutilizar."}`
      : "";
  showResult("Ação concluída", `${payload.message || "Concluído."}${scores}${stale}`);
};

async function refreshAiStatus() {
  const status = await backgroundRequest({ type: "SOTUHIRE_AI_STATUS" });
  providerConfiguration = status.providers || {};
  aiProvider.value = status.provider || aiProvider.value;
  updateProviderUi();
}

function updateProviderUi() {
  const provider = aiProvider.value;
  const external = ["gemini", "openai"].includes(provider);
  externalKeySettings.hidden = !external;
  if (provider === "gemini") {
    providerKeyLink.href = "https://aistudio.google.com/app/apikey";
    providerHelp.textContent =
      "Gemini roda diretamente no service worker da extensão.";
  } else if (provider === "openai") {
    providerKeyLink.href = "https://platform.openai.com/api-keys";
    providerHelp.textContent =
      "OpenAI roda diretamente no service worker da extensão.";
  } else if (provider === "sotuhire") {
    providerHelp.textContent =
      "A chave permanece no backend local do SotuHire.";
  } else {
    providerHelp.textContent =
      "Análise determinística no navegador, sem provider externo.";
  }
  if (external) {
    const config = providerConfiguration[provider] || {};
    keyState.textContent = config.configured
      ? config.persistent
        ? "Chave salva neste perfil"
        : "Chave ativa nesta sessão"
      : "Chave não configurada";
    rememberKey.checked = Boolean(config.persistent);
  } else {
    keyState.textContent =
      provider === "sotuhire" ? "Backend local" : "Sem chave";
  }
  updateProviderSummary();
}

function updateProviderSummary() {
  const label =
    aiProvider.options[aiProvider.selectedIndex]?.text || aiProvider.value;
  providerStatus.textContent = `${label} · ${aiModel.value || "carregando modelo"}`;
}

async function loadModels(force, preferred = "") {
  catalogStatus.textContent = force
    ? "Consultando catálogo oficial…"
    : "Carregando modelos…";
  const payload = await backgroundRequest({
    type: "SOTUHIRE_AI_LIST_MODELS",
    provider: aiProvider.value,
    force,
  });
  const saved = await chrome.storage.local.get(["aiModels"]);
  const selected =
    preferred ||
    saved.aiModels?.[aiProvider.value] ||
    payload.models?.[0] ||
    "";
  const models = [
    ...new Set([selected, ...(payload.models || [])].filter(Boolean)),
  ];
  aiModel.replaceChildren(...models.map((model) => new Option(model, model)));
  aiModel.value = selected || models[0] || "";
  await chrome.storage.local.set({
    aiModels: { ...(saved.aiModels || {}), [aiProvider.value]: aiModel.value },
  });
  catalogStatus.textContent =
    payload.warning ||
    `${models.length} modelo(s) · fonte ${payload.source}${payload.refreshedAt ? ` · ${new Date(payload.refreshedAt).toLocaleString("pt-BR")}` : ""}`;
  updateProviderSummary();
  return payload;
}

const applicationIdentity = (item) => {
  let url = item.url;
  try {
    const parsed = new URL(item.url);
    for (const key of [...parsed.searchParams.keys()]) {
      if (
        key.startsWith("utm_") ||
        ["ref", "tracking", "gclid", "fbclid"].includes(key)
      ) {
        parsed.searchParams.delete(key);
      }
    }
    parsed.hash = "";
    url = parsed.toString().replace(/\/$/, "");
  } catch (_error) {
    url = item.url;
  }
  return `${url}|${item.job_title.trim().toLowerCase()}|${item.company.trim().toLowerCase()}`;
};

const queuePendingAction = async (path, body, label) => {
  const saved = await chrome.storage.local.get(["pendingCompanionActions"]);
  const pending = saved.pendingCompanionActions || [];
  const updated = queueRuntime.upsert(pending, { path, body, label });
  await chrome.storage.local.set({ pendingCompanionActions: updated });
  return updated.length;
};

const sendOrQueue = async (path, body, label) => {
  try {
    return await request(path, body);
  } catch (error) {
    const count = await queuePendingAction(path, body, label);
    throw new Error(
      `${error.message} ${label} mantida localmente (${count} pendência(s)).`,
    );
  }
};

const retryPending = async (force = true) => {
  const saved = await chrome.storage.local.get(["pendingCompanionActions"]);
  const pending = saved.pendingCompanionActions || [];
  if (!pending.length) return { message: "Não há pendências offline." };
  const { remaining, sent } = await queueRuntime.retry(pending, request, { force });
  await chrome.storage.local.set({ pendingCompanionActions: remaining });
  return {
    message: `${sent} pendência(s) enviada(s); ${remaining.length} ainda aguardam o Companion.`,
  };
};

const exportPendingQueue = async () => {
  const saved = await chrome.storage.local.get(["pendingCompanionActions"]);
  const payload = queueRuntime.exportPayload(saved.pendingCompanionActions || []);
  const blob = new Blob([JSON.stringify(payload, null, 2)], { type: "application/json" });
  const link = document.createElement("a");
  link.href = URL.createObjectURL(blob);
  link.download = "sotuhire-extension-queue.json";
  link.click();
  URL.revokeObjectURL(link.href);
  return { message: `${payload.items.length} pendência(s) exportada(s), sem chaves.` };
};

const importPendingQueue = async (file) => {
  const payload = JSON.parse(await file.text());
  const saved = await chrome.storage.local.get(["pendingCompanionActions"]);
  const items = queueRuntime.importPayload(payload, saved.pendingCompanionActions || []);
  await chrome.storage.local.set({ pendingCompanionActions: items });
  return { message: `${items.length} pendência(s) disponíveis após a importação.` };
};

queueImportFile.addEventListener("change", async () => {
  const file = queueImportFile.files?.[0];
  if (!file) return;
  try {
    display(await importPendingQueue(file));
  } catch (error) {
    showError(error.message);
  } finally {
    queueImportFile.value = "";
  }
});

async function analyzeCurrentProject() {
  const { project } = await extract("SOTUHIRE_PROJECT");
  const payload = await backgroundRequest({
    type: "SOTUHIRE_AI_ANALYZE",
    project,
    options: {
      provider: aiProvider.value,
      model: aiModel.value,
      deep: deepProjectAnalysis.checked,
    },
  });
  await chrome.storage.local.set({
    lastProjectAnalysis: {
      project: payload.project,
      report: payload.report,
      savedAt: new Date().toISOString(),
    },
  });
  display(payload);
}

async function prepareApplication() {
  const { capture } = await extract();
  const saved = await sendOrQueue("/capture/job", capture, "Vaga para o Application Lab");
  if (!saved.capture_id || !saved.snapshot_id) {
    throw new Error("O Companion não devolveu os identificadores seguros da vaga.");
  }
  const target = new URL("/application-lab", saved.app_url || "http://127.0.0.1:5173");
  target.searchParams.set("novo", "1");
  target.searchParams.set("capture_id", saved.capture_id);
  target.searchParams.set("job_snapshot_id", saved.snapshot_id);
  await chrome.tabs.create({ url: target.toString() });
  return {
    message:
      "Application Lab aberto com capture_id e job_snapshot_id. O Perfil completo não saiu do SotuHire.",
  };
}

async function openResumeStudio() {
  const { capture } = await extract();
  const saved = await sendOrQueue("/capture/job", capture, "Vaga para o Resume Studio");
  if (!saved.capture_id || !saved.snapshot_id) {
    throw new Error("O Companion não devolveu os identificadores seguros da vaga.");
  }
  const target = new URL("/resume-studio", saved.app_url || "http://127.0.0.1:5173");
  target.searchParams.set("capture_id", saved.capture_id);
  target.searchParams.set("job_snapshot_id", saved.snapshot_id);
  await chrome.tabs.create({ url: target.toString() });
  return {
    message: [
      "Resume Studio aberto somente com capture_id e job_snapshot_id.",
      saved.artifact_status === "stale" ? saved.stale_reason : "Snapshot atual confirmado.",
    ]
      .filter(Boolean)
      .join(" "),
  };
}

const act = async (action) => {
  showResult("Processando…", "Coletando somente os dados necessários.", "…");
  try {
    if (action === "health") return display(await checkCompanion());
    if (action === "pair-companion") return display(await pairLocalCompanion());
    if (action === "compatibility") return display(await checkCompanion());
    if (action === "context-summary")
      return display(await request("/capture/context-summary"));
    if (action === "refresh-models") {
      const catalog = await loadModels(true);
      return display({
        message:
          catalog.warning ||
          `${catalog.models?.length || 0} modelos atualizados pela fonte ${catalog.source}.`,
      });
    }
    if (action === "save-key") {
      const payload = await backgroundRequest({
        type: "SOTUHIRE_AI_SAVE_KEY",
        provider: aiProvider.value,
        apiKey: aiApiKey.value,
        remember: rememberKey.checked,
      });
      aiApiKey.value = "";
      await refreshAiStatus();
      await loadModels(false);
      return display({
        message: `Chave validada. ${payload.models?.length || 0} modelos disponíveis.`,
      });
    }
    if (action === "remove-key") {
      await backgroundRequest({
        type: "SOTUHIRE_AI_REMOVE_KEY",
        provider: aiProvider.value,
      });
      aiApiKey.value = "";
      await refreshAiStatus();
      return display({
        message: "Chave removida da sessão e do perfil do navegador.",
      });
    }
    if (action === "retry-pending") return display(await retryPending());
    if (action === "export-queue") return display(await exportPendingQueue());
    if (action === "import-queue") return queueImportFile.click();
    if (action === "applications") {
      const payload = await extract("SOTUHIRE_APPLICATIONS");
      return display(
        await sendOrQueue(
          "/capture/applications",
          payload,
          "Lote de candidaturas",
        ),
      );
    }
    if (action === "collect-page") {
      const payload = await extract("SOTUHIRE_APPLICATIONS");
      const saved = await chrome.storage.local.get(["applicationBatch"]);
      const current = saved.applicationBatch || [];
      const identities = new Set(current.map(applicationIdentity));
      payload.applications.forEach((item) => {
        const identity = applicationIdentity(item);
        if (!identities.has(identity)) {
          identities.add(identity);
          current.push(item);
        }
      });
      await chrome.storage.local.set({ applicationBatch: current });
      return display({
        message: `${current.length} candidaturas acumuladas no lote.`,
      });
    }
    if (action === "send-batch") {
      const saved = await chrome.storage.local.get(["applicationBatch"]);
      const applications = saved.applicationBatch || [];
      if (!applications.length)
        return display({ message: "O lote está vazio." });
      const response = await request("/capture/applications", { applications });
      await chrome.storage.local.remove(["applicationBatch"]);
      return display(response);
    }
    // awaited: a returned promise would skip the catch below and leave "Processando…" forever
    if (action === "project-standalone") return await analyzeCurrentProject();
    if (action.startsWith("project-")) {
      const { project } = await extract("SOTUHIRE_PROJECT");
      const savedAnalysis = await chrome.storage.local.get([
        "lastProjectAnalysis",
      ]);
      const paths = {
        "project-connected": "/capture/repo-analysis",
        "project-evidence": "/capture/project",
        "project-compare": "/capture/repo-analysis",
        "project-memory": "/capture/project",
        "project-profile": "/capture/project",
      };
      project.provider_used = "local";
      project.analysis_result = {
        ...(project.analysis_result || {}),
        use_ai: aiProvider.value === "sotuhire",
        extension_ai_report: savedAnalysis.lastProjectAnalysis?.report || null,
      };
      return display(
        await sendOrQueue(paths[action], project, "Projeto público"),
      );
    }
    if (action === "prepare-application") return display(await prepareApplication());
    if (action === "resume-studio") return display(await openResumeStudio());
    const { capture } = await extract();
    if (action === "copy") {
      await navigator.clipboard.writeText(capture.visible_text);
      return display({ message: "Texto visível copiado." });
    }
    if (action === "capture-public-exam") {
      return display(
        await sendOrQueue(
          "/capture/public-exam",
          {
            ...capture,
            kind: "public_exam",
            job_title: "",
            company: "",
          },
          "Captura de edital",
        ),
      );
    }
    const paths = {
      capture: "/capture/job",
      analyze: "/capture/analyze",
      tracker: "/capture/tracker",
    };
    const body =
      action === "capture"
        ? capture
        : { capture, use_ai: aiProvider.value === "sotuhire" };
    display(await sendOrQueue(paths[action], body, "Captura de vaga"));
  } catch (error) {
    showError(error.message);
  }
};

document.querySelectorAll("button[data-action]").forEach((button) => {
  button.addEventListener("click", () => act(button.dataset.action));
});

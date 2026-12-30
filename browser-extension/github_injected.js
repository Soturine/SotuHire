(() => {
  const ROOT_ID = "sotuhire-github-companion";
  let lastPath = "";
  let currentProject = null;
  let currentReport = null;
  let preferences = { locale: "system", theme: "system" };

  const i18n = globalThis.SotuHireI18n;
  // Portuguese is the source text; i18n.js holds the English one.
  const t = (source, ...values) =>
    i18n.translate(source, i18n.resolveLocale(preferences.locale), values);

  const text = (element) =>
    (element?.innerText || "").replace(/\s+/g, " ").trim();
  // Reads the page as GitHub drew it: what SotuHire injected is hidden only while reading.
  const readWithoutInjected = (read) => {
    const nodes = [...document.querySelectorAll("[data-sotuhire-injected]")];
    const displays = nodes.map((node) => node.style.display);
    nodes.forEach((node) => (node.style.display = "none"));
    try {
      return read();
    } finally {
      nodes.forEach((node, index) => (node.style.display = displays[index]));
    }
  };
  globalThis.SotuHireReadWithoutInjected = readWithoutInjected;
  const unique = (values) => [...new Set(values.filter(Boolean))];
  const isRepo = () =>
    /^\/[^/]+\/[^/]+(?:\/(?:tree|blob)\/.*)?\/?$/.test(location.pathname);
  const isProfile = () => {
    const reserved = new Set([
      "settings",
      "marketplace",
      "explore",
      "topics",
      "collections",
      "orgs",
    ]);
    const parts = location.pathname.split("/").filter(Boolean);
    return parts.length === 1 && !reserved.has(parts[0].toLowerCase());
  };
  const pageType = () => (isRepo() ? "github_repo" : "github_profile");
  const settings = async () =>
    chrome.storage.local.get([
      "deepProjectAnalysis",
      "aiProvider",
      "aiModels",
      "uiPreferences",
    ]);

  const backgroundRequest = async (message) => {
    const response = await chrome.runtime.sendMessage(message);
    if (!response?.ok)
      throw new Error(
        response?.error || "A extensão foi atualizada. Recarregue esta página.",
      );
    return response;
  };

  const captureProject = async () => {
    const saved = await settings();
    return readWithoutInjected(() => readProject(saved));
  };

  const readProject = (saved) => {
    const deep = Boolean(saved.deepProjectAnalysis);
    const limit = deep ? 200 : 80;
    const parts = location.pathname.split("/").filter(Boolean);
    const links = [...document.querySelectorAll("a[href]")];
    const files = unique(
      links
        .map(
          (anchor) =>
            anchor.getAttribute("title") || anchor.getAttribute("href") || "",
        )
        .filter((value) =>
          /(^|\/)(README|src|app|modules|tests|docs|\.github|package\.json|pyproject\.toml|requirements\.txt|Dockerfile|docker-compose\.ya?ml)/i.test(
            value,
          ),
        ),
    ).slice(0, limit);
    const commits = unique(
      [
        ...document.querySelectorAll(
          "[data-testid*='commit'] a, [class*='commit'] a, a[href*='/commit/']",
        ),
      ].map(text),
    ).slice(0, deep ? 100 : 30);
    const readme = text(
      document.querySelector(
        "#readme, article.markdown-body, [data-testid='readme']",
      ),
    );
    const visible = text(document.querySelector("main") || document.body);
    return {
      url: location.href,
      owner: parts[0] || "",
      repo: isRepo() ? parts[1] || "" : "",
      title:
        text(document.querySelector("h1")) || document.title,
      page_type: pageType(),
      visible_text: visible.slice(0, deep ? 200000 : 100000),
      readme_text: readme.slice(0, deep ? 100000 : 50000),
      files_sampled: files,
      commit_messages: commits,
      languages: unique(
        [
          ...document.querySelectorAll(
            "[aria-label*='language'], [class*='language']",
          ),
        ].map(text),
      ).slice(0, 100),
      topics: unique(
        [
          ...document.querySelectorAll(
            "[data-octo-click*='topic'], [class*='topic']",
          ),
        ].map(text),
      ).slice(0, 100),
      analysis_result: {
        use_github_api: pageType() === "github_repo",
        use_ai: saved.aiProvider === "sotuhire",
      },
      provider_used: "local",
    };
  };

  const element = (tag, properties = {}, ...children) => {
    const { dataset, ...rest } = properties;
    const node = Object.assign(document.createElement(tag), rest);
    Object.assign(node.dataset, dataset);
    node.append(...children.flat().filter((child) => child != null && child !== ""));
    return node;
  };

  /* ---------------------------------------------------------------- the report */

  const SCORES = [
    ["README", (report) => report.documentation_score],
    ["Commits", (report) => report.commit_quality_score],
    ["Arquitetura", (report) => report.architecture_signal_score],
    ["Profundidade", (report) => report.technical_depth_score],
    [
      "Manutenção",
      (report) => report.commit_analysis?.maintenance_signal_score || report.commit_quality_score,
    ],
    ["Para recrutadores", (report) => report.recruiter_readiness_score],
  ];

  const section = (title, items, note = "") =>
    items?.length
      ? element(
          "section",
          {},
          element("h3", { textContent: t(title) }),
          note && element("p", { className: "note", textContent: t(note) }),
          element("ul", {}, items.map((item) => element("li", { textContent: t(String(item)) }))),
        )
      : null;

  const feedback = (report) => {
    if (!report.run_id) return null;
    const choice = (label, rating, decision, unsupportedClaim = false) =>
      element("button", {
        textContent: t(label),
        dataset: { action: "feedback", rating, decision, unsupportedClaim },
      });
    return element(
      "section",
      { className: "feedback" },
      element("h3", { textContent: t("Este resultado ajudou?") }),
      element("p", {
        className: "note",
        textContent: t("A resposta fica no seu SotuHire. Nada do projeto vai junto."),
      }),
      element(
        "div",
        { className: "choices" },
        choice("Útil e aceito", "useful", "accepted"),
        choice("Útil após editar", "partial", "edited"),
        choice("Não útil", "not_useful", "rejected"),
        choice("Afirma algo sem prova", "partial", "rejected", true),
      ),
    );
  };

  const renderReport = (report) => {
    const score = Number(report.overall_score) || 0;
    return element(
      "div",
      {},
      element(
        "p",
        { className: "score" },
        element("strong", { textContent: String(score) }),
        element("span", { textContent: "/100" }),
      ),
      element("p", { className: "summary", textContent: t(report.summary || "") }),
      element("p", { className: "note", textContent: globalThis.SotuHireProjectAnalyzer.notes(report)
          .map((note) => t(note))
          .join(" "), }),
      element(
        "dl",
        { className: "scores" },
        SCORES.map(([label, read]) => {
          const value = Math.max(0, Math.min(100, Number(read(report)) || 0));
          const bar = element("i");
          bar.style.width = `${value}%`;
          return element(
            "div",
            {},
            element("dt", { textContent: t(label) }),
            element("dd", {}, element("span", { className: "bar" }, bar), String(value)),
          );
        }),
      ),
      report.stack?.length
        ? element(
            "section",
            {},
            element("h3", { textContent: t("Tecnologias encontradas") }),
            element("p", { textContent: report.stack.join(", ") }),
          )
        : null,
      report.architecture_assessment
        ? element(
            "section",
            {},
            element("h3", { textContent: t("Arquitetura") }),
            element("p", { textContent: t(report.architecture_assessment) }),
          )
        : null,
      section("Pontos fortes", report.strengths),
      section("Pontos fracos", report.weaknesses),
      section("Inconsistências", report.inconsistencies),
      section("O que melhorar primeiro", report.priority_recommendations || report.risks),
      section(
        "Frases para o currículo",
        report.resume_highlights,
        "São sugestões: use só o que você fez e consegue explicar.",
      ),
      feedback(report),
      report.prompt_id && !String(report.provider_used).startsWith("local")
        ? element("p", {
            className: "note",
            textContent: t("Prompt {0}, versão {1}.", report.prompt_id, report.prompt_version || ""),
          })
        : null,
    );
  };

  /* ---------------------------------------------------------------- the panel */

  // Same sheet, ink and petrol as the app. It lies beside the repository instead of covering it.
  const styles = `
    :host{all:initial}
    *{box-sizing:border-box}
    [hidden]{display:none!important}
    .panel{--sheet:oklch(1 0 0);--desk:oklch(.94 .012 205);--hover:oklch(.93 .022 205);--ink:oklch(.24 .045 258);--quiet:oklch(.45 .025 255);--line:oklch(.86 .014 215);--control:oklch(.62 .02 225);--petrol:oklch(.56 .11 188);--petrol-text:oklch(.43 .1 190);--ochre:oklch(.8 .14 78);--error:oklch(.46 .19 27);--error-wash:oklch(.955 .025 25);--button:oklch(.25 .05 258);--button-ink:oklch(.985 .004 235);--focus:oklch(.5 .11 190);color-scheme:light}
    .panel.dark{--sheet:oklch(.21 .027 258);--desk:oklch(.165 .022 258);--hover:oklch(.27 .04 220);--ink:oklch(.95 .008 235);--quiet:oklch(.76 .02 240);--line:oklch(.32 .025 250);--control:oklch(.56 .025 240);--petrol:oklch(.7 .11 185);--petrol-text:oklch(.84 .1 185);--ochre:oklch(.8 .13 80);--error:oklch(.84 .13 27);--error-wash:oklch(.26 .06 25);--button:oklch(.95 .008 235);--button-ink:oklch(.2 .03 258);--focus:oklch(.78 .11 185);color-scheme:dark}
    .panel{position:fixed;inset:0 0 0 auto;z-index:2147483646;width:min(520px,100vw);display:flex;flex-direction:column;border-left:1px solid var(--line);background:var(--sheet);color:var(--ink);font:400 15px/1.5 "Segoe UI",system-ui,-apple-system,sans-serif;box-shadow:-18px 0 48px -28px oklch(.2 .04 258/.6)}
    h2,h3,p,ul,dl,dd{margin:0;padding:0}
    header{display:flex;align-items:center;gap:10px;padding:14px 20px;background:var(--desk)}
    header svg{width:26px;height:26px;flex:none}header span{flex:1;font-size:16px;font-weight:600}
    .body{flex:1;overflow:auto;overscroll-behavior:contain;padding:18px 20px 28px}
    h2{font:600 21px/1.25 Georgia,"Times New Roman",serif;overflow-wrap:anywhere}
    h3{margin:22px 0 4px;font-size:15px;font-weight:650}
    ul{padding-left:18px}li{margin-top:4px}li::marker{color:var(--petrol)}
    .note{font-size:13px;line-height:1.45;color:var(--quiet)}
    .settings{display:grid;grid-template-columns:1fr 1fr;gap:10px;margin-top:14px}
    .settings label{display:grid;gap:4px;font-size:13px;font-weight:600}
    .settings .toggle{grid-column:1/-1;display:flex;align-items:center;gap:8px;font-weight:400;font-size:14px}
    input[type=checkbox]{width:17px;height:17px;margin:0;accent-color:var(--petrol)}
    button,select{font:inherit;color:inherit;min-height:38px;padding:7px 12px;border:1px solid var(--control);border-radius:8px;background:var(--sheet)}
    select{width:100%}button{cursor:pointer;font-weight:600}button:hover:not(:disabled){background:var(--hover)}:is(button:disabled,[aria-busy=true]){opacity:.55;cursor:default}
    :is(button,select,input):focus-visible,.panel:focus-visible{outline:2px solid var(--focus);outline-offset:2px}.panel:focus-visible{outline-offset:-2px}
    .primary{width:100%;margin-top:14px;border-color:var(--button);background:var(--button);color:var(--button-ink)}
    .primary:hover:not(:disabled){background:color-mix(in oklab,var(--button) 86%,var(--petrol))}
    .report{margin-top:20px;padding-top:18px;border-top:1px solid var(--line)}
    .report.empty{color:var(--quiet)}
    .report.error{padding:12px 14px;border:0;border-left:3px solid var(--error);background:var(--error-wash)}
    .score strong{font-size:44px;font-weight:650;line-height:1;font-variant-numeric:tabular-nums}.score span{font-size:18px;color:var(--quiet)}
    .summary{margin:8px 0 6px;font-size:16px}
    .scores{display:grid;gap:7px;margin-top:16px}.scores>div{display:grid;grid-template-columns:140px 1fr;align-items:center;gap:12px}
    .scores dd{display:grid;grid-template-columns:1fr 30px;align-items:center;gap:10px;text-align:right;font-variant-numeric:tabular-nums}
    .bar{height:10px;border-radius:2px;background:var(--desk)}.bar i{display:block;height:100%;border-radius:2px;background:var(--petrol)}
    .choices{display:flex;flex-wrap:wrap;gap:8px;margin-top:10px}
    footer{padding:12px 20px;border-top:1px solid var(--line);background:var(--sheet)}
    footer div{display:flex;flex-wrap:wrap;gap:8px}footer .status{margin-bottom:8px;font-size:14px}footer .status:empty{display:none}
    @media(max-width:460px){.settings{grid-template-columns:1fr}.scores>div{grid-template-columns:110px 1fr}}
    @media(forced-colors:active){.bar i{forced-color-adjust:none}}
  `;

  const MARK = `<svg viewBox="0 0 32 32" aria-hidden="true" focusable="false"><rect width="32" height="32" rx="7" fill="#0e4f5c"/><rect x="7" y="21.5" width="4.5" height="3.5" rx="1" fill="#fff"/><rect x="13.75" y="15" width="4.5" height="10" rx="1" fill="#f2b84b"/><rect x="20.5" y="7" width="4.5" height="18" rx="1" fill="#fff"/></svg>`;

  const field = (label, setting, options = []) =>
    element(
      "label",
      {},
      t(label),
      element(
        "select",
        { dataset: { setting } },
        options.map(([value, text]) => new Option(t(text), value)),
      ),
    );

  const openPanel = async (opener) => {
    document.getElementById(ROOT_ID)?.remove();
    const saved = await settings();
    preferences = { ...preferences, ...(saved.uiPreferences || {}) };
    currentProject = null;
    currentReport = null;
    const host = element("div", { id: ROOT_ID });
    host.setAttribute("data-sotuhire-injected", "");
    const shadow = host.attachShadow({ mode: "open" });
    const title = location.pathname.split("/").filter(Boolean).slice(0, 2).join("/");
    const mark = element("template", { innerHTML: MARK }).content;
    const deep = element("input", {
      type: "checkbox",
      checked: Boolean(saved.deepProjectAnalysis),
      dataset: { setting: "deepProjectAnalysis" },
    });
    const panel = element(
      "div",
      {
        className: `panel ${i18n.resolveTheme(preferences.theme)}`,
        role: "dialog",
        ariaLabel: t("SotuHire Insight: análise de {0}", title),
        lang: i18n.resolveLocale(preferences.locale),
        tabIndex: -1,
      },
      element(
        "header",
        {},
        mark,
        element("span", { textContent: "SotuHire Insight" }),
        element("button", { textContent: t("Fechar"), dataset: { action: "close" } }),
      ),
      element(
        "div",
        { className: "body" },
        element("h2", { textContent: title }),
        element(
          "div",
          { className: "settings" },
          field("Análise por", "aiProvider", [
            ["sotuhire", "IA configurada no SotuHire"],
            ["local", "Regras no navegador, sem IA"],
            ["gemini", "Google Gemini, com a minha chave"],
            ["openai", "OpenAI, com a minha chave"],
          ]),
          field("Modelo", "aiModel"),
          element("label", { className: "toggle" }, deep, t("Ler mais arquivos e commits")),
        ),
        element("button", {
          className: "primary",
          textContent: t(isRepo() ? "Analisar este repositório" : "Analisar este perfil"),
          dataset: { action: "analyze" },
        }),
        element("div", {
          className: "report empty",
          textContent: t(
            "Só o que é público entra na análise: README, arquivos, commits e linguagens.",
          ),
        }),
      ),
      element(
        "footer",
        {},
        element("p", { className: "status", role: "status" }),
        element(
          "div",
          {},
          ...[
            ["save", "Salvar no SotuHire"],
            ["copy", "Copiar resumo"],
            ["export", "Baixar relatório"],
          ].map(([action, label]) =>
            element("button", {
              textContent: t(label),
              disabled: action !== "save",
              dataset: { action },
            }),
          ),
        ),
      ),
    );
    shadow.append(element("style", { textContent: styles }), panel);
    document.documentElement.append(host);
    panel.focus();

    const query = (selector) => shadow.querySelector(selector);
    const reportNode = query(".report");
    const provider = query("[data-setting=aiProvider]");
    const model = query("[data-setting=aiModel]");
    const say = (message) => (query(".status").textContent = message);
    provider.value = saved.aiProvider || "sotuhire";

    const close = () => {
      host.remove();
      opener?.focus();
    };
    const loadModels = async () => {
      model.closest("label").hidden = !["gemini", "openai"].includes(provider.value);
      const { aiModels = {} } = await settings();
      const payload = await backgroundRequest({
        type: "SOTUHIRE_AI_LIST_MODELS",
        provider: provider.value,
        force: false,
      });
      const selected = aiModels[provider.value] || payload.models?.[0] || "";
      const models = [...new Set([selected, ...(payload.models || [])].filter(Boolean))];
      model.replaceChildren(...models.map((name) => new Option(name, name)));
      model.value = selected;
      say(payload.warning ? t(payload.warning) : "");
    };
    const fail = (error) => {
      reportNode.className = "report error";
      reportNode.textContent = t(error.message);
      reportNode.scrollIntoView({ block: "nearest" });
    };
    const showReport = (report) => {
      currentReport = report;
      reportNode.className = "report";
      reportNode.replaceChildren(renderReport(report));
      for (const action of ["copy", "export"]) query(`[data-action=${action}]`).disabled = false;
    };

    const ACTIONS = {
      close,
      analyze: async () => {
        reportNode.className = "report loading";
        reportNode.textContent = t("Lendo README, arquivos e commits públicos…");
        currentProject = await captureProject();
        const payload = await backgroundRequest({
          type: "SOTUHIRE_AI_ANALYZE",
          project: currentProject,
          options: {
            provider: provider.value,
            model: model.value,
            deep: deep.checked,
            locale: i18n.resolveLocale(preferences.locale),
          },
        });
        currentProject = payload.project;
        showReport(payload.report);
      },
      save: async () => {
        currentProject ??= await captureProject();
        say(t("Enviando para o SotuHire…"));
        const saved = await backgroundRequest({
          type: "SOTUHIRE_COMPANION_REQUEST",
          path: "/capture/repo-analysis",
          body: {
            ...currentProject,
            provider_used: "local",
            analysis_result: {
              ...(currentProject.analysis_result || {}),
              extension_ai_report: currentReport,
              use_ai: provider.value === "sotuhire",
            },
          },
        });
        if (!currentReport) showReport(saved.report);
        say(t("Projeto salvo. Está em Fontes e Captura, para você revisar."));
      },
      copy: async () => {
        await navigator.clipboard.writeText(t(currentReport.summary));
        say(t("Resumo copiado."));
      },
      export: () => {
        const link = element("a", {
          href: URL.createObjectURL(
            new Blob([JSON.stringify(currentReport, null, 2)], { type: "application/json" }),
          ),
          download: `sotuhire-${currentProject.repo || currentProject.owner || "report"}.json`,
        });
        link.click();
        URL.revokeObjectURL(link.href);
      },
      feedback: async ({ rating, decision, unsupportedClaim }) => {
        await backgroundRequest({
          type: "SOTUHIRE_AI_FEEDBACK",
          feedback: {
            run_id: currentReport.run_id,
            task_id: currentReport.task_id || "github_repo_analysis",
            rating,
            decision,
            unsupported_claim: unsupportedClaim === "true",
          },
        });
        query(".feedback").replaceChildren(
          element("p", { textContent: t("Avaliação registrada no seu SotuHire.") }),
        );
      },
    };

    shadow.addEventListener("change", async ({ target }) => {
      const { setting } = target.dataset;
      if (setting === "aiModel") {
        const { aiModels = {} } = await settings();
        await chrome.storage.local.set({
          aiModels: { ...aiModels, [provider.value]: model.value },
        });
        return;
      }
      await chrome.storage.local.set({
        [setting]: target.type === "checkbox" ? target.checked : target.value,
      });
      if (setting === "aiProvider") await loadModels().catch(fail);
    });
    shadow.addEventListener("keydown", (event) => {
      event.stopPropagation(); // GitHub's own one-key shortcuts
      if (event.key === "Escape") close();
    });
    shadow.addEventListener("click", async ({ target }) => {
      const button = target.closest("[data-action]");
      if (!button) return;
      // Not `disabled`: that would drop the keyboard focus, and Escape with it.
      if (button.ariaBusy === "true") return;
      const { action } = button.dataset;
      button.ariaBusy = "true";
      try {
        await ACTIONS[action](button.dataset);
      } catch (error) {
        // An analysis that failed has nothing to show; a report already there stays.
        if (action === "analyze") fail(error);
        else say(t(error.message));
      } finally {
        button.ariaBusy = null;
      }
    });
    await loadModels().catch(fail);
  };

  const injectButton = () => {
    if (!isRepo() && !isProfile()) return;
    const id = isRepo() ? "sotuhire-repo-button" : "sotuhire-profile-button";
    if (document.getElementById(id)) return;
    const button = element("button", { id, type: "button", textContent: "SotuHire Insight" });
    button.setAttribute("data-testid", "sotuhire-github-button");
    button.setAttribute("data-sotuhire-injected", "");
    button.style.cssText =
      'margin-left:8px;padding:5px 12px;border:1px solid #0e4f5c;border-radius:6px;background:#0e4f5c;color:#fff;font:600 13px/1.5 "Segoe UI",system-ui,sans-serif;letter-spacing:normal;vertical-align:middle;cursor:pointer';
    button.addEventListener("click", () => openPanel(button));
    const preferred = document.querySelector(
      "[data-testid='repository-actions'], .file-navigation, .Layout-sidebar h2, main h1",
    );
    const fallback = document.querySelector("main, [role='main'], body");
    (preferred || fallback)?.append(button);
  };

  const refresh = () => {
    if (lastPath !== location.pathname) {
      lastPath = location.pathname;
      document.getElementById("sotuhire-repo-button")?.remove();
      document.getElementById("sotuhire-profile-button")?.remove();
      document.getElementById(ROOT_ID)?.remove();
    }
    injectButton();
  };
  refresh();
  new MutationObserver(refresh).observe(document.documentElement, {
    childList: true,
    subtree: true,
  });
})();

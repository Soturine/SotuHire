import { expect, test } from "@playwright/test";

import { expectToast, navTo } from "./nav";

const coreScreens = [
  { path: "/", heading: /Candidate-se com o que você pode provar/ },
  { path: "/dashboard", heading: "Cockpit de carreira" },
  { path: "/evidence", heading: "Evidências" },
  { path: "/portfolio", heading: "Portfólio" },
  { path: "/approvals", heading: "Aguardando sua aprovação" },
  { path: "/resume", heading: /Curr.culo/ },
  { path: "/application-lab", heading: /Preparar candidatura/ },
  { path: "/resume-studio", heading: /Est.dio de Curr.culo/ },
  { path: "/job", heading: "Vaga" },
  { path: "/match", heading: /Compatibilidade/ },
  { path: "/ats", heading: /ATS/ },
  { path: "/tailor", heading: /Ajuste/ },
  { path: "/github", heading: /GitHub/ },
  { path: "/radar", heading: "Radar de Vagas" },
  { path: "/public-exams", heading: "Editais / Concursos" },
  { path: "/profile", heading: "Perfil" },
  { path: "/tracker", heading: "Candidaturas" },
  { path: "/intelligence", heading: /Intelig.ncia/ },
  { path: "/sources", heading: "Fontes e Captura" },
  { path: "/settings", heading: /Configura..es/ },
  { path: "/privacy", heading: "Privacidade" },
];

test("home and dashboard render without legacy branding", async ({ page }) => {
  await page.goto("/");

  await expect(
    page.getByRole("heading", { name: "Candidate-se com o que você pode provar." }),
  ).toBeVisible();
  // the posting on the landing page is invented, and says so
  await expect(page.getByText("Vaga de exemplo").first()).toBeVisible();
  await expect(page.locator("body")).not.toContainText("Career Compass");
  await expect(page.locator("body")).not.toContainText("Match Engine 2.0");

  await page.goto("/dashboard");
  await expect(page.getByRole("heading", { name: "Cockpit de carreira" })).toBeVisible();
  await expect(page.getByText("Próximos passos")).toBeVisible();
  await expect(page.getByText("Aguardando sua aprovação").first()).toBeVisible();
});

test("core screens open in every configured browser", async ({ page }) => {
  test.setTimeout(90_000);
  for (const screen of coreScreens) {
    await page.goto(screen.path);
    await expect(page.getByRole("heading", { name: screen.heading }).first()).toBeVisible();
    await expect(page.locator("body")).not.toContainText("Career Compass");
    await expect(page.locator("body")).not.toContainText("Match Engine 2.0");
  }
});

test("sidebar navigates across core screens", async ({ page }) => {
  await page.goto("/dashboard");

  const routes = [
    { label: /^Currículos$/, url: /\/resume$/, heading: /Curr.culo/ },
    { label: /^Vagas$/, url: /\/job$/, heading: "Vaga" },
    { label: /Compatibilidade/i, url: /\/match$/, heading: /Compatibilidade/ },
    { label: /Radar/i, url: /\/radar$/, heading: "Radar de Vagas" },
    { label: /Editais \/ Concursos/i, url: /\/public-exams$/, heading: "Editais / Concursos" },
    { label: /^Perfil profissional$/, url: /\/profile$/, heading: "Perfil" },
    { label: /Fontes e Captura/i, url: /\/sources$/, heading: "Fontes e Captura" },
    { label: /Prefer.ncias/i, url: /\/settings$/, heading: /Configura..es/ },
  ];

  for (const route of routes) {
    await navTo(page, route.label);
    await expect(page).toHaveURL(route.url);
    await expect(page.getByRole("heading", { name: route.heading }).first()).toBeVisible();
  }
});

test("profile page imports fictitious text and keeps review before saving", async ({ page }) => {
  await page.goto("/profile");

  await expect(page.getByRole("heading", { name: "Perfil", exact: true })).toBeVisible();
  await page.getByRole("tab", { name: "Identidade e objetivos" }).click();
  // nothing changed yet: saving is not offered
  await expect(page.getByTestId("profile-save")).toBeDisabled();
  await page.getByTestId("profile-name").fill("Pessoa Ficticia E2E");
  await expect(page.getByText("Alterações ainda não salvas.")).toBeVisible();
  await page.getByTestId("profile-save").click();
  await expect(page.getByText(/Perfil atualizado|Modo Demo/i).first()).toBeVisible();

  await page.getByRole("button", { name: "Adicionar fato" }).first().click();
  const dialog = page.getByRole("dialog", { name: "Adicionar um fato ao Perfil" });
  // a fact without a title is refused inline, not sent
  await dialog.getByTestId("profile-add-item").click();
  await expect(dialog.getByText("Dê um título ao fato.")).toBeVisible();
  await page.getByTestId("profile-item-title").fill("NR10");
  await page
    .getByTestId("profile-item-evidence")
    .fill("Certificado ficticio informado pelo usuario.");
  await page.getByTestId("profile-add-item").click();
  await expect(page.getByText(/Item adicionado|Modo Demo/i).first()).toBeVisible();
  await expect(dialog).toHaveCount(0);

  await page.getByRole("tab", { name: "Importar" }).click();
  await page
    .getByTestId("profile-import-textarea")
    .fill("Sou estudante de engenharia com CREA e experiencia em obra.");
  await page.getByTestId("profile-import-text").click();
  await expect(page.getByTestId("profile-draft-items")).toBeVisible();
  await expect(page.getByTestId("profile-draft-items")).toContainText(
    /Revisar|Adicionar ao perfil/,
  );
  await page.getByRole("button", { name: "Adicionar ao perfil" }).first().click();
  await expect(page.getByText(/Item adicionado|Modo Demo/i).first()).toBeVisible();
  await page.getByRole("tab", { name: /Fatos e evidências/ }).click();
  await expect(page.getByTestId("profile-items")).toContainText(/NR10|Engenharia|Registro/);
});

test("profile page extracts Lattes candidates and confirms selected items", async ({ page }) => {
  await page.goto("/profile?tab=import");

  await expect(page.getByTestId("profile-lattes-section")).toBeVisible();
  await expect(page.getByTestId("profile-lattes-review-warning")).toBeVisible();
  await page
    .getByTestId("profile-lattes-textarea")
    .fill(
      "Formação acadêmica/titulação\nMestrado em Geofísica.\nArtigos completos publicados em periódicos\nArtigo fictício com DOI 10.1234/demo.\nProjetos de pesquisa\nProjeto PIBIC com Python.",
    );
  await page.getByTestId("profile-lattes-extract").click();
  await expect(page.getByTestId("profile-lattes-candidates")).toBeVisible();
  await expect(page.getByTestId("profile-lattes-candidates")).toContainText(/Revisar|Lattes/);
  await page.getByTestId("profile-lattes-add-selected").click();
  await expect(page.getByText(/acadêmicos adicionados|Modo Demo/i).first()).toBeVisible();
});

test("analysis demo buttons show results", async ({ page }) => {
  // Six full page loads: 12 s alone in Firefox, up to 30 s beside other workers.
  test.setTimeout(90_000);
  const demos = [
    { path: "/resume", result: /Perfil extra.do|Pessoa Fict/ },
    { path: "/job", result: /Vaga estruturada|Desenvolvedor Backend/ },
    { path: "/match", result: /Requisitos atendidos|Assistente de a..o para compatibilidade/ },
    { path: "/ats", result: /requisitos obrigatórios visíveis no currículo/ },
    { path: "/tailor", result: /Bullets seguros|Assistente de a..o para ajuste/ },
    { path: "/github", result: /fictitious-api-lab|Assistente de a..o para GitHub/ },
  ];

  for (const demo of demos) {
    await page.goto(demo.path);
    await page
      .getByRole("button", { name: /Rodar demo/i })
      .first()
      .click();
    await expect(page.locator("body")).toContainText(demo.result);
    await expect(
      page.getByText(/Análise local|Análise com IA|Fallback local/i).first(),
    ).toBeVisible();
  }
});

test("settings AI flow uses backend status shape and never stores secrets in browser storage", async ({
  page,
}) => {
  const fakeKey = "test-playwright-provider-secret";
  await page.goto("/settings#ia");

  await expect(page.getByTestId("ai-preset-local_safe")).toBeVisible();
  await expect(page.getByTestId("ai-preset-basic")).toBeVisible();
  await expect(page.getByTestId("ai-provider-openai")).toBeVisible();
  await expect(page.getByTestId("ai-key-link-gemini")).toBeVisible();
  await expect(page.getByTestId("ai-key-link-openai")).toBeVisible();
  await expect(page.getByText(/Provider atual: Local/i).first()).toBeVisible();
  const keyInput = page.getByTestId("ai-api-key-input");
  await expect(async () => {
    await page.getByTestId("ai-provider-gemini").click();
    await expect(page.getByTestId("ai-model-select")).toBeEnabled({ timeout: 1_000 });
    await expect(keyInput).toBeEnabled({ timeout: 1_000 });
    await keyInput.fill(fakeKey, { timeout: 1_000 });
  }).toPass({ timeout: 10_000 });
  await page.getByRole("button", { name: /Testar conex/i }).click();
  await expect(page.getByText(/Provider configurado com sucesso/i).first()).toBeVisible();
  await page.getByRole("button", { name: /Salvar no backend local/i }).click();
  await expect(keyInput).toHaveValue("");
  await page.getByRole("button", { name: /Remover chave/i }).click();

  const storage = await page.evaluate(() => ({
    local: JSON.stringify(localStorage),
    session: JSON.stringify(sessionStorage),
  }));
  expect(storage.local).not.toContain(fakeKey);
  expect(storage.session).not.toContain(fakeKey);
});

test("Claude can be chosen as provider with Haiku 5.5 as the default model and a backend-only key", async ({
  page,
}) => {
  const fakeKey = "test-playwright-anthropic-secret";
  await page.goto("/settings#ia");

  await expect(page.getByTestId("ai-key-link-anthropic")).toHaveAttribute(
    "href",
    "https://platform.claude.com/settings/keys",
  );
  const keyInput = page.getByTestId("ai-api-key-input");
  await expect(async () => {
    await page.getByTestId("ai-provider-anthropic").click();
    await expect(page.getByTestId("ai-model-select")).toHaveValue("claude-haiku-5-5", {
      timeout: 1_000,
    });
    await expect(keyInput).toBeEnabled({ timeout: 1_000 });
  }).toPass({ timeout: 10_000 });
  // A background refetch (window refocus) must not revert an unsaved choice: it used to put the
  // provider back to "local" and disable the key field while the person was typing.
  await page.evaluate(() => document.dispatchEvent(new Event("visibilitychange")));
  await page.waitForTimeout(500);
  await expect(page.getByTestId("ai-model-select")).toHaveValue("claude-haiku-5-5");
  await expect(keyInput).toBeEnabled();
  await keyInput.fill(fakeKey);
  await page.getByRole("button", { name: /Salvar no backend local/i }).click();
  await expect(keyInput).toHaveValue("");

  const storage = await page.evaluate(() => JSON.stringify({ ...localStorage, ...sessionStorage }));
  expect(storage).not.toContain(fakeKey);
});

test("demo personas stay coherent and can be restored without touching real data", async ({
  page,
}) => {
  await page.goto("/settings");
  const persona = page.getByTestId("demo-persona-select");
  await expect(persona.locator("option")).toHaveCount(7);
  await Promise.all([page.waitForNavigation(), persona.selectOption("nursing")]);
  await expect(page.getByRole("heading", { name: /Configura..es/ }).first()).toBeVisible();

  await page.goto("/profile");
  await expect(page.getByText("COREN ativo — exemplo fictício")).toBeVisible();
  await page.getByRole("tab", { name: "Identidade e objetivos" }).click();
  await expect(page.getByLabel("Headline")).toHaveValue(
    "Enfermeira assistencial com COREN confirmado",
  );

  await page.goto("/settings");
  await Promise.all([page.waitForNavigation(), page.getByTestId("restore-demo-data").click()]);
  await expect(page.getByRole("heading", { name: /Configura..es/ }).first()).toBeVisible();
  await page.goto("/profile?tab=identity");
  await expect(page.getByLabel("Headline")).toHaveValue(
    "Estudante de engenharia com projetos acadêmicos",
  );
});

test("sources page handles local extension offline and fake capture imports", async ({ page }) => {
  await page.goto("/settings");
  await page.getByRole("button", { name: "API Real" }).click();
  await navTo(page, /Fontes e Captura/i);
  await expect(
    page.getByText(/Companion offline|Companion conectado|API Real sem oportunidades/i).first(),
  ).toBeVisible();

  await navTo(page, /^Preferências$/);
  await page.getByRole("button", { name: "Demo" }).click();
  await navTo(page, /Fontes e Captura/i);
  await page.getByRole("tab", { name: /Extensão/ }).click();
  await expect(page.getByTestId("extension-capture-row").first()).toBeVisible();
  await page.getByTestId("import-capture-job").first().click();
  await expect(page.getByText(/Captura enviada|Modo Demo/i).first()).toBeVisible();
  await page.getByTestId("import-capture-tracker").first().click();
  await expect(page.getByText(/Candidaturas|tracker/i).first()).toBeVisible();
  await page.getByTestId("import-capture-github").first().click();
  await expect(page.getByText(/GitHub Analysis|Analise de GitHub/i).first()).toBeVisible();
  await page.getByTestId("ignore-capture-local").first().click();
  await expect(page.getByTestId("extension-capture-row")).toHaveCount(2);
  await expect(page.getByTestId("import-capture-public-exam")).toBeVisible();
  await page.getByTestId("import-capture-public-exam").click();
  await expect(page).toHaveURL(/\/public-exams\?capture_id=/);
  await expect(page.getByTestId("public-exams-page")).toBeVisible();
  await expect(page.getByTestId("public-exams-role-summary")).toContainText(/Analista|Engenheiro/);
});

test("sources inbox imports fake text csv json and connects to tracker", async ({ page }) => {
  await page.goto("/sources");

  await expect(page.getByText("Caixa de Entrada de Oportunidades")).toBeVisible();
  await expect(page.getByTestId("demo-data-badge")).toContainText("Dados de demonstração");
  await expect(page.getByTestId("source-inbox-row").first()).toBeVisible();
  await page.getByTestId("source-import-text").click();
  await expect(page.getByText(/importação concluida|Modo Demo/i).first()).toBeVisible();
  await page.getByTestId("source-import-csv").click();
  await expect(page.getByText(/CSV|duplicado/i).first()).toBeVisible();
  await page.getByTestId("source-import-json").click();
  await expect(page.getByText(/JSON|importação/i).first()).toBeVisible();
  await page.getByTestId("source-run-dedupe").click();
  await expect(page.getByText(/possiveis duplicatas|duplicata/i).first()).toBeVisible();
  await page.getByTestId("source-import-to-job").first().click();
  await expect(page.getByText(/Item enviado para Vaga|Modo Demo/i).first()).toBeVisible();
  await page.getByTestId("source-save-tracker").first().click();
  await expect(page.getByText(/Candidaturas|tracker|Modo Demo/i).first()).toBeVisible();
  await page.getByTestId("source-archive-item").first().click();
  await expect(page.getByText(/Item atualizado|Modo Demo/i).first()).toBeVisible();

  await page.goto("/tracker");
  await expect(page.getByRole("heading", { name: "Candidaturas" })).toBeVisible();
  await expect(page.locator("body")).toContainText(/Fonte|Origem|CSV|Manual|Demo/);
});

test("job radar creates wishlist/source, runs demo and saves results", async ({ page }) => {
  await page.goto("/radar");

  await expect(page.getByRole("heading", { name: "Radar de Vagas" })).toBeVisible();
  await expect(page.getByText("Dados de exemplo").first()).toBeVisible();
  await expect(page.getByTestId("radar-summary")).toBeVisible();
  const tab = (name: RegExp) => page.getByRole("tab", { name }).click();
  await tab(/O que você procura/);
  await expect(page.getByTestId("radar-wishlist-ai-text")).toBeVisible();
  await expect(page.getByTestId("radar-profile-context-badge")).toContainText(
    "Contexto do perfil aplicado",
  );
  await page
    .getByTestId("radar-wishlist-ai-text")
    .fill(
      "Sou estudante de engenharia e busco estágio em operações ou qualidade com Excel. Prefiro remoto e não quero PJ.",
    );
  await page.getByTestId("radar-generate-wishlist-draft").click();
  await expect(page.getByTestId("radar-draft-mode-badge")).toBeVisible();
  await expect(
    page.getByText(/rascunho de wishlist gerado|Wishlist sugerida/i).first(),
  ).toBeVisible();
  // one-shot: a retrying toHaveCount(0) would wait for a toast to fade and pass
  expect(await page.getByText(/wishlist criada/i).count()).toBe(0);
  await page.getByLabel("Nome").first().fill("Wishlist revisada E2E");
  await page.getByTestId("radar-create-wishlist").click();
  await expectToast(page, /wishlist criada/i);
  await tab(/Fontes/);
  await page.getByTestId("radar-create-source").click();
  await expectToast(page, /fonte criada/i);
  await page.getByTestId("radar-run-now").first().click();
  await tab(/Vagas encontradas/);
  await expect(page.getByTestId("radar-result-card").first()).toBeVisible();
  await expectToast(page, /Nova vaga|Radar concluído/i);
  await page.getByTestId("radar-save-inbox").first().click();
  await expect(page.getByText(/Caixa de Entrada|salvo/i).first()).toBeVisible();
  await page.getByTestId("radar-save-tracker").first().click();
  await expect(page.getByText(/Candidaturas|salvo/i).first()).toBeVisible();
  await page.getByTestId("radar-mark-alert-read").first().click();
  await expectToast(page, /alerta atualizado/i);
  await tab(/Agenda e avisos/);
  await expect(page.getByTestId("radar-schedules-panel")).toBeVisible();
  await page.getByTestId("radar-create-schedule").click();
  await expectToast(page, /agendamento criado/i);
  await page.getByTestId("radar-schedule-run-now").first().click();
  await expectToast(page, /agendamento executado/i);
  await page.getByTestId("radar-schedule-toggle").first().click();
  await expectToast(page, /agendamento (atualizado|pausado)/i);
  await expect(page.getByTestId("notifications-panel")).toBeVisible();
  await page.getByTestId("notification-mark-read").first().click();
  await expectToast(page, /notificação atualizada/i);
  const storage = await page.evaluate(() => ({
    local: JSON.stringify(localStorage),
    session: JSON.stringify(sessionStorage),
  }));
  expect(storage.local + storage.session).not.toMatch(/AIza|api_key|secret/i);
});

test("public exams flow analyzes edital, compares profile and creates study plan", async ({
  page,
}) => {
  await page.goto("/public-exams");

  await expect(page.getByRole("heading", { name: "Editais / Concursos" })).toBeVisible();
  await expect(page.getByTestId("public-exams-official-warning")).toContainText(
    "edital oficial sempre prevalece",
  );
  await page.getByTestId("public-exams-textarea").fill(`
Edital nº 01/2026 - Concurso Público Prefeitura Exemplo
Órgão: Prefeitura Municipal de Exemplo
Banca organizadora: Instituto Exemplo
Cargo: Engenheiro Civil
Salário: R$ 6.200,00
Taxa de inscrição: R$ 120,00
Inscrições: 01/08/2026 a 20/08/2026
Prova objetiva: 13/09/2026
Requisitos: graduação concluída em Engenharia Civil e registro ativo no CREA.
Documentos: identidade, CPF, diploma e registro profissional.
Conteúdo programático: Língua Portuguesa; Conhecimentos Específicos: obras públicas.
`);
  await page.getByTestId("public-exams-analyze").click();
  await expect(page.getByTestId("public-exams-role-summary")).toContainText("Engenheiro Civil");
  await expect(page.getByTestId("public-exams-requirements")).toContainText(/CREA|Graduação/);
  await expect(page.getByTestId("public-exams-warnings")).toContainText(/edital oficial/i);
  await page.getByTestId("public-exams-save").click();
  await expect(page.getByText(/Edital salvo|Modo Demo/i).first()).toBeVisible();
  await page.getByTestId("public-exams-compare").click();
  await expect(page.getByTestId("public-exams-fit-score")).toContainText("Exam Fit Score");
  await expect(page.getByTestId("public-exams-checklist")).toContainText(
    /Ausente|Incerto|Atendido/,
  );
  await page.getByTestId("public-exams-generate-study-plan").click();
  await expect(page.getByTestId("public-exams-study-plan")).toContainText(
    /Tópicos prioritários|Blocos sugeridos/,
  );
  await expect(page.getByRole("button", { name: /inscrever|inscrição automática/i })).toHaveCount(
    0,
  );
});

test("sources supports browser CSV/JSON upload preview, duplicate merge, export and source directory", async ({
  page,
}) => {
  await page.goto("/sources");

  await page.getByTestId("source-upload-csv-input").setInputFiles({
    name: "vagas-fictícias.csv",
    mimeType: "text/csv",
    buffer: Buffer.from(
      'cargo,empresa,link,local,descricao,fonte,status,observacoes\nAnalista de Dados,Empresa Exemplo,https://example.com/jobs/123,Remoto,"Python e SQL",CSV Manual,nova,"vaga fictícia"',
    ),
  });
  await expect(page.getByTestId("source-file-preview")).toContainText("Confira antes de importar");
  await page.getByTestId("source-upload-confirm").click();
  await expect(page.getByTestId("source-file-preview")).toBeHidden();
  await expect(page.getByText(/CSV importado|Modo Demo/i).first()).toBeVisible();

  await page.getByTestId("source-upload-json-input").setInputFiles({
    name: "vagas-fictícias.json",
    mimeType: "application/json",
    buffer: Buffer.from(
      JSON.stringify([
        {
          cargo: "Desenvolvedor Backend",
          empresa: "Tech Exemplo",
          link: "https://example.com/jobs/456",
          local: "Hibrido",
          descricao: "APIs, testes e bancos de dados.",
          fonte: "JSON Manual",
        },
      ]),
    ),
  });
  await expect(page.getByTestId("source-file-preview")).toContainText("JSON");
  await page.getByTestId("source-upload-confirm").click();
  await expect(page.getByTestId("source-file-preview")).toBeHidden();
  await expect(page.getByText(/JSON importado|Modo Demo/i).first()).toBeVisible();

  await page.getByTestId("source-upload-csv-input").setInputFiles({
    name: "arquivo-invalido.txt",
    mimeType: "text/plain",
    buffer: Buffer.from("nao e csv"),
  });
  await expect(page.getByTestId("source-upload-error")).toContainText("Formato inválido");
  await page.getByTestId("source-upload-cancel").click();

  await expect(page.getByTestId("source-duplicate-panel").first()).toBeVisible();
  await page.getByTestId("source-merge-duplicate").first().click();
  await expect(page.getByText(/mesclada|histórico preservado|Modo Demo/i).first()).toBeVisible();

  await page.getByTestId("source-select-item").first().check();
  await page.getByTestId("source-export-selected").click();
  await expect(page.getByText(/Exportação concluída|Modo Demo/i).first()).toBeVisible();

  await page.getByRole("tab", { name: "Tipos de fonte" }).click();
  await expect(page.getByTestId("source-directory-panel")).toBeVisible();
  await page.getByTestId("source-directory-search").fill("RSS");
  await expect(page.getByTestId("source-directory-panel")).toContainText("Feeds RSS públicos");
});

test("API Real empty states do not silently show demo opportunity data", async ({ page }) => {
  await page.route("**/api/v1/sources/imports", async (route) => {
    await route.fulfill({
      contentType: "application/json",
      body: JSON.stringify({
        ok: true,
        data: { items: [], batches: [] },
        warnings: [],
        request_id: "e2e",
      }),
    });
  });
  await page.route("**/api/v1/sources/stats", async (route) => {
    await route.fulfill({
      contentType: "application/json",
      body: JSON.stringify({
        ok: true,
        data: {
          total: 0,
          duplicates: 0,
          errors: 0,
          saved_to_tracker: 0,
          by_status: {},
          by_origin: {},
        },
        warnings: [],
        request_id: "e2e",
      }),
    });
  });
  await page.route("**/api/v1/sources/directory**", async (route) => {
    await route.fulfill({
      contentType: "application/json",
      body: JSON.stringify({
        ok: true,
        data: { sources: [], query: "", warnings: [] },
        warnings: [],
        request_id: "e2e",
      }),
    });
  });
  await page.route("**/api/v1/tracker/jobs", async (route) => {
    await route.fulfill({
      contentType: "application/json",
      body: JSON.stringify({ ok: true, data: { jobs: [] }, warnings: [], request_id: "e2e" }),
    });
  });

  await page.goto("/settings");
  await page.getByRole("button", { name: "API Real" }).click();
  await navTo(page, /Fontes e Captura/i);
  await expect(page.getByTestId("source-real-empty")).toContainText("API Real sem oportunidades");
  await expect(page.locator("#opportunity-inbox")).not.toContainText("Empresa Exemplo");

  await navTo(page, /Tracker/i);
  await expect(page.getByText("Nenhuma candidatura ainda")).toBeVisible();
  await expect(page.locator("body")).not.toContainText("Empresa Demo");
});

test("API Real radar empty state does not show demo radar results silently", async ({ page }) => {
  await page.route("**/api/v1/radar/wishlists", async (route) => {
    await route.fulfill({
      contentType: "application/json",
      body: JSON.stringify({ ok: true, data: { wishlists: [] }, warnings: [], request_id: "e2e" }),
    });
  });
  await page.route("**/api/v1/radar/sources", async (route) => {
    await route.fulfill({
      contentType: "application/json",
      body: JSON.stringify({
        ok: true,
        data: { sources: [], adapters: [] },
        warnings: [],
        request_id: "e2e",
      }),
    });
  });
  await page.route("**/api/v1/radar/results", async (route) => {
    await route.fulfill({
      contentType: "application/json",
      body: JSON.stringify({ ok: true, data: { results: [] }, warnings: [], request_id: "e2e" }),
    });
  });
  await page.route("**/api/v1/radar/alerts", async (route) => {
    await route.fulfill({
      contentType: "application/json",
      body: JSON.stringify({ ok: true, data: { alerts: [] }, warnings: [], request_id: "e2e" }),
    });
  });
  await page.route("**/api/v1/radar/runs", async (route) => {
    await route.fulfill({
      contentType: "application/json",
      body: JSON.stringify({ ok: true, data: { runs: [] }, warnings: [], request_id: "e2e" }),
    });
  });
  await page.route("**/api/v1/radar/schedules", async (route) => {
    await route.fulfill({
      contentType: "application/json",
      body: JSON.stringify({ ok: true, data: { schedules: [] }, warnings: [], request_id: "e2e" }),
    });
  });
  await page.route("**/api/v1/radar/scheduled-runs", async (route) => {
    await route.fulfill({
      contentType: "application/json",
      body: JSON.stringify({
        ok: true,
        data: { scheduled_runs: [] },
        warnings: [],
        request_id: "e2e",
      }),
    });
  });
  await page.route("**/api/v1/radar/scheduler/status", async (route) => {
    await route.fulfill({
      contentType: "application/json",
      body: JSON.stringify({
        ok: true,
        data: {
          running: false,
          enabled_schedules: 0,
          total_schedules: 0,
          next_run_at: null,
          due_schedules: 0,
        },
        warnings: [],
        request_id: "e2e",
      }),
    });
  });
  await page.route("**/api/v1/notifications", async (route) => {
    await route.fulfill({
      contentType: "application/json",
      body: JSON.stringify({
        ok: true,
        data: { notifications: [], unread_count: 0 },
        warnings: [],
        request_id: "e2e",
      }),
    });
  });
  await page.route("**/api/v1/radar/stats", async (route) => {
    await route.fulfill({
      contentType: "application/json",
      body: JSON.stringify({
        ok: true,
        data: {
          active_sources: 0,
          total_sources: 0,
          total_results: 0,
          new_results: 0,
          matched_results: 0,
          unread_alerts: 0,
          duplicates: 0,
          source_errors: 0,
        },
        warnings: [],
        request_id: "e2e",
      }),
    });
  });

  await page.goto("/settings");
  await page.getByRole("button", { name: "API Real" }).click();
  await navTo(page, /Radar/i);
  await expect(page.getByTestId("radar-real-empty")).toContainText("API Real sem Radar");
  await expect(page.locator("body")).not.toContainText("Empresa Exemplo");
  await expect(page.locator("body")).not.toContainText("Desenvolvedor Backend Python");
});

test("public UI does not contain common mojibake sequences", async ({ page }) => {
  test.slow(); // opens every core screen in turn
  const mojibakePattern =
    /\u00c3[\u0080-\u00bf\u0160\u0161\u2018-\u201d\u2020-\u2022]|\u00c2|\u00e2\u20ac/;

  for (const screen of coreScreens) {
    await page.goto(screen.path);
    // Wait for the lazy route to finish rendering before starting the next
    // navigation. WebKit can otherwise let a pending SPA transition from the
    // previous screen interrupt the following page.goto call.
    await expect(page.getByRole("heading", { name: screen.heading }).first()).toBeVisible();
    const bodyText = await page.locator("body").innerText();
    expect(bodyText, `${screen.path} should render valid UTF-8 copy`).not.toMatch(mojibakePattern);
  }
});

test("kanban creates and moves a fake application", async ({ page }) => {
  // both columns on screen: Playwright scrolls to the target mid-drag, which cancels an HTML5
  // drop (a person gets the browser's edge auto-scroll, and the status select as an alternative)
  await page.setViewportSize({ width: 1440, height: 1600 });
  await page.goto("/tracker");
  // Created right away, while the first list request may still be in flight (SH-NEW-041: that
  // answer used to replace the cache without the new application).
  await page.getByTestId("new-application-button").first().click();
  const dialog = page.getByTestId("create-application-dialog");
  await expect(dialog).toBeVisible();
  await dialog.getByPlaceholder("Cargo").fill("Backend Python E2E");
  await dialog.getByPlaceholder("Empresa").fill("Empresa Ficticia E2E");
  await dialog.getByPlaceholder("Origem").fill("Manual E2E");
  await dialog.getByPlaceholder("Notas").fill("Nota fictícia criada pelo smoke test.");
  await page.getByTestId("create-application-submit").click();
  await expect(page.getByTestId("create-application-dialog")).toBeHidden();

  // the created card, not whichever card the board shows first
  const newCard = page.getByTestId("kanban-card").filter({ hasText: "Backend Python E2E" });
  await expect(newCard).toHaveCount(1);
  // grab the card by its title row: its centre is the status <select>, which takes the press
  await newCard.dragTo(page.getByTestId("kanban-column-interview"), {
    sourcePosition: { x: 24, y: 14 },
  });
  await expect(page.getByTestId("kanban-column-interview")).toContainText("Backend Python E2E");
  // only the dragged application moved: the sample cards keep their columns
  await expect(page.getByTestId("kanban-column-interview").getByTestId("kanban-card")).toHaveCount(
    2,
  );
  await page.getByRole("button", { name: /Lista/i }).click();
  await page.getByTestId("application-status-select").first().selectOption("interview");
  await expect(page.locator("body")).toContainText(/Atualizada|Última análise|Sem análise/);
});

test("responsive layouts avoid page-level horizontal overflow", async ({ page }, testInfo) => {
  test.setTimeout(120_000);
  test.skip(
    testInfo.project.name !== "chromium",
    "Responsive matrix is captured once in Chromium.",
  );
  // each tab is a page of its own for layout purposes
  const tabs = [
    "/radar#busca",
    "/radar#fontes",
    "/radar#agenda",
    "/sources#extensao",
    "/sources#navegador",
    "/sources#diretorio",
    "/settings#ia",
    "/settings#sobre",
    "/evidence#confirmed",
    "/compare",
    "/career",
    "/interviews",
    "/help",
    "/ai-quality",
  ].map((path) => ({ path, heading: /./ }));
  const viewports = [
    { width: 320, height: 640 },
    { width: 390, height: 844 },
    { width: 768, height: 1024 },
    { width: 1024, height: 900 },
    { width: 1440, height: 1000 },
    { width: 1920, height: 1080 },
  ];

  for (const viewport of viewports) {
    await page.setViewportSize(viewport);
    for (const screen of [...coreScreens, ...tabs]) {
      await page.goto(screen.path);
      // Visibility is covered by the cross-browser route smoke above. This matrix isolates
      // document width and must not couple its assertion to print-preview media state.
      await expect(page.getByRole("heading", { name: screen.heading }).first()).toBeAttached();
      const overflow = await page.evaluate(
        () => document.documentElement.scrollWidth - window.innerWidth,
      );
      expect.soft(overflow, `${screen.path} at ${viewport.width}px`).toBeLessThanOrEqual(2);
    }
  }
});

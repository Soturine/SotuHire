import { expect, test, type APIResponse, type Page } from "@playwright/test";

/**
 * The person's journey against a real Local API and its SQLite file, over an empty synthetic data
 * dir: see real-api-shell.spec.ts for how to start it. What the screen says is checked again after a
 * reload, so an optimistic update that was never saved fails here. Skipped without the API.
 */
const bootstrap = process.env.REAL_API_BOOTSTRAP || "";

async function open(page: Page, path: string) {
  await page.addInitScript(() => localStorage.setItem("sotuhire.api-mode", "real"));
  await page.goto(`${path}#sotuhire-pairing=${bootstrap}`);
  await expect(page.getByRole("link", { name: /API local conectada/ }).first()).toBeVisible({
    timeout: 15_000,
  });
}

/** The answer to a request the page itself made, with the page's own session. */
const answerOf = (page: Page, path: string) =>
  page.waitForResponse((response) => response.url().endsWith(path) && response.ok());

test.describe("real local API journey", () => {
  test.describe.configure({ mode: "serial" });
  test.skip(!bootstrap, "Set REAL_API_BOOTSTRAP and run scripts/run_api.py.");

  test("a fact is confirmed in Evidence and then counts in the Cockpit", async ({ page }) => {
    await open(page, "/profile");
    await page
      .getByRole("button", { name: /Adicionar (o primeiro )?fato/ })
      .first()
      .click();
    await page.getByRole("dialog").getByLabel("Tipo").selectOption("project");
    await page.getByTestId("profile-item-title").fill("Horta comunitária fictícia");
    await page.getByTestId("profile-item-evidence").fill("Coordenei 12 voluntários (exemplo).");
    await page.getByTestId("profile-add-item").click();
    await expect(page.getByTestId("profile-items")).toContainText("Horta comunitária fictícia");

    // text the person pastes becomes a fact to review, never a confirmed one
    await page.getByRole("tab", { name: "Importar" }).click();
    await page
      .getByTestId("profile-import-textarea")
      .fill("Curso técnico em agroecologia concluído em 2020 no Instituto Fictício.");
    await page.getByTestId("profile-import-text").click();
    await page
      .getByTestId("profile-draft-items")
      .getByRole("button", { name: "Adicionar ao perfil" })
      .first()
      .click();
    await expect(
      page.getByTestId("profile-draft-items").getByText("No Perfil").first(),
    ).toBeVisible();

    await page.goto("/evidence");
    const waiting = page.getByRole("button", { name: /^Confirmar / });
    if (
      await waiting
        .first()
        .isVisible({ timeout: 5_000 })
        .catch(() => false)
    ) {
      const before = await waiting.count();
      await waiting.first().click();
      await expect(waiting).toHaveCount(before - 1);
    }
    await page.goto("/evidence#confirmed");
    await expect(page.getByRole("tabpanel")).toContainText("Horta comunitária fictícia");

    const state = answerOf(page, "/api/v2/career-state");
    await page.goto("/dashboard");
    const data = (await ((await state) as unknown as APIResponse).json()).data;
    expect(data.confirmed_facts).toBeGreaterThanOrEqual(1);
    await expect(page.getByRole("heading", { name: "Próximos passos" })).toBeVisible();
  });

  test("a portfolio project is kept, corrected and removed", async ({ page }) => {
    await open(page, "/portfolio");
    await page.getByRole("button", { name: "Adicionar projeto" }).first().click();
    const dialog = page.getByRole("dialog");
    await dialog.getByLabel("Nome do projeto").fill("Horta comunitária fictícia");
    await dialog.getByLabel("O que você fez").fill("Organizei a escala e o plantio.");
    await dialog.getByRole("checkbox", { name: /Horta/ }).check();
    await dialog.getByRole("button", { name: "Adicionar projeto" }).click();
    await expect(dialog).toHaveCount(0);
    await page.reload();
    await expect(
      page.getByRole("heading", { name: "Horta comunitária fictícia" }).first(),
    ).toBeVisible();

    await page.getByRole("button", { name: /^Editar “Horta/ }).click();
    await expect(dialog.getByRole("checkbox", { name: /Horta/ })).toBeChecked();
    await dialog.getByLabel("Nome do projeto").fill("Horta do bairro fictício");
    await dialog.getByRole("button", { name: "Salvar" }).click();
    await expect(dialog).toHaveCount(0);
    await page.reload();
    const project = page.getByRole("article").filter({ hasText: "Horta do bairro fictício" });
    await expect(project).toContainText("Organizei a escala e o plantio.");
    await expect(project).toContainText("1 evidência(s)");
    await project.getByRole("button", { name: /^Remover/ }).click();
    await page.getByRole("alertdialog").getByRole("button", { name: "Remover" }).click();
    // The open confirmation hides the page from roles, so "no project" is only true when the page says so.
    await expect(page.getByText("Nenhum projeto no portfólio")).toBeVisible();
    await page.reload();
    await expect(page.getByText("Nenhum projeto no portfólio")).toBeVisible();
  });

  test("suggestion → approval → local write → undo, each step in the audit trail", async ({
    page,
  }) => {
    // an overdue task is a reason for the Copilot to suggest something
    await open(page, "/career");
    await page.getByLabel("Tarefa", { exact: true }).fill("Responder recrutadora fictícia");
    await page.getByLabel("Prazo opcional").fill("2026-01-05T09:00");
    await page.getByRole("button", { name: /Adicionar tarefa/ }).click();
    const tasks = page.getByRole("list", { name: "Tarefas" });
    await expect(tasks).toContainText("Responder recrutadora fictícia");

    await page.goto("/dashboard");
    await page.getByRole("button", { name: "Abrir Copilot contextual" }).click();
    const drawer = page.getByRole("dialog");
    const suggestion = drawer
      .getByRole("article")
      .filter({ hasText: "Retomar candidaturas com prazo vencido" });
    await suggestion.getByRole("button", { name: "Criar proposta" }).click();
    await drawer.getByRole("link", { name: "Ver em Aprovações" }).click();

    const card = page
      .getByRole("article")
      .filter({ hasText: "Retomar candidaturas com prazo vencido" });
    await expect(card).toContainText("proposta");
    // approving writes nothing yet
    await card.getByRole("button", { name: "Aprovar" }).click();
    await page.getByRole("button", { name: /^Aprovadas/ }).click();
    await expect(card.getByRole("button", { name: "Executar localmente" })).toBeVisible();
    await page.goto("/career");
    await expect(tasks).toContainText("Responder recrutadora fictícia");
    await expect(tasks).not.toContainText("Retomar candidaturas com prazo vencido");

    await page.goto("/approvals");
    await page.getByRole("button", { name: /^Aprovadas/ }).click();
    await card.getByRole("button", { name: "Executar localmente" }).click();
    await expect(page.getByText("Executada localmente.").first()).toBeVisible();
    await page.goto("/career");
    await expect(tasks).toContainText("Retomar candidaturas com prazo vencido");

    await page.goto("/approvals");
    await page.getByRole("button", { name: /^Encerradas/ }).click();
    await card.getByRole("button", { name: "Desfazer" }).click();
    await expect(page.getByText("Desfeita.").first()).toBeVisible();
    await page.goto("/career");
    await expect(tasks).toContainText("Responder recrutadora fictícia");
    await expect(tasks).not.toContainText("Retomar candidaturas com prazo vencido");

    // finishing the overdue task is what makes the suggestion go away
    await page.getByRole("checkbox", { name: "Concluir Responder recrutadora fictícia" }).click();
    await expect(tasks).toContainText("concluída");
    await page.reload();
    await expect(tasks).toContainText("concluída");
    const state = answerOf(page, "/api/v2/career-state");
    await page.goto("/dashboard");
    expect((await (await state).json()).data.overdue_tasks).toBe(0);
  });

  test("two pasted vacancies are saved and compared by requirement", async ({ page }) => {
    await open(page, "/job");
    for (const [title, needs] of [
      ["Analista Ambiental Fictícia", "Requisitos obrigatórios:\n- Excel avançado\n- Inglês"],
      ["Técnica Agrícola Fictícia", "Requisitos obrigatórios:\n- CNH B\n- Excel avançado"],
    ] as const) {
      await page.goto("/job");
      await page
        .getByPlaceholder("Cole a descrição da vaga…")
        .fill(`Cargo: ${title}\nEmpresa: Cooperativa Fictícia\nLocal: Recife, PE\n${needs}`);
      await page.getByRole("button", { name: "Extrair vaga" }).click();
      await expect(page.getByLabel("Cargo")).toHaveValue(title, { timeout: 15_000 });
      await page.getByRole("button", { name: "Salvar vaga" }).click();
      await expect(page.getByText("Vaga salva. O que fazer agora?")).toBeVisible();
    }
    // from the last vacancy, which arrives already chosen
    await page.getByRole("link", { name: "Comparar com outra vaga" }).click();
    await page.getByRole("checkbox", { name: /Analista Ambiental/ }).check();
    await expect(page.getByRole("checkbox", { name: /Técnica Agrícola/ })).toBeChecked();
    const table = page.getByTestId("job-comparison");
    await expect(table).toContainText("CNH B");
    await expect(table).toContainText(/Excel avançado/i);

    // neither was compared with a resume, so neither has a score, and what both ask is a gap
    await page.goto("/tracker");
    const card = page.getByTestId("kanban-card").filter({ hasText: "Analista Ambiental" });
    await expect(card).toBeVisible();
    await expect(card).not.toContainText("Comp.");
    await page.goto("/intelligence");
    await expect(page.getByRole("heading", { name: "Lacunas que se repetem" })).toBeVisible();
    const gap = page.getByRole("listitem").filter({ hasText: "2 vagas." });
    await expect(gap).toContainText("Excel");
    await expect(page.getByRole("list").filter({ hasText: "CNH B" }).first()).toBeVisible();
  });

  test("a copy of the data is made and downloaded", async ({ page }) => {
    await open(page, "/privacy");
    await page.getByRole("button", { name: "Criar backup" }).click();
    const download = page.waitForEvent("download");
    await page.getByRole("button", { name: "Baixar" }).click();
    const file = await download;
    expect(file.suggestedFilename()).toMatch(/\.zip$/);
    const content = await (await file.createReadStream()).toArray();
    expect(Buffer.concat(content).subarray(0, 2).toString()).toBe("PK");
  });

  test("a feed that cannot be read is reported, not shown as no vacancies", async ({ page }) => {
    await open(page, "/radar");
    await page.getByRole("tab", { name: /Fontes/ }).click();
    await page.getByLabel("Nome da fonte RSS").fill("Feed fictício fora do ar");
    await page.getByLabel("URL do feed público").fill("https://feeds.example.invalid/vagas.xml");
    await page.getByTestId("radar-create-source").click();
    await expect(page.locator("[data-sonner-toast]").first()).toContainText(/fonte .*criada/i);
    await page.getByTestId("radar-run-now").click();
    await expect(page.getByTestId("radar-sources-panel")).toContainText(/erro|falh/i, {
      timeout: 20_000,
    });
    await page.screenshot({
      path: `${process.env.LIVE_DIR ?? test.info().outputDir}/radar.png`,
      fullPage: true,
    });
  });
});

import { expect, test, type Page } from "@playwright/test";

const stage = (page: Page, name: RegExp) =>
  page.getByRole("navigation", { name: "Etapas da preparação" }).getByRole("button", { name });

test("a vacancy becomes a resume, texts and a Tracker card, each change approved", async ({
  page,
}) => {
  test.setTimeout(60_000);
  await page.goto("/application-lab?novo=1&capture_id=capture-demo");
  await expect(page.getByTestId("application-lab-start")).toBeVisible();
  await expect(page.getByText("Vaga recebida da extensão.")).toBeVisible();
  await page.getByRole("button", { name: /Comparar com o meu currículo|Começar de novo/ }).click();

  // one click compares: no empty steps to walk through first
  await expect(page.getByTestId("application-analysis-bundle")).toBeVisible();
  await expect(page).toHaveURL(/sessao=.+#analise$/);
  await page.getByText("Como chegamos aqui").click();
  await expect(page.getByText(/Nenhum número aqui é chance de entrevista/)).toBeVisible();

  await stage(page, /Currículo para a vaga/).click();
  // chosen by content, not position: the list also holds a claim without evidence
  const backed = page
    .getByRole("listitem")
    .filter({ has: page.getByRole("button", { name: "Aceitar", exact: true, disabled: false }) })
    .first();
  await expect(backed).toBeVisible();
  const reason = (await backed.getAttribute("aria-label"))!;
  const change = page.getByRole("listitem", { name: reason, exact: true });
  await change.getByRole("button", { name: "Aceitar", exact: true }).click();
  await expect(change.getByText("Aceita", { exact: true })).toBeVisible();
  await change.getByRole("button", { name: "Desfazer decisão" }).click();
  await change.getByRole("button", { name: "Aceitar", exact: true }).click();
  await expect(change.getByText("Aceita", { exact: true })).toBeVisible();
  await page
    .getByRole("button", { name: /^(Criar currículo|Refazer com as decisões atuais)$/ })
    .click();
  await expect(page.getByRole("button", { name: "Baixar PDF" })).toBeVisible();

  await stage(page, /Textos/).click();
  await page.getByRole("button", { name: /^(Criar rascunhos|Refazer rascunhos)$/ }).click();
  const texts = page.getByTestId("application-kit-review");
  await expect(texts).toBeVisible();
  await texts.getByRole("button", { name: "Aprovar" }).first().click();
  await expect(texts.getByText("Aprovado", { exact: true })).toBeVisible();

  await stage(page, /Tracker/).click();
  await page.getByRole("button", { name: "Salvar no Tracker" }).click();
  await expect(page.getByRole("heading", { name: "Candidatura salva" })).toBeVisible();
  await expect(page.getByRole("link", { name: "Abrir Tracker" })).toBeVisible();
});

test("Resume Studio edits, reorders, previews and exports without changing the master", async ({
  page,
}) => {
  await page.goto("/resume-studio");
  await expect(page.getByTestId("resume-studio")).toBeVisible();
  await expect(page.getByText(/Derivada de/)).toBeVisible();
  const title = page.getByLabel("Nome deste currículo");
  await title.fill("Variante fictícia E2E");
  await page.getByRole("button", { name: "Desfazer" }).click();
  await expect(title).toHaveValue("Analista de Qualidade — Empresa Fictícia Aurora");
  await page.getByRole("button", { name: "Refazer" }).click();
  await expect(title).toHaveValue("Variante fictícia E2E");

  // the document opens with the person, never with the name they gave this file
  await page.getByLabel("Nome e contato").fill("Ana Exemplo\nana@example.com");
  const paper = page.locator(".resume-print-preview").last();
  await expect(paper.getByRole("heading", { level: 2 })).toHaveText("Ana Exemplo");
  await expect(paper).not.toContainText("Variante fictícia E2E");

  await page.getByRole("button", { name: /Mover Competências para cima/ }).click();
  await page.getByRole("button", { name: "Visualizar" }).click();
  await expect(page.getByText("A página como ela sai").last()).toBeVisible();
  await expect(page.getByText(/~1 pág/).last()).toBeVisible();
  await expect(page.locator(".resume-print-preview").last()).toContainText("Qualidade");

  await page.getByRole("button", { name: "Alterações" }).click();
  await expect(page.getByText("Evidência confirmada em destaque.")).toBeVisible();

  const download = page.waitForEvent("download");
  await page.getByRole("button", { name: "JSON Resume" }).click();
  expect((await download).suggestedFilename()).toBe("curriculo-demo.resume.json");
  const pdfDownload = page.waitForEvent("download");
  await page.getByRole("button", { name: "PDF", exact: true }).click();
  expect((await pdfDownload).suggestedFilename()).toBe("curriculo-demo.pdf");
  const docxDownload = page.waitForEvent("download");
  await page.getByRole("button", { name: "DOCX", exact: true }).click();
  expect((await docxDownload).suggestedFilename()).toBe("curriculo-demo.docx");
});

test("new workflow remains usable on mobile and at 200% zoom", async ({ page }) => {
  await page.setViewportSize({ width: 390, height: 844 });
  await page.goto("/application-lab?novo=1");
  await expect(page.getByTestId("application-lab-start")).toBeVisible();
  await page.evaluate(() => {
    document.documentElement.style.zoom = "2";
  });
  await expect(
    page.getByRole("button", { name: /Comparar com o meu currículo|Começar de novo/ }),
  ).toBeVisible();
  await expect(page.locator("body")).not.toHaveCSS("overflow-x", "scroll");

  await page.goto("/resume-studio");
  await expect(page.getByTestId("resume-studio")).toBeVisible();
  await expect(page.getByRole("button", { name: "Visualizar" })).toBeVisible();
});

for (const [width, height] of [
  [390, 844],
  [1100, 800],
  [1440, 900],
]) {
  test(`Resume Studio shows the page once at ${width} px`, async ({ page }) => {
    await page.setViewportSize({ width, height });
    await page.goto("/resume-studio");
    await page.getByRole("button", { name: "Visualizar" }).click();
    const papers = page.locator(".resume-print-preview").filter({ visible: true });
    await expect(papers.first()).toBeVisible();
    await expect(papers).toHaveCount(1);
  });
}

test("captured job opens Application Lab with identifiers, not profile payload", async ({
  page,
}) => {
  await page.goto("/sources#extensao");
  const prepare = page.getByTestId("prepare-capture-application").first();
  await expect(prepare).toBeVisible();
  await prepare.click();

  await expect(page).toHaveURL(/\/application-lab\?/);
  const url = new URL(page.url());
  expect(url.searchParams.get("capture_id")).toBe("demo-capture-1");
  expect(url.searchParams.get("job_snapshot_id")).toBe("job-snapshot-demo");
  expect(url.search).not.toMatch(/profile|resume|visible_text/i);
  await expect(page.getByTestId("application-lab-start")).toBeVisible();

  // The card names the vacancy; the snapshot id is only a technical detail (#59).
  const job = page.getByTestId("lab-job");
  await expect(job.getByText("Analista de Qualidade", { exact: true })).toBeVisible();
  await expect(job.getByText(/Empresa Fictícia Aurora · Recife, PE/)).toBeVisible();
  await expect(job.getByText("job-snapshot-demo")).toBeHidden();
  await job.getByText("Detalhe técnico").click();
  await expect(job.getByText("job-snapshot-demo")).toBeVisible();
});

test("a link to a vacancy that is not saved here says so instead of showing it as chosen", async ({
  page,
}) => {
  await page.goto("/application-lab?novo=1&job_snapshot_id=unknown-snapshot");
  await expect(page.getByText(/não está nos dados locais/)).toBeVisible();
});

test("a resumed preparation keeps its own vacancy, whatever the link says", async ({ page }) => {
  await page.goto("/application-lab?job_snapshot_id=unknown-snapshot");
  await stage(page, /Vaga e currículo/).click();
  await expect(page.getByTestId("lab-job")).toContainText("Analista de Qualidade");
});

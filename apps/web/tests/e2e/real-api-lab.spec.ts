import { expect, test, type Page } from "@playwright/test";
import { readFile } from "node:fs/promises";

/**
 * From a Profile to a saved application, against a real Local API over an empty synthetic data dir:
 * see real-api-shell.spec.ts for how to start it. This is the journey that used to analyse an empty
 * resume and answer "0 of 4 requirements" for everyone. Skipped without the API.
 */
const bootstrap = process.env.REAL_API_BOOTSTRAP || "";

async function open(page: Page, path: string) {
  await page.addInitScript(() => localStorage.setItem("sotuhire.api-mode", "real"));
  await page.goto(`${path}#sotuhire-pairing=${bootstrap}`);
  await expect(page.getByRole("link", { name: /API local conectada/ }).first()).toBeVisible({
    timeout: 15_000,
  });
}

async function addFact(page: Page, type: string, title: string, evidence: string) {
  await page
    .getByRole("button", { name: /Adicionar (o primeiro )?fato/ })
    .first()
    .click();
  await page.getByRole("dialog").getByLabel("Tipo").selectOption(type);
  await page.getByTestId("profile-item-title").fill(title);
  await page.getByTestId("profile-item-evidence").fill(evidence);
  await page.getByTestId("profile-add-item").click();
  await expect(page.getByTestId("profile-items")).toContainText(title);
}

test("a real Profile is compared, tailored, written and saved as one Tracker card", async ({
  page,
}) => {
  test.skip(!bootstrap, "Set REAL_API_BOOTSTRAP and run scripts/run_api.py.");
  test.setTimeout(120_000);

  await open(page, "/profile");
  await addFact(page, "project", "Painel fictício", "Criei painéis em Power BI e consultas SQL.");
  await addFact(page, "skill", "Excel", "Excel avançado em relatórios semanais (exemplo).");

  await page.goto("/resume-studio");
  await page.getByTestId("master-from-profile").click();
  await expect(page.getByTestId("resume-studio")).toBeVisible();
  await page.getByLabel("Nome e contato").fill("Ana Exemplo\nana@example.com\nRecife, PE");
  await page.getByRole("button", { name: "Usar também nos próximos currículos" }).click();
  await expect(page.getByText("já nascem com este contato")).toBeVisible();

  await page.goto("/job");
  await page
    .getByPlaceholder("Cole a descrição da vaga…")
    .fill(
      "Cargo: Analista de Dados Fictícia\nEmpresa: Cooperativa Fictícia\nLocal: Recife, PE\n" +
        "Requisitos obrigatórios:\n- Power BI\n- SQL\n- Inglês avançado",
    );
  await page.getByRole("button", { name: "Extrair vaga" }).click();
  await expect(page.getByLabel("Cargo")).toHaveValue(/Analista de Dados/, { timeout: 15_000 });
  await page.getByRole("button", { name: "Salvar vaga" }).click();
  await expect(page.getByText("Vaga salva. O que fazer agora?")).toBeVisible();

  await page.goto("/application-lab?novo=1");
  await expect(page.getByTestId("application-lab-start")).not.toContainText("sem nome e contato");
  await page.getByTestId("lab-job").getByRole("combobox").selectOption({
    label: "Analista de Dados Fictícia — Cooperativa Fictícia",
  });
  await page.getByRole("button", { name: "Comparar com o meu currículo" }).click();
  const stages = page.getByRole("navigation", { name: "Etapas da preparação" });
  await expect(stages).toContainText("2 de 3 obrigatórios");

  await stages.getByRole("button", { name: /Currículo para a vaga/ }).click();
  await page.getByRole("button", { name: "Criar currículo" }).click();
  const download = page.waitForEvent("download");
  await page.getByRole("button", { name: "Baixar PDF" }).click();
  const pdf = await readFile((await (await download).path())!);
  expect(pdf.subarray(0, 5).toString()).toBe("%PDF-");

  await stages.getByRole("button", { name: /Textos/ }).click();
  await page.getByRole("button", { name: "Criar rascunhos" }).click();
  const texts = page.getByTestId("application-kit-review");
  await expect(texts).toContainText("Power BI");
  await expect(texts).not.toContainText("Currículo Mestre");
  await texts.getByRole("button", { name: "Aprovar" }).first().click();
  await expect(texts.getByText("Aprovado", { exact: true })).toBeVisible();

  await stages.getByRole("button", { name: /Tracker/ }).click();
  await page.getByRole("button", { name: "Salvar no Tracker" }).click();
  await expect(page.getByRole("heading", { name: "Candidatura salva" })).toBeVisible();

  // the address reopens the same preparation, as it was left
  await page.reload();
  await expect(page.getByRole("heading", { name: "Candidatura salva" })).toBeVisible();
  await expect(stages).toContainText("Guardada");
  await page.goto("/tracker");
  await expect(page.getByText("Analista de Dados Fictícia").first()).toBeVisible();
  await expect(page.getByTestId("kanban-card").first()).toContainText("2 de 3 obrigatórios");
  // and the page that adds the cards up says the same
  await page.goto("/intelligence");
  await expect(page.getByText("2 de 3", { exact: true })).toHaveCount(3);
});

import { expect, test } from "@playwright/test";

test("the demo answers three separate questions and says that its answer is always this one", async ({
  page,
}) => {
  await page.goto("/ats");
  await page.getByRole("button", { name: "Rodar demo" }).click();
  const answers = page.getByRole("region", { name: "Resultado da análise" });
  await expect(answers.getByRole("heading")).toHaveText([
    "O arquivo foi lido?",
    "Está bem montado?",
    "Atende a esta vaga?",
  ]);
  await expect(answers).toContainText("Sem arquivo");
  await expect(page.getByText("Só no Perfil", { exact: true })).toBeVisible();

  await expect(page.getByTestId("ats-sample")).toContainText("Ele é sempre este");
  // This is the installed app: what is missing is the connection, not the installation.
  await expect(page.getByTestId("ats-sample")).toContainText("conecte a API local");
  await page.getByLabel("Descrição da vaga").fill("Outra vaga");
  await expect(page.getByText(/Analise de novo para atualizar/)).toHaveCount(0);
});

test("the demo never presents sample text as a reading of the person's file", async ({ page }) => {
  await page.goto("/ats");
  await page
    .locator('input[type="file"]')
    .setInputFiles({ name: "meu.pdf", mimeType: "application/pdf", buffer: Buffer.from("%PDF-") });
  await expect(page.getByTestId("readability-report")).toContainText("não foi enviado nem lido");
  await expect(page.getByText("Seu arquivo", { exact: true })).toHaveCount(0);
  await expect(page.getByText("meu.pdf")).toHaveCount(0);
});

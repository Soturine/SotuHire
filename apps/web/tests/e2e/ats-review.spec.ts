import { expect, test } from "@playwright/test";

test("the demo answers three separate questions and warns when the text changes", async ({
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

  const stale = page.getByText(/mudou o texto depois desta análise/);
  await expect(stale).toHaveCount(0);
  await page.getByLabel("Descrição da vaga").fill("Outra vaga");
  await expect(stale).toBeVisible();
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

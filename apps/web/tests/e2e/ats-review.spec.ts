import { expect, test } from "@playwright/test";

const RESUME = `Ana Fictícia
ana@example.com | (11) 90000-0000
Experiência
Enfermeira, Hospital Aurora, 2020 - 2024
- Coordenei protocolos de segurança do paciente
- Não tenho experiência com UTI neonatal
Formação
Graduação em Enfermagem, 2019`;
const JOB = `Sobre nós
Somos um hospital inovador.
Requisitos
- Graduação em Enfermagem
- Experiência com UTI neonatal
- Boa comunicação`;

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

test("a real file and vacancy go through the real local API", async ({ page }) => {
  const bootstrap = process.env.REAL_API_BOOTSTRAP;
  test.skip(!bootstrap, "Set REAL_API_BOOTSTRAP and run scripts/run_api.py.");
  await page.addInitScript(() => localStorage.setItem("sotuhire.api-mode", "real"));
  await page.goto(`/ats#sotuhire-pairing=${bootstrap}`);
  await page
    .locator('input[type="file"]')
    .setInputFiles({ name: "cv.txt", mimeType: "text/plain", buffer: Buffer.from(RESUME) });
  await expect(page.getByLabel("Texto do currículo")).toHaveValue(RESUME, { timeout: 15_000 });
  await page.getByLabel("Descrição da vaga").fill(JOB);
  await page.getByRole("button", { name: "Analisar currículo" }).click();
  await expect(page.getByText("1 de 2", { exact: true })).toBeVisible({ timeout: 15_000 });
  await expect(page.getByText(/O próprio currículo diz que não/)).toBeVisible();
  await expect(page.getByText("Confirme você", { exact: true })).toBeVisible();
  await expect(page.getByText(/inovador/i)).toHaveCount(1); // only in the pasted ad
});

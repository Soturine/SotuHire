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

  const stale = page.getByText(/mudou o texto depois desta análise/);
  await expect(stale).toHaveCount(0);
  await expect(page.getByTestId("ats-sample")).toHaveCount(0);
  await page.getByLabel("Descrição da vaga").fill("Outra vaga");
  await expect(stale).toBeVisible();
});

import { expect, test } from "@playwright/test";

test("v2 journey keeps every write behind individual approval", async ({ page }) => {
  await page.goto("/dashboard");
  await expect(page.getByRole("heading", { name: "Cockpit de carreira" })).toBeVisible();
  await page.getByRole("button", { name: /Abrir Copilot contextual/i }).click();
  await expect(page.getByText("Copilot sob sua aprovação")).toBeVisible();
  await page.getByRole("button", { name: "Criar proposta" }).first().click();
  await page.keyboard.press("Escape");

  await page.goto("/approvals");
  await expect(page.getByText(/Não existe Aprovar tudo/)).toBeVisible();
  // approving changes nothing; running does: the preview compares today with after running
  await expect(page.getByRole("columnheader", { name: "Hoje" }).first()).toBeVisible();
  await expect(
    page.getByRole("columnheader", { name: "Depois de executar" }).first(),
  ).toBeVisible();
  // after the queue rendered (the sentence above is static and shows before any data)
  await expect(page.getByRole("button", { name: /Aprovar tudo/i })).toHaveCount(0);
});

test("evidence review, portfolio and command palette are keyboard reachable", async ({ page }) => {
  await page.goto("/evidence");
  await expect(page.getByRole("heading", { name: "Caixa de evidências" })).toBeVisible();
  await expect(page.getByRole("button", { name: "Confirmar" })).toBeVisible();
  await page.getByRole("button", { name: "Confirmar" }).click();

  await page.goto("/portfolio");
  await expect(page.getByRole("heading", { name: "Portfólio" })).toBeVisible();
  await expect(page.getByText("Projeto Aurora").first()).toBeVisible();

  await page.keyboard.press("Control+K");
  const search = page.getByPlaceholder("Buscar telas, fatos, vagas, evidências…");
  await expect(search).toBeFocused();
  await search.fill("Aurora");
  await expect(page.getByText("Projeto Aurora").last()).toBeVisible();
  await page.keyboard.press("Escape");
});

test("v2 mobile cockpit and Copilot have no page overflow", async ({ page }) => {
  await page.setViewportSize({ width: 360, height: 800 });
  const routes = [
    ["/dashboard", "Cockpit de carreira"],
    ["/evidence", "Caixa de evidências"],
    ["/portfolio", "Portfólio"],
    ["/approvals", "Aguardando sua aprovação"],
  ] as const;
  for (const [path, heading] of routes) {
    await page.goto(path);
    await expect(page.getByRole("heading", { name: heading }).first()).toBeVisible();
    const overflow = await page.evaluate(() => document.documentElement.scrollWidth - innerWidth);
    expect(overflow).toBeLessThanOrEqual(2);
  }
});

test("the Copilot turns a goal into steps and opens the right screen", async ({ page }) => {
  await page.goto("/dashboard");
  await page.getByRole("button", { name: "Abrir Copilot contextual" }).click();
  await page.getByLabel("O que você quer fazer agora?").fill("Preparar entrevista");
  await page.getByRole("button", { name: "Montar plano" }).click();
  const plan = page.getByTestId("copilot-plan");
  await expect(plan).toContainText("Entendi: preparar entrevista");
  await plan.getByRole("link", { name: /Reler a vaga/ }).click();
  await expect(page).toHaveURL(/\/match$/);
  await expect(plan).toHaveCount(0);
});

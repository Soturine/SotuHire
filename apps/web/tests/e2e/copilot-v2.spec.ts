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
  await expect(page.getByRole("heading", { name: "Evidências", exact: true })).toBeVisible();
  const confirm = page.getByRole("button", { name: /^Confirmar / });
  await expect(confirm.first()).toBeVisible();
  const waiting = await confirm.count();
  const fact = (await confirm.first().getAttribute("aria-label"))!.replace("Confirmar ", "");
  await confirm.first().focus();
  await page.keyboard.press("Enter");
  await expect(confirm).toHaveCount(waiting - 1);
  // the arrow keys move between the tabs, and the fact is now under the confirmed ones
  await page.getByRole("tab", { name: /Para confirmar/ }).focus();
  await page.keyboard.press("ArrowRight");
  await expect(page.getByRole("tabpanel")).toContainText(fact);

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
    ["/evidence", "Evidências"],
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
  await page.getByRole("button", { name: "Descartar plano" }).click();
  await expect(plan).toHaveCount(0);
  const request = page.getByLabel("O que você quer fazer agora?");
  await expect(request).toHaveValue("");
  await request.fill("Preparar entrevista");
  await page.getByRole("button", { name: "Montar plano" }).click();
  await plan.getByRole("link", { name: /Reler a vaga/ }).click();
  await expect(page).toHaveURL(/\/match$/);
  await expect(plan).toHaveCount(0);
});

test("a portfolio project is added by hand, tied to evidence, and refused without a name", async ({
  page,
}) => {
  await page.goto("/portfolio");
  await page.getByRole("button", { name: "Adicionar projeto" }).first().click();
  const dialog = page.getByRole("dialog");
  await dialog.getByRole("button", { name: "Adicionar projeto" }).click();
  await expect(dialog.getByLabel("Nome do projeto")).toHaveAttribute("aria-invalid", "true");

  await dialog.getByLabel("Nome do projeto").fill("Manual de triagem fictício");
  await dialog.getByLabel("O que você fez").fill("Escrevi o manual e treinei a equipe.");
  await dialog.getByRole("checkbox").first().check();
  await dialog.getByRole("button", { name: "Adicionar projeto" }).click();
  await expect(dialog).toHaveCount(0);
  await expect(page.getByRole("heading", { name: "Manual de triagem fictício" })).toBeVisible();
});

import { expect, test } from "@playwright/test";

// SH-NEW-004: a reminder used to be attached silently to whichever task was listed first.
test("career reminders link to a task only when the user chooses one", async ({ page }) => {
  await page.goto("/career");

  await page.getByLabel("Tarefa", { exact: true }).fill("Revisar portfólio E2E");
  await page.getByRole("button", { name: /Adicionar tarefa/ }).click();
  await expect(page.locator("body")).toContainText("Revisar portfólio E2E");

  const related = page.getByRole("combobox", { name: "Tarefa relacionada (opcional)" });
  await expect(related).toHaveValue("");
  await expect(related.locator("option", { hasText: "Revisar portfólio E2E" })).toHaveCount(1);

  await page.getByLabel("Título").fill("Lembrete sem tarefa E2E");
  await page.getByLabel("Data e hora").fill("2026-12-01T09:30");
  await page.getByRole("button", { name: /Agendar lembrete local/ }).click();
  await expect(page.locator("body")).toContainText("Lembrete sem tarefa E2E");
  await expect(related).toHaveValue("");
});

// Dismissing existed in the API and had no button, so a reminder stayed on the page forever.
test("a reminder is dismissed and can be brought back", async ({ page }) => {
  await page.goto("/career");
  await page.getByLabel("Título").fill("Lembrete fictício para dispensar");
  await page.getByLabel("Data e hora").fill("2026-12-01T09:30");
  await page.getByRole("button", { name: /Agendar lembrete local/ }).click();
  const dismiss = page.getByRole("button", {
    name: "Dispensar o lembrete Lembrete fictício para dispensar",
  });
  await dismiss.click();
  await expect(dismiss).toHaveCount(0);
  await page.getByRole("button", { name: "Desfazer" }).click();
  await expect(dismiss).toBeVisible();
});

// A task could be created and never finished, so an overdue one was asked for by the Cockpit forever.
test("a task is finished, moves below the open ones, and can be reopened", async ({ page }) => {
  await page.goto("/career");
  await page.getByLabel("Tarefa", { exact: true }).fill("Tarefa fictícia para concluir");
  await page.getByRole("button", { name: /Adicionar tarefa/ }).click();
  const rows = page.getByRole("list", { name: "Tarefas" }).getByRole("listitem");
  await expect(rows).toHaveCount(2);
  const done = page.getByRole("checkbox", { name: "Concluir Tarefa fictícia para concluir" });
  await done.click();
  await expect(done).toBeChecked();
  await expect(rows.last()).toContainText("Tarefa fictícia para concluir");
  await expect(rows.last()).toContainText("concluída");
  await done.click();
  await expect(done).not.toBeChecked();
});

test("a save that the API refuses says so", async ({ page }) => {
  await page.addInitScript(() => localStorage.setItem("sotuhire.api-mode", "real"));
  await page.route("http://127.0.0.1:8787/**", (route) =>
    route.request().method() === "POST"
      ? route.fulfill({
          status: 503,
          json: { ok: false, error: { message: "Banco de dados ocupado." } },
        })
      : route.fulfill({ json: { ok: true, data: [], warnings: [], request_id: "e2e" } }),
  );
  await page.goto("/career");
  await page.getByLabel("Tarefa", { exact: true }).fill("Tarefa que não será salva");
  await page.getByRole("button", { name: /Adicionar tarefa/ }).click();
  await expect(page.locator("[data-sonner-toast]").first()).toContainText("Banco de dados ocupado");
  // what was typed stays there to try again
  await expect(page.getByLabel("Tarefa", { exact: true })).toHaveValue("Tarefa que não será salva");
});

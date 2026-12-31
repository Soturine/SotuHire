import { expect, test } from "@playwright/test";

/** A background read may answer after the person has decided something. The decision stays. */
test("coming back to the tab keeps a decision made in the Lab", async ({ page }) => {
  await page.goto("/application-lab?novo=1");
  await page.getByRole("button", { name: /Comparar com o meu currículo|Começar de novo/ }).click();
  await expect(page.getByTestId("application-analysis-bundle")).toBeVisible();
  await page
    .getByRole("navigation", { name: "Etapas da preparação" })
    .getByRole("button", { name: /Currículo para a vaga/ })
    .click();
  const accept = page.getByRole("button", { name: "Aceitar", exact: true, disabled: false });
  await accept.first().click();
  const accepted = page.getByRole("listitem").getByText("Aceita", { exact: true });
  await expect(accepted).toHaveCount(1);

  await page.evaluate(() => window.dispatchEvent(new Event("visibilitychange")));
  await page.waitForTimeout(1_200); // longer than any answer of the sample data
  await expect(accepted).toHaveCount(1);
});

test("adding a second fact right after closing the first opens the form again", async ({
  page,
}) => {
  await page.goto("/profile");
  const add = page.getByRole("button", { name: /Adicionar (o primeiro )?fato/ }).first();
  const dialog = page.getByRole("dialog");
  for (const pause of [0, 30, 60, 100, 150, 200, 250]) {
    await add.click();
    await expect(dialog.getByLabel("Tipo")).toBeVisible();
    await page.keyboard.press("Escape");
    await page.waitForTimeout(pause);
  }
  await add.click();
  await expect(dialog.getByLabel("Tipo")).toBeVisible();
  await page.waitForTimeout(500);
  await expect(dialog.getByLabel("Tipo")).toBeVisible();
});

test("moving an application right after creating it keeps all the others on the board", async ({
  page,
}) => {
  // The sample data answers after 400 ms plus a random part: the first list takes 4.4 s, so the
  // application is created before it arrives.
  await page.addInitScript(() => {
    const random = Math.random;
    Math.random = () => 10;
    window.addEventListener("quick-answers", () => (Math.random = random));
  });
  await page.goto("/tracker");
  await page.getByTestId("new-application-button").first().click();
  const dialog = page.getByTestId("create-application-dialog");
  await dialog.getByPlaceholder("Cargo").fill("Vaga nova");
  await dialog.getByPlaceholder("Empresa").fill("Empresa Fictícia");
  await expect(page.getByTestId("kanban-card")).toHaveCount(0);
  await page.evaluate(() => window.dispatchEvent(new Event("quick-answers")));
  // the card is moved as soon as it shows, while the list is being read again
  await page.evaluate(() => {
    new MutationObserver((_changes, watch) => {
      const card = [...document.querySelectorAll('[data-testid="kanban-card"]')].find((item) =>
        item.textContent?.includes("Vaga nova"),
      );
      const select = card?.querySelector("select");
      if (!select) return;
      watch.disconnect();
      select.value = "offer";
      select.dispatchEvent(new Event("change", { bubbles: true }));
    }).observe(document.body, { childList: true, subtree: true });
  });
  await page.getByTestId("create-application-submit").click();

  await expect(page.getByTestId("kanban-column-offer")).toContainText("Vaga nova");
  await expect(page.getByText("Engenheiro de APIs").first()).toBeVisible();
  await page.waitForTimeout(1_200); // longer than any answer of the sample data
  await expect(page.getByTestId("kanban-column-offer")).toContainText("Vaga nova");
  await expect(page.getByTestId("kanban-column-interview")).toContainText("Engenheiro de APIs");
});

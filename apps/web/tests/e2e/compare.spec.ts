import AxeBuilder from "@axe-core/playwright";
import { expect, test } from "@playwright/test";

test("two vacancies are compared side by side without a score", async ({ page }) => {
  await page.addInitScript(() => localStorage.setItem("sotuhire.onboarding.v1.complete", "true"));
  await page.goto("/compare");
  await expect(page.getByTestId("job-comparison")).toHaveCount(0);
  const boxes = page.getByRole("checkbox");
  await boxes.nth(0).check();
  await boxes.nth(1).check();
  const table = page.getByTestId("job-comparison");
  await expect(table.getByRole("columnheader")).not.toHaveCount(0);
  await expect(table.getByText("ISO 9001")).toBeVisible();
  await expect(table.getByText("O anúncio não diz").first()).toBeVisible();
  await expect(table.getByText("Confirme você")).toBeVisible();
  await expect(page).toHaveURL(/jobs=/);

  await page.reload();
  await expect(boxes.nth(1)).toBeChecked();
  await expect(table).toBeVisible();

  const found = await new AxeBuilder({ page }).include("main").analyze();
  expect(found.violations.filter((v) => ["serious", "critical"].includes(v.impact ?? ""))).toEqual(
    [],
  );
});

test("the comparison scrolls inside its own box on a phone", async ({ page }) => {
  await page.setViewportSize({ width: 320, height: 720 });
  await page.addInitScript(() => localStorage.setItem("sotuhire.onboarding.v1.complete", "true"));
  await page.goto("/compare?jobs=job-snapshot-demo,job-snapshot-demo-2,job-snapshot-demo-3");
  await expect(page.getByTestId("job-comparison")).toBeVisible();
  const overflow = await page.evaluate(
    () => document.documentElement.scrollWidth - document.documentElement.clientWidth,
  );
  expect(overflow).toBeLessThanOrEqual(0);
});

import { readdirSync } from "node:fs";
import AxeBuilder from "@axe-core/playwright";
import { expect, test, type Page } from "@playwright/test";

const SCREENS = readdirSync("src/routes")
  .map((file) => /^([a-z][a-z-]*)\.tsx$/.exec(file)?.[1] ?? "index")
  .filter((name) => name !== "index");

function watch(page: Page) {
  const problems: string[] = [];
  page.on("pageerror", (error) => problems.push(String(error)));
  page.on("console", (line) => line.type() === "error" && problems.push(line.text()));
  page.on("request", (request) => {
    if (/^https?:/.test(request.url()) && !request.url().includes("/SotuHire/demo/")) {
      problems.push(`left the demonstration: ${request.url()}`);
    }
  });
  return problems;
}

/** The sample data arrives without the network, so an idle network does not mean a finished page. */
async function still(page: Page) {
  await page.waitForLoadState("networkidle");
  await page.evaluate(
    () =>
      new Promise<void>((done) => {
        let timer = setTimeout(done, 400);
        new MutationObserver(() => {
          clearTimeout(timer);
          timer = setTimeout(done, 400);
        }).observe(document.body, { subtree: true, childList: true, attributes: true });
      }),
  );
}

for (const screen of SCREENS) {
  test(`/${screen} opens by its own address, with nothing failing or leaving`, async ({ page }) => {
    const problems = watch(page);
    const answer = await page.goto(`${screen}/`);
    expect(answer?.status()).toBe(200);
    await expect(page.getByTestId("online-demo")).toBeVisible();
    await expect(page.getByRole("heading", { level: 1 })).toBeVisible();
    await page.waitForLoadState("networkidle");
    await expect(page.getByText("Esta página não carregou")).toHaveCount(0);
    expect(problems).toEqual([]);
  });
}

for (const [locale, theme] of [
  ["en-US", "light"],
  ["pt-BR", "dark"],
]) {
  for (const screen of SCREENS) {
    test(`/${screen} has no accessibility finding in ${locale}, ${theme}`, async ({ page }) => {
      await page.emulateMedia({ reducedMotion: "reduce" });
      await page.addInitScript(
        (choice) => localStorage.setItem("sotuhire.ui-preferences.v1", JSON.stringify(choice)),
        { locale, theme },
      );
      await page.goto(`${screen}/`);
      await expect(page.getByRole("heading", { level: 1 })).toBeVisible();
      await still(page);
      const found = await new AxeBuilder({ page }).analyze();
      expect(found.violations.map((item) => `${item.id}: ${item.nodes[0]?.html}`)).toEqual([]);
    });
  }
}

test("the resume check says that its answer is an example, and that no AI wrote it", async ({
  page,
}) => {
  await page.goto("ats/");
  await page.getByRole("button", { name: "Rodar demo" }).click();
  await expect(page.getByTestId("ats-sample")).toContainText("use o SotuHire instalado");
  await expect(page.getByText("Análise com IA")).toHaveCount(0);
  await expect(page.getByText("provider configurado")).toHaveCount(0);
});

test("a pasted exam notice is answered with an example, and the page says so", async ({ page }) => {
  await page.goto("public-exams/");
  await page.getByTestId("public-exams-analyze").click();
  await expect(page.getByText("o seu texto não foi lido")).toBeVisible();
  await expect(page.getByText("professional_registry")).toHaveCount(0);
});

test("every screen has its own page, so no address answers 404 without a server", async ({
  request,
}) => {
  const files = readdirSync("dist-online", { withFileTypes: true });
  const folders = files.filter((item) => item.isDirectory()).map((item) => item.name);
  expect(folders.sort()).toEqual(["assets", ...SCREENS].sort());
  expect((await request.get("dashboard/index.html")).ok()).toBe(true);
});

test("neither an old choice nor a pairing code connects it to real data", async ({ page }) => {
  const problems = watch(page);
  await page.addInitScript(() => localStorage.setItem("sotuhire.api-mode", "real"));
  await page.goto("dashboard/#sotuhire-pairing=codigo-ficticio");
  await expect(page.getByText("Dados de exemplo").first()).toBeVisible();
  await page.goto("settings/");
  await expect(page.getByText("Aqui só há dados de exemplo.")).toBeVisible();
  await expect(page.getByRole("button", { name: /API Real/ })).toHaveCount(0);
  expect(problems).toEqual([]);
  const refused = await page.evaluate(() =>
    fetch("http://127.0.0.1:8787/api/v1/health").then(
      () => "answered",
      () => "refused",
    ),
  );
  expect(refused).toBe("refused");
});

test("a visitor can use it: move, decide and read, without installing", async ({ page }) => {
  await page.goto("dashboard/");
  await expect(page.getByRole("dialog")).toHaveCount(0);
  await page.getByRole("link", { name: "Aprovações" }).first().click();
  await expect(page).toHaveURL(/\/SotuHire\/demo\/approvals$/);
  await page.getByRole("button", { name: "Rejeitar" }).first().click();
  await page.goto("ats/");
  await page.getByRole("button", { name: "Rodar demo" }).click();
  await expect(page.getByRole("heading", { name: "Atende a esta vaga?" })).toBeVisible();
  await expect(page.getByRole("link", { name: "Instalar o SotuHire" })).toHaveAttribute(
    "href",
    /getting-started/,
  );
});

test("the application cards count requirements and show no old score", async ({ page }) => {
  await page.goto("tracker/");
  await expect(page.getByText(/^\d+ de \d+ obrigatórios$/).first()).toBeVisible();
  await expect(page.locator("main")).not.toContainText(/Comp\.|ATS \d/);
  await page.goto("intelligence/");
  await expect(page.getByText("33 de 52", { exact: true })).toBeVisible();
  await expect(page.locator("main")).not.toContainText(/Compat|ATS/);
});

test("on a phone the notice leaves the screen usable", async ({ page }) => {
  await page.setViewportSize({ width: 390, height: 844 });
  await page.goto("tracker/");
  await expect(page.getByTestId("online-demo")).toBeVisible();
  const wider = await page.evaluate(
    () => document.documentElement.scrollWidth > document.documentElement.clientWidth,
  );
  expect(wider).toBe(false);
});

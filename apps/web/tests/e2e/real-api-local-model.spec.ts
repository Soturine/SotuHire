import { createServer, type Server } from "node:http";
import type { AddressInfo } from "node:net";

import { expect, test } from "@playwright/test";

/**
 * A model on this computer reads the resume, against a real Local API over an empty synthetic data
 * dir (python scripts/run_real_api_e2e.py). The model here answers the same thing every time; set
 * LOCAL_MODEL_URL to use a real server instead. Skipped without the API.
 */
const bootstrap = process.env.REAL_API_BOOTSTRAP || "";

const RESUME = `Ana Fictícia
ana@example.com | (11) 90000-0000
Experiência
Camareira em hotel durante dois anos
Nunca trabalhei com vendas`;
const JOB = "Requisitos\n- Hotelaria\n- Vendas";

let server: Server | undefined;
let endpoint = process.env.LOCAL_MODEL_URL || "";
const received: string[] = [];

test.beforeAll(async () => {
  if (endpoint) return;
  server = createServer((request, response) => {
    let body = "";
    request.on("data", (part) => (body += part));
    request.on("end", () => {
      response.setHeader("Content-Type", "application/json");
      if (request.method === "GET") {
        response.end(JSON.stringify({ data: [{ id: "modelo-de-teste" }] }));
        return;
      }
      received.push(body);
      if (body.includes("plan_goal_v1")) {
        const answer = JSON.stringify({ goal: "interview", topic: "" });
        response.end(JSON.stringify({ choices: [{ message: { content: answer } }] }));
        return;
      }
      const line = Number(/(\d+)\. Camareira/.exec(JSON.parse(body).messages.at(-1).content)?.[1]);
      const reading = {
        requirement: 1,
        line: line || 0,
        link: "equivalent",
        who: "candidate",
        when: "done_or_current",
        depth: "practice",
      };
      const content = JSON.stringify({ readings: [reading] });
      response.end(JSON.stringify({ choices: [{ message: { content } }] }));
    });
  });
  await new Promise<void>((resolve) => server!.listen(0, "127.0.0.1", resolve));
  endpoint = `http://127.0.0.1:${(server.address() as AddressInfo).port}/v1`;
});
test.afterAll(() => server?.close());

test("the person turns a local model on, sees where it pointed and decides", async ({ page }) => {
  test.skip(!bootstrap, "Set REAL_API_BOOTSTRAP and run scripts/run_api.py.");
  test.setTimeout(90_000);
  await page.addInitScript(() => localStorage.setItem("sotuhire.api-mode", "real"));
  await page.goto(`/settings#sotuhire-pairing=${bootstrap}`);
  page.setDefaultTimeout(15_000);
  await page.getByRole("tab", { name: "IA", exact: true }).click();
  await page.getByLabel("Endpoint explícito").fill(endpoint);
  await page.getByRole("button", { name: "Testar endpoint" }).click();
  await page.getByRole("button", { name: "Usar este modelo nas análises" }).click();
  await expect(page.getByTestId("ai-provider-ollama")).toHaveAttribute("aria-pressed", "true");
  await expect(page.getByTestId("ai-data-destination")).toContainText("Nada é enviado para fora");

  await page.goto("/ats");
  await expect(page.getByText(/vão para Ollama, neste computador/)).toBeVisible();
  await page.getByLabel("Texto do currículo").fill(RESUME);
  await page.getByLabel("Descrição da vaga").fill(JOB);
  await page.getByRole("button", { name: "Analisar currículo" }).click();

  const answers = page.getByRole("region", { name: "Resultado da análise" });
  await expect(answers).toContainText("0 de 2", { timeout: 40_000 }); // a suggestion is not proof
  await expect(answers).toContainText("Mais 1 para você confirmar");
  await expect(page.getByTestId("meaning-use")).toContainText("Ollama releu 1 requisito e só");
  await expect(page.getByText("Parece atender", { exact: true })).toBeVisible();
  await expect(page.getByText(/O próprio currículo diz que não/)).toBeVisible();
  if (process.env.CAPTURE_UX_DIR) {
    await page.screenshot({
      path: `${process.env.CAPTURE_UX_DIR}/ats-local-model.png`,
      fullPage: true,
    });
  }

  // While the answer is made again, the one being read stays, and the page does not jump.
  let answer = () => {};
  const waiting = new Promise<void>((resolve) => (answer = resolve));
  await page.route("**/ats/analyze", async (route) => {
    await waiting;
    await route.continue();
  });
  const same = page.getByRole("button", { name: /guardar Hotelaria no Perfil/ });
  const again = page.waitForRequest("**/ats/analyze");
  await same.click();
  const place = await page.evaluate(() => scrollY);
  await again;
  await expect(answers).toBeVisible();
  await expect(same).toBeDisabled();
  expect(await page.evaluate(() => scrollY)).toBe(place);
  answer();
  await expect(page.getByText("Só no Perfil", { exact: true })).toBeVisible({ timeout: 40_000 });
  await page.goto("/profile");
  await expect(page.getByTestId("profile-items")).toContainText("Hotelaria");

  // The Copilot asks the model only after the button, and only about the sentence.
  await page.getByRole("button", { name: "Abrir Copilot contextual" }).click();
  await page.getByLabel("O que você quer fazer agora?").fill("Vou falar com a gerente na terça");
  await page.getByRole("button", { name: "Montar plano" }).click();
  const plan = page.getByTestId("copilot-plan");
  await expect(plan).toContainText("Não reconheci um objetivo");
  await page.getByRole("button", { name: "Perguntar ao Ollama" }).click();
  await expect(plan).toContainText("Entendi: preparar entrevista", { timeout: 40_000 });
  await page.getByRole("button", { name: "Descartar plano" }).click();
  await expect(plan).toHaveCount(0);

  for (const body of received) expect(body).not.toMatch(/ana@example|90000|Ana Fict/i);
});

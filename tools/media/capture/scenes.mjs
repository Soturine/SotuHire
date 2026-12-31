/**
 * What happens on the screen while each line of the script is said. `r.at("word")` waits for the
 * voice. An entry without a name prepares data between scenes and is not filmed.
 */
import path from "node:path";

const STORE = "sotuhire.ui-preferences.v1";
const role = (page, kind, name, more = {}) => page.getByRole(kind, { name, ...more });
const starts = (text) => new RegExp(`^${text.replace(/[.*+?^${}()|[\]\\]/g, "\\$&")}`);

async function go(t, where) {
  await t.page.goto(t.app.web + where);
  await t.page.waitForLoadState("networkidle").catch(() => {});
  await t.page.waitForTimeout(500);
}
/** Notices from the step before would cover the title of the next scene. */
async function quiet(t) {
  await t.page.addStyleTag({ content: "[data-sonner-toaster]{visibility:hidden}" });
}
const prefer = (t, theme = "light", locale = t.lang === "pt" ? "pt-BR" : "en-US") =>
  t.page.evaluate(
    ([key, value]) => localStorage.setItem(key, value),
    [STORE, JSON.stringify({ locale, theme })],
  );

export const scenes = [
  [
    null,
    async (_, t) => {
      await t.context.addInitScript(
        ([api]) => {
          localStorage.setItem("sotuhire.api-mode", "real");
          localStorage.setItem("sotuhire.api-url", api);
        },
        [t.app.api],
      );
      await go(t, `/#sotuhire-pairing=${t.app.boot}`);
      await t.page.evaluate(() => localStorage.setItem("sotuhire.onboarding.v1.complete", "true"));
      await prefer(t);
      await go(t, "/");
    },
  ],
  [
    "landing",
    async (r, t) => {
      await r.at(t.L("código aberto", "open source"));
      await r.mark(t.page.getByText(t.T("Grátis, de código aberto e sem login.")), 2400);
      await r.at(t.L("Serve", "It works"));
      await r.scroll(t.page.getByRole("heading", { level: 2 }).first(), { top: 90, ms: 1300 });
      await r.rest();
    },
  ],
  [
    "landing2",
    async (r, t) => {
      const facts = t.page.locator("dt");
      await r.scroll(t.page.getByRole("heading", { level: 2 }).nth(1), { top: 120, ms: 700 });
      await r.at(t.L("inteligência", "Artificial"));
      await r.mark(facts.nth(1).locator("xpath=.."), 2300);
      await r.at(t.L("E ele", "And it"));
      await r.mark(facts.nth(2).locator("xpath=.."), 3200);
      await r.rest();
    },
  ],
  [
    null,
    async (_, t) => {
      await t.page.evaluate((key) => {
        localStorage.removeItem("sotuhire.onboarding.v1.complete");
        localStorage.setItem(key, JSON.stringify({ locale: "system", theme: "system" }));
      }, STORE);
      await go(t, "/dashboard");
    },
  ],
  [
    "onboarding",
    async (r, t) => {
      const dialog = t.page.getByRole("dialog");
      const language = dialog.getByRole("combobox").nth(0);
      await r.at(t.L("idioma", "language"));
      await r.move(language);
      await language.selectOption(t.lang === "pt" ? "pt-BR" : "en-US");
      await t.page.waitForTimeout(400);
      await r.at(t.L("tema", "theme"));
      await r.move(dialog.getByRole("combobox").nth(1));
      await dialog.getByRole("combobox").nth(1).selectOption("light");
      await r.at(t.L("lê", "read"));
      await r.mark(dialog.getByRole("list").first(), 2200);
      await r.hold(1500);
      await r.click(role(t.page, "button", t.T("Próxima")));
      await r.rest();
    },
  ],
  [
    null,
    async (_, t) => {
      await t.page.evaluate(() => localStorage.setItem("sotuhire.onboarding.v1.complete", "true"));
      await prefer(t);
      await go(t, "/dashboard");
    },
  ],
  [
    "cockpit_empty",
    async (r, t) => {
      await r.at("Cockpit");
      await r.mark(t.page.getByRole("heading", { level: 1 }), 2000);
      await r.at(t.L("ainda", "nothing"));
      await r.move(t.page.locator("main").getByRole("link").first());
      await r.rest();
    },
  ],
  [
    "menu",
    async (r, t) => {
      const nav = t.page.getByRole("navigation", { name: t.T("Navegação principal") });
      for (const [said, group] of [
        [t.L("quem", "who"), "Quem eu sou"],
        [t.L("currículos", "resumes"), "Currículos"],
        [t.L("oportunidades", "opportunities"), "Oportunidades"],
        [t.L("candidaturas", "applications"), "Candidaturas"],
      ]) {
        await r.at(said, 450);
        const heading = nav.getByRole("button", { name: t.T(group) });
        await (group === "Candidaturas" ? r.click(heading, { ms: 330 }) : r.move(heading, { ms: 330 }));
      }
      await r.at("Control", 250);
      await t.page.keyboard.press("Control+K");
      await r.settle();
      await r.hold(400);
      for (const letter of t.L("entrevistas", "interviews")) {
        await t.page.keyboard.type(letter);
        await t.page.waitForTimeout(60);
        await r.snap();
        r.t += 75;
      }
      await r.settle();
      await r.rest();
      await t.page.keyboard.press("Escape");
    },
  ],
  [null, (_, t) => go(t, "/profile?tab=import")],
  [
    "import",
    async (r, t) => {
      const box = t.page.getByTestId("profile-import-textarea");
      await r.scroll(box, { top: 190, ms: 900 });
      await r.at(t.L("cola", "pastes"), 700);
      await r.paste(box, t.persona.resume);
      await t.page.getByLabel(t.T("Tipo de fonte")).first().selectOption({ label: t.T("Currículo") });
      await r.settle();
      await r.at(t.L("separa", "splits"), 900);
      await r.click(t.page.getByTestId("profile-import-text"));
      const drafts = t.page.getByTestId("profile-draft-items");
      await r.wait(drafts, 300);
      const job = drafts.getByRole("heading", { level: 3 }).nth(1);
      await r.scroll(job, { top: 170, ms: 900 });
      await r.at(t.L("cursos", "courses"), 0);
      await r.scroll(300, { ms: 1000 });
      await r.rest();
    },
  ],
  [
    "confirm",
    async (r, t) => {
      const drafts = t.page.getByTestId("profile-draft-items");
      const add = drafts.getByRole("button", { name: t.T("Adicionar ao perfil") });
      await r.scroll(drafts.getByRole("heading", { level: 3 }).first(), { top: 150, ms: 700 });
      await quiet(t);
      const added = async (left) => {
        for (let i = 0; i < 100 && (await add.count()) >= left; i++) await t.page.waitForTimeout(50);
      };
      for (let left = await add.count(), i = 0; left; left--, i++) {
        if (i < 3) await r.click(add.first(), { ms: 380 });
        else await add.first().click();
        await added(left);
        if (i < 3) await r.settle();
      }
      await go(t, "/profile");
      await quiet(t);
      await r.settle();
      await r.at(t.L("Essa regra", "This rule"));
      await r.scroll(t.page.getByTestId("profile-items"), { top: 200, ms: 900 });
      await r.rest();
    },
  ],
  [
    null,
    async (_, t) => {
      // The other vacancy, saved the same way as the one on the screen; and the resume, with the
      // contact, made before the new fact arrives.
      await go(t, "/job");
      await t.page.getByPlaceholder(t.T("Cole a descrição da vaga…")).fill(t.persona.second);
      await role(t.page, "button", t.T("Extrair vaga")).click();
      await role(t.page, "button", t.T("Salvar vaga")).click();
      await t.page.getByText(t.T("Vaga salva. O que fazer agora?")).waitFor();
      await go(t, "/resume-studio");
      await t.page.getByTestId("master-from-profile").click();
      const contact = t.persona.resume.split("\n");
      const [mail, phone] = contact[3].split(" | ");
      await t.page.getByLabel(t.T("Nome e contato")).fill([contact[0], mail, phone, contact[2]].join("\n"));
      await role(t.page, "button", t.T("Usar também nos próximos currículos")).click();
      await t.page.waitForTimeout(2500);
      const download = t.page.waitForEvent("download");
      await role(t.page, "button", "PDF", { exact: true }).click();
      t.resumePdf = path.join(t.out, `${t.L("curriculo", "resume")}.pdf`);
      await (await download).saveAs(t.resumePdf);
      await go(t, "/job");
    },
  ],
  [
    "job",
    async (r, t) => {
      const box = t.page.getByPlaceholder(t.T("Cole a descrição da vaga…"));
      await r.at(t.L("cola", "pastes"), 800);
      await r.paste(box, t.persona.job);
      await r.click(role(t.page, "button", t.T("Extrair vaga")), { ms: 420 });
      const required = t.page.getByText(t.T("Obrigatórios"), { exact: true });
      await r.wait(required, 200);
      await quiet(t);
      await r.at(t.L("obrigatório", "required"));
      await r.zoom(required.locator("xpath=../.."), { most: 1.45 });
      await r.mark(required.locator("xpath=.."), 1700);
      await r.at(t.L("desejável", "nice"));
      await r.mark(t.page.getByText(t.T("Diferenciais"), { exact: true }).locator("xpath=.."), 2000);
      await r.rest();
      await role(t.page, "button", t.T("Salvar vaga")).click();
      await t.page.getByText(t.T("Vaga salva. O que fazer agora?")).waitFor();
      await role(t.page, "link", t.T("Comparar com outra vaga")).click();
      await t.page.waitForTimeout(1200);
      await quiet(t);
    },
  ],
  [
    "compare",
    async (r, t) => {
      const other = t.page.getByRole("checkbox").last();
      if (!(await other.isChecked())) await r.click(other);
      else await r.click(t.page.getByRole("checkbox").first());
      const table = t.page.getByTestId("job-comparison");
      await r.wait(table, 300);
      await quiet(t);
      await r.at(t.L("lado", "side"));
      await r.scroll(table, { top: 60, ms: 900 });
      await r.at(t.L("Ele não", "It does not"));
      await r.rest();
    },
  ],
  [
    null,
    async (_, t) => {
      t.sample = await t.browser.newContext({
        viewport: t.page.viewportSize(),
        deviceScaleFactor: 2,
        locale: t.lang === "pt" ? "pt-BR" : "en-US",
      });
      await t.sample.addInitScript(
        ([key, value]) => {
          localStorage.setItem("sotuhire.api-mode", "demo");
          localStorage.setItem("sotuhire.onboarding.v1.complete", "true");
          localStorage.setItem(key, value);
        },
        [STORE, JSON.stringify({ locale: t.lang === "pt" ? "pt-BR" : "en-US", theme: "light" })],
      );
      t.samplePage = await t.sample.newPage();
      await t.samplePage.goto(t.app.web + "/radar");
      await t.samplePage.waitForTimeout(1500);
    },
  ],
  [
    "radar",
    async (r, t) => {
      const page = t.samplePage;
      await r.at(t.L("fontes", "sources"), 500);
      await r.click(page.getByRole("tab", { name: starts(t.T("Fontes")) }));
      await r.at(t.L("Nesta", "In this"), 600);
      await r.click(page.getByRole("tab").first());
      await r.rest();
    },
    "samplePage",
  ],
  [null, (_, t) => go(t, "/ats")],
  [
    "ats_file",
    async (r, t) => {
      await t.page.getByLabel(t.T("Descrição da vaga")).fill(t.persona.job);
      await t.page
        .getByLabel(t.T("Descrição da vaga"))
        .evaluate((el) => (el.scrollTop = 0));
      await r.at(t.L("Ele lê", "It reads"), 700);
      await r.move(t.page.getByText(t.T("Ler arquivo")).first());
      r.log.clicks.push(Math.round(r.t));
      await t.page.locator('input[type="file"]').first().setInputFiles(t.resumePdf);
      await t.page.waitForFunction(
        (label) => (document.querySelector(`[aria-label="${label}"]`)?.value ?? "x").length > 0,
        t.T("Texto do currículo"),
      );
      await r.wait(t.page.getByText(t.resumePdf.split(/[\\/]/).pop()).first(), 400);
      await r.at(t.L("três", "three"), 700);
      await r.click(role(t.page, "button", t.T("Analisar currículo")));
      await r.wait(role(t.page, "region", t.T("Resultado da análise")), 500);
      await quiet(t);
      await r.rest();
    },
  ],
  [
    "ats_answers",
    async (r, t) => {
      const answers = role(t.page, "region", t.T("Resultado da análise"));
      const said = (text) => answers.getByText(t.T(text), { exact: true }).locator("xpath=..");
      await r.scroll(answers, { top: 150, ms: 380 });
      await r.zoom(["O arquivo foi lido?", "Atende a esta vaga?"].map(said), { most: 1.35 });
      await r.at(t.L("O arquivo", "Can the"));
      await r.mark(said("O arquivo foi lido?"), 1500);
      await r.at(t.L("Está", "Is it"));
      await r.mark(said("Está bem montado?"), 1400);
      await r.at(t.L("E atende", "And does"));
      await r.mark(said("Atende a esta vaga?"), 1800);
      await r.rest();
    },
  ],
  [
    "ats_proof",
    async (r, t) => {
      const item = (n) => requirement(t, n);
      await r.zoom(null);
      await r.scroll(item(0), { top: 200, ms: 1000 });
      await r.at(t.L("linha", "line"));
      await r.zoom([item(0), item(2)], { most: 1.4 });
      await r.at(t.L("Planejamento", "Route planning"));
      await r.mark(item(0), 2600);
      await r.at("Excel", 500);
      await r.mark(item(1), 2300);
      await r.rest();
    },
  ],
  [
    "ats_doubt",
    async (r, t) => {
      const [sql, language] = [requirement(t, 5), requirement(t, 6)];
      await r.scroll(sql, { top: 260, ms: 400 });
      await r.zoom([sql, language], { most: 1.4 });
      await r.at("SQL", 0);
      await r.mark(sql, 4200);
      await r.at(t.L("O mesmo", "The same"));
      await r.mark(language, 4500);
      await r.rest();
    },
  ],
  [
    "ats_missing",
    async (r, t) => {
      const sap = requirement(t, 7);
      await r.scroll(sap, { top: 300, ms: 700 });
      await r.zoom([sap, requirement(t, 9)], { most: 1.4 });
      await r.at("SAP", 0);
      await r.mark(sap, 3000);
      await r.rest();
    },
  ],
  [
    null,
    async (_, t) => {
      await go(t, "/settings");
      await t.page.getByRole("tab", { name: t.L("IA", "AI"), exact: true }).click();
      await t.page.getByLabel(t.T("Endpoint explícito")).fill(process.env.TOUR_MODEL ?? "http://127.0.0.1:8099/v1");
      await role(t.page, "button", t.T("Testar endpoint")).click();
      await role(t.page, "button", t.T("Usar este modelo nas análises")).click();
      await t.page.waitForTimeout(1200);
      await go(t, "/ats");
      await t.page.locator('input[type="file"]').first().setInputFiles(t.resumePdf);
      await t.page.waitForTimeout(2500);
      await t.page.getByLabel(t.T("Descrição da vaga")).fill(t.persona.job);
      await t.page.getByLabel(t.T("Descrição da vaga")).evaluate((el) => (el.scrollTop = 0));
      await quiet(t);
    },
  ],
  [
    "ats_ai",
    async (r, t) => {
      await r.at(t.L("Com um", "With an"), 900);
      await r.click(role(t.page, "button", t.T("Analisar currículo")));
      await r.wait(t.page.getByTestId("meaning-use"), 900);
      // What the model found goes to the top of its group, with a button.
      const seen = requirements(t).filter({ has: t.page.getByRole("button") }).first();
      await r.scroll(seen, { top: 270, ms: 1000 });
      await r.zoom(seen, { most: 1.4 });
      await r.at(t.L("a vaga", "the job"));
      await r.mark(seen, 5200);
      await r.at(t.L("Quem", "She is"), 900);
      await r.zoom(null);
      await r.click(seen.getByRole("button").first());
      // The analysis is made again, now with what she confirmed.
      await r.wait(t.page.getByText(t.T("Só no Perfil"), { exact: true }).first(), 500);
      await r.rest();
    },
  ],
  [null, (_, t) => go(t, "/application-lab?novo=1")],
  [
    "lab",
    async (r, t) => {
      const job = t.page.getByTestId("lab-job").getByRole("combobox");
      await r.move(job);
      const options = await job.locator("option").allTextContents();
      await job.selectOption({ label: options.find((o) => o.includes(t.persona.job.split("\n")[1])) });
      await r.settle();
      await r.at(t.L("O SotuHire", "SotuHire"), 300);
      await r.click(role(t.page, "button", t.T("Comparar com o meu currículo")));
      const steps = role(t.page, "navigation", t.T("Etapas da preparação"));
      await r.wait(steps.getByText(/\d (de|of) \d/).first(), 700);
      await r.at(t.L("sugere", "suggests"), 900);
      await r.click(steps.getByRole("button", { name: new RegExp(t.T("Currículo para a vaga")) }));
      await r.settle();
      await r.rest();
    },
  ],
  [
    "lab_decide",
    async (r, t) => {
      await r.at(t.L("aceita", "accepts"), 800);
      const accept = role(t.page, "button", t.T("Aceitar"), { exact: true });
      await r.zoom(accept.first().locator("xpath=../.."), { most: 1.35 });
      await r.click(accept);
      await r.at(t.L("O que não", "Whatever"));
      const gaps = role(t.page, "heading", t.T("O que a vaga pede e você ainda não mostra"));
      await r.zoom(null);
      await r.scroll(gaps, { top: 160, ms: 1000 });
      await r.rest();
      await role(t.page, "button", t.T("Criar currículo")).click();
      const edit = role(t.page, "link", t.T("Editar no Estúdio"));
      await edit.waitFor();
      t.studio = await edit.getAttribute("href");
      await go(t, t.studio);
      await quiet(t);
    },
  ],
  [
    "studio",
    async (r, t) => {
      await r.at(t.L("ela", "she"), 400);
      const text = t.page.getByRole("textbox").filter({ hasText: t.persona.resume.match(/- (P.*)\./)[1].slice(0, 20) }).first();
      await r.scroll(text, { top: 330, ms: 900 });
      await r.click(text, { dy: 0.2 });
      await text.press("Control+Home");
      await t.page.keyboard.press("End");
      await r.at(t.L("página", "page"), 300);
      await r.settle();
      await r.rest();
    },
  ],
  [
    "export",
    async (r, t) => {
      const pdf = role(t.page, "button", "PDF", { exact: true });
      await r.at(t.L("baixa", "downloads"), 700);
      const download = t.page.waitForEvent("download");
      await r.click(pdf);
      const file = await download;
      await file.saveAs(path.join(t.out, `tailored-${t.lang}.pdf`));
      await r.settle();
      await r.at("Word", 600);
      await r.move(role(t.page, "button", "DOCX", { exact: true }));
      await r.rest();
    },
  ],
  [
    null,
    async (_, t) => {
      await t.page.goBack().catch(() => {});
      await t.page.waitForTimeout(1500);
      const steps = role(t.page, "navigation", t.T("Etapas da preparação"));
      await steps.getByRole("button", { name: /Tracker/ }).click();
      await role(t.page, "button", t.T("Salvar no Tracker")).click();
      await t.page.waitForTimeout(1500);
      await go(t, "/tracker");
      await quiet(t);
    },
  ],
  [
    "tracker",
    async (r, t) => {
      const card = t.page.getByTestId("kanban-card").filter({ hasText: t.persona.job.split("\n")[1].slice(0, 12) });
      await r.scroll(card, { top: 200, ms: 800 });
      await r.at(t.L("move", "moves"), 700);
      const status = card.getByTestId("kanban-card-status-select");
      await r.click(status);
      await status.selectOption("applied");
      await t.page.waitForTimeout(700);
      await r.settle();
      await r.scroll(card, { top: 260, ms: 900 });
      await r.mark(card, 2200);
      await r.rest();
    },
  ],
  [null, (_, t) => go(t, "/interviews")],
  [
    "interview",
    async (r, t) => {
      await r.type(t.page.getByLabel(t.T("Organização")).first(), t.L("Rota Clara", "Clear Route"), 45);
      await r.type(t.page.getByLabel(t.T("Cargo")).first(), t.persona.job.split("\n")[0], 35);
      await r.click(role(t.page, "button", t.T("Nova entrevista")));
      await r.at(t.L("histórias", "stories"), 500);
      await r.move(t.page.getByLabel(t.T("Título")).first());
      await r.rest();
    },
  ],
  [
    null,
    async (_, t) => {
      await go(t, "/career");
      const due = new Date(Date.now() - 864e5).toISOString().slice(0, 16);
      await t.page.getByLabel(t.T("Tarefa"), { exact: true }).fill(t.L("Responder a Rota Clara", "Reply to Clear Route"));
      await t.page.getByLabel(t.T("Prazo opcional")).fill(due);
      await role(t.page, "button", t.T("Adicionar tarefa")).click();
      await t.page.waitForTimeout(800);
      await go(t, "/dashboard");
    },
  ],
  [
    "copilot",
    async (r, t) => {
      await r.click(role(t.page, "button", t.L("Abrir Copilot contextual", "Open contextual Copilot")));
      await r.at(t.L("conta", "tell"), 700);
      const goal = t.page.getByLabel(t.L("O que você quer fazer agora?", "What do you want to do now?"));
      await r.type(goal, t.L("Quero me preparar para a entrevista", "I want to prepare for the interview"), 30);
      await r.click(role(t.page, "button", t.L("Montar plano", "Make a plan")), { ms: 380 });
      await r.wait(t.page.getByTestId("copilot-plan"), 200);
      await r.at(t.L("baseou", "based"), 500);
      const seen = t.page.getByText(t.L("O que foi considerado", "What was considered")).locator("xpath=..");
      await r.scrollInside(seen, 120);
      await r.mark(seen, 2600);
      await r.rest();
    },
  ],
  [
    "approve",
    async (r, t) => {
      const create = role(t.page, "button", t.L("Criar proposta", "Create proposal")).first();
      await r.scrollInside(create, 420);
      await r.click(create);
      const link = role(t.page, "link", t.L("Ver em Aprovações", "See in Approvals"));
      await r.wait(link, 200);
      await r.click(link.first(), { ms: 380 });
      await r.wait(t.page.getByRole("article").first(), 200);
      await quiet(t);
      await r.at(t.L("vê", "see"));
      const card = t.page.getByRole("article").first();
      await r.scroll(card, { top: 120, ms: 400 });
      await r.at(t.L("aprova", "approve"), 600);
      await r.click(card.getByRole("button", { name: t.L("Aprovar", "Approve"), exact: true }));
      await r.click(role(t.page, "button", starts(t.L("Aprovadas", "Approved"))), { ms: 300 });
      await r.click(role(t.page, "button", t.T("Executar localmente")).first(), { ms: 300 });
      await r.at(t.L("desfazer", "undo"), 700);
      await r.click(role(t.page, "button", starts(t.L("Encerradas", "Closed"))), { ms: 380 });
      await r.move(role(t.page, "button", t.L("Desfazer", "Undo")).first());
      await r.rest();
    },
  ],
  [null, (_, t) => go(t, "/privacy")],
  [
    "privacy",
    async (r, t) => {
      await r.at(t.L("você cria", "you make"), 900);
      const make = role(t.page, "button", t.T("Criar backup"));
      await r.click(make);
      await r.wait(role(t.page, "button", t.T("Baixar")).first(), 300);
      await quiet(t);
      await r.mark(role(t.page, "button", t.T("Baixar")).first().locator("xpath=../.."), 2000);
      await r.rest();
      await go(t, "/settings");
      await t.page.getByRole("tab", { name: t.L("IA", "AI"), exact: true }).click();
      await t.page.waitForTimeout(700);
    },
  ],
  [
    "ai_settings",
    async (r, t) => {
      const provider = role(t.page, "button", "Gemini", { exact: true });
      await r.scroll(provider, { top: 260, ms: 700 });
      await r.at(t.L("chave", "key"), 500);
      await r.move(provider);
      await r.at(t.L("desliga", "turn it off"), 1100);
      const toggle = t.page.getByRole("switch").first();
      await r.scroll(toggle, { top: 380, ms: 800 });
      await r.move(toggle);
      await r.rest();
    },
  ],
  [
    null,
    async (_, t) => {
      await go(t, "/ats");
      await t.page.evaluate(() => window.scrollTo(0, 0));
      await go(t, "/dashboard");
    },
  ],
  [
    "themes",
    async (r, t) => {
      const other = t.lang === "pt" ? ["en-US", "pt-BR"] : ["pt-BR", "en-US"];
      const set = async (theme, locale) => {
        await prefer(t, theme, locale);
        await t.page.reload();
        await t.page.waitForTimeout(1100);
        await quiet(t);
        await r.settle();
      };
      await r.at(t.L("inglês", "Portuguese"), 200);
      await set("light", other[0]);
      await r.at(t.L("escuro", "dark"), 200);
      await set("dark", other[1]);
      await r.at(t.L("pequena", "small"), 350);
      await r.phone(true);
      await r.at(t.L("Ajuda", "Help"), 350);
      await r.phone(false);
      await prefer(t);
      await go(t, "/help");
      await r.settle();
      await r.rest();
    },
  ],
  [null, (_, t) => go(t, "/dashboard")],
  [
    "cockpit_full",
    async (r, t) => {
      await quiet(t);
      await r.at(t.L("falta", "missing"));
      await r.scroll(260, { ms: 1200 });
      await r.rest();
    },
  ],
];

function requirements(t) {
  return t.page
    .getByRole("region", { name: new RegExp(`^(${t.T("Obrigatórios")}|${t.T("Desejáveis")}) ·`) })
    .getByRole("listitem");
}
const requirement = (t, n) => requirements(t).nth(n);

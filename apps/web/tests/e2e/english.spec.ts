import { expect, test } from "@playwright/test";

/**
 * Every page, opened in English with sample data, shows no Portuguese (#65). The check reads what is
 * on the screen, including names given to assistive technology, so it also catches text that never
 * went through `tx`.
 */
const ROUTES = [
  "/",
  "/dashboard",
  "/approvals",
  "/profile",
  "/evidence",
  "/portfolio",
  "/github",
  "/resume-studio",
  "/resume",
  "/tailor",
  "/ats",
  "/radar",
  "/job",
  "/compare?jobs=job-snapshot-demo,job-snapshot-demo-2,job-snapshot-demo-3",
  "/public-exams",
  "/sources",
  "/application-lab",
  "/match",
  "/tracker",
  "/interviews",
  "/career",
  "/intelligence",
  "/settings",
  "/privacy",
  "/ai-quality",
  "/help",
];

// Site addresses, names of places and people, and the language's own name in the language switch.
const NAMES =
  /https?:\S+|\S+\.com\.br|Português(?: \(Brasil\))?|São (?:Paulo|José dos Campos)|Brasília|Aurora/g;
const PORTUGUESE =
  /[ãõçêôáâéíóú]|\b(?:não|você|para|com|uma|das|dos|sem|seu|sua|pelo|pela|vaga|vagas|nenhum|nenhuma|salvar|abrir|editar|fonte|fontes|perfil|dados|ainda|captura|capturas|empresa|cargo)\b/i;

for (const route of ROUTES) {
  test(`${route} in English`, async ({ page }) => {
    await page.addInitScript(() => {
      localStorage.setItem(
        "sotuhire.ui-preferences.v1",
        JSON.stringify({ locale: "en-US", theme: "light" }),
      );
      localStorage.setItem("sotuhire.onboarding.v1.complete", "true");
    });
    await page.goto(route);
    await expect(page.locator("h1").first()).toBeVisible();
    await page.waitForLoadState("networkidle");
    const texts = await page.evaluate(() => {
      const found = new Set<string>([document.title]);
      const walker = document.createTreeWalker(document.body, NodeFilter.SHOW_TEXT);
      while (walker.nextNode()) {
        const parent = walker.currentNode.parentElement;
        if (parent && !parent.closest("script, style, code, pre, textarea"))
          found.add(walker.currentNode.textContent?.trim() ?? "");
      }
      for (const element of document.querySelectorAll(
        "[aria-label], [placeholder], [title], [alt]",
      ))
        for (const name of ["aria-label", "placeholder", "title", "alt"])
          found.add(element.getAttribute(name) ?? "");
      return [...found];
    });
    expect(texts.filter((text) => PORTUGUESE.test(text.replace(NAMES, "")))).toEqual([]);
  });
}

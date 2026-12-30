import { resolveLocale, type LocalePreference } from "./index";
import type { ServerTranslator } from "./server";

/**
 * Portuguese is the source text: `tx("Salvar")` or tx`Movida para ${status}.` reads as Portuguese in
 * the code and is looked up in `en.ts` when the interface is in English. The catalog is only
 * downloaded then, before any module that uses `tx` runs, so constants are translated too. Changing
 * the language reloads the page (see `preferences.tsx`).
 *
 * `src/lib/i18n/catalog.test.ts` fails if a text has no English version.
 */
type Value = string | number | boolean | null | undefined;

export const PREFERENCES_KEY = "sotuhire.ui-preferences.v1";

function storedPreference(): LocalePreference {
  try {
    const value = (
      JSON.parse(window.localStorage.getItem(PREFERENCES_KEY) ?? "{}") as { locale?: string }
    ).locale;
    return value === "pt-BR" || value === "en-US" ? value : "system";
  } catch {
    return "system";
  }
}

/** The language this page was loaded in. */
export const pageLocale = resolveLocale(storedPreference());

let catalog: Readonly<Record<string, string>> = {};
/** Puts the messages of an API answer in the page's language (see `server.ts`). */
export let translateAnswer: ServerTranslator = (answer) => answer;
if (pageLocale === "en-US") {
  try {
    const [pages, messages, { createServerTranslator }] = await Promise.all([
      import("./en"),
      import("./en-server"),
      import("./server"),
    ]);
    catalog = pages.en;
    translateAnswer = createServerTranslator(messages.enServer);
  } catch {
    // the page still works in Portuguese
  }
}

export function fill(text: string, values: readonly Value[]): string {
  return text.replace(/\{(\d+)\}/g, (_, index: string) => {
    const value = values[Number(index)];
    return value === null || value === undefined || typeof value === "boolean" ? "" : String(value);
  });
}

export function sourceKey(strings: readonly string[]): string {
  return strings.reduce((key, part, index) => (index ? `${key}{${index - 1}}${part}` : part), "");
}

export function tx(text: string | TemplateStringsArray, ...values: Value[]): string {
  if (typeof text === "string") return catalog[text] ?? text;
  const key = sourceKey(text);
  return fill(catalog[key] ?? key, values);
}

// The texts on the screen in the language being filmed, from the app's own catalogs.
import { en } from "../../../apps/web/src/lib/i18n/en.ts";
import { enUSMessages, ptBRMessages } from "../../../apps/web/src/lib/i18n/messages.ts";

export function screenWords(lang) {
  return (portuguese) => {
    if (lang === "pt") return portuguese;
    const key = Object.keys(ptBRMessages).find((key) => ptBRMessages[key] === portuguese);
    const english = en[portuguese] ?? (key && enUSMessages[key]);
    if (!english) throw new Error(`no English for "${portuguese}"`);
    return english;
  };
}

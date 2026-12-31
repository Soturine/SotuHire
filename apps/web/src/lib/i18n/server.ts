import { fill } from "./fill";

/**
 * The local API writes its messages in Portuguese. In English, the client replaces the ones it
 * recognizes, whole texts only: anything else in an answer, such as what the person wrote, is
 * returned as it came.
 */
export type ServerTranslator = <T>(answer: T) => T;

const HOLE = /\{(\d+)\}/;

export function createServerTranslator(
  catalog: Readonly<Record<string, string>>,
): ServerTranslator {
  const patterns = Object.entries(catalog)
    .filter(([text]) => HOLE.test(text))
    .map(([text, english]) => {
      const parts = text.split(/\{\d+\}/);
      const escaped = parts.map((part) =>
        part
          .replace(/[.*+?^${}()|[\]\\]/g, "\\$&")
          // "[vaga|vagas]" arrives as one of the two
          .replace(/\\\[([^[\]|]*)\\\|([^[\]|]*)\\\]/g, "(?:$1|$2)"),
      );
      return {
        start: parts[0] ?? "",
        english,
        test: new RegExp(`^${escaped.join("(.+?)")}$`, "s"),
      };
    })
    // the most specific first, so a short pattern never takes a longer message
    .sort((a, b) => b.test.source.length - a.test.source.length);

  const text = (value: string): string => {
    const trimmed = value.trim();
    if (trimmed.length < 8 || !trimmed.includes(" ")) return value;
    const known = catalog[trimmed];
    if (known !== undefined) return known;
    for (const pattern of patterns) {
      if (!trimmed.startsWith(pattern.start)) continue;
      const match = pattern.test.exec(trimmed);
      if (match) return fill(pattern.english, match.slice(1));
    }
    return value;
  };

  const walk = (value: unknown): unknown => {
    if (typeof value === "string") return text(value);
    if (Array.isArray(value)) return value.map(walk);
    if (value && typeof value === "object")
      return Object.fromEntries(Object.entries(value).map(([key, item]) => [key, walk(item)]));
    return value;
  };
  return <T>(answer: T) => walk(answer) as T;
}

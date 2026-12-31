export type Value = string | number | boolean | null | undefined;

const PLACE = /\{(\d+)\}|\[([^[\]|]*)\|([^[\]|]*)\]/g;

/**
 * Puts the values into a text with `{0}`, `{1}` places. `[vaga|vagas]` follows the last number
 * before it: "1 vaga", "0 vagas".
 */
export function fill(text: string, values: readonly Value[]): string {
  let last: Value;
  return text.replace(PLACE, (_, index: string | undefined, one: string, many: string) => {
    if (index === undefined) return Number(last) === 1 ? one : many;
    last = values[Number(index)];
    return last === null || last === undefined || typeof last === "boolean" ? "" : String(last);
  });
}

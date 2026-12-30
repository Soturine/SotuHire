export type Value = string | number | boolean | null | undefined;

/** Puts the values into a text with `{0}`, `{1}` places. */
export function fill(text: string, values: readonly Value[]): string {
  return text.replace(/\{(\d+)\}/g, (_, index: string) => {
    const value = values[Number(index)];
    return value === null || value === undefined || typeof value === "boolean" ? "" : String(value);
  });
}

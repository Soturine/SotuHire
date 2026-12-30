import type { QueryClient, QueryKey, Updater } from "@tanstack/react-query";

/** Put on screen what the server just saved, so that no older answer replaces it.
 *
 * A page asks for its data again when it opens and when the person comes back to the tab. If that
 * answer was on its way when a decision was saved, it still tells the time before the decision. */
export async function keepSaved<T>(
  qc: QueryClient,
  key: QueryKey,
  saved: Updater<T | undefined, T | undefined>,
): Promise<void> {
  await qc.cancelQueries({ queryKey: key, exact: true });
  qc.setQueryData<T>(key, saved);
}

/** Sample data never changes on the server: reading it again would only undo what was tried. */
export function staleTime(query: { queryKey: QueryKey }): number {
  return query.queryKey.includes("demo") ? Number.POSITIVE_INFINITY : 0;
}

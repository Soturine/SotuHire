import { QueryClient, QueryObserver } from "@tanstack/react-query";
import { expect, test } from "vitest";

import { keepSaved, staleTime } from "./keep";

const key = ["lab", "real"];

async function decideWhileReading(
  decide: (qc: QueryClient) => Promise<void> | void,
): Promise<string | undefined> {
  const qc = new QueryClient();
  qc.setQueryData(key, "pending");
  let answer = (_value: string) => {};
  const reading = new QueryObserver(qc, {
    queryKey: key,
    queryFn: () => new Promise<string>((resolve) => (answer = resolve)),
  });
  const leave = reading.subscribe(() => {});
  await decide(qc);
  answer("pending"); // read before the decision, delivered after it
  await new Promise((resolve) => setTimeout(resolve, 0));
  leave();
  return qc.getQueryData(key);
}

test("an answer that was on its way does not undo a saved decision", async () => {
  expect(await decideWhileReading((qc) => keepSaved(qc, key, () => "accepted"))).toBe("accepted");
});

test("the race is real: writing the cache alone loses the decision", async () => {
  expect(await decideWhileReading((qc) => void qc.setQueryData(key, "accepted"))).toBe("pending");
});

test("only sample data is never read again by itself", () => {
  expect(staleTime({ queryKey: ["lab", "demo", ""] })).toBe(Number.POSITIVE_INFINITY);
  expect(staleTime({ queryKey: ["lab", "real", ""] })).toBe(0);
});

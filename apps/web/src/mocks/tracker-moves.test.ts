import { afterEach, beforeEach, expect, test, vi } from "vitest";

import { makeApi } from "@/lib/api/client";

import { DEMO_PERSONA_STORAGE_KEY, DEMO_PERSONAS } from "./personas";

beforeEach(() => void vi.useFakeTimers());
afterEach(() => {
  vi.useRealTimers();
  window.localStorage.removeItem(DEMO_PERSONA_STORAGE_KEY);
});

async function settle<T>(answer: Promise<T>): Promise<T> {
  await vi.runAllTimersAsync();
  return answer;
}

test("a sample application stays where it was moved when the list is read again", async () => {
  const demo = makeApi("demo", "http://127.0.0.1:1");
  const before = (await settle(demo.trackerJobs())).jobs;
  const moved = before.find((job) => job.status === "interview")!;

  await settle(demo.trackerUpdate(moved.id, { status: "offer" }));

  const after = (await settle(demo.trackerJobs())).jobs;
  expect(after).toHaveLength(before.length);
  expect(after.find((job) => job.id === moved.id)).toEqual({ ...moved, status: "offer" });
  expect(after.filter((job) => job.id !== moved.id)).toEqual(
    before.filter((job) => job.id !== moved.id),
  );
});

test("a moved sample application does not follow the person to another sample profile", async () => {
  const demo = makeApi("demo", "http://127.0.0.1:1");
  const [first, second] = DEMO_PERSONAS;
  await settle(demo.trackerUpdate(`job-${first!.id}`, { status: "offer" }));

  window.localStorage.setItem(DEMO_PERSONA_STORAGE_KEY, second!.id);

  const ids = (await settle(demo.trackerJobs())).jobs.map((job) => job.id);
  expect(ids[0]).toBe(`job-${second!.id}`);
  expect(ids).not.toContain(`job-${first!.id}`);
});

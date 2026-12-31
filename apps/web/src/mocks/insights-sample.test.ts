import { expect, it } from "vitest";

import { makeApi } from "@/lib/api/client";

it("the sample Insights add up: by stage and by source it is the same total", async () => {
  const api = makeApi("demo", "");
  const { required_by_status } = await api.trackerMetrics();
  const { sources } = await api.trackerSources();
  const sum = (counts: Array<{ met: number; total: number } | undefined>) =>
    counts.reduce((all, one) => [all[0]! + one!.met, all[1]! + one!.total], [0, 0]);

  expect(sum(Object.values(required_by_status))).toEqual(sum(sources.map((s) => s.required)));
  expect(sum(sources.map((s) => s.required))[1]).toBeGreaterThan(0);
});

it("reads the counts of the local API, and leaves out what was not prepared", async () => {
  const answers: Record<string, unknown> = {
    metrics: { required_by_status: { applied: { met: 3, total: 5 }, found: null } },
    sources: {
      sources: [
        { name: "a", required: { met: 2, total: 4 } },
        { name: "b", required: null },
      ],
    },
  };
  const real = globalThis.fetch;
  globalThis.fetch = async (url) =>
    Response.json({ ok: true, data: answers[String(url).split("/").pop()!] });
  try {
    const api = makeApi("real", "http://127.0.0.1:8787/api/v1");
    expect((await api.trackerMetrics()).required_by_status).toEqual({
      applied: { met: 3, total: 5 },
    });
    expect((await api.trackerSources()).sources.map((s) => s.required)).toEqual([
      { met: 2, total: 4 },
      undefined,
    ]);
  } finally {
    globalThis.fetch = real;
  }
});

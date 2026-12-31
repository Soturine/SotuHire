import { afterEach, expect, it, vi } from "vitest";

import { makeApi } from "./client";

afterEach(() => vi.unstubAllGlobals());

it("keeps how many requirements are met when a card changes stage", async () => {
  const data = {
    job: { id: "a", job_title: "Analista", status: "applied" },
    required_met: 5,
    required_total: 7,
  };
  vi.stubGlobal("fetch", async () => Response.json({ ok: true, data }));
  const moved = await makeApi("real", "http://127.0.0.1:8787/api/v1").trackerUpdate("a", {
    status: "applied",
  });
  expect(moved.job.required).toEqual({ met: 5, total: 7 });
});

import { afterEach, expect, it } from "vitest";

import { makeApi } from "@/lib/api/client";

import { mockRequirements } from "./data";
import { DEMO_PERSONA_STORAGE_KEY, DEMO_PERSONAS } from "./personas";

afterEach(() => window.localStorage.removeItem(DEMO_PERSONA_STORAGE_KEY));

it.each(DEMO_PERSONAS.map((persona) => persona.id))(
  "the sample cards of %s count requirements, as the app does, and show no score",
  async (persona) => {
    window.localStorage.setItem(DEMO_PERSONA_STORAGE_KEY, persona);
    const { jobs } = await makeApi("demo", "").trackerJobs();

    expect(jobs[0]?.id).toBe(`job-${persona}`);
    for (const job of jobs) {
      expect(job.required?.total, job.title).toBe(job.requirements?.length);
      expect(job.required?.met, job.title).toBeLessThanOrEqual(job.required!.total);
      expect([job.match_score, job.ats_score], job.title).toEqual([undefined, undefined]);
    }
  },
);

it("a card does not count what the sample says has no evidence", async () => {
  const known = new Map(
    mockRequirements.top_requirements.map((item) => [item.name, item.candidate_has_evidence]),
  );
  const { jobs } = await makeApi("demo", "").trackerJobs();
  for (const job of jobs.slice(1)) {
    const names = job.requirements ?? [];
    const without = names.filter((name) => known.get(name) === false).length;
    const proven = names.filter((name) => known.get(name)).length;
    expect(job.required!.met, job.title).toBeGreaterThanOrEqual(proven);
    expect(job.required!.met, job.title).toBeLessThanOrEqual(names.length - without);
  }
});

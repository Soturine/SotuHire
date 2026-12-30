import { describe, expect, it } from "vitest";

import type { ApplicationLabDetail } from "@/lib/api/types";
import { mockKit, mockLabDetail, mockLabSession } from "@/mocks/application-lab";
import { currentAnalysis, stageStates } from "./stages";

const walked: ApplicationLabDetail = {
  ...mockLabDetail,
  // every page was visited, nothing was done
  session: { ...mockLabSession, current_step: 10, analysis_bundle_id: "" },
  analysis_bundle: null,
  report: null,
  suggestions: [],
};

describe("stages of an application", () => {
  it("does not call done what was only visited", () => {
    const states = stageStates(walked);
    expect(Object.values(states).map((state) => state.done)).toEqual([
      true,
      false,
      false,
      false,
      false,
    ]);
  });

  it("does not answer with an analysis of other inputs", () => {
    const stale = {
      ...mockLabDetail,
      session: { ...mockLabSession, analysis_bundle_id: "" },
    };
    expect(currentAnalysis(mockLabDetail)).not.toBeNull();
    expect(currentAnalysis(stale)).toBeNull();
    expect(stageStates(stale).analise.done).toBe(false);
  });

  it("counts only texts that exist", () => {
    const [first, second, ...others] = mockKit.items;
    const kit = {
      ...mockKit,
      items: [{ ...first!, status: "accepted" as const }, { ...second!, content: "" }, ...others],
    };
    expect(stageStates({ ...mockLabDetail, kit }).textos.note).toBe(
      `1 de ${mockKit.items.length - 1} aprovados`,
    );
  });
});

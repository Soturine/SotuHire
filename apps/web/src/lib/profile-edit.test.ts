import { describe, expect, it } from "vitest";

import type { ProfileItem } from "@/lib/api/types";
import { profileItemDraft, profileItemPatch } from "./profile-edit";

const item = {
  title: "Triagm",
  organization: "",
  institution: "Universidade Exemplo",
  area: "Saúde",
  domain: "Enfermagem",
  description: "App usado por 40 enfermeiros",
  evidence: "README e 12 commits",
} as ProfileItem;

describe("editing a profile fact", () => {
  it("fixing the title changes nothing else", () => {
    const draft = { ...profileItemDraft(item), title: "Triagem" };
    // Before: the description, which goes to the resume, was replaced by the evidence.
    expect(profileItemPatch(item, draft)).toEqual({ title: "Triagem" });
  });

  it("description and evidence are two texts", () => {
    const draft = profileItemDraft(item);
    expect([draft.description, draft.evidence]).toEqual([item.description, item.evidence]);
    expect(profileItemPatch(item, { ...draft, description: "" })).toEqual({ description: "" });
    expect(profileItemPatch(item, { ...draft, evidence: "Link" })).toEqual({ evidence: "Link" });
  });

  it("edits the field each box shows", () => {
    const draft = { ...profileItemDraft(item), organization: "Escola Exemplo", domain: "UTI" };
    expect(profileItemPatch(item, draft)).toEqual({ institution: "Escola Exemplo", domain: "UTI" });
    const plain = { ...item, institution: null, domain: null };
    expect(
      profileItemPatch(plain, { ...profileItemDraft(plain), organization: "Alfa", domain: "UTI" }),
    ).toEqual({ organization: "Alfa", area: "UTI" });
  });
});

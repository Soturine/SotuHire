import { describe, expect, it } from "vitest";

import type { ProfileItem, UniversalCareerProfile } from "@/lib/api/types";
import {
  changedFields,
  followSaved,
  identityForm,
  identityPatch,
  profileItemDraft,
  profileItemPatch,
} from "./profile-edit";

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

describe("editing who the person is", () => {
  const stored = {
    display_name: null,
    headline: "Garçom",
    summary: "",
    primary_domains: ["Restaurantes"],
  } as unknown as UniversalCareerProfile;
  const typing = (patch: object) => ({
    form: { ...identityForm(stored), ...patch },
    base: stored,
  });

  it("sends only what changed, with the value it replaces", () => {
    expect(
      identityPatch(typing({ display_name: "Ana", primary_domains: "Hotéis, Bares" })),
    ).toEqual({
      display_name: "Ana",
      primary_domains: ["Hotéis", "Bares"],
      expected: { display_name: null, primary_domains: ["Restaurantes"] },
    });
  });

  it("a city keeps its state", () => {
    const base = { ...stored, preferred_locations: ["São Paulo, SP"] } as UniversalCareerProfile;
    const form = {
      ...identityForm(base),
      preferred_locations: "São Paulo, SP, Recife, PE, Remoto",
    };
    expect(identityPatch({ form, base }).preferred_locations).toEqual([
      "São Paulo, SP",
      "Recife, PE",
      "Remoto",
    ]);
  });

  it("a newer profile never takes the place of what is being typed", () => {
    const newer = { ...stored, headline: "Maître", summary: "Dez anos de salão" };
    const next = followSaved(typing({ headline: "Garçom líder" }), newer);
    expect([next.form.headline, next.form.summary]).toEqual(["Garçom líder", "Dez anos de salão"]);
    // The save still says it started from "Garçom", so the API can refuse it.
    expect(identityPatch(next)).toEqual({
      headline: "Garçom líder",
      expected: { headline: "Garçom" },
    });
  });

  it("after a save, only what was typed meanwhile is still pending", () => {
    const sent = typing({ headline: "Maître", primary_domains: "Hotéis,Bares" });
    const saved = { ...stored, headline: "Maître", primary_domains: ["Hotéis", "Bares"] };
    const form = { ...sent.form, summary: "Novo" };
    const next = followSaved({ form, base: saved }, saved, sent.form);
    expect(changedFields(next)).toEqual(["summary"]);
    expect(next.form.primary_domains).toBe("Hotéis, Bares");
  });
});

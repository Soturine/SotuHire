import { describe, expect, it } from "vitest";
import type { MasterResume, ResumeSection, ResumeVariant } from "@/lib/api/types";
import { pickDraft, variantFromMaster } from "./draft";

const base = {
  resume_variant_id: "v1",
  master_resume_id: "m1",
  job_snapshot_id: "",
  title: "Variante",
  target_role: "Analista",
  sections: [],
  source_profile_item_ids: [],
  change_set: [],
  validation_warnings: [],
  created_at: "2026-11-01T10:00:00Z",
} satisfies Omit<ResumeVariant, "updated_at">;

const server: ResumeVariant = { ...base, updated_at: "2026-11-14T12:00:00Z", title: "Servidor" };

describe("pickDraft", () => {
  it("keeps the server copy when there is no draft", () => {
    expect(pickDraft(null, server)).toEqual({ variant: server, restoredDraft: false });
  });

  it("restores a draft of the same variant that is newer than the server copy", () => {
    const draft = { ...base, updated_at: "2026-11-14T12:05:00Z", title: "Rascunho" };
    expect(pickDraft(draft, server)).toEqual({ variant: draft, restoredDraft: true });
  });

  it("never lets an older draft overwrite newer server content", () => {
    // The bug: any stored draft used to win, so an edit saved elsewhere was silently replaced.
    const stale = { ...base, updated_at: "2026-11-13T09:00:00Z", title: "Velho" };
    expect(pickDraft(stale, server).variant.title).toBe("Servidor");
  });

  it("ignores a draft of another variant", () => {
    const other = { ...base, resume_variant_id: "v2", updated_at: "2026-11-15T00:00:00Z" };
    expect(pickDraft(other, server).restoredDraft).toBe(false);
  });
});

describe("variantFromMaster", () => {
  const section = (type: string, title: string, position: number): ResumeSection => ({
    section_id: type,
    section_type: type,
    title,
    position,
    enabled: true,
    content: "",
    entries: [],
    created_at: base.created_at,
    updated_at: base.created_at,
  });
  const master = (changes: Partial<MasterResume>): MasterResume => ({
    master_resume_id: "m1",
    profile_id: "",
    title: "Currículo Mestre",
    target_role: "Analista",
    summary: "Analista fictícia com dez anos de operação.",
    raw_text: "",
    source_type: "profile",
    source_refs: [],
    source_profile_item_ids: [],
    sections: [section("contact", "Contato", 0), section("experience", "Experiência", 1)],
    validation_warnings: [],
    created_at: base.created_at,
    updated_at: base.created_at,
    ...changes,
  });

  it("keeps the opening text, right below the contact", () => {
    // The bug: the summary is a field of the Master, and the exported version never had it.
    const { sections } = variantFromMaster(master({}));
    expect(sections.map((item) => [item.section_type, item.position])).toEqual([
      ["contact", 0],
      ["summary", 1],
      ["experience", 2],
    ]);
    expect(sections[1]!.content).toBe("Analista fictícia com dez anos de operação.");
    expect(sections[1]!.title).toBe("Resumo");
  });

  it("adds nothing when the summary is empty or already a section", () => {
    expect(variantFromMaster(master({ summary: " " })).sections).toHaveLength(2);
    const own = [section("summary", "Resumo", 0)];
    expect(variantFromMaster(master({ sections: own })).sections).toHaveLength(1);
  });
});

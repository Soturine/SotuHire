import type { MasterResume, ResumeSection, ResumeVariant } from "@/lib/api/types";
import { tx } from "@/lib/i18n/tx";

/* Browser drafts of the Resume Studio. The server copy is the saved state; a draft only bridges
   an interrupted save (offline, API down) and never silently replaces newer server content. */

export function draftKey(masterResumeId: string): string {
  return `sotuhire:resume-draft:${masterResumeId}`;
}

export function safeStorage(action: () => void): void {
  try {
    action();
  } catch {
    /* storage can be unavailable (private mode, quota); the server copy still holds. */
  }
}

export function readDraft(storageKey: string): ResumeVariant | null {
  try {
    const stored = localStorage.getItem(storageKey);
    return stored ? (JSON.parse(stored) as ResumeVariant) : null;
  } catch {
    return null;
  }
}

/** A browser draft wins only when it is the same variant and newer than what the server holds. */
export function pickDraft(
  draft: ResumeVariant | null,
  server: ResumeVariant,
): { variant: ResumeVariant; restoredDraft: boolean } {
  if (!draft || draft.resume_variant_id !== server.resume_variant_id) {
    return { variant: server, restoredDraft: false };
  }
  const draftTime = Date.parse(draft.updated_at);
  const serverTime = Date.parse(server.updated_at);
  return Number.isFinite(draftTime) && (!Number.isFinite(serverTime) || draftTime > serverTime)
    ? { variant: draft, restoredDraft: true }
    : { variant: server, restoredDraft: false };
}

/** A first editable version. The opening text of the Master is a field of its own there, so it becomes
    a section here: the exported file is made of sections only. */
export function variantFromMaster(master: MasterResume): ResumeVariant {
  const now = new Date().toISOString();
  return {
    resume_variant_id: crypto.randomUUID().replaceAll("-", ""),
    master_resume_id: master.master_resume_id,
    job_snapshot_id: "",
    title: tx("Meu currículo"),
    target_role: master.target_role,
    sections: withSummary(master),
    source_profile_item_ids: master.source_profile_item_ids,
    change_set: [],
    validation_warnings: [],
    created_at: now,
    updated_at: now,
  };
}

function withSummary(master: MasterResume): ResumeSection[] {
  const sections = structuredClone(master.sections).sort((a, b) => a.position - b.position);
  const summary = master.summary.trim();
  if (!summary || sections.some((section) => section.section_type === "summary")) return sections;
  const now = new Date().toISOString();
  const english = sections.some((section) =>
    /^(experience|education|skills)$/i.test(section.title),
  );
  const contact = sections.findIndex((section) => section.section_type === "contact");
  sections.splice(contact + 1, 0, {
    section_id: crypto.randomUUID().replaceAll("-", ""),
    section_type: "summary",
    title: english ? "Summary" : "Resumo",
    position: 0,
    enabled: true,
    content: summary,
    entries: [],
    created_at: now,
    updated_at: now,
  });
  return sections.map((section, position) => ({ ...section, position }));
}

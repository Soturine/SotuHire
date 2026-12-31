import type { ProfileItem, UniversalCareerProfile } from "@/lib/api/types";

export type ProfileItemDraft = {
  title: string;
  organization: string;
  domain: string;
  description: string;
  evidence: string;
};

/** The boxes that show one of two fields edit the field they show. */
const organizationField = (item: ProfileItem) =>
  !item.organization && item.institution ? "institution" : "organization";
const domainField = (item: ProfileItem) => (!item.domain && item.area ? "area" : "domain");

export function profileItemDraft(item: ProfileItem): ProfileItemDraft {
  return {
    title: item.title,
    organization: item[organizationField(item)] ?? "",
    domain: item[domainField(item)] ?? "",
    description: item.description ?? "",
    evidence: item.evidence ?? "",
  };
}

/** Only what the person changed: fixing a letter of the title leaves the rest as it was. */
export function profileItemPatch(item: ProfileItem, draft: ProfileItemDraft): Partial<ProfileItem> {
  const before = profileItemDraft(item);
  const patch: Partial<ProfileItem> = {};
  if (draft.title !== before.title) patch.title = draft.title;
  if (draft.organization !== before.organization)
    patch[organizationField(item)] = draft.organization;
  if (draft.domain !== before.domain) patch[domainField(item)] = draft.domain;
  if (draft.description !== before.description) patch.description = draft.description;
  if (draft.evidence !== before.evidence) patch.evidence = draft.evidence;
  return patch;
}

const TEXTS = ["display_name", "headline", "summary"] as const;
const LISTS = [
  "primary_domains",
  "secondary_domains",
  "career_moments",
  "target_roles",
  "target_seniority",
  "preferred_locations",
  "preferred_work_models",
  "preferred_contract_types",
] as const;
export type IdentityKey = (typeof TEXTS)[number] | (typeof LISTS)[number];
export type IdentityForm = Record<IdentityKey, string>;
/** What is on screen, and the stored value each field was edited from. */
export type IdentityDraft = { form: IdentityForm; base: UniversalCareerProfile };

const KEYS: IdentityKey[] = [...TEXTS, ...LISTS];

// "São Paulo, SP" is one place: a state after a comma stays with its city.
const STATE = /,(?!\s*(?:A[CLMP]|BA|CE|DF|ES|GO|M[AGST]|P[ABEIR]|R[JNORS]|S[CEP]|TO)\s*(?:,|$))/;

export const splitList = (value: string) =>
  value
    .split(STATE)
    .map((item) => item.trim())
    .filter(Boolean);

export const identityForm = (profile: UniversalCareerProfile) =>
  Object.fromEntries(
    KEYS.map((key) => [key, [profile[key] ?? ""].flat().join(", ")]),
  ) as IdentityForm;

export function changedFields({ form, base }: IdentityDraft): IdentityKey[] {
  const before = identityForm(base);
  return KEYS.filter((key) => form[key] !== before[key]);
}

/** Only the fields the person changed, each with the value it replaces: the API refuses to write
    over something else that another tab saved there. */
export function identityPatch(draft: IdentityDraft) {
  const changed = changedFields(draft);
  const pick = (value: (key: IdentityKey) => unknown) =>
    Object.fromEntries(changed.map((key) => [key, value(key)]));
  const lists: readonly string[] = LISTS;
  return {
    ...pick((key) => (lists.includes(key) ? splitList(draft.form[key]) : draft.form[key])),
    expected: pick((key) => draft.base[key] ?? null),
  } as Partial<UniversalCareerProfile> & { expected: Record<string, string | string[] | null> };
}

/** Take a newer stored profile into the form, except in the fields the person is editing: the ones
    that differ from `settled`, by default the stored values they started from. */
export function followSaved(
  { form, base }: IdentityDraft,
  saved: UniversalCareerProfile,
  settled: IdentityForm = identityForm(base),
): IdentityDraft {
  const now = identityForm(saved);
  const editing = KEYS.filter((key) => form[key] !== settled[key] && form[key] !== now[key]);
  const keep = <T extends object>(from: T) =>
    Object.fromEntries(editing.map((key) => [key, from[key as keyof T]]));
  return { form: { ...now, ...keep(form) }, base: { ...saved, ...keep(base) } };
}

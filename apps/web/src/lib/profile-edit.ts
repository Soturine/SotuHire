import type { ProfileItem } from "@/lib/api/types";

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

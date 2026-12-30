import { describe, expect, it } from "vitest";
import { mockVariant } from "@/mocks/application-lab";
import {
  contactText,
  approximatePageCount,
  createResumeEditorState,
  resumeEditorReducer,
} from "./resume-editor-state";

describe("resume editor state", () => {
  it("keeps edits undoable and redoable", () => {
    const initial = createResumeEditorState(structuredClone(mockVariant));
    const section = initial.present.sections[1]!;
    const edited = resumeEditorReducer(initial, {
      type: "edit-section",
      sectionId: section.section_id,
      content: "Conteúdo fictício revisado",
    });
    const undone = resumeEditorReducer(edited, { type: "undo" });
    const redone = resumeEditorReducer(undone, { type: "redo" });

    expect(edited.present.sections[1]?.content).toBe("Conteúdo fictício revisado");
    expect(undone.present.sections[1]?.content).toBe(section.content);
    expect(redone.present.sections[1]?.content).toBe("Conteúdo fictício revisado");
  });

  it("reorders without deleting master content and estimates at least one page", () => {
    const variant = structuredClone(mockVariant);
    variant.sections.push({
      ...structuredClone(variant.sections[1]!),
      section_id: "section-second",
      title: "Formação",
      position: 2,
    });
    const initial = createResumeEditorState(variant);
    const moved = resumeEditorReducer(initial, {
      type: "move-section",
      sectionId: "section-second",
      direction: -1,
    });

    expect(moved.present.sections.map((section) => section.section_id)).toEqual([
      "section-demo-contact",
      "section-demo-experience",
      "section-second",
      "section-demo-skills",
    ]);
    expect(moved.present.sections.map((section) => section.position)).toEqual([0, 1, 2, 3]);
    expect(approximatePageCount(moved.present, "A4")).toBeGreaterThanOrEqual(1);
  });

  it("keeps one contact block, first, whatever an import split it into", () => {
    const variant = structuredClone(mockVariant);
    const [contact, ...others] = variant.sections;
    variant.sections = [
      ...others,
      { ...contact!, content: "Ana Exemplo" },
      { ...contact!, section_id: "links", content: "exemplo.com/ana" },
    ];
    expect(contactText(variant.sections)).toBe("Ana Exemplo\nexemplo.com/ana");
    const edited = resumeEditorReducer(createResumeEditorState(variant), {
      type: "edit-contact",
      value: "Ana Exemplo\nana@example.com",
    }).present.sections;
    expect(edited.map((section) => section.section_type === "contact")).toEqual([
      true,
      false,
      false,
    ]);
    expect(contactText(edited)).toBe("Ana Exemplo\nana@example.com");
  });

  it("a restored browser draft stays dirty so autosave stores it", () => {
    const initial = createResumeEditorState(mockVariant);
    const restored = resumeEditorReducer(initial, {
      type: "replace",
      variant: mockVariant,
      dirty: true,
    });
    expect(restored.dirty).toBe(true);
    expect(resumeEditorReducer(initial, { type: "replace", variant: mockVariant }).dirty).toBe(
      false,
    );
  });
});

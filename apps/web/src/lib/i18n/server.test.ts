import { describe, expect, it } from "vitest";

import { enServer } from "./en-server";
import { createServerTranslator } from "./server";

const translate = createServerTranslator(enServer);

describe("API messages in English", () => {
  it("translates known messages anywhere in the answer, with their values", () => {
    expect(
      translate({
        ok: true,
        warnings: ["Captura não encontrada.", "Página 3 sem texto: é imagem."],
        data: { note: "2 de 3 requisitos tiveram evidência textual.", score: 4 },
      }),
    ).toEqual({
      ok: true,
      warnings: ["Capture not found.", "Página 3 sem texto: é imagem."],
      data: { note: "2 of 3 requirements had textual evidence.", score: 4 },
    });
  });

  it("leaves what the person wrote as it is", () => {
    const summary = "Coordenei a equipe e aprendi que Captura não encontrada. era um aviso.";
    expect(translate({ summary, title: "Análise" })).toEqual({ summary, title: "Análise" });
  });
});

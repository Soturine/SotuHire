import { readdirSync, readFileSync } from "node:fs";
import { join } from "node:path";
import ts from "typescript";
import { describe, expect, it } from "vitest";

import { en } from "./en";
import { fill } from "./fill";
import { sourceKey, tx } from "./tx";

/** Every text given to `tx` in the source, by reading the code rather than running it. */
function sourceTexts(directory: string, found = new Map<string, string>()): Map<string, string> {
  for (const entry of readdirSync(directory, { withFileTypes: true })) {
    const path = join(directory, entry.name);
    if (entry.isDirectory()) sourceTexts(path, found);
    else if (/\.tsx?$/.test(entry.name) && !/\.test\./.test(entry.name)) {
      const file = ts.createSourceFile(
        path,
        readFileSync(path, "utf8"),
        ts.ScriptTarget.Latest,
        true,
        entry.name.endsWith("x") ? ts.ScriptKind.TSX : ts.ScriptKind.TS,
      );
      const visit = (node: ts.Node) => {
        if (ts.isCallExpression(node) && node.expression.getText() === "tx") {
          const [text] = node.arguments;
          if (text && ts.isStringLiteralLike(text)) found.set(text.text, path);
        }
        if (ts.isTaggedTemplateExpression(node) && node.tag.getText() === "tx") {
          const { template } = node;
          const parts = ts.isNoSubstitutionTemplateLiteral(template)
            ? [template.text]
            : [template.head.text, ...template.templateSpans.map((span) => span.literal.text)];
          found.set(sourceKey(parts), path);
        }
        ts.forEachChild(node, visit);
      };
      visit(file);
    }
  }
  return found;
}

const texts = sourceTexts(join(process.cwd(), "src"));
const holes = (text: string) => (text.match(/\{\d+\}/g) ?? []).sort().join();

describe("English catalog", () => {
  it("has an English version of every interface text", () => {
    expect(texts.size).toBeGreaterThan(2000);
    expect([...texts].filter(([text]) => !(text in en))).toEqual([]);
  });

  it("keeps no text that the interface no longer uses", () => {
    expect(Object.keys(en).filter((text) => !texts.has(text))).toEqual([]);
  });

  it("keeps the same values in both languages", () => {
    expect(Object.entries(en).filter(([text, english]) => holes(text) !== holes(english))).toEqual(
      [],
    );
  });
});

describe("tx", () => {
  it("reads as Portuguese when the page is in Portuguese", () => {
    expect(tx("Salvar")).toBe("Salvar");
    expect(tx`Movida para ${"Oferta"}.`).toBe("Movida para Oferta.");
  });

  it("shows nothing for an absent value, never the word undefined", () => {
    expect(fill("a {0} b {1}{2}", [undefined, null, false])).toBe("a  b ");
  });
});

describe("loading the English catalog", () => {
  /** Files a module needs before it can run (type imports are erased). */
  const needs = (file: string, found = new Set<string>()): Set<string> => {
    const code = readFileSync(join(process.cwd(), "src/lib/i18n", file), "utf8");
    for (const [, name] of code.matchAll(/^(?:import|export) (?!type)[^;]*?from "\.\/([\w-]+)"/gm))
      if (name && !found.has(`${name}.ts`)) {
        found.add(`${name}.ts`);
        needs(`${name}.ts`, found);
      }
    return found;
  };

  it("never waits for a module that waits for it", () => {
    const code = readFileSync(join(process.cwd(), "src/lib/i18n/tx.ts"), "utf8");
    const awaited = [...code.matchAll(/import\("\.\/([\w-]+)"\)/g)].map(([, name]) => `${name}.ts`);
    expect(awaited).toHaveLength(3);
    expect(awaited.filter((file) => needs(file).has("tx.ts"))).toEqual([]);
  });
});

describe("counted texts", () => {
  it("follows the last number before the choice", () => {
    expect(fill("{0} [vaga|vagas]", [1])).toBe("1 vaga");
    expect(fill("{0} [vaga|vagas]", [0])).toBe("0 vagas");
    expect(fill("{0} de {1} [fato|fatos], {2} [fonte|fontes]", [1, 3, 1])).toBe(
      "1 de 3 fatos, 1 fonte",
    );
  });
});

it("no interface text leaves the plural to the reader", () => {
  const texts = [...Object.keys(en), ...Object.values(en)];
  expect(texts.filter((text) => /[a-zç]\((?:s|ões|es|is)\)/.test(text))).toEqual([]);
});

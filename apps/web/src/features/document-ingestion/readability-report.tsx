import { AlertTriangle, CheckCircle2, FileX2, Info } from "lucide-react";
import { useEffect, useState } from "react";
import type { DocumentPage, DocumentReadability, ReadabilityFinding } from "@/lib/api/types";
import { cn } from "@/lib/utils";
import { tx } from "@/lib/i18n/tx";

const TONE = {
  problem: { icon: FileX2, cls: "text-destructive-strong", label: tx("Faltou conteúdo") },
  attention: { icon: AlertTriangle, cls: "text-warning-strong", label: tx("Atenção") },
  info: { icon: Info, cls: "text-muted-foreground", label: tx("Para saber") },
} satisfies Record<ReadabilityFinding["severity"], { icon: unknown; cls: string; label: string }>;

const REASON = {
  page_number: tx("número de página"),
  repeated_header_or_footer: tx("cabeçalho ou rodapé repetido"),
  hidden_text: tx("texto oculto no Word, que não aparece na página"),
} satisfies Record<DocumentReadability["omitted"][number]["reason"], string>;

/** One sentence: was everything read? "complete" only when no content is known to be missing. */
export function readingSummary(readability: DocumentReadability): {
  tone: "ok" | "attention" | "problem";
  text: string;
} {
  if (readability.words === 0) return { tone: "problem", text: tx("Nenhum texto foi lido") };
  const missing = readability.findings.filter((item) => item.severity === "problem");
  if (missing.length > 0) {
    const pages = [...new Set(missing.flatMap((item) => item.pages))];
    return {
      tone: "problem",
      text: pages.length ? tx`Faltou a página ${pages.join(", ")}` : tx("Faltou parte do texto"),
    };
  }
  return readability.findings.some((item) => item.severity === "attention")
    ? { tone: "attention", text: tx("Lido, com ressalvas") }
    : { tone: "ok", text: tx("Lido por inteiro") };
}

export function ReadabilityReport({ readability }: { readability: DocumentReadability }) {
  const { findings, omitted, links } = readability;
  return (
    <div className="space-y-3 text-sm" data-testid="readability-report">
      <p className="text-xs text-muted-foreground">{tx`${readability.words} [palavra|palavras] em ${readability.pages_with_text} de ${readability.pages_total} [página|páginas] · leitor ${readability.parser}`}</p>
      {findings.length === 0 ? (
        <p className="flex items-start gap-2">
          <CheckCircle2 aria-hidden className="mt-0.5 h-4 w-4 shrink-0 text-success-strong" />
          {tx("Nenhum problema de leitura encontrado neste arquivo.")}
        </p>
      ) : (
        <ul className="space-y-2">
          {findings.map((finding) => {
            const tone = TONE[finding.severity];
            const Icon = tone.icon;
            return (
              <li key={finding.code} className="flex items-start gap-2">
                <Icon aria-hidden className={cn("mt-0.5 h-4 w-4 shrink-0", tone.cls)} />
                <span>
                  <span className="sr-only">{tone.label}: </span>
                  {finding.message}
                </span>
              </li>
            );
          })}
        </ul>
      )}
      {omitted.length > 0 && (
        <details className="rounded-lg border px-3 py-2">
          <summary className="cursor-pointer text-xs font-medium">{tx`${omitted.length} [linha|linhas] deixadas de fora de propósito`}</summary>
          <ul className="mt-2 space-y-1 text-xs text-muted-foreground">
            {omitted.map((item, index) => (
              <li key={index}>
                {tx`Página ${item.page} · ${REASON[item.reason]}:`}{" "}
                <span className="font-mono">{item.text}</span>
              </li>
            ))}
          </ul>
        </details>
      )}
      {links.length > 0 && (
        <details className="rounded-lg border px-3 py-2">
          <summary className="cursor-pointer text-xs font-medium">{tx`${links.length} [link|links] no arquivo`}</summary>
          <ul className="mt-2 space-y-1 break-all font-mono text-xs text-muted-foreground">
            {links.map((link) => (
              <li key={link}>{link}</li>
            ))}
          </ul>
        </details>
      )}
    </div>
  );
}

/** The person's own file beside the text that came out of it. The file never leaves the page. */
export function OriginalBesideText({ file, pages }: { file: File | null; pages: DocumentPage[] }) {
  const [url, setUrl] = useState("");
  const isPdf = Boolean(file?.name.toLowerCase().endsWith(".pdf"));

  useEffect(() => {
    if (!file || !isPdf) return;
    // The type is fixed here: whatever the file contains, the browser opens it as a PDF only.
    const created = URL.createObjectURL(new Blob([file], { type: "application/pdf" }));
    setUrl(created);
    return () => URL.revokeObjectURL(created);
  }, [file, isPdf]);

  return (
    <div className={cn("grid gap-4", isPdf && "lg:grid-cols-2")}>
      {isPdf && url && (
        <figure className="min-w-0">
          <figcaption className="mb-2 text-xs font-semibold">{tx("Seu arquivo")}</figcaption>
          <iframe
            title={tx`Arquivo original: ${file?.name ?? ""}`}
            src={`${url}#toolbar=0&navpanes=0&view=FitH`}
            className="h-[32rem] w-full rounded-lg border bg-muted"
          />
        </figure>
      )}
      <div className="min-w-0">
        <p className="mb-2 text-xs font-semibold">{tx("O que foi lido, nesta ordem")}</p>
        <div
          tabIndex={0}
          role="region"
          aria-label={tx("Texto extraído do arquivo")}
          className="h-[32rem] space-y-4 overflow-y-auto rounded-lg border bg-surface p-4"
        >
          {pages.map((page) => (
            <div key={page.number}>
              {pages.length > 1 && (
                <p className="mb-1 text-xs font-medium text-muted-foreground">{tx`Página ${page.number}`}</p>
              )}
              {page.text.trim() ? (
                <p className="whitespace-pre-wrap text-sm leading-relaxed">{page.text}</p>
              ) : (
                <p className="text-sm text-destructive-strong">
                  {tx("Nada foi lido nesta página.")}
                </p>
              )}
            </div>
          ))}
        </div>
        {file && !isPdf && (
          <p className="mt-2 text-xs text-muted-foreground">
            {tx("O navegador só mostra PDF. Compare com o arquivo aberto no seu editor.")}
          </p>
        )}
      </div>
    </div>
  );
}

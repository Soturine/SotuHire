import { AlertTriangle, CheckCircle2, FileUp, Loader2 } from "lucide-react";
import { useState } from "react";
import { useApi } from "@/lib/api/hooks";
import { useApiMode } from "@/lib/api/mode";
import type { MasterResume, ResumeIngestionResult } from "@/lib/api/types";
import { OriginalBesideText, ReadabilityReport, readingSummary } from "./readability-report";
import { toast } from "@/lib/notify";
import { tx } from "@/lib/i18n/tx";

const MAX_BYTES = 10 * 1024 * 1024;

function countEntries(resume: MasterResume): number {
  return resume.sections.reduce((total, section) => total + section.entries.length, 0);
}

export async function fileToBase64(file: File): Promise<string> {
  const bytes = new Uint8Array(await file.arrayBuffer());
  let binary = "";
  for (let offset = 0; offset < bytes.length; offset += 32_768) {
    binary += String.fromCharCode(...bytes.subarray(offset, offset + 32_768));
  }
  return btoa(binary);
}

export function ResumeImport({
  onImported,
  current,
}: {
  onImported: (resume: MasterResume) => void;
  /** The Master Resume in use, when there is one: adopting the import replaces it. */
  current?: MasterResume | null;
}) {
  const api = useApi();
  const { mode } = useApiMode();
  const [file, setFile] = useState<File | null>(null);
  const [result, setResult] = useState<ResumeIngestionResult | null>(null);
  const [includedEntryIds, setIncludedEntryIds] = useState<Set<string>>(new Set());
  const [reviewConfirmed, setReviewConfirmed] = useState(false);
  const [replaceConfirmed, setReplaceConfirmed] = useState(false);
  const [busy, setBusy] = useState<"ingest" | "save" | null>(null);

  async function inspect(): Promise<void> {
    if (!file) return;
    if (file.size > MAX_BYTES) {
      toast.error(tx("O arquivo excede o limite local de 10 MiB."));
      return;
    }
    setBusy("ingest");
    try {
      const imported = await api.resumeStudioIngest(file.name, await fileToBase64(file));
      setResult(imported);
      setIncludedEntryIds(
        new Set(
          imported.master_resume_draft.sections.flatMap((section) =>
            section.entries.map((entry) => entry.entry_id),
          ),
        ),
      );
      setReviewConfirmed(false);
      setReplaceConfirmed(false);
      toast.success(
        mode === "demo"
          ? tx("DEMO: prévia fictícia criada; nenhum dado real foi alterado.")
          : tx("Documento extraído localmente. Revise antes de adotar o rascunho."),
      );
    } catch (error) {
      toast.error(error instanceof Error ? error.message : String(error));
    } finally {
      setBusy(null);
    }
  }

  async function adopt(): Promise<void> {
    if (!result) return;
    if (!reviewConfirmed) {
      toast.warning(tx("Confirme a revisão dos blocos antes de criar o Currículo Mestre."));
      return;
    }
    if (current && !replaceConfirmed) {
      toast.warning(tx("Confirme que este currículo substitui o Currículo Mestre atual."));
      return;
    }
    if (includedEntryIds.size === 0) {
      toast.warning(tx("Selecione ao menos um bloco para o Currículo Mestre."));
      return;
    }
    setBusy("save");
    try {
      const reviewedResume: MasterResume = {
        ...result.master_resume_draft,
        raw_text: result.master_resume_draft.sections
          .flatMap((section) => section.entries)
          .filter((entry) => includedEntryIds.has(entry.entry_id))
          .map((entry) => entry.content)
          .filter(Boolean)
          .join("\n\n"),
        sections: result.master_resume_draft.sections.map((section) => ({
          ...section,
          entries: section.entries.map((entry) => {
            const accepted = includedEntryIds.has(entry.entry_id);
            return {
              ...entry,
              enabled: accepted,
              confirmed_by_user: accepted,
              review_status: accepted ? ("confirmed" as const) : ("rejected" as const),
            };
          }),
        })),
      };
      const saved = await api.resumeStudioSaveMaster(reviewedResume, current ?? undefined);
      onImported(saved.resume);
      toast.success(
        mode === "demo"
          ? tx("DEMO: alteração apenas simulada; nenhum currículo real foi salvo.")
          : tx("Rascunho adotado como Currículo Mestre."),
      );
    } catch (error) {
      toast.error(error instanceof Error ? error.message : String(error));
    } finally {
      setBusy(null);
    }
  }

  const empty = result?.document.status === "rejected";

  return (
    <section className="rounded-2xl border bg-card p-5 shadow-[var(--shadow-soft)]">
      <div className="flex flex-wrap items-start justify-between gap-3">
        <div>
          <p className="text-[10px] font-bold uppercase tracking-[0.18em] text-accent-strong">
            {tx("Ingestão segura")}
          </p>
          <h2 className="mt-1 text-display text-lg">{tx("Importar e revisar")}</h2>
          <p className="mt-1 text-xs text-muted-foreground">
            {tx("PDF, DOCX, HTML, TXT ou JSON Resume · até 10 MiB · sem macros, scripts ou rede.")}
          </p>
        </div>
        <label className="inline-flex cursor-pointer items-center gap-2 rounded-md border px-3 py-2 text-xs font-semibold hover:bg-muted">
          <FileUp className="h-4 w-4" /> {tx("Escolher arquivo")}
          <input
            type="file"
            className="sr-only"
            accept=".pdf,.docx,.html,.htm,.txt,.json"
            onChange={(event) => {
              setFile(event.target.files?.[0] ?? null);
              setResult(null);
            }}
          />
        </label>
      </div>

      {mode === "demo" && (
        <p className="mt-4 rounded-lg border border-warning/30 bg-warning/10 p-3 text-xs">
          <strong>{tx("DEMO:")}</strong>{" "}
          {tx("a leitura é simulada e nenhum dado real é enviado ou persistido.")}
        </p>
      )}

      {file && (
        <div className="mt-4 flex flex-wrap items-center justify-between gap-3 rounded-lg bg-muted/40 p-3 text-xs">
          <span>
            <strong>{file.name}</strong> {tx`· ${(file.size / 1024).toFixed(1)} KiB`}
          </span>
          <button
            type="button"
            onClick={inspect}
            disabled={Boolean(busy)}
            className="inline-flex items-center gap-2 rounded-md bg-primary px-3 py-2 font-semibold text-primary-foreground disabled:opacity-50"
          >
            {busy === "ingest" && <Loader2 className="h-3.5 w-3.5 animate-spin" />}
            {tx("Extrair com segurança")}
          </button>
        </div>
      )}

      {result && (
        <div className="mt-4 space-y-3 rounded-xl border p-4">
          <div className="flex flex-wrap items-center justify-between gap-2 text-xs">
            <span className="inline-flex items-center gap-1.5 font-semibold">
              {readingSummary(result.document.readability).tone === "ok" ? (
                <CheckCircle2 className="h-4 w-4 text-success-strong" />
              ) : (
                <AlertTriangle className="h-4 w-4 text-warning-strong" />
              )}
              {readingSummary(result.document.readability).text}
            </span>
            <code title={tx("Hash SHA-256 do arquivo de origem")}>
              SHA-256 {result.document.source_hash.slice(0, 12)}…
            </code>
          </div>
          <ReadabilityReport readability={result.document.readability} />
          <details className="rounded-lg border p-3">
            <summary className="cursor-pointer text-xs font-semibold">
              {tx("Comparar o arquivo com o texto lido")}
            </summary>
            <div className="mt-3">
              <OriginalBesideText
                file={mode === "demo" ? null : file}
                pages={result.document.pages}
              />
            </div>
          </details>
          {empty && (
            <p role="alert" className="text-sm font-medium text-destructive-strong">
              {tx(
                "Não há texto para importar. Exporte o currículo de novo a partir do editor de texto e tente outra vez.",
              )}
            </p>
          )}
          <div className="space-y-2" data-testid="ingestion-block-review" hidden={empty}>
            <p className="text-xs font-semibold">{tx("Revisão de blocos")}</p>
            {result.master_resume_draft.sections.flatMap((section) =>
              section.entries.map((entry) => (
                <label
                  key={entry.entry_id}
                  className="flex items-start gap-3 rounded-lg bg-muted/40 p-3 text-xs leading-5"
                >
                  <input
                    type="checkbox"
                    checked={includedEntryIds.has(entry.entry_id)}
                    onChange={() => {
                      setIncludedEntryIds((current) => {
                        const next = new Set(current);
                        if (next.has(entry.entry_id)) next.delete(entry.entry_id);
                        else next.add(entry.entry_id);
                        return next;
                      });
                      setReviewConfirmed(false);
                    }}
                  />
                  <span>
                    <strong>{entry.title || section.title}</strong>
                    <span className="mt-1 block whitespace-pre-wrap">{entry.content}</span>
                  </span>
                </label>
              )),
            )}
          </div>
          <details className="rounded-lg border p-3 text-xs" data-testid="ingestion-provenance">
            <summary className="cursor-pointer font-semibold">
              {tx("De onde veio cada página")}
            </summary>
            <ul className="mt-2 space-y-1 text-muted-foreground">
              {result.document.provenance.slice(0, 6).map((item) => (
                <li key={`${item.source_ref}-${JSON.stringify(item.location)}`}>
                  {item.extraction_method} · {item.source} · {item.source_ref}
                  {Object.keys(item.location).length > 0
                    ? ` · ${Object.entries(item.location)
                        .map(([key, value]) => `${key}=${value}`)
                        .join(", ")}`
                    : ""}
                </li>
              ))}
            </ul>
          </details>
          <label className="flex items-start gap-2 text-xs">
            <input
              type="checkbox"
              checked={reviewConfirmed}
              onChange={(event) => setReviewConfirmed(event.target.checked)}
            />
            {tx(
              "Revisei os blocos selecionados; eles podem entrar como evidência confirmada no Currículo Mestre.",
            )}
          </label>
          {current && (
            <div
              role="alert"
              data-testid="master-replace-warning"
              className="space-y-2 rounded-lg border border-warning/40 bg-warning/10 p-3 text-xs"
            >
              <p className="flex items-start gap-2 font-semibold">
                <AlertTriangle aria-hidden className="mt-0.5 h-3.5 w-3.5 shrink-0" />
                {tx("Isto substitui o Currículo Mestre atual")}
              </p>
              <p>{tx`“${current.title || tx("Currículo Mestre")}” (${countEntries(current)} blocos) deixa de ser o Mestre usado nas variantes novas e no Application Lab. Ele não é apagado: continua guardado no banco local e nos backups, e as variantes já criadas não mudam. Para trazer só itens novos, use as atualizações do Perfil.`}</p>
              <label className="flex items-start gap-2">
                <input
                  type="checkbox"
                  data-testid="master-replace-confirm"
                  checked={replaceConfirmed}
                  onChange={(event) => setReplaceConfirmed(event.target.checked)}
                />
                {tx("Quero substituir o Currículo Mestre atual por este currículo.")}
              </label>
            </div>
          )}
          <button
            type="button"
            onClick={adopt}
            disabled={
              Boolean(busy) ||
              !reviewConfirmed ||
              includedEntryIds.size === 0 ||
              Boolean(current && !replaceConfirmed)
            }
            className="inline-flex items-center gap-2 rounded-md border px-3 py-2 text-xs font-semibold hover:bg-muted disabled:opacity-50"
          >
            {busy === "save" && <Loader2 className="h-3.5 w-3.5 animate-spin" />}
            {current
              ? tx("Substituir o Currículo Mestre")
              : tx("Adotar rascunho como Currículo Mestre")}
          </button>
        </div>
      )}
    </section>
  );
}

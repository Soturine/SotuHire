import { createFileRoute, Link } from "@tanstack/react-router";
import { useMutation } from "@tanstack/react-query";
import { ArrowRight, FileUp, Loader2, PlayCircle, RotateCcw, ScanSearch, X } from "lucide-react";
import { useRef, useState } from "react";
import { AppShell } from "@/components/app-shell";
import { AnalysisStateNote, ProviderBadge } from "@/components/provider-badge";
import { SectionCard } from "@/components/section-card";
import { ErrorState, LoadingState } from "@/components/states";
import { useAiReader, whatIsSent } from "@/features/ats/ai-reader";
import { AdherenceSection, AtsAnswers, StructureSection } from "@/features/ats/ats-report";
import {
  OriginalBesideText,
  ReadabilityReport,
} from "@/features/document-ingestion/readability-report";
import { fileToBase64 } from "@/features/document-ingestion/resume-import";
import { useApi } from "@/lib/api/hooks";
import { useApiMode } from "@/lib/api/mode";
import type { AdherenceItem, AtsReview, ResumeFileReading } from "@/lib/api/types";
import { toast } from "@/lib/notify";
import { SAMPLE_JOB, SAMPLE_RESUME } from "@/mocks/samples";
import { tx } from "@/lib/i18n/tx";
import { ONLINE_DEMO } from "@/lib/online-demo";

export const Route = createFileRoute("/ats")({
  head: () => ({ meta: [{ title: tx("Análise ATS — SotuHire") }] }),
  component: AtsPage,
});

const MAX_BYTES = 10 * 1024 * 1024;
const FIELD =
  "h-56 w-full resize-y rounded-lg border border-input bg-card p-3 text-sm leading-relaxed outline-none focus:border-accent/50 focus:ring-2 focus:ring-accent/20";
const SECONDARY =
  "inline-flex items-center gap-1.5 rounded-md border border-input bg-card px-3 py-1.5 text-xs font-medium hover:bg-muted";

type Texts = { resume: string; job: string };

function AtsPage() {
  const api = useApi();
  const { mode } = useApiMode();
  const [resume, setResume] = useState("");
  const [job, setJob] = useState("");
  const [file, setFile] = useState<File | null>(null);
  const [reading, setReading] = useState<ResumeFileReading | null>(null);
  const input = useRef<HTMLInputElement>(null);
  const aiReader = useAiReader();
  // The answer on screen while it is made again: without it the page would jump under the person.
  const [before, setBefore] = useState<AtsReview>();

  const analysis = useMutation({
    mutationFn: (texts: Texts) =>
      api.atsAnalyze({ resume_text: texts.resume, job_text: texts.job }),
    onError: (error: Error) => toast.error(error.message),
    onSettled: () => setBefore(undefined),
  });
  const reader = useMutation({
    mutationFn: async (chosen: File) => api.resumeReadFile(chosen.name, await fileToBase64(chosen)),
    onSuccess: (read, chosen) => {
      // Sample data beside the person's own file would look like a wrong reading of it.
      setFile(mode === "demo" ? null : chosen);
      setReading(read);
      setResume(read.pages.map((page) => page.text).join("\n"));
      analysis.reset();
    },
    onError: (error: Error) => toast.error(error.message),
  });

  // A model only suggested it. The fact exists from here on because the person said so.
  const confirm = useMutation({
    mutationFn: (item: AdherenceItem) =>
      api.profileAddItem({
        type: "technical_skill",
        title: item.requirement,
        description: item.evidence,
        evidence: item.evidence,
      }),
    onSuccess: (_saved, item) => {
      toast.success(tx`${item.requirement} está no seu Perfil.`);
      setBefore(analysis.data);
      if (analysis.variables) analysis.mutate(analysis.variables);
    },
    onError: (error: Error) => toast.error(error.message),
  });

  const choose = (chosen: File | undefined) => {
    if (!chosen) return;
    if (chosen.size > MAX_BYTES) {
      toast.error(tx("O arquivo passa do limite de 10 MiB."));
      return;
    }
    reader.mutate(chosen);
  };
  const forgetFile = () => {
    setFile(null);
    setReading(null);
    if (input.current) input.current.value = "";
  };
  const runDemo = () => {
    forgetFile();
    setResume(SAMPLE_RESUME);
    setJob(SAMPLE_JOB);
    analysis.mutate({ resume: SAMPLE_RESUME, job: SAMPLE_JOB });
  };

  const result = analysis.data ?? before;
  const starting = analysis.isPending && !before;
  const changed =
    result && (analysis.variables?.resume !== resume || analysis.variables?.job !== job);

  return (
    <AppShell
      title={tx("Análise ATS")}
      description={tx(
        "Veja se o arquivo é legível, se está bem montado e o que ele mostra para uma vaga.",
      )}
      actions={
        <>
          <button type="button" onClick={runDemo} className={SECONDARY}>
            <PlayCircle aria-hidden className="h-3.5 w-3.5" /> {tx("Rodar demo")}
          </button>
          <button
            type="button"
            onClick={() => {
              forgetFile();
              setResume("");
              setJob("");
              analysis.reset();
            }}
            className={SECONDARY}
          >
            <RotateCcw aria-hidden className="h-3.5 w-3.5" /> {tx("Limpar")}
          </button>
        </>
      }
    >
      <div className="grid gap-6 lg:grid-cols-2">
        <SectionCard
          title={tx("Currículo")}
          actions={
            <label className="inline-flex cursor-pointer items-center gap-1.5 rounded-md border border-input bg-card px-2.5 py-1 text-xs font-medium focus-within:ring-2 focus-within:ring-ring hover:bg-muted">
              {reader.isPending ? (
                <Loader2 aria-hidden className="h-3.5 w-3.5 animate-spin" />
              ) : (
                <FileUp aria-hidden className="h-3.5 w-3.5" />
              )}
              {reader.isPending ? tx("Lendo…") : tx("Ler arquivo")}
              <input
                ref={input}
                type="file"
                className="sr-only"
                accept=".pdf,.docx,.html,.htm,.txt,.json"
                disabled={reader.isPending}
                onChange={(event) => choose(event.target.files?.[0])}
              />
            </label>
          }
        >
          {file && (
            <p className="mb-2 flex items-center justify-between gap-2 rounded-md bg-muted/60 px-3 py-1.5 text-xs">
              <span className="min-w-0 truncate">
                {tx("Texto lido de")} <strong>{file.name}</strong>
              </span>
              <button type="button" onClick={forgetFile} aria-label={tx`Esquecer ${file.name}`}>
                <X aria-hidden className="h-3.5 w-3.5" />
              </button>
            </p>
          )}
          <textarea
            aria-label={tx("Texto do currículo")}
            value={resume}
            onChange={(event) => setResume(event.target.value)}
            placeholder={tx("Leia um PDF ou DOCX, ou cole o texto aqui.")}
            className={FIELD}
          />
        </SectionCard>
        <SectionCard title={tx("Vaga")}>
          <textarea
            aria-label={tx("Descrição da vaga")}
            value={job}
            onChange={(event) => setJob(event.target.value)}
            placeholder={tx("Cole o anúncio completo, com os requisitos.")}
            className={FIELD}
          />
        </SectionCard>
      </div>

      <div className="mt-4 flex flex-wrap items-center justify-between gap-3">
        <p className="max-w-prose text-xs text-muted-foreground">
          {mode === "demo"
            ? tx(
                "Nesta demonstração, nem o arquivo nem os textos são lidos: a resposta já vem pronta.",
              )
            : tx(
                "O arquivo é lido neste computador e não fica guardado. O resultado é uma conferência local: não reproduz o sistema de nenhuma empresa nem prevê contratação.",
              )}
          {aiReader && (
            <>
              {" "}
              {whatIsSent(aiReader)}{" "}
              <Link to="/settings" hash="ia" className="font-semibold underline">
                {tx("Mudar em Configurações")}
              </Link>
            </>
          )}
        </p>
        <button
          type="button"
          onClick={() => analysis.mutate({ resume, job })}
          disabled={analysis.isPending || !resume.trim() || !job.trim()}
          className="inline-flex items-center gap-1.5 rounded-md bg-primary px-4 py-2 text-sm font-semibold text-primary-foreground hover:opacity-90 disabled:opacity-50"
        >
          <ScanSearch aria-hidden className="h-4 w-4" />
          {analysis.isPending ? tx("Analisando…") : tx("Analisar currículo")}
        </button>
      </div>

      <div className="mt-8 space-y-6" aria-live="polite">
        {starting ? (
          <LoadingState label={tx("Comparando currículo e vaga…")} />
        ) : analysis.isError ? (
          <ErrorState
            error={analysis.error}
            onRetry={() => analysis.variables && analysis.mutate(analysis.variables)}
          />
        ) : result ? (
          <>
            {mode === "demo" && (
              <p
                data-testid="ats-sample"
                className="rounded-md bg-highlight px-3 py-2 text-sm text-highlight-foreground"
              >
                <strong className="font-semibold">{tx("Resultado de exemplo.")}</strong>{" "}
                {tx("Ele é sempre este, mude ou não os textos acima.")}{" "}
                {ONLINE_DEMO
                  ? tx("Para analisar o seu currículo, use o SotuHire instalado.")
                  : tx("Para analisar o seu currículo, conecte a API local em Configurações.")}
              </p>
            )}
            {changed && mode !== "demo" && (
              <p className="rounded-md bg-highlight px-3 py-2 text-sm text-highlight-foreground">
                {tx("Você mudou o texto depois desta análise. Analise de novo para atualizar.")}
              </p>
            )}
            <AtsAnswers report={result.report} readability={reading?.readability ?? null} />
            {result.report.adherence && (
              <AdherenceSection
                adherence={result.report.adherence}
                onSame={(item) => confirm.mutate(item)}
                pending={confirm.isPending || analysis.isPending}
              />
            )}
            {result.report.structure && <StructureSection structure={result.report.structure} />}
          </>
        ) : null}

        {reading && (
          <SectionCard
            title={tx("Leitura do arquivo")}
            description={tx(
              "Compare com o original. Se algo saiu da ordem aqui, outros leitores também podem errar.",
            )}
          >
            <div className="space-y-5">
              <ReadabilityReport readability={reading.readability} />
              <OriginalBesideText file={file} pages={reading.pages} />
            </div>
          </SectionCard>
        )}

        {result && !starting && (
          <SectionCard
            title={tx("Próximo passo")}
            actions={
              <ProviderBadge
                provider={result.provider_used}
                mode={result.analysis_mode}
                fallback={result.fallback_used}
              />
            }
          >
            <p className="max-w-prose text-sm">
              {tx(
                "Leve para o currículo só o que é verdade. O que aparece como “Só no Perfil” já foi confirmado por você e costuma ser o ajuste mais rápido.",
              )}
            </p>
            {result.ai_insights && result.ai_insights.length > 0 && (
              <ul className="mt-3 list-disc space-y-1 pl-5 text-sm">
                {result.ai_insights.map((insight) => (
                  <li key={insight}>{insight}</li>
                ))}
              </ul>
            )}
            <Link
              to="/tailor"
              className="mt-4 inline-flex items-center gap-1.5 rounded-md bg-primary px-4 py-2 text-sm font-semibold text-primary-foreground hover:opacity-90"
            >
              {tx("Ajustar currículo para a vaga")} <ArrowRight aria-hidden className="h-4 w-4" />
            </Link>
            <AnalysisStateNote
              provider={result.provider_used}
              mode={result.analysis_mode}
              fallback={result.fallback_used}
              model={result.model_used || result.model}
              warnings={result.warnings}
              trace={result}
            />
          </SectionCard>
        )}
      </div>
    </AppShell>
  );
}

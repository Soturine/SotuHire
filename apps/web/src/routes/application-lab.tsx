import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { createFileRoute, Link, useNavigate, useRouterState } from "@tanstack/react-router";
import { Check, Loader2, Plus, RotateCcw } from "lucide-react";
import { useEffect, useState, type ReactNode } from "react";

import { AppShell } from "@/components/app-shell";
import { SectionCard } from "@/components/section-card";
import { EmptyState, ErrorState, LoadingState } from "@/components/states";
import { Button } from "@/components/ui/button";
import { SideScroll } from "@/components/ui/side-scroll";
import { ApplicationKitReview } from "@/features/application-lab/application-kit-review";
import { JobPicker } from "@/features/application-lab/job-picker";
import { ResumeForJob } from "@/features/application-lab/resume-for-job";
import {
  answered,
  currentAnalysis,
  STAGE_LABEL,
  STAGES,
  stageStates,
  type Stage,
  type StageState,
} from "@/features/application-lab/stages";
import { useAiReader, whatIsSent } from "@/features/ats/ai-reader";
import { AdherenceSection, AtsAnswers } from "@/features/ats/ats-report";
import { providerName } from "@/lib/api/provider-name";
import { keepSaved } from "@/lib/api/keep";
import { useApi } from "@/lib/api/hooks";
import { useApiMode } from "@/lib/api/mode";
import type {
  ApplicationKitItem,
  ApplicationLabDetail,
  ApplicationLabJob,
  ApplicationSuggestion,
  MasterResume,
} from "@/lib/api/types";
import { formatDate } from "@/lib/i18n";
import { pageLocale, tx } from "@/lib/i18n/tx";
import { showError, toast } from "@/lib/notify";
import { cn } from "@/lib/utils";

type LabSearch = {
  capture_id?: string;
  job_snapshot_id?: string;
  novo?: boolean;
  sessao?: string;
};

const text = (value: unknown) => (typeof value === "string" && value ? value : undefined);

export const Route = createFileRoute("/application-lab")({
  validateSearch: (search: Record<string, unknown>): LabSearch => ({
    capture_id: text(search.capture_id),
    job_snapshot_id: text(search.job_snapshot_id),
    novo: search.novo === true || search.novo === "1" || search.novo === 1 || undefined,
    sessao: text(search.sessao),
  }),
  head: () => ({ meta: [{ title: tx("Preparar candidatura — SotuHire") }] }),
  component: ApplicationLabPage,
});

const jobName = (job: ApplicationLabJob | null | undefined) =>
  job ? [job.title, job.organization].filter(Boolean).join(" — ") : "";

function ApplicationLabPage() {
  const api = useApi();
  const { mode, baseUrl } = useApiMode();
  const search = Route.useSearch();
  const navigate = useNavigate();
  const qc = useQueryClient();

  const sessionsQ = useQuery({
    queryKey: ["application-lab-sessions", mode, baseUrl],
    queryFn: () => api.applicationLabSessions(),
  });
  const masterQ = useQuery({
    queryKey: ["resume-studio-master", mode, baseUrl],
    queryFn: () => api.resumeStudioMaster(),
    retry: false,
  });
  const sessions = (sessionsQ.data?.items ?? []).filter((item) => item.status !== "cancelled");
  // the address names the preparation, so a reload or a shared bookmark reopens the same one
  const sessionId = search.sessao ?? (search.novo ? undefined : sessions[0]?.session_id);
  const detailKey = ["application-lab-session", mode, baseUrl, sessionId] as const;
  const detailQ = useQuery({
    queryKey: detailKey,
    queryFn: () => api.applicationLabSession(sessionId!),
    enabled: Boolean(sessionId),
  });
  const detail = detailQ.data;

  const open = (session: string, stage?: Stage) =>
    void navigate({ to: ".", search: { sessao: session }, hash: stage, hashScrollIntoView: false });

  const start = useMutation({
    mutationFn: async (jobSnapshotId: string) => {
      const created = await api.applicationLabCreate({
        master_resume_id: masterQ.data?.resume.master_resume_id,
        job_snapshot_id: jobSnapshotId,
      });
      const id = created.session.session_id;
      qc.setQueryData(["application-lab-session", mode, baseUrl, id], created);
      try {
        qc.setQueryData(
          ["application-lab-session", mode, baseUrl, id],
          await api.applicationLabAnalyze(id),
        );
      } catch (error) {
        showError(error as Error); // the preparation exists: its own page offers to compare again
      }
      return id;
    },
    onSuccess: (id) => {
      void qc.invalidateQueries({ queryKey: ["application-lab-sessions"] });
      open(id, "analise");
    },
    onError: showError,
  });

  return (
    <AppShell
      title={tx("Preparar candidatura")}
      description={tx("Da vaga ao currículo certo, com cada mudança sob a sua decisão.")}
      actions={
        sessionId && !search.novo ? (
          <>
            {sessions.length > 1 && (
              <select
                aria-label={tx("Outra preparação")}
                value={sessionId}
                onChange={(event) => open(event.target.value)}
                className="h-9 max-w-64 rounded-lg border border-input bg-card px-2.5 text-sm"
              >
                {sessions.map((item) => {
                  const job = sessionsQ.data?.jobs?.find(
                    (one) => one.job_snapshot_id === item.job_snapshot_id,
                  );
                  return (
                    <option key={item.session_id} value={item.session_id}>
                      {[jobName(job), formatDate(item.updated_at, pageLocale)]
                        .filter(Boolean)
                        .join(", ")}
                    </option>
                  );
                })}
              </select>
            )}
            <Button variant="outline" asChild>
              <Link to="/application-lab" search={{ novo: true }}>
                <Plus aria-hidden /> {tx("Preparar outra vaga")}
              </Link>
            </Button>
          </>
        ) : undefined
      }
    >
      {sessionsQ.isLoading || masterQ.isLoading ? (
        <LoadingState label={tx("Abrindo suas preparações…")} />
      ) : sessionsQ.isError ? (
        <ErrorState error={sessionsQ.error} onRetry={() => void sessionsQ.refetch()} />
      ) : start.isPending ? (
        <LoadingState label={tx("Comparando a vaga com o seu currículo…")} />
      ) : !sessionId ? (
        <Start
          key={search.job_snapshot_id}
          fromExtension={Boolean(search.capture_id)}
          initialJob={search.job_snapshot_id ?? (mode === "demo" ? "job-snapshot-demo" : "")}
          master={masterQ.data?.resume}
          previous={(job) => sessions.find((item) => item.job_snapshot_id === job)?.session_id}
          onOpen={(id) => open(id)}
          onStart={(job) => start.mutate(job)}
        />
      ) : detailQ.isLoading ? (
        <LoadingState label={tx("Abrindo a preparação…")} />
      ) : detailQ.isError || !detail ? (
        <ErrorState error={detailQ.error} onRetry={() => void detailQ.refetch()} />
      ) : (
        <Preparation
          key={sessionId}
          detail={detail}
          master={masterQ.data?.resume}
          captureId={search.capture_id}
          onDetail={(change) =>
            keepSaved<ApplicationLabDetail>(qc, detailKey, (current) => current && change(current))
          }
          onSessions={() => void qc.invalidateQueries({ queryKey: ["application-lab-sessions"] })}
        />
      )}
    </AppShell>
  );
}

function Start({
  fromExtension,
  initialJob,
  master,
  previous,
  onOpen,
  onStart,
}: {
  fromExtension: boolean;
  initialJob: string;
  master: MasterResume | undefined;
  previous: (jobSnapshotId: string) => string | undefined;
  onOpen: (sessionId: string) => void;
  onStart: (jobSnapshotId: string) => void;
}) {
  const [job, setJob] = useState(initialJob);
  const earlier = job ? previous(job) : undefined;
  return (
    <div className="max-w-4xl space-y-8" data-testid="application-lab-start">
      {fromExtension && (
        <p className="text-sm text-muted-foreground">
          <strong className="text-foreground">{tx("Vaga recebida da extensão.")}</strong>{" "}
          {tx("O anúncio já está salvo neste computador.")}
        </p>
      )}
      <div className="grid gap-x-12 gap-y-8 md:grid-cols-2">
        <SectionCard title={tx("A vaga")}>
          <JobPicker value={job} onChange={setJob} />
        </SectionCard>
        <SectionCard title={tx("O seu currículo")}>
          <ResumeSummary master={master} />
        </SectionCard>
      </div>
      {earlier ? (
        <div className="space-y-3">
          <p className="text-sm">{tx("Você já começou a preparar esta vaga.")}</p>
          <div className="flex flex-wrap gap-2">
            <Button size="lg" onClick={() => onOpen(earlier)}>
              {tx("Continuar de onde parou")}
            </Button>
            <Button size="lg" variant="outline" disabled={!master} onClick={() => onStart(job)}>
              {tx("Começar de novo")}
            </Button>
          </div>
        </div>
      ) : (
        <Button size="lg" disabled={!master || !job} onClick={() => onStart(job)}>
          {tx("Comparar com o meu currículo")}
        </Button>
      )}
    </div>
  );
}

/** What the resume holds, so the person knows what will be compared before it is. */
function ResumeSummary({ master }: { master: MasterResume | undefined }) {
  if (!master) {
    return (
      <EmptyState
        title={tx("Você ainda não tem um Currículo Mestre")}
        description={tx("Ele nasce do seu Perfil ou de um arquivo que você já tem.")}
        action={
          <Button asChild>
            <Link to="/resume-studio">{tx("Criar Currículo Mestre")}</Link>
          </Button>
        }
      />
    );
  }
  const sections = master.sections.filter(
    (section) => section.enabled && section.section_type !== "contact",
  );
  const waiting = sections
    .flatMap((section) => section.entries)
    .filter((entry) => entry.enabled && !entry.confirmed_by_user).length;
  const reachable = master.sections.some(
    (section) =>
      section.section_type === "contact" &&
      (section.content.trim() || section.entries.some((entry) => entry.content.trim())),
  );
  return (
    <div className="space-y-3 text-sm">
      <dl className="grid grid-cols-[auto_1fr] gap-x-4 gap-y-1">
        {sections.map((section) => {
          const confirmed = section.entries.filter(
            (entry) => entry.enabled && entry.confirmed_by_user,
          ).length;
          return (
            <div key={section.section_id} className="contents">
              <dt className="tabular text-right font-semibold">{confirmed}</dt>
              <dd>{section.title}</dd>
            </div>
          );
        })}
      </dl>
      <p className="text-muted-foreground">
        {waiting
          ? tx`Só entram os fatos confirmados. ${waiting} ainda esperam a sua confirmação.`
          : tx("São os fatos que você confirmou. A comparação usa só eles.")}
      </p>
      {!reachable && (
        <p className="text-warning-strong">
          {tx("O currículo está sem nome e contato. Adicione no Estúdio antes de baixar.")}
        </p>
      )}
      <Link to="/resume-studio" className="inline-block font-semibold underline">
        {tx("Abrir o Estúdio de Currículo")}
      </Link>
    </div>
  );
}

function Preparation({
  detail,
  master,
  captureId,
  onDetail,
  onSessions,
}: {
  detail: ApplicationLabDetail;
  master: MasterResume | undefined;
  captureId: string | undefined;
  onDetail: (change: (current: ApplicationLabDetail) => ApplicationLabDetail) => Promise<void>;
  onSessions: () => void;
}) {
  const api = useApi();
  const navigate = useNavigate();
  const hash = useRouterState({ select: (state) => state.location.hash });
  const id = detail.session.session_id;
  const states = stageStates(detail);
  const analysis = currentAnalysis(detail);
  const [firstOpen] = useState<Stage>(
    () => STAGES.find((stage) => !states[stage].done) ?? "guardar",
  );
  const stage = STAGES.find((item) => item === hash) ?? firstOpen;
  const go = (to: Stage) =>
    void navigate({ to: ".", search: true, hash: to, hashScrollIntoView: false });

  const analyze = useMutation({
    mutationFn: (useAi: boolean) => api.applicationLabAnalyze(id, useAi),
    onSuccess: (result) => onDetail(() => result),
    onError: showError,
  });
  const review = useMutation({
    mutationFn: (input: {
      item: ApplicationSuggestion;
      action: "accept" | "edit" | "reject" | "undo";
      value?: string;
    }) =>
      api.applicationLabReviewSuggestion(
        id,
        input.item.suggestion_id,
        input.action,
        input.value ?? "",
      ),
    onSuccess: (saved) =>
      onDetail((current) => ({
        ...current,
        suggestions: current.suggestions.map((item) =>
          item.suggestion_id === saved.suggestion_id ? saved : item,
        ),
      })),
    onError: showError,
  });
  const variant = useMutation({
    mutationFn: () => api.applicationLabCreateVariant(id),
    onSuccess: (created) => {
      onDetail((current) => ({ ...current, variant: created }));
      toast.success(tx("Currículo criado. O mestre continua igual."));
    },
    onError: showError,
  });
  const kit = useMutation({
    mutationFn: () => api.applicationLabCreateKit(id),
    onSuccess: (result) => onDetail((current) => ({ ...current, kit: result.kit })),
    onError: showError,
  });
  const kitReview = useMutation({
    mutationFn: (input: {
      item: ApplicationKitItem;
      status: ApplicationKitItem["status"];
      text?: string;
    }) => api.applicationLabReviewKitItem(id, input.item.item_id, input.status, input.text ?? ""),
    onSuccess: ({ item: saved }) =>
      onDetail((current) =>
        current.kit
          ? {
              ...current,
              kit: {
                ...current.kit,
                items: current.kit.items.map((item) =>
                  item.item_id === saved.item_id ? saved : item,
                ),
              },
            }
          : current,
      ),
    onError: showError,
  });
  const tracker = useMutation({
    mutationFn: () =>
      api.applicationLabSaveTracker(id, {
        privacy_acknowledged: true, // the notice is right above the button
        source_capture_id: captureId,
      }),
    onSuccess: (result) => {
      onDetail((current) => ({ ...current, session: result.session }));
      onSessions();
    },
    onError: showError,
  });
  const busy = [analyze, variant, kit, kitReview, tracker, review].some((item) => item.isPending);
  const next = STAGES[STAGES.indexOf(stage) + 1];

  const needsAnalysis = (
    <EmptyState
      title={
        detail.report ? tx("A vaga ou o currículo mudou") : tx("Esta vaga ainda não foi comparada")
      }
      description={tx(
        "A comparação roda neste computador, em segundos, e usa só os fatos que você confirmou.",
      )}
      action={
        <Button onClick={() => analyze.mutate(false)} disabled={busy}>
          {tx("Comparar com o meu currículo")}
        </Button>
      }
    />
  );

  const content: Record<Stage, ReactNode> = {
    vaga: (
      <div className="grid gap-x-12 gap-y-8 md:grid-cols-2">
        <SectionCard title={tx("A vaga")}>
          <JobSummary job={detail.job} />
        </SectionCard>
        <SectionCard title={tx("O seu currículo")}>
          <ResumeSummary master={master} />
        </SectionCard>
      </div>
    ),
    analise: analysis ? (
      <Analysis
        {...analysis}
        resumeChanged={
          Boolean(master) && Date.parse(master!.updated_at) > Date.parse(analysis.report.created_at)
        }
        pending={busy}
        onAgain={(useAi) => analyze.mutate(useAi)}
      />
    ) : (
      needsAnalysis
    ),
    curriculo: analysis ? (
      <ResumeForJob
        suggestions={detail.suggestions}
        variant={detail.variant}
        pending={busy}
        onReview={(item, action, value) => review.mutate({ item, action, value })}
        onCreate={() => variant.mutate()}
      />
    ) : (
      needsAnalysis
    ),
    textos: !analysis ? (
      needsAnalysis
    ) : detail.kit ? (
      <ApplicationKitReview
        kit={detail.kit}
        pending={busy}
        onRegenerate={() => kit.mutate()}
        onReview={(item, status, value) => kitReview.mutate({ item, status, text: value })}
      />
    ) : (
      <EmptyState
        title={tx("Mensagem, carta e resumo para esta vaga")}
        description={tx(
          "Os rascunhos juntam o que a vaga pede com frases que você já confirmou, no idioma do anúncio. Você revisa cada um.",
        )}
        action={
          <Button onClick={() => kit.mutate()} disabled={busy}>
            {tx("Criar rascunhos")}
          </Button>
        }
      />
    ),
    guardar: analysis ? (
      <SaveToTracker detail={detail} pending={busy} onSave={() => tracker.mutate()} />
    ) : (
      needsAnalysis
    ),
  };

  return (
    <div className="space-y-8">
      <div>
        <h2 className="text-display text-2xl leading-tight">
          {detail.job?.title || tx("Vaga sem título")}
        </h2>
        {detail.job?.organization && (
          <p className="text-muted-foreground">{detail.job.organization}</p>
        )}
      </div>
      <Stages current={stage} states={states} onSelect={go} />
      {analyze.isPending ? (
        <LoadingState label={tx("Comparando a vaga com o seu currículo…")} />
      ) : (
        content[stage]
      )}
      {next && analysis && !analyze.isPending && (
        <div className="border-t pt-5">
          <Button variant="outline" onClick={() => go(next)}>
            {tx`Seguir para: ${STAGE_LABEL[next]}`}
          </Button>
        </div>
      )}
    </div>
  );
}

function Stages({
  current,
  states,
  onSelect,
}: {
  current: Stage;
  states: Record<Stage, StageState>;
  onSelect: (stage: Stage) => void;
}) {
  // on a phone the row scrolls: keep the open stage in sight
  useEffect(() => {
    document
      .getElementById(`etapa-${current}`)
      ?.scrollIntoView?.({ block: "nearest", inline: "center" });
  }, [current]);
  return (
    <nav aria-label={tx("Etapas da preparação")}>
      <SideScroll className="overflow-x-auto pb-1">
        <ol className="grid min-w-[42rem] grid-cols-5 gap-1.5">
          {STAGES.map((stage, index) => {
            const { done, note } = states[stage];
            const active = stage === current;
            return (
              <li key={stage}>
                <button
                  id={`etapa-${stage}`}
                  type="button"
                  aria-current={active ? "step" : undefined}
                  onClick={() => onSelect(stage)}
                  className={cn(
                    "flex h-full w-full flex-col items-start border-t-4 px-1 pb-1.5 pt-2.5 text-left transition-colors focus-visible:ring-2 focus-visible:ring-inset focus-visible:ring-ring",
                    active
                      ? "border-accent"
                      : done
                        ? "border-accent/45 hover:bg-secondary"
                        : "border-border hover:bg-secondary",
                  )}
                >
                  <span className={cn("text-sm", active ? "font-bold" : "font-medium")}>
                    {index + 1}. {STAGE_LABEL[stage]}
                  </span>
                  <span className="mt-0.5 inline-flex max-w-full items-center gap-1 text-xs text-muted-foreground">
                    {done && (
                      <Check aria-hidden className="h-3.5 w-3.5 shrink-0 text-success-strong" />
                    )}
                    <span className="truncate">{note}</span>
                  </span>
                </button>
              </li>
            );
          })}
        </ol>
      </SideScroll>
    </nav>
  );
}

function JobSummary({ job }: { job: ApplicationLabJob | null | undefined }) {
  if (!job) {
    return <p className="text-sm">{tx("O anúncio não está mais salvo neste computador.")}</p>;
  }
  return (
    <div className="space-y-1 text-sm" data-testid="lab-job">
      <p className="font-medium">{jobName(job)}</p>
      <p className="text-muted-foreground">
        {[job.location, job.source_domain].filter(Boolean).join(", ")}
      </p>
      <p className="text-muted-foreground">
        {tx`Anúncio guardado em ${formatDate(job.captured_at, pageLocale)}, como estava naquele dia.`}
      </p>
    </div>
  );
}

function Analysis({
  bundle,
  report,
  resumeChanged,
  pending,
  onAgain,
}: NonNullable<ReturnType<typeof currentAnalysis>> & {
  resumeChanged: boolean;
  pending: boolean;
  onAgain: (useAi: boolean) => void;
}) {
  const reader = useAiReader();
  const ats = bundle.ats_result.report;
  const match = bundle.match_result.score_breakdown;
  return (
    <div className="space-y-8" data-testid="application-analysis-bundle">
      {resumeChanged && (
        <div className="flex flex-wrap items-center gap-3 rounded-xl border border-warning/40 bg-highlight/50 px-4 py-3 text-sm">
          <p className="min-w-0 flex-1">{tx("Seu currículo mudou depois desta comparação.")}</p>
          <Button size="sm" variant="outline" onClick={() => onAgain(false)} disabled={pending}>
            {tx("Comparar de novo")}
          </Button>
        </div>
      )}
      {ats && (
        <>
          <AtsAnswers
            report={ats}
            readability={null}
            unreadNote={tx("Confira a leitura no PDF ou DOCX depois de baixar o currículo.")}
          />
          {ats.adherence && <AdherenceSection adherence={ats.adherence} />}
          {reader && ats.adherence && !ats.adherence.meaning && (
            // Each reading is asked for here: nothing is sent just because AI is on.
            <div className="flex flex-wrap items-center gap-3 rounded-xl border px-4 py-3 text-sm">
              <p className="min-w-0 flex-1 basis-72">
                {tx(
                  "As regras comparam palavras. Um modelo pode achar a mesma coisa dita de outro jeito.",
                )}{" "}
                {whatIsSent(reader)}
              </p>
              <Button variant="outline" onClick={() => onAgain(true)} disabled={pending}>
                {tx`Reler com ${reader.name}`}
              </Button>
            </div>
          )}
        </>
      )}
      <details className="border-t pt-4 text-sm" data-testid="readiness-report">
        <summary className="cursor-pointer font-semibold">{tx("Como chegamos aqui")}</summary>
        <div className="mt-4 max-w-prose space-y-4">
          <p>
            {ats?.adherence?.meaning?.answered
              ? tx`Regras fixas compararam cada requisito com os fatos que você confirmou. ${providerName(ats.adherence.meaning.provider)} só apontou frases parecidas, que não contam como prova. Nenhum número aqui é chance de entrevista.`
              : tx(
                  "Regras fixas, sem IA, leram o anúncio e procuraram cada requisito nos fatos que você confirmou. Nenhum número aqui é chance de entrevista.",
                )}
          </p>
          <dl className="divide-y border-y">
            <Reading
              label={tx("Compatibilidade com o seu Perfil")}
              value={tx`${match.assessed_match_score ?? match.match_score} de 100`}
            />
            <Reading
              label={tx("Requisitos que deu para avaliar")}
              value={tx`${match.applicable_requirement_count - match.unknown_requirement_count} de ${match.applicable_requirement_count}`}
            />
            <Reading
              label={tx("Preparo do currículo para esta vaga")}
              value={tx`${Math.round(report.readiness_score)} de 100`}
            />
          </dl>
          <ul className="space-y-1.5">
            {Object.values(report.source_dimensions)
              .filter((item) => item.status !== "not_applicable")
              .map((item) => (
                <li key={item.dimension}>
                  <strong className="font-semibold">{item.label}.</strong>{" "}
                  <span className="text-muted-foreground">{item.explanation}</span>
                </li>
              ))}
          </ul>
          <Button size="sm" variant="outline" onClick={() => onAgain(false)} disabled={pending}>
            <RotateCcw aria-hidden /> {tx("Comparar de novo")}
          </Button>
        </div>
      </details>
    </div>
  );
}

function Reading({ label, value }: { label: string; value: string }) {
  return (
    <div className="flex flex-wrap justify-between gap-x-4 py-2">
      <dt>{label}</dt>
      <dd className="tabular font-semibold">{value}</dd>
    </div>
  );
}

function SaveToTracker({
  detail,
  pending,
  onSave,
}: {
  detail: ApplicationLabDetail;
  pending: boolean;
  onSave: () => void;
}) {
  const { session, variant, kit } = detail;
  const saved = session.status === "completed";
  const approved = kit?.items.filter((item) => answered(item.status)).length ?? 0;
  return (
    <SectionCard
      title={saved ? tx("Candidatura salva") : tx("Guardar no Tracker")}
      description={
        saved
          ? tx("O Tracker guardou a vaga com este currículo e estes textos, como estão hoje.")
          : tx("Se a vaga já está no Tracker, o cartão dela recebe esta preparação.")
      }
    >
      <ul className="max-w-prose divide-y border-y text-sm">
        <Kept label={tx("Anúncio da vaga")} value={tx("Como estava quando você salvou")} />
        <Kept
          label={tx("Currículo")}
          value={variant?.title ?? tx("O Currículo Mestre, sem mudanças")}
        />
        <Kept
          label={tx("Textos")}
          value={kit ? tx`${approved} [aprovado|aprovados]` : tx("Nenhum criado")}
        />
      </ul>
      <p className="mt-4 text-sm text-muted-foreground">
        {tx("Fica só neste computador. Nenhuma candidatura é enviada por você.")}
      </p>
      <div className="mt-4 flex flex-wrap gap-2">
        {saved ? (
          <Button asChild>
            <Link to="/tracker">{tx("Abrir Tracker")}</Link>
          </Button>
        ) : (
          <Button size="lg" onClick={onSave} disabled={pending}>
            {pending && <Loader2 aria-hidden className="animate-spin" />}
            {tx("Salvar no Tracker")}
          </Button>
        )}
      </div>
    </SectionCard>
  );
}

function Kept({ label, value }: { label: string; value: string }) {
  return (
    <li className="grid gap-x-4 py-2.5 sm:grid-cols-[9.5rem_1fr]">
      <span className="text-muted-foreground">{label}</span>
      <span>{value}</span>
    </li>
  );
}

import { createFileRoute, Link } from "@tanstack/react-router";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import {
  AlertTriangle,
  ArrowLeft,
  ArrowRight,
  BriefcaseBusiness,
  Check,
  CheckCircle2,
  ClipboardCheck,
  FileDiff,
  FileText,
  FlaskConical,
  Loader2,
  RotateCcw,
  Save,
  ShieldCheck,
  Sparkles,
  X,
} from "lucide-react";
import { useEffect, useMemo, useRef, useState } from "react";
import { AppShell } from "@/components/app-shell";
import { EmptyState, ErrorState, LoadingState } from "@/components/states";
import { ApplicationKitReview } from "@/features/application-lab/application-kit-review";
import { JobPicker } from "@/features/application-lab/job-picker";
import { Progress } from "@/components/ui/progress";
import { useApi } from "@/lib/api/hooks";
import { useApiMode } from "@/lib/api/mode";
import type {
  ApplicationLabDetail,
  ApplicationKitItem,
  ApplicationSuggestion,
  SuggestionStatus,
} from "@/lib/api/types";
import { toast } from "@/lib/notify";
import { cn } from "@/lib/utils";
import { AdherenceSection, AtsAnswers } from "@/features/ats/ats-report";
import { tx } from "@/lib/i18n/tx";

type LabSearch = {
  capture_id?: string;
  job_snapshot_id?: string;
  novo?: boolean;
};

export const Route = createFileRoute("/application-lab")({
  validateSearch: (search: Record<string, unknown>): LabSearch => ({
    capture_id: typeof search.capture_id === "string" ? search.capture_id : undefined,
    job_snapshot_id:
      typeof search.job_snapshot_id === "string" ? search.job_snapshot_id : undefined,
    novo: search.novo === true || search.novo === "1" || search.novo === 1,
  }),
  head: () => ({ meta: [{ title: tx("Preparar candidatura — SotuHire") }] }),
  component: ApplicationLabPage,
});

const STEPS = [
  tx("Objetivo"),
  tx("Perfil e evidências"),
  tx("Currículo Mestre"),
  tx("Vaga"),
  tx("Análise"),
  tx("Melhorias"),
  tx("Variante"),
  tx("Kit de candidatura"),
  tx("Plano de ação"),
  tx("Salvar no Tracker"),
];

const REAL_PROGRESS = [
  tx("Extraindo currículo"),
  tx("Carregando evidências"),
  tx("Estruturando vaga"),
  tx("Comparando requisitos"),
  tx("Validando afirmações"),
  tx("Gerando sugestões"),
  tx("Criando variante"),
  tx("Salvando snapshots"),
];

function ApplicationLabPage() {
  const api = useApi();
  const { mode, baseUrl } = useApiMode();
  const search = Route.useSearch();
  const qc = useQueryClient();
  const [sessionId, setSessionId] = useState<string | null>(null);
  const hydratedSessionId = useRef<string | null>(null);
  const [viewStep, setViewStep] = useState(1);
  const [jobSnapshotId, setJobSnapshotId] = useState(
    search.job_snapshot_id ?? (mode === "demo" ? "job-snapshot-demo" : ""),
  );
  const [objective, setObjective] = useState(tx("Preparar uma candidatura revisada e rastreável"));
  const [privacyAcknowledged, setPrivacyAcknowledged] = useState(false);
  const [editingSuggestion, setEditingSuggestion] = useState<string | null>(null);
  const [editedValue, setEditedValue] = useState("");
  const [offline, setOffline] = useState(
    typeof navigator !== "undefined" ? !navigator.onLine : false,
  );

  const sessionsQ = useQuery({
    queryKey: ["application-lab-sessions", mode, baseUrl],
    queryFn: () => api.applicationLabSessions(),
  });
  const masterQ = useQuery({
    queryKey: ["resume-studio-master", mode, baseUrl],
    queryFn: () => api.resumeStudioMaster(),
    retry: false,
  });
  const detailQ = useQuery({
    queryKey: ["application-lab-session", mode, baseUrl, sessionId],
    queryFn: () => api.applicationLabSession(sessionId!),
    enabled: Boolean(sessionId),
  });

  useEffect(() => {
    if (!sessionId && !search.novo && sessionsQ.data?.items[0]) {
      setSessionId(sessionsQ.data.items[0].session_id);
    }
  }, [search.novo, sessionId, sessionsQ.data]);

  useEffect(() => {
    const session = detailQ.data?.session;
    if (session && hydratedSessionId.current !== session.session_id) {
      hydratedSessionId.current = session.session_id;
      setViewStep(session.current_step);
      // Without this a resumed session reached step 4 with no vacancy, and "Continuar" erased it.
      setJobSnapshotId(session.job_snapshot_id);
    }
  }, [detailQ.data?.session]);

  useEffect(() => {
    const online = () => setOffline(false);
    const offlineHandler = () => setOffline(true);
    window.addEventListener("online", online);
    window.addEventListener("offline", offlineHandler);
    return () => {
      window.removeEventListener("online", online);
      window.removeEventListener("offline", offlineHandler);
    };
  }, []);

  const detailKey = ["application-lab-session", mode, baseUrl, sessionId] as const;
  const setDetail = (detail: ApplicationLabDetail) => qc.setQueryData(detailKey, detail);

  const create = useMutation({
    mutationFn: () =>
      api.applicationLabCreate({
        master_resume_id: masterQ.data?.resume.master_resume_id,
        job_snapshot_id: jobSnapshotId,
        selected_context_refs: masterQ.data?.resume.source_refs ?? [],
      }),
    onSuccess: (detail) => {
      setSessionId(detail.session.session_id);
      setViewStep(1);
      qc.setQueryData(["application-lab-session", mode, detail.session.session_id], detail);
      toast.success(tx("Sessão criada. Você pode sair e continuar depois."));
    },
    onError: (error: Error) => toast.error(error.message),
  });

  const update = useMutation({
    mutationFn: (patch: Parameters<typeof api.applicationLabUpdate>[1]) =>
      api.applicationLabUpdate(sessionId!, patch),
    onSuccess: setDetail,
    onError: (error: Error) => toast.error(error.message),
  });

  const analyze = useMutation({
    mutationFn: () => api.applicationLabAnalyze(sessionId!),
    onSuccess: (result) => {
      setDetail(result);
      setViewStep(5);
      toast.success(tx("Relatório de prontidão concluído."));
    },
    onError: (error: Error) => toast.error(error.message),
  });

  const review = useMutation({
    mutationFn: ({
      item,
      action,
      value,
    }: {
      item: ApplicationSuggestion;
      action: "accept" | "edit" | "reject" | "undo";
      value?: string;
    }) => api.applicationLabReviewSuggestion(sessionId!, item.suggestion_id, action, value ?? ""),
    onSuccess: (suggestion) => {
      const current = qc.getQueryData<ApplicationLabDetail>(detailKey);
      if (current) {
        setDetail({
          ...current,
          suggestions: current.suggestions.map((item) =>
            item.suggestion_id === suggestion.suggestion_id ? suggestion : item,
          ),
        });
      }
      setEditingSuggestion(null);
      setEditedValue("");
      toast.success(tx("Decisão registrada. O currículo ainda não foi alterado."));
    },
    onError: (error: Error) => toast.error(error.message),
  });

  const variant = useMutation({
    mutationFn: () => api.applicationLabCreateVariant(sessionId!),
    onSuccess: (createdVariant) => {
      const current = qc.getQueryData<ApplicationLabDetail>(detailKey);
      if (current) setDetail({ ...current, variant: createdVariant });
      setViewStep(7);
      toast.success(tx("Variante criada sem alterar o Currículo Mestre."));
    },
    onError: (error: Error) => toast.error(error.message),
  });

  const kit = useMutation({
    mutationFn: () => api.applicationLabCreateKit(sessionId!),
    onSuccess: (result) => {
      const current = qc.getQueryData<ApplicationLabDetail>(detailKey);
      if (current) setDetail({ ...current, kit: result.kit });
      setViewStep(8);
      toast.success(tx("Kit criado como rascunho revisável."));
    },
    onError: (error: Error) => toast.error(error.message),
  });

  const kitReview = useMutation({
    mutationFn: ({
      item,
      status,
      editedContent,
    }: {
      item: ApplicationKitItem;
      status: ApplicationKitItem["status"];
      editedContent?: string;
    }) => api.applicationLabReviewKitItem(sessionId!, item.item_id, status, editedContent ?? ""),
    onSuccess: ({ item }) => {
      const current = qc.getQueryData<ApplicationLabDetail>(detailKey);
      if (current?.kit) {
        setDetail({
          ...current,
          kit: {
            ...current.kit,
            items: current.kit.items.map((candidate) =>
              candidate.item_id === item.item_id ? item : candidate,
            ),
          },
        });
      }
      toast.success(
        mode === "demo"
          ? tx("DEMO: decisão simulada; nenhum dado real foi alterado.")
          : tx("Decisão do item registrada."),
      );
    },
    onError: (error: Error) => toast.error(error.message),
  });

  const kitExport = useMutation({
    mutationFn: () => api.applicationLabExportKit(sessionId!),
    onSuccess: (result) => {
      const content = Object.entries(result.items)
        .map(([type, value]) => `${type.replaceAll("_", " ")}\n${value}`)
        .join("\n\n");
      const href = URL.createObjectURL(new Blob([content], { type: "text/plain;charset=utf-8" }));
      const link = document.createElement("a");
      link.href = href;
      link.download = `application-kit-${result.application_kit_id.slice(0, 8)}.txt`;
      link.click();
      window.setTimeout(() => URL.revokeObjectURL(href), 0);
      toast.success(
        mode === "demo"
          ? tx("DEMO: exportação fictícia; nenhum dado real foi alterado.")
          : tx("Kit revisado exportado."),
      );
    },
    onError: (error: Error) => toast.error(error.message),
  });

  const plan = useMutation({
    mutationFn: () => api.applicationLabCreatePlan(sessionId!, 7),
    onSuccess: (createdPlan) => {
      const current = qc.getQueryData<ApplicationLabDetail>(detailKey);
      if (current) setDetail({ ...current, action_plan: createdPlan });
      setViewStep(9);
      toast.success(tx("Plano de 7 dias criado."));
    },
    onError: (error: Error) => toast.error(error.message),
  });

  const tracker = useMutation({
    mutationFn: () =>
      api.applicationLabSaveTracker(sessionId!, {
        privacy_acknowledged: privacyAcknowledged,
        source_capture_id: search.capture_id,
      }),
    onSuccess: (result) => {
      const current = qc.getQueryData<ApplicationLabDetail>(detailKey);
      if (current) setDetail({ ...current, session: result.session });
      toast.success(tx("Candidatura salva no Tracker com snapshots vinculados."));
    },
    onError: (error: Error) => toast.error(error.message),
  });

  const cancel = useMutation({
    mutationFn: () => api.applicationLabCancel(sessionId!),
    onSuccess: (result) => {
      setDetail(result);
      toast.message(tx("Sessão cancelada; nenhum documento foi enviado."));
    },
  });

  const detail = detailQ.data;
  const operationPending =
    analyze.isPending ||
    variant.isPending ||
    kit.isPending ||
    kitReview.isPending ||
    kitExport.isPending ||
    plan.isPending ||
    tracker.isPending;

  return (
    <AppShell
      title={tx("Preparar candidatura")}
      description={tx("Uma jornada guiada, local-first e sempre sob sua aprovação.")}
      actions={
        sessionId ? (
          <button
            type="button"
            onClick={() => cancel.mutate()}
            disabled={cancel.isPending || detail?.session.status === "cancelled"}
            className="rounded-md border border-input bg-card px-3 py-1.5 text-xs font-medium hover:bg-muted disabled:opacity-50"
          >
            {tx("Cancelar sessão")}
          </button>
        ) : undefined
      }
    >
      {offline && (
        <div
          role="status"
          className="mb-4 flex items-center gap-2 rounded-lg border border-warning/30 bg-warning/10 px-4 py-3 text-sm"
        >
          <AlertTriangle className="h-4 w-4" />{" "}
          {tx("Você está offline. Edições locais são preservadas; sincronize quando a API voltar.")}
        </div>
      )}
      {sessionsQ.isLoading || masterQ.isLoading ? (
        <LoadingState label={tx("Carregando laboratório local…")} />
      ) : sessionsQ.isError ? (
        <ErrorState error={sessionsQ.error} onRetry={() => sessionsQ.refetch()} />
      ) : !sessionId ? (
        <LabStart
          captureId={search.capture_id}
          masterTitle={masterQ.data?.resume.title}
          jobSnapshotId={jobSnapshotId}
          onJobSnapshotId={setJobSnapshotId}
          objective={objective}
          onObjective={setObjective}
          onStart={() => create.mutate()}
          pending={create.isPending}
          hasMaster={Boolean(masterQ.data?.resume)}
        />
      ) : detailQ.isLoading ? (
        <LoadingState label={tx("Retomando sua sessão…")} />
      ) : detailQ.isError || !detail ? (
        <ErrorState error={detailQ.error} onRetry={() => detailQ.refetch()} />
      ) : (
        <div className="grid gap-6 xl:grid-cols-[270px_minmax(0,1fr)]">
          <LabStepper
            current={viewStep}
            persisted={detail.session.current_step}
            invalidated={detail.session.invalidated_steps}
            onSelect={setViewStep}
          />
          <section className="min-w-0 space-y-5" aria-live="polite">
            <SessionStatus detail={detail} />
            {analyze.isPending ? (
              <AnalysisProgress />
            ) : (
              <StepPanel
                step={viewStep}
                detail={detail}
                objective={objective}
                onObjective={setObjective}
                jobSnapshotId={jobSnapshotId}
                onJobSnapshotId={setJobSnapshotId}
                masterTitle={masterQ.data?.resume.title ?? ""}
                editingSuggestion={editingSuggestion}
                editedValue={editedValue}
                onEditSuggestion={(item) => {
                  setEditingSuggestion(item.suggestion_id);
                  setEditedValue(item.edited_value || item.after);
                }}
                onEditedValue={setEditedValue}
                onReview={(item, action) =>
                  review.mutate({ item, action, value: action === "edit" ? editedValue : "" })
                }
                onAnalyze={() => analyze.mutate()}
                onVariant={() => variant.mutate()}
                onKit={() => kit.mutate()}
                onKitReview={(item, status, editedContent) =>
                  kitReview.mutate({ item, status, editedContent })
                }
                onKitExport={() => kitExport.mutate()}
                onPlan={() => plan.mutate()}
                onTracker={() => tracker.mutate()}
                privacyAcknowledged={privacyAcknowledged}
                onPrivacyAcknowledged={setPrivacyAcknowledged}
                pending={operationPending || review.isPending}
                demo={mode === "demo"}
              />
            )}
            <div className="flex flex-wrap items-center justify-between gap-3 border-t pt-4">
              <button
                type="button"
                onClick={() => setViewStep((step) => Math.max(1, step - 1))}
                disabled={viewStep === 1 || operationPending}
                className="inline-flex items-center gap-2 rounded-md border border-input px-3 py-2 text-sm font-medium hover:bg-muted disabled:opacity-40"
              >
                <ArrowLeft className="h-4 w-4" /> {tx("Voltar")}
              </button>
              <p className="text-xs text-muted-foreground">{tx`Salvo localmente · etapa ${detail.session.current_step} de 10`}</p>
              <button
                type="button"
                onClick={() => {
                  const next = Math.min(10, viewStep + 1);
                  setViewStep(next);
                  if (viewStep === 4 && jobSnapshotId !== detail.session.job_snapshot_id) {
                    update.mutate({ job_snapshot_id: jobSnapshotId, current_step: next });
                  } else if (next > detail.session.current_step) {
                    update.mutate({ current_step: next });
                  }
                }}
                disabled={viewStep === 10 || operationPending}
                className="inline-flex items-center gap-2 rounded-md bg-primary px-3 py-2 text-sm font-medium text-primary-foreground hover:opacity-90 disabled:opacity-40"
              >
                {tx("Continuar")} <ArrowRight className="h-4 w-4" />
              </button>
            </div>
          </section>
        </div>
      )}
    </AppShell>
  );
}

function LabStart({
  captureId,
  masterTitle,
  jobSnapshotId,
  onJobSnapshotId,
  objective,
  onObjective,
  onStart,
  pending,
  hasMaster,
}: {
  captureId?: string;
  masterTitle?: string;
  jobSnapshotId: string;
  onJobSnapshotId: (value: string) => void;
  objective: string;
  onObjective: (value: string) => void;
  onStart: () => void;
  pending: boolean;
  hasMaster: boolean;
}) {
  return (
    <div className="mx-auto max-w-5xl space-y-6" data-testid="application-lab-start">
      <div className="overflow-hidden rounded-3xl border bg-[image:var(--gradient-ink)] px-6 py-10 text-primary-foreground shadow-[var(--shadow-elevated)] sm:px-10">
        <div className="grid gap-8 md:grid-cols-[1fr_280px] md:items-center">
          <div>
            <span className="inline-flex items-center gap-2 rounded-full border border-white/15 bg-white/10 px-3 py-1 text-xs">
              <FlaskConical className="h-3.5 w-3.5 text-accent-strong" /> {tx("Application Lab")}
            </span>
            <h2 className="mt-5 text-display text-3xl leading-tight sm:text-4xl">
              {tx("Da vaga ao Tracker, com cada mudança sob seu controle.")}
            </h2>
            <p className="mt-4 max-w-2xl text-sm leading-6 text-white/70">
              {tx(
                "Revise evidências, entenda bloqueadores, aprove sugestões individualmente e preserve snapshots do que realmente foi usado.",
              )}
            </p>
          </div>
          <div className="grid grid-cols-2 gap-2 text-xs">
            {[tx("10 etapas reais"), "3 perspectivas", "0 auto-apply", "Local-first"].map(
              (item) => (
                <div key={item} className="rounded-xl border border-white/10 bg-white/5 p-3">
                  <CheckCircle2 className="mb-2 h-4 w-4 text-accent-strong" /> {item}
                </div>
              ),
            )}
          </div>
        </div>
      </div>

      {captureId && (
        <div className="rounded-xl border border-accent/25 bg-accent/5 px-4 py-3 text-sm">
          <strong>{tx("Vaga recebida da extensão.")}</strong>{" "}
          {tx("O link traz só identificadores; o texto da vaga já está salvo neste computador.")}
        </div>
      )}

      <div className="grid gap-4 md:grid-cols-3">
        <StartCard
          icon={<Sparkles className="h-5 w-5" />}
          label={tx("Objetivo")}
          ready={Boolean(objective.trim())}
        >
          <label className="text-xs font-medium" htmlFor="lab-objective">
            {tx("O que você quer preparar?")}
          </label>
          <textarea
            id="lab-objective"
            value={objective}
            onChange={(event) => onObjective(event.target.value)}
            className="mt-2 min-h-24 w-full rounded-md border bg-background p-2 text-sm"
          />
        </StartCard>
        <StartCard
          icon={<FileText className="h-5 w-5" />}
          label={tx("Currículo Mestre")}
          ready={hasMaster}
        >
          <p className="text-sm font-medium">{masterTitle ?? tx("Nenhum currículo mestre")}</p>
          <p className="mt-2 text-xs text-muted-foreground">
            {tx("O mestre nunca é alterado por uma sugestão do Lab.")}
          </p>
          <Link to="/resume-studio" className="mt-3 inline-block text-xs font-semibold underline">
            {"Abrir Resume Studio"}
          </Link>
        </StartCard>
        <StartCard
          icon={<BriefcaseBusiness className="h-5 w-5" />}
          label={tx("Vaga")}
          ready={Boolean(jobSnapshotId)}
        >
          <JobPicker value={jobSnapshotId} onChange={onJobSnapshotId} />
          <p className="mt-2 text-xs text-muted-foreground">
            {tx("A vaga original permanece imutável.")}
          </p>
        </StartCard>
      </div>

      <button
        type="button"
        onClick={onStart}
        disabled={pending || !hasMaster || !jobSnapshotId || !objective.trim()}
        className="mx-auto flex items-center gap-2 rounded-lg bg-primary px-5 py-3 text-sm font-semibold text-primary-foreground shadow-sm hover:opacity-90 disabled:opacity-40"
      >
        {pending ? (
          <Loader2 className="h-4 w-4 animate-spin" />
        ) : (
          <FlaskConical className="h-4 w-4" />
        )}
        {tx("Iniciar preparação")}
      </button>
    </div>
  );
}

function StartCard({
  icon,
  label,
  ready,
  children,
}: {
  icon: React.ReactNode;
  label: string;
  ready: boolean;
  children: React.ReactNode;
}) {
  return (
    <div className="rounded-2xl border bg-card p-5 shadow-[var(--shadow-soft)]">
      <div className="mb-4 flex items-center justify-between">
        <div className="grid h-9 w-9 place-items-center rounded-lg bg-muted text-primary">
          {icon}
        </div>
        <span
          className={cn(
            "rounded-full px-2 py-1 text-[10px] font-semibold uppercase tracking-wide",
            ready ? "bg-success/15 text-success-strong" : "bg-warning/15 text-warning-strong",
          )}
        >
          {ready ? tx("Pronto") : tx("Pendente")}
        </span>
      </div>
      <h3 className="mb-3 font-semibold">{label}</h3>
      {children}
    </div>
  );
}

function LabStepper({
  current,
  persisted,
  invalidated,
  onSelect,
}: {
  current: number;
  persisted: number;
  invalidated: number[];
  onSelect: (step: number) => void;
}) {
  return (
    <aside className="h-fit rounded-2xl border bg-card p-4 shadow-[var(--shadow-soft)] xl:sticky xl:top-24">
      <div className="mb-4 flex items-center justify-between">
        <span className="text-xs font-semibold uppercase tracking-wider text-muted-foreground">
          {tx("Progresso")}
        </span>
        <span className="text-xs tabular-nums">{persisted}/10</span>
      </div>
      <Progress value={persisted * 10} aria-label={tx`${persisted} de 10 etapas`} />
      <ol className="mt-5 grid gap-1 sm:grid-cols-2 xl:grid-cols-1">
        {STEPS.map((label, index) => {
          const step = index + 1;
          const active = step === current;
          const complete = step < persisted && !invalidated.includes(step);
          const stale = invalidated.includes(step);
          return (
            <li key={label}>
              <button
                type="button"
                onClick={() => onSelect(step)}
                aria-current={active ? "step" : undefined}
                className={cn(
                  "flex w-full items-center gap-3 rounded-lg px-2.5 py-2 text-left text-xs transition-colors",
                  active ? "bg-primary text-primary-foreground" : "hover:bg-muted",
                )}
              >
                <span
                  className={cn(
                    "grid h-6 w-6 shrink-0 place-items-center rounded-full border text-[10px] font-bold",
                    active && "border-white/30 bg-white/10",
                    complete && !active && "border-success/30 bg-success/15 text-success-strong",
                    stale && !active && "border-warning/30 bg-warning/15 text-warning-strong",
                  )}
                >
                  {complete ? <Check className="h-3 w-3" /> : stale ? "!" : step}
                </span>
                <span className="truncate">{label}</span>
              </button>
            </li>
          );
        })}
      </ol>
    </aside>
  );
}

const SESSION_STATUS: Record<string, string> = {
  draft: "rascunho",
  ready: tx("pronta para análise"),
  analyzing: "analisando",
  review: tx("em revisão"),
  completed: tx("concluída"),
  cancelled: "cancelada",
  failed: "falhou",
};

function SessionStatus({ detail }: { detail: ApplicationLabDetail }) {
  const { session, report } = detail;
  return (
    <div className="flex flex-wrap items-center justify-between gap-3 rounded-xl border bg-card px-4 py-3 text-xs">
      <div className="flex items-center gap-2">
        <Save className="h-4 w-4 text-accent-strong" />
        <span>
          {tx("Sessão salva neste computador ·")}{" "}
          <span className="font-medium">{SESSION_STATUS[session.status] ?? session.status}</span>
        </span>
      </div>
      <div className="flex flex-wrap gap-2">
        <span className="rounded-full bg-success/10 px-2 py-1 text-success-strong">
          {tx("local-first")}
        </span>
        <span className="rounded-full bg-muted px-2 py-1">
          {report?.provider_metadata.provider_used === "local" ? tx("análise local") : "provider"}
        </span>
        {session.invalidated_steps.length > 0 && (
          <span className="rounded-full bg-warning/15 px-2 py-1 text-warning-strong">{tx`recalcular ${session.invalidated_steps.join(", ")}`}</span>
        )}
      </div>
    </div>
  );
}

function AnalysisProgress() {
  const [active, setActive] = useState(0);
  useEffect(() => {
    const timer = window.setInterval(
      () => setActive((value) => Math.min(REAL_PROGRESS.length - 1, value + 1)),
      350,
    );
    return () => window.clearInterval(timer);
  }, []);
  return (
    <div className="rounded-2xl border bg-card p-6 shadow-[var(--shadow-soft)]" aria-live="polite">
      <div className="flex items-center gap-3">
        <Loader2 className="h-5 w-5 animate-spin text-accent-strong" />
        <div>
          <h2 className="font-semibold">{tx("Análise consolidada em andamento")}</h2>
          <p className="text-xs text-muted-foreground">{REAL_PROGRESS[active]}</p>
        </div>
      </div>
      <Progress className="mt-5" value={((active + 1) / REAL_PROGRESS.length) * 100} />
      <ol className="mt-5 grid gap-2 sm:grid-cols-2">
        {REAL_PROGRESS.map((step, index) => (
          <li
            key={step}
            className={cn(
              "flex items-center gap-2 rounded-lg border px-3 py-2 text-xs",
              index <= active ? "border-accent/30 bg-accent/5" : "text-muted-foreground",
            )}
          >
            {index < active ? (
              <Check className="h-3.5 w-3.5 text-success-strong" />
            ) : (
              <span>○</span>
            )}
            {step}
          </li>
        ))}
      </ol>
    </div>
  );
}

function StepPanel({
  step,
  detail,
  objective,
  onObjective,
  jobSnapshotId,
  onJobSnapshotId,
  masterTitle,
  editingSuggestion,
  editedValue,
  onEditSuggestion,
  onEditedValue,
  onReview,
  onAnalyze,
  onVariant,
  onKit,
  onKitReview,
  onKitExport,
  onPlan,
  onTracker,
  privacyAcknowledged,
  onPrivacyAcknowledged,
  pending,
  demo,
}: {
  step: number;
  detail: ApplicationLabDetail;
  objective: string;
  onObjective: (value: string) => void;
  jobSnapshotId: string;
  onJobSnapshotId: (value: string) => void;
  masterTitle: string;
  editingSuggestion: string | null;
  editedValue: string;
  onEditSuggestion: (item: ApplicationSuggestion) => void;
  onEditedValue: (value: string) => void;
  onReview: (item: ApplicationSuggestion, action: "accept" | "edit" | "reject" | "undo") => void;
  onAnalyze: () => void;
  onVariant: () => void;
  onKit: () => void;
  onKitReview: (
    item: ApplicationKitItem,
    status: ApplicationKitItem["status"],
    editedContent?: string,
  ) => void;
  onKitExport: () => void;
  onPlan: () => void;
  onTracker: () => void;
  privacyAcknowledged: boolean;
  onPrivacyAcknowledged: (value: boolean) => void;
  pending: boolean;
  demo: boolean;
}) {
  const report = detail.report;
  if (step === 1)
    return (
      <Panel title={tx("Qual é o objetivo desta candidatura?")} eyebrow={tx("Etapa 1")}>
        <label htmlFor="objective-edit" className="text-sm font-medium">
          {tx("Objetivo revisável")}
        </label>
        <textarea
          id="objective-edit"
          value={objective}
          onChange={(event) => onObjective(event.target.value)}
          className="mt-2 min-h-32 w-full rounded-lg border bg-background p-3 text-sm"
        />
        <p className="mt-2 text-xs text-muted-foreground">
          {tx("Isto orienta a preparação; não é enviado a nenhuma empresa.")}
        </p>
      </Panel>
    );
  if (step === 2)
    return (
      <Panel title={tx("Perfil e evidências selecionadas")} eyebrow={tx("Etapa 2")}>
        <div className="grid gap-3 sm:grid-cols-2">
          {detail.session.selected_context_refs.map((ref) => (
            <div key={ref} className="rounded-lg border bg-muted/30 p-3 text-xs">
              <ShieldCheck className="mb-2 h-4 w-4 text-success-strong" />
              <code className="break-all">{ref}</code>
              <p className="mt-2 text-muted-foreground">
                {tx("Confirmada e incluída nesta sessão.")}
              </p>
            </div>
          ))}
        </div>
        {detail.session.selected_context_refs.length === 0 && (
          <EmptyState
            title={tx("Nenhuma evidência selecionada")}
            description={tx("A análise continuará em modo parcial e mostrará essa limitação.")}
          />
        )}
        <div className="mt-4 grid gap-3 sm:grid-cols-3" data-testid="evidence-review-states">
          <div className="rounded-lg border border-success/30 bg-success/5 p-3 text-xs">
            <strong>{tx("Confirmed · incluída")}</strong>
            <p className="mt-1 text-muted-foreground">
              {tx("Revisada pela pessoa e selecionada no EvidenceScope desta sessão.")}
            </p>
          </div>
          <div className="rounded-lg border border-warning/30 bg-warning/5 p-3 text-xs">
            <strong>{tx("Potential / sourced · fora")}</strong>
            <p className="mt-1 text-muted-foreground">
              {tx("Mantida para revisão; não conta como experiência confirmada.")}
            </p>
          </div>
          <div className="rounded-lg border p-3 text-xs">
            <strong>{tx("Rejected / stale · bloqueada")}</strong>
            <p className="mt-1 text-muted-foreground">
              {tx("Preservada para auditoria e excluída das análises atuais.")}
            </p>
          </div>
        </div>
      </Panel>
    );
  if (step === 3)
    return (
      <Panel title={tx("Currículo Mestre")} eyebrow={tx("Etapa 3")}>
        <div className="flex items-start justify-between gap-4 rounded-xl border p-4">
          <div>
            <h3 className="font-semibold">{masterTitle || detail.session.master_resume_id}</h3>
            <p className="mt-1 text-xs text-muted-foreground">
              {tx("Fonte imutável das variantes; sugestões nunca alteram este documento sozinhas.")}
            </p>
          </div>
          <Link
            to="/resume-studio"
            className="shrink-0 rounded-md border px-3 py-2 text-xs font-semibold hover:bg-muted"
          >
            {tx("Editar mestre")}
          </Link>
        </div>
      </Panel>
    );
  if (step === 4)
    return (
      <Panel title={tx("Vaga")} eyebrow={tx("Etapa 4")}>
        <JobPicker value={jobSnapshotId} onChange={onJobSnapshotId} />
        <p className="mt-3 rounded-lg bg-muted p-3 text-xs text-muted-foreground">
          {tx(
            "Trocar a vaga inválida apenas as etapas 5–10. Sugestões já aceitas ficam registradas.",
          )}
        </p>
      </Panel>
    );
  if (step === 5)
    return (
      <Panel title={tx("Relatório de prontidão")} eyebrow={tx("Etapa 5")}>
        {!report ? (
          <div className="py-8 text-center">
            <ClipboardCheck className="mx-auto h-8 w-8 text-accent-strong" />
            <h3 className="mt-3 font-semibold">{tx("Pronto para uma análise consolidada")}</h3>
            <p className="mx-auto mt-2 max-w-lg text-xs text-muted-foreground">
              {tx(
                "O score é determinístico. A explicação separa cobertura, evidência insuficiente e itens não aplicáveis — nunca “probabilidade de entrevista”.",
              )}
            </p>
            <PrimaryAction
              onClick={onAnalyze}
              pending={pending}
              label={tx("Analisar candidatura")}
            />
          </div>
        ) : (
          <ReadinessReport detail={detail} onAnalyze={onAnalyze} pending={pending} />
        )}
      </Panel>
    );
  if (step === 6)
    return (
      <Panel title={tx("Sugestões revisáveis")} eyebrow={tx("Etapa 6")}>
        <p className="mb-4 text-xs text-muted-foreground">
          {tx(
            "Aceite, edite ou rejeite individualmente. Nenhuma decisão altera o currículo até você criar a variante.",
          )}
        </p>
        <div className="space-y-3">
          {detail.suggestions.map((item) => (
            <SuggestionCard
              key={item.suggestion_id}
              item={item}
              editing={editingSuggestion === item.suggestion_id}
              editedValue={editedValue}
              onEditedValue={onEditedValue}
              onEdit={() => onEditSuggestion(item)}
              onReview={(action) => onReview(item, action)}
              pending={pending}
            />
          ))}
        </div>
        {detail.suggestions.length === 0 && (
          <EmptyState
            title={tx("Sem sugestões ainda")}
            description={tx("Execute ou repita a análise depois de escolher currículo e vaga.")}
          />
        )}
      </Panel>
    );
  if (step === 7)
    return (
      <Panel title={tx("Variante e diff")} eyebrow={tx("Etapa 7")}>
        {!detail.variant ? (
          <div className="py-8 text-center">
            <FileDiff className="mx-auto h-8 w-8 text-accent-strong" />
            <p className="mt-3 text-sm">{tx("Crie uma cópia apenas com sugestões aprovadas.")}</p>
            <PrimaryAction onClick={onVariant} pending={pending} label={tx("Criar variante")} />
          </div>
        ) : (
          <div className="space-y-4">
            <div className="flex flex-wrap items-center justify-between gap-3">
              <h3 className="font-semibold">{detail.variant.title}</h3>
              <Link to="/resume-studio" className="text-xs font-semibold underline">
                {tx("Abrir no Resume Studio")}
              </Link>
            </div>
            {detail.variant.change_set.map((change) => (
              <div key={change.change_id} className="overflow-hidden rounded-xl border">
                <div className="border-b bg-muted/40 px-4 py-2 text-xs font-semibold">
                  {change.section} · {change.change_type}
                </div>
                <div className="grid md:grid-cols-2">
                  <DiffBlock label={tx("Antes")} value={change.before} tone="before" />
                  <DiffBlock label={tx("Depois")} value={change.after} tone="after" />
                </div>
                <div className="border-t px-4 py-3 text-xs text-muted-foreground">
                  <strong>{tx("Motivo:")}</strong> {change.reason} ·{" "}
                  <strong>{tx("Evidências:")}</strong> {change.source_refs.length}
                </div>
              </div>
            ))}
          </div>
        )}
      </Panel>
    );
  if (step === 8)
    return (
      <Panel title={tx("Kit de candidatura")} eyebrow={tx("Etapa 8")}>
        {!detail.kit ? (
          <div className="py-8 text-center">
            <Sparkles className="mx-auto h-8 w-8 text-accent-strong" />
            <p className="mt-3 text-sm">{tx("Gere rascunhos factuais para revisar e copiar.")}</p>
            <PrimaryAction onClick={onKit} pending={pending} label={tx("Criar kit")} />
          </div>
        ) : (
          <ApplicationKitReview
            kit={detail.kit}
            demo={demo}
            pending={pending}
            onRegenerate={onKit}
            onExport={onKitExport}
            onReview={onKitReview}
          />
        )}
      </Panel>
    );
  if (step === 9)
    return (
      <Panel title={tx("Plano de ação")} eyebrow={tx("Etapa 9")}>
        {!detail.action_plan ? (
          <div className="py-8 text-center">
            <ClipboardCheck className="mx-auto h-8 w-8 text-accent-strong" />
            <p className="mt-3 text-sm">
              {tx("Transforme bloqueadores reais em tarefas de 7 dias.")}
            </p>
            <PrimaryAction onClick={onPlan} pending={pending} label={tx("Criar plano de 7 dias")} />
          </div>
        ) : (
          <ol className="space-y-3">
            {detail.action_plan.items.map((item, index) => (
              <li key={item.action_item_id} className="flex gap-3 rounded-xl border p-4">
                <span className="grid h-7 w-7 shrink-0 place-items-center rounded-full bg-primary text-xs text-primary-foreground">
                  {index + 1}
                </span>
                <div>
                  <h3 className="text-sm font-semibold">{item.title}</h3>
                  <p className="mt-1 text-xs text-muted-foreground">{tx`${item.estimated_effort} · prioridade ${item.priority}`}</p>
                </div>
              </li>
            ))}
          </ol>
        )}
      </Panel>
    );
  return (
    <Panel title={tx("Salvar no Tracker")} eyebrow={tx("Etapa 10")}>
      {detail.session.status === "completed" ? (
        <div className="py-8 text-center">
          <CheckCircle2 className="mx-auto h-10 w-10 text-success-strong" />
          <h3 className="mt-3 text-lg font-semibold">{tx("Candidatura salva")}</h3>
          <p className="mt-2 text-xs text-muted-foreground">
            {tx("Tracker")} <code>{detail.session.tracker_application_id}</code>{" "}
            {tx("com vaga, currículo, relatório e kit vinculados por snapshots.")}
          </p>
          <Link
            to="/tracker"
            className="mt-5 inline-flex rounded-md bg-primary px-4 py-2 text-sm font-semibold text-primary-foreground"
          >
            {"Abrir Tracker"}
          </Link>
        </div>
      ) : (
        <div className="space-y-5">
          <div className="rounded-xl border bg-muted/30 p-4 text-sm">
            <h3 className="font-semibold">{tx("O que será salvo")}</h3>
            <ul className="mt-3 grid gap-2 text-xs text-muted-foreground sm:grid-cols-2">
              <li>{tx("✓ Snapshot da vaga")}</li>
              <li>{tx("✓ Currículo/variante usados")}</li>
              <li>{tx("✓ Relatório determinístico")}</li>
              <li>{tx("✓ Kit e plano vinculados")}</li>
            </ul>
          </div>
          <label className="flex cursor-pointer items-start gap-3 rounded-xl border p-4 text-sm">
            <input
              type="checkbox"
              checked={privacyAcknowledged}
              onChange={(event) => onPrivacyAcknowledged(event.target.checked)}
              className="mt-0.5 h-4 w-4"
            />
            <span>
              <strong>{tx("Confirmo o aviso de privacidade.")}</strong>
              <span className="mt-1 block text-xs text-muted-foreground">
                {tx("Nenhuma candidatura será enviada automaticamente.")}
              </span>
            </span>
          </label>
          <PrimaryAction
            onClick={onTracker}
            pending={pending}
            disabled={!privacyAcknowledged}
            label={tx("Salvar no Tracker")}
          />
        </div>
      )}
    </Panel>
  );
}

function Panel({
  title,
  eyebrow,
  children,
}: {
  title: string;
  eyebrow: string;
  children: React.ReactNode;
}) {
  return (
    <div className="rounded-2xl border bg-card p-5 shadow-[var(--shadow-soft)] sm:p-6">
      <p className="text-[10px] font-bold uppercase tracking-[0.18em] text-accent-strong">
        {eyebrow}
      </p>
      <h2 className="mt-1 mb-5 text-display text-xl">{title}</h2>
      {children}
    </div>
  );
}

function ReadinessReport({
  detail,
  onAnalyze,
  pending,
}: {
  detail: ApplicationLabDetail;
  onAnalyze: () => void;
  pending: boolean;
}) {
  const report = detail.report!;
  const dimensions = Object.values(report.source_dimensions);
  return (
    <div className="space-y-6" data-testid="readiness-report">
      {detail.analysis_bundle && <AnalysisBundleSummary bundle={detail.analysis_bundle} />}
      <div className="grid gap-4 lg:grid-cols-[180px_1fr]">
        <div className="grid place-items-center rounded-2xl bg-[image:var(--gradient-ink)] p-5 text-primary-foreground">
          <span className="text-display text-5xl tabular-nums">{report.readiness_score}</span>
          <span className="mt-1 text-xs text-white/65">{tx("readiness / 100")}</span>
        </div>
        <div className="rounded-xl border p-4">
          <h3 className="text-sm font-semibold">{tx("Cobertura, não promessa")}</h3>
          <p className="mt-2 text-xs leading-5 text-muted-foreground">{report.score_explanation}</p>
          <p className="mt-2 text-xs font-semibold text-warning-strong">
            {tx("Readiness não é probabilidade de entrevista.")}
          </p>
          <div className="mt-4 grid grid-cols-2 gap-3">
            <Metric
              label={tx("Evidências")}
              value={`${Math.round(report.evidence_coverage * 100)}%`}
            />
            <Metric
              label={tx("Requisitos")}
              value={`${Math.round(report.requirement_coverage * 100)}%`}
            />
          </div>
        </div>
      </div>
      <div className="grid gap-2 sm:grid-cols-2">
        {dimensions.map((dimension) => (
          <div key={dimension.dimension} className="flex items-start gap-3 rounded-lg border p-3">
            <StatusMark status={dimension.status} />
            <div className="min-w-0">
              <div className="flex items-center gap-2">
                <h4 className="text-xs font-semibold">{dimension.label}</h4>
                <span className="text-[10px] text-muted-foreground">
                  {dimension.status === "not_applicable"
                    ? "N/A"
                    : `${Math.round((dimension.coverage ?? 0) * 100)}%`}
                </span>
              </div>
              <p className="mt-1 text-[11px] leading-4 text-muted-foreground">
                {dimension.explanation}
              </p>
            </div>
          </div>
        ))}
      </div>
      <div>
        <h3 className="mb-3 text-sm font-semibold">
          {tx("Uma análise consolidada em três perspectivas")}
        </h3>
        <div className="grid gap-3 md:grid-cols-3">
          {Object.values(report.perspectives).map((perspective) => (
            <article key={perspective.perspective_id} className="rounded-xl border p-4">
              <h4 className="text-sm font-semibold">{perspective.label}</h4>
              <p className="mt-2 text-xs leading-5 text-muted-foreground">{perspective.summary}</p>
              <ul className="mt-3 space-y-2 text-xs">
                {perspective.findings.map((finding) => (
                  <li key={finding} className="flex gap-2">
                    <span className="text-accent-strong">•</span> {finding}
                  </li>
                ))}
              </ul>
            </article>
          ))}
        </div>
      </div>
      {report.top_blockers.length > 0 && (
        <div className="rounded-xl border border-warning/30 bg-warning/5 p-4">
          <h3 className="text-sm font-semibold">{tx("Bloqueadores prioritários")}</h3>
          <ul className="mt-2 space-y-1 text-xs text-muted-foreground">
            {report.top_blockers.map((item) => (
              <li key={item}>• {item}</li>
            ))}
          </ul>
        </div>
      )}
      <button
        type="button"
        onClick={onAnalyze}
        disabled={pending}
        className="inline-flex items-center gap-2 text-xs font-semibold underline disabled:opacity-50"
      >
        <RotateCcw className="h-3.5 w-3.5" /> {tx("Reexecutar somente a análise")}
      </button>
    </div>
  );
}

function AnalysisBundleSummary({
  bundle,
}: {
  bundle: NonNullable<ApplicationLabDetail["analysis_bundle"]>;
}) {
  const match = bundle.match_result.score_breakdown;
  const report = bundle.ats_result.report;
  return (
    <section className="space-y-3" data-testid="application-analysis-bundle">
      <div className="flex flex-wrap items-center justify-between gap-2">
        <div>
          <p className="text-[10px] font-bold uppercase tracking-[0.16em] text-accent-strong">
            {tx("Application Analysis Bundle")}
          </p>
          <h3 className="text-sm font-semibold">
            {tx("Quatro produtos independentes e rastreáveis")}
          </h3>
        </div>
        <span
          className={cn(
            "rounded-full px-2 py-1 text-[10px] font-semibold",
            bundle.status === "current"
              ? "bg-success/15 text-success-strong"
              : "bg-warning/15 text-warning-strong",
          )}
        >
          {bundle.status === "current" ? tx("Atual") : tx("Desatualizado")}
        </span>
      </div>
      {bundle.stale_reason && (
        <p className="rounded-lg border border-warning/30 bg-warning/5 p-3 text-xs">{tx`Artefato stale: ${bundle.stale_reason}`}</p>
      )}
      <div className="grid gap-3 md:grid-cols-2 xl:grid-cols-4">
        <BundleCard title={tx("Match")} score={match.assessed_match_score ?? match.match_score}>
          <span>{tx`Cobertura ${Math.round((match.requirement_coverage ?? 0) * 100)}%`}</span>
          <span>{tx`Confiança ${Math.round(match.confidence_score * 100)}%`}</span>
          <span>{tx`Risco ${match.risk_score}/100`}</span>
          <span>{tx`${match.unknown_requirement_count} requisito(s) unknown`}</span>
        </BundleCard>
        <BundleCard title="ATS" score={report ? null : bundle.ats_result.ats_score}>
          <span>{tx`${bundle.ats_result.present_keywords.length} termo(s) sustentado(s)`}</span>
          <span>{tx`${bundle.ats_result.missing_keywords.length} termo(s) ausente(s)`}</span>
          <span>{bundle.ats_result.assessment_status}</span>
        </BundleCard>
        <BundleCard title={tx("Readiness")} score={bundle.readiness_result.readiness_score}>
          <span>{tx`Evidência ${Math.round(bundle.readiness_result.evidence_coverage * 100)}%`}</span>
          <span>{tx`Requisitos ${Math.round(bundle.readiness_result.requirement_coverage * 100)}%`}</span>
          <span>{tx("Não é probabilidade de entrevista")}</span>
        </BundleCard>
        <BundleCard title={tx("Tailor")} score={null}>
          <span>{tx`${bundle.tailor_result.improved_bullets.length} bullet(s) revisável(is)`}</span>
          <span>{tx`${bundle.tailor_result.evidence_used.length} evidência(s) usada(s)`}</span>
        </BundleCard>
      </div>
      {report && (
        <>
          <AtsAnswers
            report={report}
            readability={null}
            unreadNote={tx("Confira a leitura no PDF ou DOCX depois de exportar a variante.")}
          />
          {report.adherence && <AdherenceSection adherence={report.adherence} />}
        </>
      )}
    </section>
  );
}

function BundleCard({
  title,
  score,
  children,
}: {
  title: string;
  score: number | null;
  children: React.ReactNode;
}) {
  return (
    <article className="rounded-xl border bg-muted/20 p-4">
      <div className="flex items-baseline justify-between gap-2">
        <h4 className="text-sm font-semibold">{title}</h4>
        {score !== null && <strong className="text-display text-2xl tabular-nums">{score}</strong>}
      </div>
      <div className="mt-3 grid gap-1 text-[11px] text-muted-foreground">{children}</div>
    </article>
  );
}

function SuggestionCard({
  item,
  editing,
  editedValue,
  onEditedValue,
  onEdit,
  onReview,
  pending,
}: {
  item: ApplicationSuggestion;
  editing: boolean;
  editedValue: string;
  onEditedValue: (value: string) => void;
  onEdit: () => void;
  onReview: (action: "accept" | "edit" | "reject" | "undo") => void;
  pending: boolean;
}) {
  // No replacement text: it is advice, it never changes the resume (the service skips it when
  // building the variant). Saying "cannot become a fact" next to an enabled Accept read as a
  // contradiction; the person acknowledges it instead.
  const advisory = !item.after.trim();
  return (
    <article className="rounded-xl border bg-card p-4 shadow-[var(--shadow-soft)]">
      <div className="flex flex-wrap items-start justify-between gap-3">
        <div>
          <p className="text-[10px] font-bold uppercase tracking-wider text-muted-foreground">
            {item.section} · {item.suggestion_type}
          </p>
          <p className="mt-2 text-xs text-muted-foreground">{item.reason}</p>
        </div>
        <StatusPill status={item.status} />
      </div>
      {(item.before || item.after) && (
        <div className="mt-4 grid gap-2 md:grid-cols-2">
          <DiffBlock label={tx("Antes")} value={item.before || "—"} tone="before" />
          <DiffBlock label={tx("Depois")} value={item.after || "—"} tone="after" />
        </div>
      )}
      {editing && (
        <div className="mt-4">
          <label htmlFor={`edit-${item.suggestion_id}`} className="text-xs font-semibold">
            {tx("Sua versão")}
          </label>
          <textarea
            id={`edit-${item.suggestion_id}`}
            value={editedValue}
            onChange={(event) => onEditedValue(event.target.value)}
            className="mt-2 min-h-24 w-full rounded-md border p-3 text-sm"
          />
        </div>
      )}
      <div className="mt-4 flex flex-wrap items-center gap-2">
        {item.status === "pending" ? (
          <>
            <button
              type="button"
              onClick={() => onReview("accept")}
              disabled={pending || (!item.evidence_used.length && Boolean(item.after))}
              className="rounded-md bg-primary px-3 py-1.5 text-xs font-semibold text-primary-foreground disabled:opacity-40"
            >
              {advisory ? tx("Entendi") : tx("Aceitar")}
            </button>
            <button
              type="button"
              onClick={editing ? () => onReview("edit") : onEdit}
              disabled={pending || !item.after}
              className="rounded-md border px-3 py-1.5 text-xs font-semibold disabled:opacity-40"
            >
              {editing ? tx("Salvar edição") : tx("Editar")}
            </button>
            <button
              type="button"
              onClick={() => onReview("reject")}
              disabled={pending}
              className="rounded-md border px-3 py-1.5 text-xs font-semibold text-destructive-strong"
            >
              {tx("Rejeitar")}
            </button>
          </>
        ) : (
          <button
            type="button"
            onClick={() => onReview("undo")}
            disabled={pending}
            className="inline-flex items-center gap-1 rounded-md border px-3 py-1.5 text-xs font-semibold"
          >
            <RotateCcw className="h-3 w-3" /> {tx("Desfazer decisão")}
          </button>
        )}
        <span className="ml-auto text-[11px] text-muted-foreground">
          {advisory
            ? tx("Orientação: não altera o currículo")
            : item.evidence_used.length > 0
              ? tx`${item.evidence_used.length} evidência(s)`
              : tx("Sem evidência — não pode virar fato")}
        </span>
      </div>
      {item.warnings.map((warning) => (
        <p key={warning} className="mt-3 flex items-center gap-2 text-xs text-warning-strong">
          <AlertTriangle className="h-3.5 w-3.5" /> {warning}
        </p>
      ))}
    </article>
  );
}

function DiffBlock({
  label,
  value,
  tone,
}: {
  label: string;
  value: string;
  tone: "before" | "after";
}) {
  return (
    <div
      className={cn(
        "p-3 text-xs leading-5",
        tone === "before" ? "bg-destructive/5" : "bg-success/5",
      )}
    >
      <p className="mb-1 text-[10px] font-bold uppercase tracking-wider text-muted-foreground">
        {label}
      </p>
      {value}
    </div>
  );
}

function Metric({ label, value }: { label: string; value: string }) {
  return (
    <div className="rounded-lg bg-muted p-3">
      <p className="text-[10px] uppercase tracking-wider text-muted-foreground">{label}</p>
      <p className="mt-1 text-display text-xl">{value}</p>
    </div>
  );
}

function StatusMark({ status }: { status: string }) {
  return (
    <span
      className={cn(
        "mt-0.5 grid h-5 w-5 shrink-0 place-items-center rounded-full text-[10px]",
        status === "met" && "bg-success/15 text-success-strong",
        status === "partial" && "bg-warning/15 text-warning-strong",
        status === "missing" && "bg-destructive/10 text-destructive-strong",
        status === "not_applicable" && "bg-muted text-muted-foreground",
      )}
    >
      {status === "met" ? (
        <Check className="h-3 w-3" />
      ) : status === "missing" ? (
        <X className="h-3 w-3" />
      ) : (
        "•"
      )}
    </span>
  );
}

function StatusPill({ status }: { status: SuggestionStatus }) {
  const labels: Record<SuggestionStatus, string> = {
    pending: tx("Pendente"),
    accepted: tx("Aceita"),
    edited: tx("Editada"),
    rejected: tx("Rejeitada"),
  };
  return (
    <span
      className={cn(
        "rounded-full px-2 py-1 text-[10px] font-semibold",
        status === "pending" && "bg-muted",
        (status === "accepted" || status === "edited") && "bg-success/15 text-success-strong",
        status === "rejected" && "bg-destructive/10 text-destructive-strong",
      )}
    >
      {labels[status]}
    </span>
  );
}

function PrimaryAction({
  onClick,
  pending,
  label,
  disabled = false,
}: {
  onClick: () => void;
  pending: boolean;
  label: string;
  disabled?: boolean;
}) {
  return (
    <button
      type="button"
      onClick={onClick}
      disabled={pending || disabled}
      className="mx-auto mt-5 inline-flex items-center gap-2 rounded-md bg-primary px-4 py-2.5 text-sm font-semibold text-primary-foreground hover:opacity-90 disabled:opacity-40"
    >
      {pending ? <Loader2 className="h-4 w-4 animate-spin" /> : <Sparkles className="h-4 w-4" />}
      {label}
    </button>
  );
}

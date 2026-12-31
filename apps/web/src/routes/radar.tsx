import { createFileRoute, Link } from "@tanstack/react-router";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import {
  AlertCircle,
  Bell,
  CheckCircle2,
  Database,
  ExternalLink,
  FileSearch,
  Filter,
  Inbox,
  Loader2,
  Play,
  Plus,
  RadioTower,
  Save,
  Search,
  ShieldCheck,
  Sparkles,
  Target,
  WandSparkles,
  type LucideIcon,
} from "lucide-react";
import type { ReactNode } from "react";
import { useMemo, useState } from "react";
import { toast } from "@/lib/notify";
import { AppShell } from "@/components/app-shell";
import { PageTabs } from "@/components/page-tabs";
import { SectionCard } from "@/components/section-card";
import { EmptyState, ErrorState, LoadingState } from "@/components/states";
import { useApi } from "@/lib/api/hooks";
import { useApiMode } from "@/lib/api/mode";
import type {
  JobWishlist,
  LocalNotification,
  RadarAlert,
  RadarResult,
  RadarSchedule,
  RadarSource,
  WishlistDraftResult,
} from "@/lib/api/types";
import { cn } from "@/lib/utils";
import { levelLabel, stateLabel } from "@/lib/codes";
import { pageLocale, tx } from "@/lib/i18n/tx";

export const Route = createFileRoute("/radar")({
  head: () => ({
    meta: [
      { title: tx("Radar de Vagas - SotuHire") },
      {
        name: "description",
        content: tx(
          "Radar local-first para fontes públicas, feeds RSS e alertas de vagas alinhadas à wishlist.",
        ),
      },
    ],
  }),
  component: RadarPage,
});

function RadarPage() {
  const api = useApi();
  const { mode, baseUrl } = useApiMode();
  const qc = useQueryClient();
  const [lastRunResults, setLastRunResults] = useState<RadarResult[]>([]);
  const [lastRunAlerts, setLastRunAlerts] = useState<RadarAlert[]>([]);
  const [wishlistName, setWishlistName] = useState(tx("Busca profissional revisada"));
  const [targetTitles, setTargetTitles] = useState(
    tx("Estágio em Engenharia, Analista Júnior, Assistente Técnico"),
  );
  const [targetDomains, setTargetDomains] = useState(tx("Engenharia, Operações, Dados"));
  const [targetSeniority, setTargetSeniority] = useState(tx("estágio, júnior"));
  const [requiredSkills, setRequiredSkills] = useState(tx("Excel, relatórios técnicos, qualidade"));
  const [desiredSkills, setDesiredSkills] = useState(tx("Python, Power BI, comunicação"));
  const [excludedTerms, setExcludedTerms] = useState("PJ");
  const [locations, setLocations] = useState("Remoto, Brasil");
  const [minScore, setMinScore] = useState(70);
  const [minAtsScore, setMinAtsScore] = useState(60);
  const [wishlistNotes, setWishlistNotes] = useState(
    tx("Revise esta wishlist antes de rodar o Radar."),
  );
  const [aiWishlistText, setAiWishlistText] = useState(
    tx(
      "Sou estudante de engenharia e quero estágio ou vaga júnior em operações, qualidade ou dados. Tenho Excel, relatórios técnicos e interesse em Power BI. Prefiro remoto ou híbrido e não quero PJ.",
    ),
  );
  const [useProfileContext, setUseProfileContext] = useState(true);
  const [useAiForRadar, setUseAiForRadar] = useState(false);
  const [draft, setDraft] = useState<WishlistDraftResult | null>(null);
  const [sourceName, setSourceName] = useState(tx("Feed público fictício"));
  const [sourceUrl, setSourceUrl] = useState("https://example.com/jobs.xml");
  const [sourceFilter, setSourceFilter] = useState("all");
  const [scheduleName, setScheduleName] = useState(tx("Radar diário com perfil"));
  const [scheduleFrequency, setScheduleFrequency] = useState<RadarSchedule["frequency"]>("daily");
  const [scheduleInterval, setScheduleInterval] = useState(120);
  const [scheduleQuietStart, setScheduleQuietStart] = useState("22:00");
  const [scheduleQuietEnd, setScheduleQuietEnd] = useState("07:00");
  const [scheduleCooldown, setScheduleCooldown] = useState(720);
  const [scheduleUseAi, setScheduleUseAi] = useState(false);
  const [scheduleUseProfile, setScheduleUseProfile] = useState(true);

  const wishlistsQ = useQuery({
    queryKey: ["radar-wishlists", mode, baseUrl],
    queryFn: () => api.radarWishlists(),
    retry: false,
  });
  const sourcesQ = useQuery({
    queryKey: ["radar-sources", mode, baseUrl],
    queryFn: () => api.radarSources(),
    retry: false,
  });
  const resultsQ = useQuery({
    queryKey: ["radar-results", mode, baseUrl],
    queryFn: () => api.radarResults(),
    retry: false,
  });
  const alertsQ = useQuery({
    queryKey: ["radar-alerts", mode, baseUrl],
    queryFn: () => api.radarAlerts(),
    retry: false,
  });
  const statsQ = useQuery({
    queryKey: ["radar-stats", mode, baseUrl],
    queryFn: () => api.radarStats(),
    retry: false,
  });
  const runsQ = useQuery({
    queryKey: ["radar-runs", mode, baseUrl],
    queryFn: () => api.radarRuns(),
    retry: false,
  });
  const schedulesQ = useQuery({
    queryKey: ["radar-schedules", mode, baseUrl],
    queryFn: () => api.radarSchedules(),
    retry: false,
  });
  const scheduledRunsQ = useQuery({
    queryKey: ["radar-scheduled-runs", mode, baseUrl],
    queryFn: () => api.radarScheduledRuns(),
    retry: false,
  });
  const schedulerStatusQ = useQuery({
    queryKey: ["radar-scheduler-status", mode, baseUrl],
    queryFn: () => api.radarSchedulerStatus(),
    retry: false,
  });
  const notificationsQ = useQuery({
    queryKey: ["notifications", mode, baseUrl],
    queryFn: () => api.notifications(),
    retry: false,
  });

  const activeWishlist = wishlistsQ.data?.wishlists.find((item) => item.is_active);
  const activeSources = sourcesQ.data?.sources.filter((item) => item.is_active) ?? [];
  const shownResults = (
    lastRunResults.length ? lastRunResults : (resultsQ.data?.results ?? [])
  ).filter((result) => sourceFilter === "all" || result.source_type === sourceFilter);
  const shownAlerts = lastRunAlerts.length ? lastRunAlerts : (alertsQ.data?.alerts ?? []);
  const schedules = schedulesQ.data?.schedules ?? [];
  const notifications = notificationsQ.data?.notifications ?? [];

  const invalidateRadar = () => {
    qc.invalidateQueries({ queryKey: ["radar-wishlists"] });
    qc.invalidateQueries({ queryKey: ["radar-sources"] });
    qc.invalidateQueries({ queryKey: ["radar-results"] });
    qc.invalidateQueries({ queryKey: ["radar-alerts"] });
    qc.invalidateQueries({ queryKey: ["radar-stats"] });
    qc.invalidateQueries({ queryKey: ["radar-runs"] });
    qc.invalidateQueries({ queryKey: ["radar-schedules"] });
    qc.invalidateQueries({ queryKey: ["radar-scheduled-runs"] });
    qc.invalidateQueries({ queryKey: ["radar-scheduler-status"] });
    qc.invalidateQueries({ queryKey: ["notifications"] });
  };

  function applyDraftToForm(data: WishlistDraftResult) {
    const wishlist = data.wishlist;
    setWishlistName(wishlist.name);
    setTargetTitles(wishlist.target_titles.join(", "));
    setTargetDomains(wishlist.target_domains.join(", "));
    setTargetSeniority(wishlist.target_seniority.join(", "));
    setRequiredSkills(wishlist.required_skills.join(", "));
    setDesiredSkills(wishlist.desired_skills.join(", "));
    setExcludedTerms(wishlist.excluded_terms.join(", "));
    setLocations(wishlist.locations.join(", "));
    setMinScore(wishlist.min_match_score);
    setMinAtsScore(wishlist.min_ats_score);
    setWishlistNotes(wishlist.notes || tx("Rascunho revisado manualmente antes de salvar."));
  }

  const createWishlist = useMutation({
    mutationFn: () =>
      api.radarCreateWishlist({
        name: wishlistName,
        target_titles: splitList(targetTitles),
        target_domains: splitList(targetDomains),
        target_seniority: splitList(targetSeniority),
        required_skills: splitList(requiredSkills),
        desired_skills: splitList(desiredSkills),
        excluded_terms: splitList(excludedTerms),
        locations: splitList(locations),
        remote_preferences: splitList(locations).some((item) => /remoto/i.test(item))
          ? ["remoto"]
          : [],
        min_match_score: minScore,
        min_ats_score: minAtsScore,
        notify_on_new_matches: true,
        notes: wishlistNotes,
        is_active: true,
      }),
    onSuccess: (data) => {
      toast.success(data.message || tx("Wishlist criada."));
      invalidateRadar();
    },
    onError: (error) =>
      toast.error(error instanceof Error ? error.message : tx("Falha ao criar wishlist.")),
  });

  const draftWishlist = useMutation({
    mutationFn: () =>
      api.radarDraftWishlist({
        free_text: aiWishlistText,
        use_profile_context: useProfileContext,
        language: "pt-BR",
      }),
    onSuccess: (data) => {
      setDraft(data);
      applyDraftToForm(data);
      toast.success(tx("Rascunho de wishlist gerado. Revise antes de salvar."));
    },
    onError: (error) =>
      toast.error(error instanceof Error ? error.message : tx("Falha ao gerar rascunho.")),
  });

  const createSource = useMutation({
    mutationFn: () =>
      api.radarCreateSource({
        name: sourceName,
        source_type: "public_feed",
        url: sourceUrl,
        status: "available",
        max_results: 20,
        timeout_seconds: 6,
        rate_limit_seconds: 1,
        is_active: true,
      }),
    onSuccess: (data) => {
      toast.success(data.message || tx("Fonte criada."));
      invalidateRadar();
    },
    onError: (error) =>
      toast.error(error instanceof Error ? error.message : tx("Falha ao criar fonte.")),
  });

  const runRadar = useMutation({
    mutationFn: () =>
      api.radarRun({
        wishlist_id: activeWishlist?.id,
        source_ids: activeSources.map((item) => item.id),
        keywords: activeWishlist ? [] : splitList(targetTitles),
        use_ai: useAiForRadar,
      }),
    onSuccess: (data) => {
      setLastRunResults(data.results);
      setLastRunAlerts(data.alerts);
      const notice = data.run.errors.length ? toast.warning : toast.success;
      notice(data.message || tx("Radar concluído."));
      if (data.run.warnings.length) toast.warning(data.run.warnings.join(" "));
      invalidateRadar();
    },
    onError: (error) =>
      toast.error(error instanceof Error ? error.message : tx("Falha ao rodar radar.")),
  });
  const canRunRadar = activeSources.length > 0 && !runRadar.isPending;

  const createSchedule = useMutation({
    mutationFn: () =>
      api.radarCreateSchedule({
        name: scheduleName,
        enabled: true,
        wishlist_id: activeWishlist?.id || null,
        source_ids: activeSources.map((item) => item.id),
        keywords: activeWishlist ? [] : splitList(targetTitles),
        use_ai: scheduleUseAi,
        use_profile_context: scheduleUseProfile,
        frequency: scheduleFrequency,
        interval_minutes: scheduleFrequency === "custom_interval" ? scheduleInterval : null,
        quiet_hours_start: scheduleQuietStart || null,
        quiet_hours_end: scheduleQuietEnd || null,
        cooldown_minutes: scheduleCooldown,
        min_match_score: minScore,
        min_ats_score: minAtsScore,
        notify_on_new_matches: true,
        notify_on_score_threshold: true,
      }),
    onSuccess: (data) => {
      toast.success(data.message || tx("Agendamento criado."));
      invalidateRadar();
    },
    onError: (error) =>
      toast.error(error instanceof Error ? error.message : tx("Falha ao criar agendamento.")),
  });

  const patchSchedule = useMutation({
    mutationFn: ({ id, patch }: { id: string; patch: Partial<RadarSchedule> }) =>
      api.radarPatchSchedule(id, patch),
    onSuccess: (data) => {
      toast.success(data.message || tx("Agendamento atualizado."));
      invalidateRadar();
    },
    onError: (error) =>
      toast.error(error instanceof Error ? error.message : tx("Falha ao atualizar agendamento.")),
  });

  const deleteSchedule = useMutation({
    mutationFn: (id: string) => api.radarDeleteSchedule(id),
    onSuccess: (data) => {
      toast.success(data.message || tx("Agendamento pausado."));
      invalidateRadar();
    },
    onError: (error) =>
      toast.error(error instanceof Error ? error.message : tx("Falha ao pausar agendamento.")),
  });

  const runScheduleNow = useMutation({
    mutationFn: (id: string) => api.radarRunScheduleNow(id),
    onSuccess: (data) => {
      toast.success(data.message || tx("Agendamento executado."));
      invalidateRadar();
    },
    onError: (error) =>
      toast.error(error instanceof Error ? error.message : tx("Falha ao rodar agendamento.")),
  });

  const startScheduler = useMutation({
    mutationFn: () => api.radarSchedulerStart(),
    onSuccess: () => {
      toast.success(tx("Scheduler local iniciado."));
      invalidateRadar();
    },
    onError: (error) =>
      toast.error(error instanceof Error ? error.message : tx("Falha ao iniciar scheduler.")),
  });

  const stopScheduler = useMutation({
    mutationFn: () => api.radarSchedulerStop(),
    onSuccess: () => {
      toast.success(tx("Scheduler local parado."));
      invalidateRadar();
    },
    onError: (error) =>
      toast.error(error instanceof Error ? error.message : tx("Falha ao parar scheduler.")),
  });

  const saveInbox = useMutation({
    mutationFn: (id: string) => api.radarSaveInbox(id),
    onSuccess: (data) => {
      toast.success(data.message || tx("Salvo na Caixa de Entrada."));
      invalidateRadar();
    },
    onError: (error) =>
      toast.error(error instanceof Error ? error.message : tx("Não foi possível salvar.")),
  });

  const saveTracker = useMutation({
    mutationFn: (id: string) => api.radarSaveTracker(id),
    onSuccess: (data) => {
      toast.success(data.message || tx("Salvo em Candidaturas."));
      invalidateRadar();
    },
    onError: (error) =>
      toast.error(
        error instanceof Error ? error.message : tx("Não foi possível salvar no tracker."),
      ),
  });

  const patchResult = useMutation({
    mutationFn: ({ id, status }: { id: string; status: RadarResult["radar_status"] }) =>
      api.radarPatchResult(id, { status }),
    onSuccess: (data) => {
      toast.success(data.message || tx("Resultado atualizado."));
      invalidateRadar();
    },
    onError: (error) =>
      toast.error(error instanceof Error ? error.message : tx("Falha ao atualizar resultado.")),
  });

  const markAlertRead = useMutation({
    mutationFn: (id: string) => api.radarPatchAlert(id, { status: "read" }),
    onSuccess: (data) => {
      toast.success(data.message || tx("Alerta marcado como lido."));
      invalidateRadar();
    },
    onError: (error) =>
      toast.error(error instanceof Error ? error.message : tx("Falha ao atualizar alerta.")),
  });

  const markNotificationRead = useMutation({
    mutationFn: (id: string) => api.notificationPatch(id, { read: true }),
    onSuccess: (data) => {
      toast.success(data.message || tx("Notificação marcada como lida."));
      invalidateRadar();
    },
    onError: (error) =>
      toast.error(error instanceof Error ? error.message : tx("Falha ao atualizar notificação.")),
  });

  const markAllNotificationsRead = useMutation({
    mutationFn: () => api.notificationsMarkAllRead(),
    onSuccess: (data) => {
      toast.success(data.message || tx("Notificações marcadas como lidas."));
      invalidateRadar();
    },
    onError: (error) =>
      toast.error(error instanceof Error ? error.message : tx("Falha ao atualizar notificações.")),
  });

  const clearReadNotifications = useMutation({
    mutationFn: () => api.notificationsDeleteRead(),
    onSuccess: (data) => {
      toast.success(data.message || tx("Notificações lidas removidas."));
      invalidateRadar();
    },
    onError: (error) =>
      toast.error(error instanceof Error ? error.message : tx("Falha ao limpar notificações.")),
  });

  const hasRealEmpty =
    mode === "real" &&
    !wishlistsQ.isLoading &&
    !sourcesQ.isLoading &&
    !resultsQ.isLoading &&
    (wishlistsQ.data?.wishlists.length ?? 0) === 0 &&
    (sourcesQ.data?.sources.length ?? 0) === 0 &&
    (resultsQ.data?.results.length ?? 0) === 0;

  return (
    <AppShell
      title={tx("Radar de Vagas")}
      description={tx(
        "Monitore fontes públicas e feeds permitidos, compare com sua wishlist e revise tudo manualmente.",
      )}
      actions={
        <button
          onClick={() => runRadar.mutate()}
          disabled={!canRunRadar}
          data-testid="radar-run-now"
          title={
            activeSources.length ? tx("Rodar fontes ativas") : tx("Adicione uma fonte ativa antes")
          }
          className="inline-flex items-center gap-1.5 rounded-md bg-primary px-3 py-1.5 text-xs font-medium text-primary-foreground hover:opacity-90 disabled:opacity-60"
        >
          {runRadar.isPending ? (
            <Loader2 className="h-3.5 w-3.5 animate-spin" />
          ) : (
            <Play className="h-3.5 w-3.5" />
          )}
          {tx("Rodar radar agora")}
        </button>
      }
    >
      <div className="space-y-6">
        <section id="radar-summary" data-testid="radar-summary" aria-label={tx("Resumo do Radar")}>
          {/* One strip, not four look-alike cards: each figure jumps to where it is handled.
              "—" when the numbers did not load, never a zero that looks like data. */}
          <ul className="grid grid-cols-2 gap-x-6 gap-y-5 sm:grid-cols-4">
            {(
              [
                [tx("Resultados"), statsQ.data?.total_results, "resultados", "border-accent"],
                [
                  tx("Alertas novos"),
                  statsQ.data?.unread_alerts ??
                    (statsQ.isError
                      ? undefined
                      : shownAlerts.filter((a) => a.status === "unread").length),
                  "resultados",
                  "border-seal",
                ],
                [tx("Fontes ativas"), statsQ.data?.active_sources, "fontes", ""],
                [tx("Duplicatas"), statsQ.data?.duplicates, "resultados", ""],
              ] as const
            ).map(([label, value, tab, tone]) => (
              <li key={label}>
                <Link
                  to="/radar"
                  hash={tab}
                  className={cn(
                    "group block border-l-[3px] py-0.5 pl-4",
                    (value ?? 0) > 0 && tone ? tone : "border-rule",
                  )}
                >
                  <span className="text-metric block text-3xl">{value ?? "—"}</span>
                  <span className="mt-1 block text-sm text-muted-foreground group-hover:text-foreground group-hover:underline">
                    {label}
                  </span>
                </Link>
              </li>
            ))}
          </ul>
        </section>

        {hasRealEmpty && (
          <div
            data-testid="radar-real-empty"
            className="rounded-xl border border-dashed border-border bg-muted/30 p-5 text-sm text-muted-foreground"
          >
            {tx(
              "API Real sem Radar configurado. Crie uma wishlist, adicione uma fonte RSS pública e rode a busca manualmente.",
            )}
          </div>
        )}

        {!sourcesQ.isLoading && activeSources.length === 0 && (
          <div className="rounded-xl border border-warning/30 bg-warning/5 p-4 text-sm text-muted-foreground">
            {tx(
              "Adicione uma fonte ativa antes de rodar o Radar. Fontes RSS públicas e páginas públicas simples sempre ficam sob revisão manual.",
            )}
          </div>
        )}

        <PageTabs
          label={tx("Partes do Radar")}
          tabs={[
            {
              id: "resultados",
              label: tx("Vagas encontradas"),
              count: shownResults.length,
              content: (
                <div className="grid gap-x-10 gap-y-6 xl:grid-cols-[1.5fr_1fr]">
                  <SectionCard
                    id="radar-results"
                    title={
                      <span className="flex items-center gap-2">
                        <Search className="h-4 w-4 text-accent-strong" />
                        {tx("Resultados do Radar")}
                      </span>
                    }
                    description={tx("Revise evidências, lacunas e origem antes de salvar.")}
                    actions={
                      <select
                        value={sourceFilter}
                        onChange={(event) => setSourceFilter(event.target.value)}
                        aria-label={tx("Filtrar oportunidades por fonte")}
                        data-testid="radar-source-filter"
                        className="h-8 rounded-md border border-input bg-card px-2 text-xs outline-none"
                      >
                        <option value="all">{tx("Todas as fontes")}</option>
                        <option value="public_feed">{tx("RSS")}</option>
                        <option value="official_api">{tx("API oficial")}</option>
                        <option value="manual_public_page">{tx("Página pública")}</option>
                        <option value="authenticated_assisted_capture">
                          {tx("Captura assistida")}
                        </option>
                        <option value="public_exam">{tx("Edital / concurso")}</option>
                      </select>
                    }
                  >
                    {resultsQ.isLoading && !shownResults.length ? (
                      <LoadingState />
                    ) : resultsQ.isError ? (
                      <ErrorState error={resultsQ.error} onRetry={() => resultsQ.refetch()} />
                    ) : shownResults.length ? (
                      <div className="space-y-3" data-testid="radar-results-panel">
                        {shownResults.map((result) => (
                          <ResultCard
                            key={result.id}
                            result={result}
                            onSaveInbox={() => saveInbox.mutate(result.id)}
                            onSaveTracker={() => saveTracker.mutate(result.id)}
                            onIgnore={() =>
                              patchResult.mutate({ id: result.id, status: "ignored" })
                            }
                          />
                        ))}
                      </div>
                    ) : (
                      <EmptyState
                        title={tx("Nenhum resultado do Radar")}
                        description={tx(
                          "Cadastre fontes públicas, crie uma wishlist e rode o Radar manualmente.",
                        )}
                      />
                    )}
                  </SectionCard>
                  <div className="space-y-6">
                    <SectionCard
                      id="radar-alerts"
                      title={
                        <span className="flex items-center gap-2">
                          <Bell className="h-4 w-4 text-accent-strong" />
                          {tx("Alertas")}
                        </span>
                      }
                      description={tx("Avisos locais gerados por score e erros de fonte.")}
                    >
                      <div className="space-y-3" data-testid="radar-alerts-panel">
                        {alertsQ.isLoading && !shownAlerts.length ? (
                          <LoadingState />
                        ) : shownAlerts.length ? (
                          shownAlerts.map((alert) => (
                            <div
                              key={alert.id}
                              className="rounded-lg border border-border bg-muted/30 p-3"
                            >
                              <div className="flex items-start justify-between gap-3">
                                <div>
                                  <div className="text-sm font-semibold">{alert.title}</div>
                                  <p className="mt-1 text-xs text-muted-foreground">
                                    {alert.message}
                                  </p>
                                </div>
                                <ScoreBadge value={alert.score} />
                              </div>
                              <button
                                onClick={() => markAlertRead.mutate(alert.id)}
                                data-testid="radar-mark-alert-read"
                                className="mt-3 inline-flex items-center gap-1 rounded-md border border-input bg-card px-2.5 py-1.5 text-xs font-medium hover:bg-muted"
                              >
                                <CheckCircle2 className="h-3 w-3" /> {tx("Marcar como lido")}
                              </button>
                            </div>
                          ))
                        ) : (
                          <p className="text-sm text-muted-foreground">
                            {tx(
                              "Nenhum alerta ainda. Rode o Radar depois de configurar wishlist e fonte.",
                            )}
                          </p>
                        )}
                      </div>
                    </SectionCard>
                    <SectionCard
                      id="radar-runs"
                      title={tx("Rodadas")}
                      description={tx("Histórico local das execuções manuais.")}
                    >
                      <div className="space-y-3">
                        {(runsQ.data?.runs ?? []).slice(0, 5).map((run) => (
                          <div
                            key={run.id}
                            className="rounded-lg border border-border bg-muted/30 p-3 text-sm"
                          >
                            <div className="flex items-center justify-between gap-3">
                              <span className="font-medium">{tx`Rodada ${run.id.slice(0, 8)}`}</span>
                              <span className="text-xs text-muted-foreground">{tx`${run.total_found} [vaga|vagas]`}</span>
                            </div>
                            <div className="mt-2 grid grid-cols-3 gap-2 text-xs text-muted-foreground">
                              <span>{tx`${run.total_sources} [fonte|fontes]`}</span>
                              <span>{tx`${run.total_alerted} [alerta|alertas]`}</span>
                              <span>{tx`${run.total_errors} [erro|erros]`}</span>
                            </div>
                          </div>
                        ))}
                        {!runsQ.isLoading && !(runsQ.data?.runs.length ?? 0) && (
                          <p className="text-sm text-muted-foreground">
                            {tx("Nenhuma rodada registrada.")}
                          </p>
                        )}
                        <div className="rounded-lg border border-border bg-muted/30 p-3 text-xs text-muted-foreground">
                          {tx(
                            "Limites padrão: até 10 fontes por rodada, 50 resultados por fonte, timeout curto e revisão manual antes de salvar.",
                          )}
                        </div>
                      </div>
                    </SectionCard>
                  </div>
                </div>
              ),
            },
            {
              id: "busca",
              label: tx("O que você procura"),
              content: (
                <div className="space-y-6">
                  <SectionCard
                    id="radar-ai-wishlist"
                    title={
                      <span className="flex items-center gap-2">
                        <WandSparkles className="h-4 w-4 text-accent-strong" />
                        {tx("Criar wishlist com IA")}
                      </span>
                    }
                    description={tx(
                      "Transforme um pedido em texto livre em um rascunho editável. Nada é salvo automaticamente.",
                    )}
                  >
                    <div className="grid gap-4 lg:grid-cols-[1fr_0.9fr]">
                      <div className="space-y-3">
                        <label className="text-xs font-medium">
                          {tx("O que você está procurando?")}
                          <textarea
                            value={aiWishlistText}
                            onChange={(event) => setAiWishlistText(event.target.value)}
                            data-testid="radar-wishlist-ai-text"
                            className="mt-1 min-h-28 w-full rounded-md border border-input bg-card px-3 py-2 text-sm outline-none focus:border-accent/50 focus:ring-2 focus:ring-accent/20"
                          />
                        </label>
                        <label className="flex items-start gap-2 rounded-lg border border-border bg-muted/30 p-3 text-xs text-muted-foreground">
                          <input
                            type="checkbox"
                            checked={useProfileContext}
                            onChange={(event) => setUseProfileContext(event.target.checked)}
                            data-testid="radar-wishlist-profile-context"
                            className="mt-0.5"
                          />
                          {tx(
                            "Usar o contexto do Perfil para sugerir os campos. Ele só vai para a IA se “Contexto da memória local” estiver ligado em Configurações.",
                          )}
                        </label>
                        {useProfileContext && (
                          <span
                            data-testid="radar-profile-context-badge"
                            className="inline-flex rounded-full border border-accent/30 bg-accent/10 px-2.5 py-1 text-xs font-semibold text-accent-strong"
                          >
                            {tx("Contexto do perfil aplicado")}
                          </span>
                        )}
                        <div className="flex flex-wrap items-center gap-2">
                          <button
                            onClick={() => draftWishlist.mutate()}
                            disabled={draftWishlist.isPending || !aiWishlistText.trim()}
                            data-testid="radar-generate-wishlist-draft"
                            className="inline-flex items-center gap-1.5 rounded-md bg-primary px-3 py-2 text-xs font-medium text-primary-foreground hover:opacity-90 disabled:opacity-60"
                          >
                            {draftWishlist.isPending ? (
                              <Loader2 className="h-3.5 w-3.5 animate-spin" />
                            ) : (
                              <Sparkles className="h-3.5 w-3.5" />
                            )}
                            {tx("Gerar sugestão")}
                          </button>
                          {draft && (
                            <Badge
                              tone={
                                draft.analysis_mode === "ai"
                                  ? "success"
                                  : draft.analysis_mode === "fallback"
                                    ? "warning"
                                    : "muted"
                              }
                            >
                              <span data-testid="radar-draft-mode-badge">
                                {draft.analysis_mode === "ai"
                                  ? tx("IA")
                                  : draft.analysis_mode === "fallback"
                                    ? tx("Fallback local")
                                    : tx("Local")}
                              </span>
                            </Badge>
                          )}
                        </div>
                      </div>

                      <div className="space-y-3">
                        {draft ? (
                          <>
                            <div className="rounded-lg border border-border bg-muted/30 p-3">
                              <div className="flex items-center justify-between gap-2">
                                <div>
                                  <div className="text-sm font-semibold">{draft.wishlist.name}</div>
                                  <div className="text-xs text-muted-foreground">{tx`Confiança ${Math.round(draft.confidence * 100)}% · revisão humana obrigatória`}</div>
                                </div>
                                <button
                                  onClick={() => applyDraftToForm(draft)}
                                  data-testid="radar-apply-wishlist-draft"
                                  className="rounded-md border border-input bg-card px-2.5 py-1.5 text-xs font-medium hover:bg-muted"
                                >
                                  {tx("Preencher formulário")}
                                </button>
                              </div>
                              <div className="mt-3 space-y-2">
                                <MiniList title={tx("Suposições")} items={draft.assumptions} />
                                <MiniList
                                  title={tx("Perguntas para confirmar")}
                                  items={draft.questions_to_confirm}
                                />
                                <MiniList title={tx("Avisos")} items={draft.warnings} />
                              </div>
                            </div>
                          </>
                        ) : (
                          <div className="rounded-lg border border-dashed border-border bg-muted/30 p-4 text-sm text-muted-foreground">
                            {tx(
                              "Descreva cargos, áreas, habilidades, locais e termos que quer evitar. O SotuHire gera um rascunho e você decide o que salvar.",
                            )}
                          </div>
                        )}
                      </div>
                    </div>
                  </SectionCard>
                  <SectionCard
                    id="radar-wishlist"
                    title={
                      <span className="flex items-center gap-2">
                        <Target className="h-4 w-4 text-accent-strong" />
                        {tx("Wishlist")}
                      </span>
                    }
                    description={tx("Defina o pedido de vaga que deve gerar alerta.")}
                    className="xl:col-span-2"
                  >
                    {wishlistsQ.isError ? (
                      <ErrorState error={wishlistsQ.error} onRetry={() => wishlistsQ.refetch()} />
                    ) : (
                      <div className="grid gap-4 lg:grid-cols-[1.1fr_0.9fr]">
                        <div className="space-y-3">
                          <TextField
                            label={tx("Nome")}
                            value={wishlistName}
                            onChange={setWishlistName}
                          />
                          <TextField
                            label={tx("Cargos aceitos")}
                            value={targetTitles}
                            onChange={setTargetTitles}
                          />
                          <div className="grid gap-3 sm:grid-cols-2">
                            <TextField
                              label={tx("Domínios/áreas")}
                              value={targetDomains}
                              onChange={setTargetDomains}
                            />
                            <TextField
                              label={tx("Senioridade")}
                              value={targetSeniority}
                              onChange={setTargetSeniority}
                            />
                          </div>
                          <TextField
                            label={tx("Skills obrigatórias")}
                            value={requiredSkills}
                            onChange={setRequiredSkills}
                          />
                          <TextField
                            label={tx("Skills desejáveis")}
                            value={desiredSkills}
                            onChange={setDesiredSkills}
                          />
                          <TextField
                            label={tx("Termos a evitar")}
                            value={excludedTerms}
                            onChange={setExcludedTerms}
                          />
                          <div className="grid gap-3 sm:grid-cols-[1fr_120px_120px]">
                            <TextField
                              label={tx("Locais/modelos aceitos")}
                              value={locations}
                              onChange={setLocations}
                            />
                            <label className="text-xs font-medium">
                              {tx("Score mínimo")}
                              <input
                                value={minScore}
                                onChange={(event) => setMinScore(Number(event.target.value) || 0)}
                                type="number"
                                min={0}
                                max={100}
                                className="mt-1 h-9 w-full rounded-md border border-input bg-card px-3 text-sm outline-none focus:border-accent/50 focus:ring-2 focus:ring-accent/20"
                              />
                            </label>
                            <label className="text-xs font-medium">
                              {tx("ATS mínimo")}
                              <input
                                value={minAtsScore}
                                onChange={(event) =>
                                  setMinAtsScore(Number(event.target.value) || 0)
                                }
                                type="number"
                                min={0}
                                max={100}
                                className="mt-1 h-9 w-full rounded-md border border-input bg-card px-3 text-sm outline-none focus:border-accent/50 focus:ring-2 focus:ring-accent/20"
                              />
                            </label>
                          </div>
                          <TextField
                            label={tx("Notas")}
                            value={wishlistNotes}
                            onChange={setWishlistNotes}
                          />
                          <button
                            onClick={() => createWishlist.mutate()}
                            disabled={createWishlist.isPending}
                            data-testid="radar-create-wishlist"
                            className="inline-flex items-center gap-1.5 rounded-md bg-primary px-3 py-2 text-xs font-medium text-primary-foreground hover:opacity-90 disabled:opacity-60"
                          >
                            <Plus className="h-3.5 w-3.5" /> {tx("Salvar wishlist")}
                          </button>
                        </div>
                        <div className="rounded-lg border border-border bg-muted/30 p-3">
                          <h3 className="text-sm font-semibold">{tx("Wishlist ativa")}</h3>
                          {wishlistsQ.isLoading ? (
                            <LoadingState />
                          ) : activeWishlist ? (
                            <WishlistCard wishlist={activeWishlist} />
                          ) : (
                            <p className="mt-2 text-sm text-muted-foreground">
                              {tx(
                                "Nenhuma wishlist ativa. O Radar pode rodar com palavras-chave rápidas, mas os alertas ficam melhores com uma wishlist salva.",
                              )}
                            </p>
                          )}
                        </div>
                      </div>
                    )}
                  </SectionCard>
                </div>
              ),
            },
            {
              id: "fontes",
              label: tx("Fontes"),
              count: sourcesQ.data?.sources.length,
              content: (
                <div className="space-y-6">
                  <SectionCard
                    id="radar-sources"
                    title={
                      <span className="flex items-center gap-2">
                        <RadioTower className="h-4 w-4 text-accent-strong" />
                        {tx("Fontes do Radar")}
                      </span>
                    }
                    description={tx(
                      "Adicione feeds públicos ou registre APIs oficiais planejadas. Nada roda em massa nem tenta login.",
                    )}
                  >
                    <div className="grid gap-4 xl:grid-cols-[0.9fr_1.1fr]">
                      <div className="space-y-3">
                        <TextField
                          label={tx("Nome da fonte RSS")}
                          value={sourceName}
                          onChange={setSourceName}
                        />
                        <TextField
                          label={tx("URL do feed público")}
                          value={sourceUrl}
                          onChange={setSourceUrl}
                        />
                        <button
                          onClick={() => createSource.mutate()}
                          disabled={createSource.isPending}
                          data-testid="radar-create-source"
                          className="inline-flex items-center gap-1.5 rounded-md bg-primary px-3 py-2 text-xs font-medium text-primary-foreground hover:opacity-90 disabled:opacity-60"
                        >
                          <Plus className="h-3.5 w-3.5" /> {tx("Adicionar RSS")}
                        </button>
                        <div className="rounded-lg border border-warning/30 bg-warning/5 p-3 text-xs text-muted-foreground">
                          {tx(
                            "APIs oficiais aparecem como estrutura planejada: exigem contrato documentado e chave armazenada somente no backend local quando aplicável.",
                          )}
                        </div>
                      </div>
                      <div className="grid gap-3 md:grid-cols-2" data-testid="radar-sources-panel">
                        {(sourcesQ.data?.sources ?? []).map((source) => (
                          <SourceBox key={source.id} source={source} />
                        ))}
                        {!sourcesQ.isLoading && !(sourcesQ.data?.sources.length ?? 0) && (
                          <div className="rounded-lg border border-dashed border-border p-4 text-sm text-muted-foreground">
                            {tx("Nenhuma fonte cadastrada. Adicione um RSS público para começar.")}
                          </div>
                        )}
                      </div>
                    </div>
                  </SectionCard>
                  <SectionCard
                    id="radar-settings"
                    title={
                      <span className="flex items-center gap-2">
                        <ShieldCheck className="h-4 w-4 text-accent-strong" />
                        {tx("Segurança e próximos passos")}
                      </span>
                    }
                  >
                    <label className="mb-4 flex items-start gap-2 rounded-lg border border-border bg-muted/30 p-3 text-xs text-muted-foreground">
                      <input
                        type="checkbox"
                        checked={useAiForRadar}
                        onChange={(event) => setUseAiForRadar(event.target.checked)}
                        className="mt-0.5"
                      />
                      {tx(
                        "Usar IA explicativa no Radar quando estiver configurada. Se falhar, o SotuHire mantém análise local e mostra fallback.",
                      )}
                    </label>
                    <div className="grid gap-3 md:grid-cols-3">
                      <InfoBox
                        icon={Database}
                        title={tx("Caixa de Entrada")}
                        text={tx(
                          "Resultados salvos preservam origem Radar, fonte original e score local.",
                        )}
                        to="/sources"
                      />
                      <InfoBox
                        icon={Inbox}
                        title={tx("Candidaturas")}
                        text={tx(
                          "Tracker recebe fonte, score e referência à wishlist quando você decide salvar.",
                        )}
                        to="/tracker"
                      />
                      <InfoBox
                        icon={AlertCircle}
                        title={tx("Limites")}
                        text={tx(
                          "Sem SERP scraping, sem login automático, sem auto-apply e sem captura de sessão.",
                        )}
                        to="/privacy"
                      />
                    </div>
                  </SectionCard>
                </div>
              ),
            },
            {
              id: "agenda",
              label: tx("Agenda e avisos"),
              content: (
                <div className="grid gap-x-10 gap-y-6 xl:grid-cols-[1.4fr_1fr]">
                  <SectionCard
                    id="radar-schedules"
                    title={
                      <span className="flex items-center gap-2">
                        <Bell className="h-4 w-4 text-accent-strong" />
                        {tx("Agendamentos")}
                      </span>
                    }
                    description={tx(
                      "Rode o Radar enquanto a API local estiver aberta. Nada salva candidatura automaticamente.",
                    )}
                    actions={
                      <div className="flex flex-wrap gap-2">
                        <button
                          onClick={() => startScheduler.mutate()}
                          data-testid="radar-scheduler-start"
                          className="rounded-md border border-input bg-card px-2.5 py-1.5 text-xs font-medium hover:bg-muted"
                        >
                          {tx("Iniciar")}
                        </button>
                        <button
                          onClick={() => stopScheduler.mutate()}
                          data-testid="radar-scheduler-stop"
                          className="rounded-md border border-input bg-card px-2.5 py-1.5 text-xs font-medium hover:bg-muted"
                        >
                          {tx("Parar")}
                        </button>
                      </div>
                    }
                  >
                    <div className="space-y-4" data-testid="radar-schedules-panel">
                      <div className="rounded-lg border border-border bg-muted/30 p-3 text-xs text-muted-foreground">
                        {tx("Status:")}{" "}
                        <strong className="text-foreground">
                          {schedulerStatusQ.data?.running ? "rodando" : "parado"}
                        </strong>{" "}
                        {tx`· ${schedulerStatusQ.data?.enabled_schedules ?? 0} [ativo|ativos] · próxima execução ${formatDate(schedulerStatusQ.data?.next_run_at)}`}
                      </div>
                      <div className="grid gap-3 lg:grid-cols-2">
                        <TextField
                          label={tx("Nome")}
                          value={scheduleName}
                          onChange={setScheduleName}
                        />
                        <label className="text-xs font-medium">
                          {tx("Frequência")}
                          <select
                            value={scheduleFrequency}
                            onChange={(event) =>
                              setScheduleFrequency(event.target.value as RadarSchedule["frequency"])
                            }
                            data-testid="radar-schedule-frequency"
                            className="mt-1 h-9 w-full rounded-md border border-input bg-card px-3 text-sm outline-none"
                          >
                            <option value="hourly">{tx("A cada hora")}</option>
                            <option value="daily">{tx("Diário")}</option>
                            <option value="weekly">{tx("Semanal")}</option>
                            <option value="custom_interval">{tx("Intervalo customizado")}</option>
                          </select>
                        </label>
                        <label className="text-xs font-medium">
                          {tx("Intervalo customizado (min)")}
                          <input
                            type="number"
                            min={60}
                            value={scheduleInterval}
                            onChange={(event) => setScheduleInterval(Number(event.target.value))}
                            className="mt-1 h-9 w-full rounded-md border border-input bg-card px-3 text-sm outline-none"
                          />
                        </label>
                        <label className="text-xs font-medium">
                          {tx("Cooldown de alertas (min)")}
                          <input
                            type="number"
                            min={0}
                            value={scheduleCooldown}
                            onChange={(event) => setScheduleCooldown(Number(event.target.value))}
                            className="mt-1 h-9 w-full rounded-md border border-input bg-card px-3 text-sm outline-none"
                          />
                        </label>
                        <TextField
                          label={tx("Silêncio começa")}
                          value={scheduleQuietStart}
                          onChange={setScheduleQuietStart}
                        />
                        <TextField
                          label={tx("Silêncio termina")}
                          value={scheduleQuietEnd}
                          onChange={setScheduleQuietEnd}
                        />
                      </div>
                      <div className="flex flex-wrap gap-2 text-xs text-muted-foreground">
                        <label className="inline-flex items-center gap-2 rounded-md border border-border bg-card px-3 py-2">
                          <input
                            type="checkbox"
                            checked={scheduleUseProfile}
                            onChange={(event) => setScheduleUseProfile(event.target.checked)}
                          />
                          {tx("Usar Perfil Profissional")}
                        </label>
                        <label className="inline-flex items-center gap-2 rounded-md border border-border bg-card px-3 py-2">
                          <input
                            type="checkbox"
                            checked={scheduleUseAi}
                            onChange={(event) => setScheduleUseAi(event.target.checked)}
                          />
                          {tx("IA opcional")}
                        </label>
                      </div>
                      <button
                        onClick={() => createSchedule.mutate()}
                        disabled={createSchedule.isPending}
                        data-testid="radar-create-schedule"
                        className="inline-flex items-center gap-1.5 rounded-md bg-primary px-3 py-2 text-xs font-medium text-primary-foreground hover:opacity-90 disabled:opacity-60"
                      >
                        <Plus className="h-3.5 w-3.5" /> {tx("Criar agendamento")}
                      </button>

                      <div className="grid gap-3 md:grid-cols-2">
                        {schedules.map((schedule) => (
                          <ScheduleCard
                            key={schedule.schedule_id}
                            schedule={schedule}
                            onToggle={() =>
                              patchSchedule.mutate({
                                id: schedule.schedule_id,
                                patch: { enabled: !schedule.enabled },
                              })
                            }
                            onRunNow={() => runScheduleNow.mutate(schedule.schedule_id)}
                            onDelete={() => deleteSchedule.mutate(schedule.schedule_id)}
                          />
                        ))}
                        {!schedulesQ.isLoading && !schedules.length && (
                          <div className="rounded-lg border border-dashed border-border p-4 text-sm text-muted-foreground">
                            {tx(
                              "Nenhum agendamento. Crie uma wishlist e uma fonte para receber alertas locais.",
                            )}
                          </div>
                        )}
                      </div>
                      {!!(scheduledRunsQ.data?.scheduled_runs.length ?? 0) && (
                        <div className="rounded-lg border border-border bg-muted/30 p-3 text-xs text-muted-foreground">{tx`Última execução agendada: ${scheduledRunsQ.data?.scheduled_runs[0] ? stateLabel(scheduledRunsQ.data.scheduled_runs[0].status).toLowerCase() : tx("sem histórico")} · ${scheduledRunsQ.data?.scheduled_runs[0]?.total_results ?? 0} [resultado|resultados]`}</div>
                      )}
                    </div>
                  </SectionCard>
                  <SectionCard
                    id="radar-notifications"
                    title={tx("Notificações locais")}
                    description={tx("Avisos in-app ficam só no armazenamento local.")}
                    actions={
                      <div className="flex flex-wrap gap-2">
                        <button
                          onClick={() => markAllNotificationsRead.mutate()}
                          data-testid="notifications-mark-all-read"
                          className="rounded-md border border-input bg-card px-2.5 py-1.5 text-xs font-medium hover:bg-muted"
                        >
                          {tx("Marcar lidas")}
                        </button>
                        <button
                          onClick={() => clearReadNotifications.mutate()}
                          data-testid="notifications-clear-read"
                          className="rounded-md border border-input bg-card px-2.5 py-1.5 text-xs font-medium hover:bg-muted"
                        >
                          {tx("Limpar lidas")}
                        </button>
                      </div>
                    }
                  >
                    <div className="space-y-3" data-testid="notifications-panel">
                      <div className="text-xs text-muted-foreground">
                        {tx("Não lidas:")} <strong>{notificationsQ.data?.unread_count ?? 0}</strong>
                      </div>
                      {notifications.map((notification) => (
                        <NotificationBox
                          key={notification.notification_id}
                          notification={notification}
                          onRead={() => markNotificationRead.mutate(notification.notification_id)}
                        />
                      ))}
                      {!notificationsQ.isLoading && !notifications.length && (
                        <p className="text-sm text-muted-foreground">
                          {tx("Nenhuma notificação local ainda.")}
                        </p>
                      )}
                    </div>
                  </SectionCard>
                </div>
              ),
            },
          ]}
        />
      </div>
    </AppShell>
  );
}

function WishlistCard({ wishlist }: { wishlist: JobWishlist }) {
  return (
    <div className="mt-3 space-y-3 text-xs">
      <div className="flex items-start justify-between gap-3">
        <div>
          <div className="font-semibold">{wishlist.name}</div>
          <div className="text-muted-foreground">{tx`Score mínimo ${wishlist.min_match_score}%`}</div>
        </div>
        <span className="rounded-full bg-success/15 px-2 py-0.5 font-medium text-success-strong">
          {tx("Ativa")}
        </span>
      </div>
      <ChipList items={wishlist.target_titles} />
      <div className="grid gap-2 sm:grid-cols-2">
        <div>
          <div className="mb-1 font-medium">{tx("Áreas")}</div>
          <ChipList items={wishlist.target_domains} />
        </div>
        <div>
          <div className="mb-1 font-medium">{tx("Momento")}</div>
          <ChipList items={wishlist.target_seniority} />
        </div>
      </div>
      <div>
        <div className="mb-1 font-medium">{tx("Obrigatórias")}</div>
        <ChipList items={wishlist.required_skills} />
      </div>
      <div>
        <div className="mb-1 font-medium">{tx("Desejáveis")}</div>
        <ChipList items={wishlist.desired_skills} />
      </div>
      {wishlist.notes && (
        <p className="rounded-md bg-muted p-2 text-muted-foreground">{wishlist.notes}</p>
      )}
    </div>
  );
}

function SourceBox({ source }: { source: RadarSource }) {
  return (
    <div className="rounded-lg border border-border bg-muted/30 p-3 text-sm">
      <div className="flex items-start justify-between gap-3">
        <div className="min-w-0">
          <div className="truncate font-semibold">{source.name}</div>
          <div className="mt-1 truncate text-xs text-muted-foreground">
            {source.url || tx("Sem URL")}
          </div>
        </div>
        <StatusBadge status={source.status} />
      </div>
      <div className="mt-3 flex flex-wrap gap-1.5">
        <Badge>{sourceLabel(source.source_type)}</Badge>
        <Badge>{source.is_active ? tx("Ativa") : tx("Desativada")}</Badge>
        {source.last_error && <Badge tone="error">{tx("Erro")}</Badge>}
      </div>
      {source.notes && <p className="mt-3 text-xs text-muted-foreground">{source.notes}</p>}
      {source.last_error && (
        <p className="mt-2 rounded-md bg-destructive/10 p-2 text-xs text-destructive-strong">
          {source.last_error}
        </p>
      )}
    </div>
  );
}

function ScheduleCard({
  schedule,
  onToggle,
  onRunNow,
  onDelete,
}: {
  schedule: RadarSchedule;
  onToggle: () => void;
  onRunNow: () => void;
  onDelete: () => void;
}) {
  return (
    <article className="rounded-lg border border-border bg-muted/30 p-3 text-sm">
      <div className="flex items-start justify-between gap-3">
        <div>
          <div className="font-semibold">{schedule.name}</div>
          <div className="mt-1 text-xs text-muted-foreground">{tx`${scheduleFrequencyLabel(schedule.frequency)} · próxima ${formatDate(schedule.next_run_at)}`}</div>
        </div>
        <Badge tone={schedule.enabled ? "success" : "warning"}>
          {schedule.enabled ? tx("Ativo") : tx("Pausado")}
        </Badge>
      </div>
      <div className="mt-3 flex flex-wrap gap-1.5">
        {schedule.use_profile_context && <Badge>{tx("Perfil")}</Badge>}
        {schedule.use_ai && <Badge tone="success">{tx("IA")}</Badge>}
        <Badge>{tx`${schedule.source_ids.length || 0} [fonte|fontes]`}</Badge>
        <Badge>{tx`Cooldown ${schedule.cooldown_minutes} min`}</Badge>
      </div>
      <div className="mt-3 text-xs text-muted-foreground">{tx`Silêncio: ${schedule.quiet_hours_start || "-"} até ${schedule.quiet_hours_end || "-"}`}</div>
      <div className="mt-3 flex flex-wrap gap-2">
        <button
          onClick={onRunNow}
          data-testid="radar-schedule-run-now"
          className="rounded-md border border-input bg-card px-2.5 py-1.5 text-xs font-medium hover:bg-muted"
        >
          {tx("Run now")}
        </button>
        <button
          onClick={onToggle}
          data-testid="radar-schedule-toggle"
          className="rounded-md border border-input bg-card px-2.5 py-1.5 text-xs font-medium hover:bg-muted"
        >
          {schedule.enabled ? tx("Pausar") : tx("Ativar")}
        </button>
        <button
          onClick={onDelete}
          className="rounded-md border border-input bg-card px-2.5 py-1.5 text-xs font-medium hover:bg-muted"
        >
          {tx("Arquivar")}
        </button>
      </div>
    </article>
  );
}

function NotificationBox({
  notification,
  onRead,
}: {
  notification: LocalNotification;
  onRead: () => void;
}) {
  return (
    <article className="rounded-lg border border-border bg-muted/30 p-3 text-sm">
      <div className="flex items-start justify-between gap-3">
        <div>
          <div className="font-semibold">{notification.title}</div>
          <p className="mt-1 text-xs text-muted-foreground">{notification.message}</p>
        </div>
        <Badge tone={notificationSeverityTone(notification.severity)}>
          {levelLabel(notification.severity)}
        </Badge>
      </div>
      <div className="mt-3 flex items-center justify-between gap-3 text-xs text-muted-foreground">
        <span>{formatDate(notification.created_at)}</span>
        {!notification.read_at && (
          <button
            onClick={onRead}
            data-testid="notification-mark-read"
            className="rounded-md border border-input bg-card px-2.5 py-1.5 font-medium hover:bg-muted"
          >
            {tx("Marcar como lida")}
          </button>
        )}
      </div>
    </article>
  );
}

function ResultCard({
  result,
  onSaveInbox,
  onSaveTracker,
  onIgnore,
}: {
  result: RadarResult;
  onSaveInbox: () => void;
  onSaveTracker: () => void;
  onIgnore: () => void;
}) {
  return (
    <article
      data-testid="radar-result-card"
      className="rounded-xl border border-border bg-muted/20 p-4"
    >
      <div className="flex flex-col gap-3 lg:flex-row lg:items-start lg:justify-between">
        <div className="min-w-0">
          <div className="flex flex-wrap items-center gap-2">
            <h3 className="text-base font-semibold">{result.title}</h3>
            <Badge>{sourceLabel(result.source_type)}</Badge>
            <Badge tone={result.analysis_mode === "ai" ? "success" : "muted"}>
              {result.analysis_mode === "ai"
                ? tx("IA")
                : result.analysis_mode === "fallback"
                  ? tx("Fallback local")
                  : tx("Local")}
            </Badge>
            {result.radar_status === "duplicate" && <Badge tone="warning">{tx("Duplicata")}</Badge>}
          </div>
          <p className="mt-1 text-sm text-muted-foreground">{tx`${result.company || tx("Empresa não informada")} · ${result.location || tx("Local não informado")} · Fonte: ${result.source_name || tx("Radar")}`}</p>
        </div>
        <ScoreBadge value={result.radar_score} label={tx("Radar")} />
      </div>

      <div className="mt-4 grid gap-3 md:grid-cols-3">
        <MiniList title={tx("Por que alertou")} items={result.reasons} />
        <MiniList title={tx("Evidências usadas")} items={result.evidence} />
        <MiniList title={tx("Lacunas")} items={result.gaps} empty={tx("Sem lacunas claras.")} />
      </div>

      <div className="mt-4 flex flex-wrap items-center gap-2">
        <button
          onClick={onSaveInbox}
          data-testid="radar-save-inbox"
          className="inline-flex items-center gap-1.5 rounded-md bg-primary px-3 py-1.5 text-xs font-medium text-primary-foreground hover:opacity-90"
        >
          <Save className="h-3.5 w-3.5" /> {tx("Salvar na Caixa de Entrada")}
        </button>
        <button
          onClick={onSaveTracker}
          data-testid="radar-save-tracker"
          className="inline-flex items-center gap-1.5 rounded-md border border-input bg-card px-3 py-1.5 text-xs font-medium hover:bg-muted"
        >
          <Inbox className="h-3.5 w-3.5" /> {tx("Salvar em Candidaturas")}
        </button>
        <button
          onClick={onIgnore}
          data-testid="radar-ignore-result"
          className="rounded-md border border-input bg-card px-3 py-1.5 text-xs font-medium hover:bg-muted"
        >
          {tx("Ignorar")}
        </button>
        {result.url && (
          <a
            href={result.url}
            target="_blank"
            rel="noreferrer"
            className="inline-flex items-center gap-1 text-xs font-medium text-accent-strong hover:underline"
          >
            {tx("Ver fonte")} <ExternalLink className="h-3 w-3" />
          </a>
        )}
      </div>
    </article>
  );
}

function MiniList({
  title,
  items,
  empty = tx("Sem dados."),
}: {
  title: string;
  items: string[];
  empty?: string;
}) {
  return (
    <div className="rounded-lg border border-border bg-card p-3">
      <div className="mb-2 text-xs font-semibold">{title}</div>
      <ul className="space-y-1 text-xs text-muted-foreground">
        {(items.length ? items : [empty]).slice(0, 4).map((item) => (
          <li key={item} className="leading-relaxed">
            {item}
          </li>
        ))}
      </ul>
    </div>
  );
}

function TextField({
  label,
  value,
  onChange,
}: {
  label: string;
  value: string;
  onChange: (value: string) => void;
}) {
  return (
    <label className="text-xs font-medium">
      {label}
      <input
        value={value}
        onChange={(event) => onChange(event.target.value)}
        className="mt-1 h-9 w-full rounded-md border border-input bg-card px-3 text-sm outline-none focus:border-accent/50 focus:ring-2 focus:ring-accent/20"
      />
    </label>
  );
}

function ChipList({ items }: { items: string[] }) {
  return (
    <div className="flex flex-wrap gap-1.5">
      {items.slice(0, 8).map((item) => (
        <Badge key={item}>{item}</Badge>
      ))}
      {!items.length && <span className="text-xs text-muted-foreground">{tx("Não definido")}</span>}
    </div>
  );
}

function Badge({
  children,
  tone = "muted",
}: {
  children: ReactNode;
  tone?: "muted" | "success" | "warning" | "error";
}) {
  return (
    <span
      className={cn(
        "rounded-full px-2 py-0.5 text-xs font-medium",
        tone === "success" && "bg-success/15 text-success-strong",
        tone === "warning" && "bg-warning/15 text-warning-strong",
        tone === "error" && "bg-destructive/15 text-destructive-strong",
        tone === "muted" && "bg-muted text-muted-foreground",
      )}
    >
      {children}
    </span>
  );
}

function ScoreBadge({ value, label = tx("Score") }: { value: number; label?: string }) {
  return (
    <div className="grid h-16 w-16 shrink-0 place-items-center rounded-xl border border-border bg-card text-center">
      <div>
        <div className="text-lg font-semibold tabular-nums">{value}</div>
        <div className="text-xs text-muted-foreground">{label}</div>
      </div>
    </div>
  );
}

function StatusBadge({ status }: { status: RadarSource["status"] }) {
  const tone = status === "available" ? "success" : status === "error" ? "error" : "warning";
  return <Badge tone={tone}>{sourceStatusLabel(status)}</Badge>;
}

function InfoBox({
  icon: Icon,
  title,
  text,
  to,
}: {
  icon: LucideIcon;
  title: string;
  text: string;
  to: string;
}) {
  return (
    <a
      href={to}
      className="rounded-lg border border-border bg-muted/30 p-4 transition-colors hover:bg-muted"
    >
      <Icon className="h-4 w-4 text-accent-strong" />
      <div className="mt-2 text-sm font-semibold">{title}</div>
      <p className="mt-1 text-xs leading-relaxed text-muted-foreground">{text}</p>
    </a>
  );
}

function splitList(value: string): string[] {
  return value
    .split(",")
    .map((item) => item.trim())
    .filter(Boolean);
}

function sourceLabel(sourceType: RadarSource["source_type"]): string {
  const labels: Record<RadarSource["source_type"], string> = {
    public_feed: tx("RSS público"),
    official_api: tx("API oficial"),
    manual_public_page: tx("Página pública"),
    manual_url: tx("Link manual"),
    recurring_csv_json: tx("CSV/JSON recorrente"),
    authenticated_assisted_capture: tx("Captura assistida"),
    public_exam: tx("Edital/concurso"),
    academic_call: tx("Chamada acadêmica"),
    scholarship: tx("Bolsa"),
    residency: tx("Residência"),
    internship_public: tx("Estágio público"),
  };
  return labels[sourceType];
}

function scheduleFrequencyLabel(value: RadarSchedule["frequency"]): string {
  const labels: Record<RadarSchedule["frequency"], string> = {
    hourly: tx("A cada hora"),
    daily: tx("Diário"),
    weekly: tx("Semanal"),
    custom_interval: tx("Intervalo customizado"),
  };
  return labels[value];
}

function notificationSeverityTone(
  severity: LocalNotification["severity"],
): "muted" | "success" | "warning" | "error" {
  if (severity === "success") return "success";
  if (severity === "warning") return "warning";
  if (severity === "error") return "error";
  return "muted";
}

function formatDate(value?: string | null): string {
  if (!value) return "-";
  const date = new Date(value);
  if (Number.isNaN(date.getTime())) return "-";
  return date.toLocaleString(pageLocale, {
    day: "2-digit",
    month: "2-digit",
    hour: "2-digit",
    minute: "2-digit",
  });
}

function sourceStatusLabel(status: RadarSource["status"]): string {
  const labels: Record<RadarSource["status"], string> = {
    available: tx("Disponível"),
    experimental: tx("Experimental"),
    requires_official_api: tx("Requer API oficial"),
    requires_user_key: tx("Requer chave"),
    planned: tx("Planejado"),
    disabled: tx("Desativado"),
    error: tx("Erro"),
  };
  return labels[status];
}

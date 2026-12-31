import { createFileRoute, Link } from "@tanstack/react-router";
import {
  ArrowRight,
  Activity,
  Beaker,
  Brain,
  ExternalLink,
  Eye,
  EyeOff,
  Loader2,
  Radio,
  RefreshCw,
  ShieldAlert,
  Trash2,
  WifiOff,
} from "lucide-react";
import { useEffect, useRef, useState, type ReactNode } from "react";
import { AppShell } from "@/components/app-shell";
import { PageTabs } from "@/components/page-tabs";
import { SectionCard } from "@/components/section-card";
import { Button } from "@/components/ui/button";
import { LoadingState } from "@/components/states";
import { useApiStatus } from "@/components/api-mode-badge";
import { keepSaved } from "@/lib/api/keep";
import { useApi } from "@/lib/api/hooks";
import { DEFAULT_API_URL, useApiMode } from "@/lib/api/mode";
import { INSTALL_GUIDE, ONLINE_DEMO } from "@/lib/online-demo";
import { APP_VERSION } from "@/lib/labels";
import type {
  AiProvider,
  AiSettings,
  AiSettingsPreset,
  AiSettingsStatus,
  LocalAiHealth,
  LocalAiProviderId,
} from "@/lib/api/types";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { toast } from "@/lib/notify";
import { usePreferences } from "@/lib/preferences";
import {
  DEMO_PERSONAS,
  getActiveDemoPersona,
  restoreDemoPersona,
  setActiveDemoPersona,
} from "@/mocks/personas";
import { stateLabel } from "@/lib/codes";
import { isLocalServer, providerName } from "@/lib/api/provider-name";
import { tx } from "@/lib/i18n/tx";

export const Route = createFileRoute("/settings")({
  head: () => ({ meta: [{ title: tx("Configurações — SotuHire") }] }),
  component: SettingsPage,
});

function SettingsPage() {
  const { mode, setMode, baseUrl, setBaseUrl } = useApiMode();
  const api = useApi();
  const healthQ = useQuery({
    queryKey: ["health-settings", mode, baseUrl],
    queryFn: () => api.health(),
    retry: false,
  });
  const status = useApiStatus();
  const [demoPersona, setDemoPersona] = useState(() => getActiveDemoPersona().id);

  return (
    <AppShell
      title={tx("Configurações")}
      description={tx("Modo da API, providers de IA e verificações do ambiente local.")}
    >
      <div className="space-y-6">
        <PageTabs
          label={tx("Seções das configurações")}
          tabs={[
            {
              id: "geral",
              label: tx("Geral"),
              content: (
                <div className="space-y-8">
                  <section
                    id="geral"
                    aria-labelledby="settings-general"
                    className="grid gap-6 lg:grid-cols-2"
                  >
                    <h2 id="settings-general" className="sr-only">
                      {tx("Geral")}
                    </h2>
                    <SectionCard
                      title={tx("Modo de operação")}
                      description={
                        ONLINE_DEMO
                          ? undefined
                          : tx("Demo usa dados fictícios. Real consome sua API local.")
                      }
                    >
                      {ONLINE_DEMO ? (
                        <p className="text-sm">
                          {tx("Aqui só há dados de exemplo.")}{" "}
                          <a
                            href={INSTALL_GUIDE}
                            className="font-semibold underline underline-offset-4"
                          >
                            {tx("Para usar os seus, instale no seu computador.")}
                          </a>
                        </p>
                      ) : (
                        <>
                          <div className="grid grid-cols-2 gap-3">
                            <ModeCard
                              active={mode === "demo"}
                              onClick={() => setMode("demo")}
                              icon={<Beaker className="h-4 w-4" />}
                              title={tx("Demo")}
                              desc={tx("Dados fictícios, ideal para explorar a UI.")}
                              tone="warning"
                            />
                            <ModeCard
                              active={mode === "real"}
                              onClick={() => setMode("real")}
                              icon={<Radio className="h-4 w-4" />}
                              title={tx("API Real")}
                              desc={tx("Consome 127.0.0.1:8787 (FastAPI local).")}
                              tone="success"
                            />
                          </div>

                          <div className="mt-5">
                            <label
                              htmlFor="settings-api-base-url"
                              className="block text-xs font-semibold text-muted-foreground"
                            >
                              {tx("Base URL da API")}
                            </label>
                            <div className="mt-1.5 flex gap-2">
                              <input
                                id="settings-api-base-url"
                                value={baseUrl}
                                onChange={(e) => setBaseUrl(e.target.value)}
                                className="flex-1 rounded-md border border-input bg-card px-3 py-2 font-mono text-sm outline-none focus:border-accent/50 focus:ring-2 focus:ring-accent/20"
                              />
                              <button
                                onClick={() => {
                                  setBaseUrl(DEFAULT_API_URL);
                                  toast.success(tx("Restaurado para o padrão"));
                                }}
                                className="rounded-md border border-input bg-card px-3 py-2 text-xs font-medium hover:bg-muted"
                              >
                                {tx("Padrão")}
                              </button>
                            </div>
                            <p className="mt-2 text-xs text-muted-foreground">
                              {tx("Padrão:")}{" "}
                              <code className="rounded bg-muted px-1 py-0.5">
                                {DEFAULT_API_URL}
                              </code>
                            </p>
                            {mode === "real" && (
                              <p
                                className="mt-3 rounded-lg border border-success/30 bg-success/5 p-3 text-xs"
                                data-testid="local-pairing-status"
                              >
                                <strong>{tx("Pareamento local protegido:")}</strong>{" "}
                                {tx(
                                  "a sessão HttpOnly é negociada automaticamente e mutações usam CSRF mantido apenas em memória. Tokens nunca são exibidos nesta tela.",
                                )}
                              </p>
                            )}
                          </div>
                        </>
                      )}
                    </SectionCard>

                    <SectionCard title={tx("Status da API")}>
                      <ApiStatusPanel
                        status={status.status}
                        message={status.message}
                        onRefetch={() => healthQ.refetch()}
                        refreshing={healthQ.isFetching}
                        capabilities={healthQ.data?.capabilities}
                      />
                    </SectionCard>
                  </section>

                  <PreferenceSettingsCards />

                  {mode === "demo" && (
                    <SectionCard
                      title={tx("Dados de demonstração multiárea")}
                      description={tx(
                        "Escolha uma persona fictícia coerente. Esta ação nunca altera dados da API Real.",
                      )}
                    >
                      <div className="flex flex-col gap-3 sm:flex-row sm:items-end">
                        <label className="flex-1 text-xs font-semibold text-muted-foreground">
                          {tx("Persona ativa")}
                          <select
                            value={demoPersona}
                            onChange={(event) => {
                              const next = event.target.value;
                              setDemoPersona(next);
                              setActiveDemoPersona(next);
                              window.location.reload();
                            }}
                            data-testid="demo-persona-select"
                            className="mt-1.5 w-full rounded-md border border-input bg-card px-3 py-2 text-sm font-normal normal-case tracking-normal text-foreground"
                          >
                            {DEMO_PERSONAS.map((persona) => (
                              <option key={persona.id} value={persona.id}>
                                {persona.label}
                              </option>
                            ))}
                          </select>
                        </label>
                        <button
                          type="button"
                          data-testid="restore-demo-data"
                          onClick={() => {
                            restoreDemoPersona();
                            toast.success(
                              tx("Dados fictícios restaurados. Nenhum dado real foi apagado."),
                            );
                            window.location.reload();
                          }}
                          className="rounded-md border border-input bg-card px-4 py-2 text-sm font-medium hover:bg-muted"
                        >
                          {tx("Restaurar dados de demonstração")}
                        </button>
                      </div>
                      <p className="mt-3 text-xs text-muted-foreground">
                        {tx(
                          "Perfil, evidência, oportunidade, wishlist, Tracker, notificação e contexto usam a mesma persona selecionada.",
                        )}
                      </p>
                    </SectionCard>
                  )}
                </div>
              ),
            },
            {
              id: "ia",
              label: tx("IA"),
              content: (
                <section id="ia" aria-labelledby="settings-ai">
                  <h2 id="settings-ai" className="sr-only">
                    {tx("IA")}
                  </h2>
                  <div className="space-y-6">
                    <AiProvidersCard />
                    <LocalAiInteropCard />
                  </div>
                </section>
              ),
            },
            { id: "sobre", label: tx("Dados, ajuda e versão"), content: <OtherSettings /> },
          ]}
        />
      </div>
    </AppShell>
  );
}

const ELSEWHERE = [
  {
    to: "/privacy",
    title: tx("Privacidade e dados"),
    body: tx("Backup, exportação, restauração e o que pode sair deste computador."),
  },
  {
    to: "/sources",
    title: tx("Extensão e fontes"),
    body: tx("Pareamento com o navegador e as capturas recebidas."),
  },
  {
    to: "/career",
    title: tx("Tarefas e lembretes"),
    body: tx("Avisos locais, sempre revisáveis."),
  },
  {
    to: "/help",
    title: tx("Ajuda"),
    body: tx("Guias por fluxo, limites e solução de problemas."),
  },
];

/** Settings that live with the screen they belong to, and the version. */
function OtherSettings() {
  return (
    <div className="max-w-3xl space-y-8">
      <ul className="divide-y border-y">
        {ELSEWHERE.map((item) => (
          <li key={item.to}>
            <Link to={item.to} className="group flex items-center justify-between gap-4 py-4">
              <span>
                <span className="block text-base font-semibold group-hover:underline">
                  {item.title}
                </span>
                <span className="text-sm text-muted-foreground">{item.body}</span>
              </span>
              <ArrowRight aria-hidden className="h-4 w-4 shrink-0 text-accent-strong" />
            </Link>
          </li>
        ))}
      </ul>
      <p className="text-sm text-muted-foreground">
        SotuHire {APP_VERSION}. {tx("Contrato da API")} v1.
      </p>
    </div>
  );
}

function PreferenceSettingsCards() {
  const { localePreference, setLocalePreference, themePreference, setThemePreference, t } =
    usePreferences();
  return (
    <div className="grid gap-6 lg:grid-cols-2">
      <section id="idioma">
        <SectionCard title={t("preferences.locale")} description={t("preferences.description")}>
          <label className="text-sm font-medium" htmlFor="settings-locale">
            {t("preferences.locale")}
          </label>
          <select
            id="settings-locale"
            value={localePreference}
            onChange={(event) =>
              setLocalePreference(event.target.value as "system" | "pt-BR" | "en-US")
            }
            className="mt-2 w-full rounded-md border border-input bg-card px-3 py-2 text-sm"
          >
            <option value="system">{t("preferences.locale.system")}</option>
            <option value="pt-BR">{t("preferences.locale.pt-BR")}</option>
            <option value="en-US">{t("preferences.locale.en-US")}</option>
          </select>
        </SectionCard>
      </section>
      <section id="aparencia">
        <SectionCard title={t("preferences.theme")} description={t("preferences.description")}>
          <label className="text-sm font-medium" htmlFor="settings-theme">
            {t("preferences.theme")}
          </label>
          <select
            id="settings-theme"
            value={themePreference}
            onChange={(event) =>
              setThemePreference(event.target.value as "system" | "light" | "dark")
            }
            className="mt-2 w-full rounded-md border border-input bg-card px-3 py-2 text-sm"
          >
            <option value="system">{t("preferences.theme.system")}</option>
            <option value="light">{t("preferences.theme.light")}</option>
            <option value="dark">{t("preferences.theme.dark")}</option>
          </select>
        </SectionCard>
      </section>
    </div>
  );
}

const LOCAL_AI_DEFAULTS: Record<LocalAiProviderId, string> = {
  ollama: "http://127.0.0.1:11434/v1",
  lm_studio: "http://127.0.0.1:1234/v1",
  openai_compatible: "http://127.0.0.1:8000/v1",
};

function LocalAiInteropCard() {
  const api = useApi();
  const [provider, setProvider] = useState<LocalAiProviderId>("ollama");
  const [endpoint, setEndpoint] = useState(LOCAL_AI_DEFAULTS.ollama);
  const [advancedRemoteOptIn, setAdvancedRemoteOptIn] = useState(false);
  const [health, setHealth] = useState<LocalAiHealth | null>(null);
  const [chosen, setChosen] = useState("");
  const { mode, baseUrl } = useApiMode();
  const queryClient = useQueryClient();
  const model = health?.models.some((item) => item.id === chosen)
    ? chosen
    : (health?.models[0]?.id ?? "");
  const use = useMutation({
    mutationFn: async () => {
      const {
        warnings: _w,
        updated_at: _u,
        configured: _c,
        status: _s,
        ...saved
      } = await api.aiSettings();
      const basic = basicAiToggles();
      return api.aiSettingsSave({
        ...saved,
        // what was allowed for another provider stays; from "only rules", the basic flows
        ...(saved.use_ai
          ? {}
          : {
              allow_profile: basic.profile,
              allow_lattes: basic.lattes,
              allow_public_exams: basic.publicExams,
              allow_match: basic.match,
              allow_ats: basic.ats,
              allow_tailor: basic.tailor,
            }),
        preset: "custom",
        use_ai: true,
        provider,
        model,
        endpoint,
      });
    },
    onSuccess: (data) => {
      void keepSaved(queryClient, ["ai-settings", mode, baseUrl], data);
      toast.success(tx`As análises agora usam ${data.model}, neste computador.`);
    },
    onError: (error: Error) => toast.error(error.message),
  });
  const check = useMutation({
    mutationFn: () =>
      api.localAiHealth({
        provider,
        endpoint,
        advanced_remote_opt_in: advancedRemoteOptIn,
      }),
    onSuccess: setHealth,
    onError: () => setHealth(null),
  });

  const selectProvider = (value: LocalAiProviderId) => {
    setProvider(value);
    setEndpoint(LOCAL_AI_DEFAULTS[value]);
    setAdvancedRemoteOptIn(false);
    setHealth(null);
  };

  return (
    <SectionCard
      title={tx("IA local e compatível")}
      description={tx(
        "Teste somente o endpoint escolhido. O SotuHire nunca procura servidores na rede.",
      )}
    >
      <div className="grid gap-4 md:grid-cols-[minmax(0,0.7fr)_minmax(0,1.3fr)]">
        <label className="text-sm font-medium" htmlFor="local-ai-provider">
          {tx("Provider")}
          <select
            id="local-ai-provider"
            value={provider}
            onChange={(event) => selectProvider(event.target.value as LocalAiProviderId)}
            className="mt-2 w-full rounded-md border border-input bg-card px-3 py-2 text-sm"
          >
            <option value="ollama">Ollama</option>
            <option value="lm_studio">LM Studio</option>
            <option value="openai_compatible">{tx("OpenAI-compatible")}</option>
          </select>
        </label>
        <label className="text-sm font-medium" htmlFor="local-ai-endpoint">
          {tx("Endpoint explícito")}
          <input
            id="local-ai-endpoint"
            type="url"
            value={endpoint}
            onChange={(event) => {
              setEndpoint(event.target.value);
              setHealth(null);
            }}
            spellCheck={false}
            className="mt-2 w-full rounded-md border border-input bg-card px-3 py-2 font-mono text-sm"
          />
        </label>
      </div>
      <label className="mt-4 flex items-start gap-2 rounded-lg border border-warning/30 bg-warning/5 p-3 text-xs">
        <input
          type="checkbox"
          checked={advancedRemoteOptIn}
          onChange={(event) => {
            setAdvancedRemoteOptIn(event.target.checked);
            setHealth(null);
          }}
          className="mt-0.5"
        />
        <span>
          <strong className="block text-foreground">
            {tx("Permitir endpoint remoto avançado")}
          </strong>
          {tx("Exige HTTPS e validação contra SSRF. Por padrão, somente loopback é aceito.")}
        </span>
      </label>
      <div className="mt-4 flex flex-wrap items-center gap-3">
        <button
          type="button"
          onClick={() => check.mutate()}
          disabled={check.isPending || !endpoint.trim()}
          className="inline-flex items-center gap-2 rounded-md bg-primary px-3 py-2 text-xs font-medium text-primary-foreground disabled:opacity-50"
        >
          {check.isPending && <Loader2 className="h-3.5 w-3.5 animate-spin" />}
          {tx("Testar endpoint")}
        </button>
        <span className="text-xs text-muted-foreground">
          {tx("Nenhuma consulta ocorre antes deste botão.")}
        </span>
      </div>
      {check.isError && (
        <p
          role="alert"
          className="mt-4 rounded-md border border-destructive/30 bg-destructive/5 p-3 text-xs text-destructive-strong"
        >
          {tx("Não foi possível validar o endpoint informado.")}
        </p>
      )}
      {health && (
        <div
          className="mt-4 rounded-lg border border-border bg-muted/30 p-3 text-xs"
          aria-live="polite"
          data-testid="local-ai-health-result"
        >
          <div className="flex flex-wrap items-center gap-2">
            <strong>{tx`Situação: ${stateLabel(health.status).toLowerCase()}`}</strong>
            {health.latency_ms != null && <span>{tx`· ${health.latency_ms} ms`}</span>}
            <span>{tx`· ${health.models.length} [modelo|modelos]`}</span>
          </div>
          <p className="mt-1 text-muted-foreground">{health.message}</p>
          {health.models.length > 0 && (
            <p className="mt-2 break-words font-mono text-muted-foreground">
              {health.models.map((model) => model.id).join(", ")}
            </p>
          )}
          {health.status === "ready" && model && !advancedRemoteOptIn && (
            <div className="mt-3 flex flex-wrap items-end gap-3">
              <label className="font-medium">
                {tx("Modelo")}
                <select
                  value={model}
                  onChange={(event) => setChosen(event.target.value)}
                  className="mt-1 block max-w-72 rounded-md border border-input bg-card px-3 py-2 font-mono"
                >
                  {health.models.map((item) => (
                    <option key={item.id}>{item.id}</option>
                  ))}
                </select>
              </label>
              <Button size="sm" onClick={() => use.mutate()} disabled={use.isPending}>
                {tx("Usar este modelo nas análises")}
              </Button>
            </div>
          )}
          <div className="mt-2 flex flex-wrap gap-1.5">
            {health.capabilities.map((capability) => (
              <span key={capability} className="rounded bg-card px-2 py-1 font-mono">
                {capability}
              </span>
            ))}
          </div>
        </div>
      )}
    </SectionCard>
  );
}

function ApiStatusPanel({
  status,
  message,
  onRefetch,
  refreshing,
  capabilities,
}: {
  status: ReturnType<typeof useApiStatus>["status"];
  message: string;
  onRefetch: () => void;
  refreshing: boolean;
  capabilities?: string[];
}) {
  const cfg = {
    demo: {
      Icon: Beaker,
      cls: "border-warning/30 bg-warning/10 text-warning-strong",
      title: tx("Modo Demo ativo"),
    },
    checking: {
      Icon: Loader2,
      cls: "border-border bg-muted/40 text-muted-foreground",
      title: tx("Verificando…"),
    },
    online: {
      Icon: Activity,
      cls: "border-success/30 bg-success/5 text-success-strong",
      title: tx("Online"),
    },
    offline: {
      Icon: WifiOff,
      cls: "border-destructive/30 bg-destructive/5 text-destructive-strong",
      title: tx("Offline"),
    },
    error: {
      Icon: ShieldAlert,
      cls: "border-destructive/30 bg-destructive/5 text-destructive-strong",
      title: tx("Erro de CORS/API"),
    },
  }[status];
  const { Icon } = cfg;
  return (
    <>
      <div className={`flex items-start gap-3 rounded-lg border p-3 ${cfg.cls}`}>
        <Icon className={`h-5 w-5 shrink-0 ${status === "checking" ? "animate-spin" : ""}`} />
        <div className="flex-1 text-sm">
          <div className="font-semibold text-foreground">{cfg.title}</div>
          <div className="mt-0.5 text-xs text-muted-foreground">{message}</div>
        </div>
        <button
          onClick={onRefetch}
          disabled={refreshing}
          className="rounded-md border border-input bg-card px-2.5 py-1 text-xs font-medium text-foreground hover:bg-muted disabled:opacity-50"
        >
          {refreshing ? "…" : tx("Re-verificar")}
        </button>
      </div>
      {capabilities && capabilities.length > 0 && (
        // Technical identifiers: useful when diagnosing, noise otherwise, so collapsed by default.
        <details className="mt-4 rounded-lg border bg-surface px-3 py-2">
          <summary className="cursor-pointer text-xs font-medium text-muted-foreground">{tx`${capabilities.length} [capacidade técnica|capacidades técnicas] da API (diagnóstico)`}</summary>
          <div className="mt-2 flex flex-wrap gap-1.5">
            {capabilities.map((c) => (
              <span key={c} className="rounded-md bg-muted px-2 py-0.5 font-mono text-xs">
                {c}
              </span>
            ))}
          </div>
        </details>
      )}
      {status === "offline" && (
        <p className="mt-3 rounded-md bg-muted/50 p-3 text-xs text-muted-foreground">
          {tx("Dica: rode")} <code className="rounded bg-card px-1 py-0.5">python start.py</code>{" "}
          {tx("ou use o modo Demo enquanto a API local não estiver disponível.")}
        </p>
      )}
    </>
  );
}

// ---------------- AI Providers ----------------

type AiUiStatus = "idle" | "testing" | "ready" | "configured" | "planned" | "error";

const AI_PRESETS: Array<{
  id: AiSettingsPreset;
  label: string;
  description: string;
}> = [
  {
    id: "local_safe",
    label: tx("Local seguro"),
    description: tx("Sem provider externo e sem memória enviada."),
  },
  {
    id: "basic",
    label: tx("IA básica"),
    description: tx("Perfil, Lattes, vaga, edital, match, ATS e tailor."),
  },
  {
    id: "complete",
    label: tx("IA completa"),
    description: tx("Inclui Radar, extensão e GitHub; memória continua desligada."),
  },
  {
    id: "custom",
    label: tx("Personalizado"),
    description: tx("Mostra permissões avançadas agrupadas."),
  },
];

/** A local server is chosen in its own card; once saved it shows here like the others. */
const providerChoices = (saved: AiProvider | undefined): AiProvider[] => [
  "local",
  "gemini",
  "openai",
  "anthropic",
  ...(saved && isLocalServer(saved) ? [saved] : []),
];

type AiToggleState = {
  enabled: boolean;
  profile: boolean;
  lattes: boolean;
  resume: boolean;
  job: boolean;
  publicExams: boolean;
  match: boolean;
  ats: boolean;
  tailor: boolean;
  github: boolean;
  sourceImport: boolean;
  extension: boolean;
  radar: boolean;
  notifications: boolean;
  memory: boolean;
};

function AiProvidersCard() {
  const { mode, baseUrl } = useApiMode();
  const api = useApi();
  const queryClient = useQueryClient();
  const aiQueryKey = ["ai-settings", mode, baseUrl];
  const [provider, setProvider] = useState<AiProvider>("local");
  const [apiKey, setApiKey] = useState("");
  const [model, setModel] = useState("local");
  const [customModel, setCustomModel] = useState("");
  const [preset, setPreset] = useState<AiSettingsPreset>("local_safe");
  const [showKey, setShowKey] = useState(false);
  const [status, setStatus] = useState<AiUiStatus>("idle");
  const [toggles, setToggles] = useState<AiToggleState>(localAiToggles());

  const settingsQ = useQuery({
    queryKey: aiQueryKey,
    queryFn: () => api.aiSettings(),
    retry: false,
  });
  const providersQ = useQuery({
    queryKey: ["ai-providers", mode, baseUrl],
    queryFn: () => api.aiProviders(),
    retry: false,
  });
  const modelsQ = useQuery({
    queryKey: ["ai-models", mode, baseUrl, provider],
    queryFn: () => api.aiModels(provider),
    retry: false,
  });

  // Hydrate the form from what is saved only when the saved settings actually change. A refetch
  // with the same content (window refocus, remount) used to reset an unsaved choice of provider
  // and disable the key field while the person was typing.
  const hydratedFrom = useRef("");
  useEffect(() => {
    if (!settingsQ.data) return;
    const data = settingsQ.data;
    const snapshot = JSON.stringify(data);
    if (snapshot === hydratedFrom.current) return;
    hydratedFrom.current = snapshot;
    setProvider(data.provider);
    setModel(data.model || defaultModel(data.provider));
    setCustomModel("");
    setPreset(data.preset || "custom");
    setStatus(statusFromSettings(data));
    setToggles({
      enabled: data.use_ai,
      profile: data.allow_profile,
      lattes: data.allow_lattes,
      resume: data.allow_resume,
      job: data.allow_job,
      publicExams: data.allow_public_exams,
      match: data.allow_match,
      ats: data.allow_ats,
      tailor: data.allow_tailor,
      github: data.allow_github,
      sourceImport: data.allow_source_import,
      extension: data.allow_extension,
      radar: data.allow_radar,
      notifications: data.allow_notifications,
      memory: data.allow_memory_context,
    });
  }, [settingsQ.data]);

  const providerAllowsKey =
    provider === "gemini" || provider === "openai" || provider === "anthropic";
  const selectedProviderInfo = providersQ.data?.providers.find((item) => item.id === provider);
  const modelOptions = modelsQ.data?.models ?? [];
  const selectedModel = provider === "local" ? "local" : customModel.trim() || model;

  const saveMutation = useMutation({
    mutationFn: () =>
      api.aiSettingsSave({
        provider,
        model: selectedModel,
        endpoint: isLocalServer(provider) ? settingsQ.data?.endpoint : undefined,
        api_key: providerAllowsKey && apiKey.trim() ? apiKey.trim() : undefined,
        preset,
        use_ai: toggles.enabled,
        allow_profile: toggles.profile,
        allow_lattes: toggles.lattes,
        allow_resume: toggles.resume,
        allow_job: toggles.job,
        allow_public_exams: toggles.publicExams,
        allow_match: toggles.match,
        allow_ats: toggles.ats,
        allow_tailor: toggles.tailor,
        allow_github: toggles.github,
        allow_source_import: toggles.sourceImport,
        allow_extension: toggles.extension,
        allow_radar: toggles.radar,
        allow_notifications: toggles.notifications,
        allow_memory_context: toggles.memory,
      }),
    onSuccess: (data) => {
      setApiKey("");
      setStatus(statusFromSettings(data));
      void keepSaved(queryClient, aiQueryKey, data);
      toast.success(tx("Configuração salva no backend local."));
    },
    onError: (error) => {
      setStatus("error");
      toast.error(
        error instanceof Error ? error.message : tx("Não foi possível salvar a configuração."),
      );
    },
  });

  const testMutation = useMutation({
    mutationFn: () =>
      api.aiSettingsTest({
        provider,
        model: selectedModel,
        endpoint: isLocalServer(provider) ? settingsQ.data?.endpoint : undefined,
        api_key: providerAllowsKey && apiKey.trim() ? apiKey.trim() : undefined,
      }),
    onMutate: () => setStatus("testing"),
    onSuccess: (data) => {
      setStatus(statusFromTest(data.status, data.success));
      if (data.success) {
        toast.success(data.message || tx("Provider configurado."));
      } else {
        toast.warning(data.message || tx("Provider indisponível."));
      }
    },
    onError: (error) => {
      setStatus("error");
      toast.error(
        error instanceof Error ? error.message : tx("Não foi possível testar o provider."),
      );
    },
  });

  const deleteMutation = useMutation({
    mutationFn: () => api.aiSettingsDelete(provider),
    onSuccess: (data) => {
      setApiKey("");
      setStatus(statusFromSettings(data));
      void keepSaved(queryClient, aiQueryKey, data);
      toast.success(tx`Chave de ${providerName(provider)} removida do backend local.`);
    },
    onError: (error) => {
      setStatus("error");
      toast.error(error instanceof Error ? error.message : tx("Não foi possível remover a chave."));
    },
  });

  const refreshModels = useMutation({
    mutationFn: () =>
      provider === "gemini" || provider === "openai" || provider === "anthropic"
        ? api.aiModelsRefresh(provider)
        : api.aiModels(provider),
    onSuccess: (data) => {
      void keepSaved(queryClient, ["ai-models", mode, baseUrl, provider], data);
      toast.success(tx("Catálogo de modelos atualizado ou fallback mantido."));
    },
    onError: (error) =>
      toast.error(
        error instanceof Error ? error.message : tx("Não foi possível atualizar modelos."),
      ),
  });

  function applyPreset(nextPreset: AiSettingsPreset) {
    setPreset(nextPreset);
    if (nextPreset === "local_safe") {
      setProvider("local");
      setModel("local");
      setCustomModel("");
      setToggles(localAiToggles());
      return;
    }
    if (provider === "local") {
      setProvider("gemini");
      setModel("gemini-2.5-flash");
    }
    if (nextPreset === "basic") setToggles(basicAiToggles());
    if (nextPreset === "complete") setToggles(completeAiToggles());
  }

  const busy =
    saveMutation.isPending ||
    testMutation.isPending ||
    deleteMutation.isPending ||
    refreshModels.isPending;

  // Until the saved settings arrive the form would show defaults, and a choice made then was
  // overwritten when they did (the late hydration reverted the provider to "local").
  if (settingsQ.isLoading) {
    return (
      <SectionCard
        className="lg:col-span-2"
        title={
          <span className="flex items-center gap-2">
            <Brain className="h-4 w-4 text-accent-strong" /> {tx("IA e Providers")}
          </span>
        }
      >
        <LoadingState label={tx("Lendo a configuração de IA salva…")} />
      </SectionCard>
    );
  }

  return (
    <SectionCard
      className="lg:col-span-2"
      title={
        <span className="flex items-center gap-2">
          <Brain className="h-4 w-4 text-accent-strong" /> {tx("IA e Providers")}
        </span>
      }
      description={tx(
        "Escolha um preset simples. A API key vai apenas para o backend local e nunca é salva no frontend.",
      )}
    >
      <div className="grid gap-5 lg:grid-cols-2">
        <div className="space-y-4">
          <div>
            <label className="block text-xs font-semibold text-muted-foreground">
              {tx("Preset")}
            </label>
            <div className="mt-1.5 grid grid-cols-2 gap-2">
              {AI_PRESETS.map((item) => (
                <button
                  key={item.id}
                  type="button"
                  onClick={() => applyPreset(item.id)}
                  data-testid={`ai-preset-${item.id}`}
                  className={`rounded-md border px-3 py-2 text-left text-xs transition-colors ${
                    preset === item.id
                      ? "border-accent/50 bg-accent/10 text-foreground"
                      : "border-input bg-card hover:bg-muted"
                  }`}
                >
                  <span className="block font-semibold">{item.label}</span>
                  <span className="mt-0.5 block text-xs text-muted-foreground">
                    {item.description}
                  </span>
                </button>
              ))}
            </div>
          </div>

          <div>
            <label className="block text-xs font-semibold text-muted-foreground">
              {tx("Provider")}
            </label>
            <div className="mt-1.5 grid grid-cols-2 gap-2 sm:grid-cols-4">
              {providerChoices(settingsQ.data?.provider).map((item) => (
                <button
                  key={item}
                  type="button"
                  onClick={() => {
                    setProvider(item);
                    setModel(
                      item === settingsQ.data?.provider ? settingsQ.data.model : defaultModel(item),
                    );
                    setCustomModel("");
                    if (item === "local") {
                      setPreset("local_safe");
                      setToggles(localAiToggles());
                    } else if (preset === "local_safe") {
                      setPreset("basic");
                      setToggles(basicAiToggles());
                    }
                  }}
                  data-testid={`ai-provider-${item}`}
                  aria-pressed={provider === item}
                  className={`rounded-md border px-3 py-2 text-xs font-medium transition-colors ${
                    provider === item
                      ? "border-accent/50 bg-accent/10 text-foreground"
                      : "border-input bg-card hover:bg-muted"
                  }`}
                >
                  {providerName(item)}
                </button>
              ))}
            </div>
            {/* The question people ask first: where does my text go? */}
            <p
              role="status"
              data-testid="ai-data-destination"
              className={`mt-2 rounded-md px-3 py-2 text-xs ${
                provider === "local" || isLocalServer(provider)
                  ? "bg-success/10 text-success-strong"
                  : "bg-highlight/60 text-highlight-foreground"
              }`}
            >
              {provider === "local"
                ? tx("Nada sai da sua máquina: as análises usam só regras e modelos locais.")
                : isLocalServer(provider)
                  ? tx`Com a IA ligada, os fluxos permitidos ao lado usam ${providerName(provider)} neste computador. Nada é enviado para fora.`
                  : tx`Com a IA ligada, os fluxos permitidos ao lado enviam o texto necessário para ${providerName(provider)} pelo backend local. A chave fica só no backend; custo e retenção seguem a conta ${providerName(provider)}.`}
            </p>
          </div>

          <div>
            <label className="block text-xs font-semibold text-muted-foreground">
              {tx("Chave de IA")}
            </label>
            <div className="mt-1.5 flex gap-2">
              <div className="relative flex-1">
                <input
                  type={showKey ? "text" : "password"}
                  value={apiKey}
                  onChange={(e) => setApiKey(e.target.value)}
                  data-testid="ai-api-key-input"
                  placeholder={
                    providerAllowsKey
                      ? tx`Cole a chave ${providerName(provider)} para salvar no backend`
                      : tx("Não necessário")
                  }
                  disabled={!providerAllowsKey}
                  className="w-full rounded-md border border-input bg-card px-3 py-2 pr-9 font-mono text-xs outline-none focus:border-accent/50 focus:ring-2 focus:ring-accent/20 disabled:opacity-50"
                />
                <button
                  type="button"
                  onClick={() => setShowKey((v) => !v)}
                  className="absolute right-1.5 top-1/2 -translate-y-1/2 rounded p-1 text-muted-foreground hover:bg-muted"
                  aria-label={tx("Alternar visualização")}
                >
                  {showKey ? <EyeOff className="h-3.5 w-3.5" /> : <Eye className="h-3.5 w-3.5" />}
                </button>
              </div>
            </div>
            <p className="mt-1.5 text-xs text-muted-foreground">
              {tx(
                "Após salvar, a chave nunca é exibida novamente. Use variáveis de ambiente para testes reais locais.",
              )}
            </p>
            <div className="mt-2 flex flex-wrap gap-2">
              <ProviderKeyLink provider="gemini" />
              <ProviderKeyLink provider="openai" />
              <ProviderKeyLink provider="anthropic" />
            </div>
          </div>

          <div>
            <label className="block text-xs font-semibold text-muted-foreground">
              {tx("Modelo")}
            </label>
            <div className="mt-1.5 flex gap-2">
              <select
                value={model}
                onChange={(event) => {
                  setModel(event.target.value);
                  setCustomModel("");
                }}
                disabled={provider === "local"}
                aria-label={tx("Modelo de IA")}
                data-testid="ai-model-select"
                className="min-w-0 flex-1 rounded-md border border-input bg-card px-3 py-2 font-mono text-xs outline-none focus:border-accent/50 focus:ring-2 focus:ring-accent/20 disabled:opacity-50"
              >
                {(modelOptions.length ? modelOptions : [{ id: model, label: model }]).map(
                  (item) => (
                    <option key={item.id} value={item.id}>
                      {item.label || item.id}
                    </option>
                  ),
                )}
              </select>
              <button
                type="button"
                onClick={() => refreshModels.mutate()}
                disabled={busy || provider === "local"}
                data-testid="ai-refresh-models"
                className="inline-flex items-center gap-1.5 rounded-md border border-input bg-card px-3 py-2 text-xs font-medium hover:bg-muted disabled:opacity-50"
              >
                <RefreshCw
                  className={`h-3.5 w-3.5 ${refreshModels.isPending ? "animate-spin" : ""}`}
                />
                {tx("Atualizar modelos")}
              </button>
            </div>
            <details className="mt-2 rounded-md border border-border bg-muted/30 p-2 text-xs">
              <summary className="cursor-pointer font-medium">
                {tx("Modelo customizado avançado")}
              </summary>
              <input
                value={customModel}
                onChange={(event) => setCustomModel(event.target.value)}
                disabled={provider === "local"}
                data-testid="ai-custom-model"
                placeholder={tx("Ex.: modelo customizado do provider")}
                className="mt-2 w-full rounded-md border border-input bg-card px-3 py-2 font-mono text-xs outline-none focus:border-accent/50 focus:ring-2 focus:ring-accent/20 disabled:opacity-50"
              />
            </details>
            <p className="mt-1.5 text-xs text-muted-foreground">{tx`Atual: ${selectedModel}. Fonte do catálogo: ${modelsQ.data?.source || "builtin"}.`}</p>
          </div>

          <div className="flex flex-wrap gap-2">
            <button
              type="button"
              onClick={() => testMutation.mutate()}
              disabled={busy}
              className="inline-flex items-center gap-1.5 rounded-md border border-input bg-card px-3 py-1.5 text-xs font-medium hover:bg-muted disabled:opacity-50"
            >
              {testMutation.isPending && <Loader2 className="h-3.5 w-3.5 animate-spin" />}
              {tx("Testar conexão")}
            </button>
            <button
              type="button"
              onClick={() => saveMutation.mutate()}
              disabled={busy}
              className="inline-flex items-center gap-1.5 rounded-md bg-primary px-3 py-1.5 text-xs font-medium text-primary-foreground hover:opacity-90 disabled:opacity-50"
            >
              {saveMutation.isPending && <Loader2 className="h-3.5 w-3.5 animate-spin" />}
              {tx("Salvar no backend local")}
            </button>
            <button
              type="button"
              onClick={() => deleteMutation.mutate()}
              disabled={busy || !providerAllowsKey}
              className="inline-flex items-center gap-1.5 rounded-md border border-destructive/30 bg-destructive/5 px-3 py-1.5 text-xs font-medium text-destructive-strong hover:bg-destructive/10 disabled:opacity-50"
            >
              <Trash2 className="h-3.5 w-3.5" /> {tx("Remover chave")}
            </button>
            <StatusPill status={status} />
          </div>
          <p className="rounded-md border border-border bg-muted/30 p-2 text-xs text-muted-foreground">
            {tx`Provider atual: ${providerName(provider)}. Modelo: ${selectedModel}. IA ${toggles.enabled ? tx("ligada") : tx("desligada")}. Chave ${settingsQ.data?.configured ? tx("salva no backend local") : tx("não configurada")}.`}
            {selectedProviderInfo?.status
              ? tx` Situação: ${stateLabel(selectedProviderInfo.status).toLowerCase()}.`
              : ""}
          </p>
          <p className="rounded-md border border-border bg-muted/30 p-2 text-xs text-muted-foreground">
            {aiStatusMessage(status, provider)}
          </p>
          {[...(settingsQ.data?.warnings ?? []), ...(modelsQ.data?.warnings ?? [])].map(
            (warning) => (
              <p key={warning} className="rounded-md bg-warning/10 p-2 text-xs text-warning-strong">
                {warning}
              </p>
            ),
          )}
        </div>

        <div className="space-y-3">
          <Toggle
            label={tx("Usar IA nos fluxos permitidos")}
            checked={toggles.enabled}
            onChange={(value) => {
              setPreset("custom");
              setToggles({ ...toggles, enabled: value });
            }}
          />
          <div className="rounded-lg border border-border bg-muted/30 p-3 text-xs">
            <div className="font-semibold text-foreground">{tx("Fluxos usando IA")}</div>
            <p className="mt-1 text-muted-foreground">{enabledFlowSummary(toggles)}</p>
          </div>
          <details
            className="rounded-lg border border-border bg-card p-3 text-xs"
            open={preset === "custom"}
          >
            <summary className="cursor-pointer font-semibold text-foreground">
              {tx("Avançado: permissões por grupo")}
            </summary>
            <div className="mt-3 space-y-3">
              <ToggleGroup title={tx("Documentos e Perfil")}>
                <Toggle
                  label="Lattes"
                  checked={toggles.lattes}
                  onChange={(value) => setToggles({ ...toggles, lattes: value })}
                  disabled={!toggles.enabled}
                />
                <Toggle
                  label={tx("Perfil Universal")}
                  checked={toggles.profile}
                  onChange={(value) => setToggles({ ...toggles, profile: value })}
                  disabled={!toggles.enabled}
                />
              </ToggleGroup>
              <ToggleGroup title={tx("Oportunidades")}>
                <Toggle
                  label={tx("Editais / Concursos")}
                  checked={toggles.publicExams}
                  onChange={(value) => setToggles({ ...toggles, publicExams: value })}
                  disabled={!toggles.enabled}
                />
                <Toggle
                  label={tx("Fontes / Extensão")}
                  checked={toggles.sourceImport && toggles.extension}
                  onChange={(value) =>
                    setToggles({ ...toggles, sourceImport: value, extension: value })
                  }
                  disabled={!toggles.enabled}
                />
              </ToggleGroup>
              <ToggleGroup title={tx("Análises")}>
                <Toggle
                  label={tx("Match")}
                  checked={toggles.match}
                  onChange={(value) => setToggles({ ...toggles, match: value })}
                  disabled={!toggles.enabled}
                />
                <Toggle
                  label="ATS"
                  checked={toggles.ats}
                  onChange={(value) => setToggles({ ...toggles, ats: value })}
                  disabled={!toggles.enabled}
                />
                <Toggle
                  label={tx("Tailor")}
                  checked={toggles.tailor}
                  onChange={(value) => setToggles({ ...toggles, tailor: value })}
                  disabled={!toggles.enabled}
                />
                <Toggle
                  label={tx("GitHub / Portfólio")}
                  checked={toggles.github}
                  onChange={(value) => setToggles({ ...toggles, github: value })}
                  disabled={!toggles.enabled}
                />
              </ToggleGroup>
              <ToggleGroup title={tx("Radar e Memória")}>
                <Toggle
                  label={tx("Radar / Wishlist")}
                  checked={toggles.radar}
                  onChange={(value) => setToggles({ ...toggles, radar: value })}
                  disabled={!toggles.enabled}
                />
                <Toggle
                  label={tx("Contexto da memória local")}
                  hint={tx("Desligado por padrão")}
                  checked={toggles.memory}
                  onChange={(value) => setToggles({ ...toggles, memory: value })}
                  disabled={!toggles.enabled}
                />
              </ToggleGroup>
            </div>
          </details>
          <div className="mt-2 flex items-start gap-2 rounded-lg border border-warning/30 bg-warning/5 p-3 text-xs">
            <ShieldAlert className="mt-0.5 h-4 w-4 shrink-0 text-warning-strong" />
            <p className="text-muted-foreground">
              {tx(
                "A chave de IA nunca é salva no frontend, localStorage ou sessionStorage. O backend local executa Gemini/OpenAI e usa fallback local quando necessário.",
              )}
            </p>
          </div>
          <details className="rounded-lg border border-border bg-muted/30 p-3 text-xs text-muted-foreground">
            <summary className="cursor-pointer font-medium text-foreground">
              {tx("Endpoints ativos no backend local")}
            </summary>
            <ul className="mt-2 space-y-0.5 font-mono">
              <li>{"GET /api/v1/settings/ai"}</li>
              <li>{"POST /api/v1/settings/ai"}</li>
              <li>{"POST /api/v1/settings/ai/test"}</li>
              <li>{"DELETE /api/v1/settings/ai"}</li>
              <li>{"GET /api/v1/settings/ai/status"}</li>
              <li>{"GET /api/v1/settings/ai/providers"}</li>
              <li>{"GET /api/v1/settings/ai/models"}</li>
              <li>{"POST /api/v1/settings/ai/models/refresh"}</li>
            </ul>
          </details>
        </div>
      </div>
    </SectionCard>
  );
}

function StatusPill({ status }: { status: AiUiStatus }) {
  const cfg = {
    idle: { cls: "bg-muted text-muted-foreground", label: tx("Não configurado") },
    testing: { cls: "bg-muted text-muted-foreground", label: tx("Testando…") },
    ready: { cls: "bg-success/15 text-success-strong", label: tx("Pronto local") },
    configured: { cls: "bg-success/15 text-success-strong", label: tx("Configurado") },
    planned: { cls: "bg-warning/15 text-warning-strong", label: tx("Planejado") },
    error: { cls: "bg-destructive/15 text-destructive-strong", label: tx("Erro") },
  }[status];
  return (
    <span
      className={`inline-flex items-center rounded-full px-2.5 py-1 text-xs font-medium ${cfg.cls}`}
    >
      {cfg.label}
    </span>
  );
}

function Toggle({
  label,
  hint,
  checked,
  onChange,
  disabled,
}: {
  label: string;
  hint?: string;
  checked: boolean;
  onChange: (v: boolean) => void;
  disabled?: boolean;
}) {
  return (
    <label
      className={`flex items-center justify-between gap-3 rounded-lg border border-border bg-card px-3 py-2.5 ${disabled ? "opacity-50" : ""}`}
    >
      <div className="min-w-0">
        <div className="text-sm font-medium">{label}</div>
        {hint && <div className="text-xs text-muted-foreground">{hint}</div>}
      </div>
      <button
        type="button"
        role="switch"
        aria-checked={checked}
        disabled={disabled}
        onClick={() => onChange(!checked)}
        className={`relative h-5 w-9 shrink-0 rounded-full transition-colors ${checked ? "bg-accent" : "bg-muted"}`}
      >
        <span
          className={`absolute top-0.5 h-4 w-4 rounded-full bg-card shadow transition-all ${checked ? "left-[18px]" : "left-0.5"}`}
        />
      </button>
    </label>
  );
}

function ToggleGroup({ title, children }: { title: string; children: ReactNode }) {
  return (
    <div className="space-y-2 rounded-lg border border-border bg-muted/20 p-2">
      <div className="text-xs font-semibold text-muted-foreground">{title}</div>
      {children}
    </div>
  );
}

const PROVIDER_KEY_URLS = {
  gemini: "https://aistudio.google.com/app/apikey",
  openai: "https://platform.openai.com/api-keys",
  anthropic: "https://platform.claude.com/settings/keys",
} as const;

function ProviderKeyLink({ provider }: { provider: keyof typeof PROVIDER_KEY_URLS }) {
  const href = PROVIDER_KEY_URLS[provider];
  return (
    <a
      href={href}
      target="_blank"
      rel="noreferrer"
      data-testid={`ai-key-link-${provider}`}
      className="inline-flex items-center gap-1.5 rounded-md border border-input bg-card px-2.5 py-1 text-xs font-medium hover:bg-muted"
    >
      <ExternalLink className="h-3 w-3" />
      {tx`Obter chave ${providerName(provider)}`}
    </a>
  );
}

function localAiToggles(): AiToggleState {
  return {
    enabled: false,
    profile: false,
    lattes: false,
    resume: false,
    job: false,
    publicExams: false,
    match: false,
    ats: false,
    tailor: false,
    github: false,
    sourceImport: false,
    extension: false,
    radar: false,
    notifications: false,
    memory: false,
  };
}

function basicAiToggles(): AiToggleState {
  return {
    ...localAiToggles(),
    enabled: true,
    profile: true,
    lattes: true,
    resume: true,
    job: true,
    publicExams: true,
    match: true,
    ats: true,
    tailor: true,
  };
}

function completeAiToggles(): AiToggleState {
  return {
    ...basicAiToggles(),
    github: true,
    sourceImport: true,
    extension: true,
    radar: true,
    notifications: true,
    memory: false,
  };
}

function enabledFlowSummary(toggles: AiToggleState): string {
  if (!toggles.enabled) return tx("IA desligada. Todos os fluxos usam fallback local.");
  const flows = [
    toggles.lattes && "Lattes",
    toggles.profile && tx("Perfil Universal"),
    toggles.publicExams && tx("Editais / Concursos"),
    toggles.match && tx("Match"),
    toggles.ats && "ATS",
    toggles.tailor && tx("Tailor"),
    toggles.github && tx("GitHub/Portfólio"),
    toggles.sourceImport && tx("Fontes"),
    toggles.extension && tx("Extensão"),
    toggles.radar && "Radar/Wishlist",
  ].filter(Boolean);
  return flows.length
    ? flows.join(", ")
    : tx("IA ligada, mas nenhum fluxo avançado está permitido.");
}

function ModeCard({
  active,
  onClick,
  icon,
  title,
  desc,
  tone,
}: {
  active: boolean;
  onClick: () => void;
  icon: ReactNode;
  title: string;
  desc: string;
  tone: "warning" | "success";
}) {
  const ring = tone === "warning" ? "ring-warning/40 bg-warning/5" : "ring-success/40 bg-success/5";
  return (
    <button
      onClick={onClick}
      className={`group rounded-xl border border-border p-4 text-left transition-all hover: ${
        active ? `ring-2 ${ring}` : ""
      }`}
    >
      <div className="flex items-center gap-2">
        <div
          className={`grid h-7 w-7 place-items-center rounded-md ${tone === "warning" ? "bg-warning/20 text-warning-strong" : "bg-success/20 text-success-strong"}`}
        >
          {icon}
        </div>
        <span className="font-semibold">{title}</span>
        {active && (
          <span className="ml-auto text-xs font-semibold text-accent-strong">{tx("Ativo")}</span>
        )}
      </div>
      <p className="mt-2 text-xs text-muted-foreground">{desc}</p>
    </button>
  );
}

function defaultModel(provider: AiProvider): string {
  if (provider === "local") return "local";
  if (provider === "gemini") return "gemini-2.5-flash";
  if (provider === "anthropic") return "claude-haiku-5-5";
  if (isLocalServer(provider)) return "";
  return "gpt-5-mini";
}

function statusFromSettings(settings: AiSettings): AiUiStatus {
  if (settings.status === "planned") return "planned";
  if (settings.status === "error") return "error";
  if (settings.status === "ready") return "ready";
  return settings.configured ? "configured" : "idle";
}

function statusFromTest(status: AiSettingsStatus, success: boolean): AiUiStatus {
  if (status === "planned") return "planned";
  if (status === "ready") return "ready";
  if (success) return "configured";
  return "error";
}

function aiStatusMessage(status: AiUiStatus, provider: AiProvider): string {
  if (status === "testing") return tx("Analisando com IA: teste em andamento com timeout curto.");
  if (provider === "local") return tx("Provider local: regras internas, sem chave externa.");
  if (isLocalServer(provider) && status !== "error")
    return tx("Modelo neste computador: não usa chave e nada sai da máquina.");
  if (status === "configured")
    return tx("Provider configurado: a chave fica somente no backend local.");
  if (status === "planned")
    return tx("Provider legado detectado; use Gemini, OpenAI ou Claude no backend local.");
  if (status === "error") {
    return tx(
      "Limite, timeout, chave inválida ou erro do provider: use fallback local e revise a configuração.",
    );
  }
  return tx("Provider não configurado. Configure uma chave em Configurações -> IA e Providers.");
}

function Item({ k, v }: { k: string; v: string }) {
  return (
    <div className="flex items-center justify-between rounded-lg border border-border bg-muted/30 px-3 py-2">
      <span className="text-xs text-muted-foreground">{k}</span>
      <span className="font-mono text-xs">{v}</span>
    </div>
  );
}

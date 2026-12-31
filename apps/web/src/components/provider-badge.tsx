import {
  Cpu,
  FlaskConical,
  KeyRound,
  Loader2,
  Sparkles,
  TriangleAlert,
  WifiOff,
} from "lucide-react";
import type { AiUiState, AnalysisMeta, AnalysisMode } from "@/lib/api/types";
import { useApiMode } from "@/lib/api/mode";
import { providerName } from "@/lib/api/provider-name";
import { cn } from "@/lib/utils";
import { tx } from "@/lib/i18n/tx";

type EffectiveMode = AnalysisMode | AiUiState | "sample";

export function ProviderBadge({
  provider,
  mode,
  fallback,
  model,
  state,
}: {
  provider?: string;
  mode?: AnalysisMode;
  fallback?: boolean;
  model?: string;
  state?: AiUiState;
}) {
  // Sample answers come ready: saying that an AI wrote them would be false.
  const sample = useApiMode().mode === "demo";
  const effectiveMode: EffectiveMode = sample
    ? "sample"
    : (state ?? (fallback ? "fallback" : (mode ?? (provider === "local" ? "local" : "ai"))));
  const cfg = {
    sample: {
      icon: FlaskConical,
      label: tx("Exemplo pronto"),
      cls: "border-warning/30 bg-warning/10 text-warning-strong",
    },
    local: {
      icon: Cpu,
      label: tx("Análise local"),
      cls: "border-border bg-muted/40 text-muted-foreground",
    },
    provider_local: {
      icon: Cpu,
      label: tx("Provider local"),
      cls: "border-border bg-muted/40 text-muted-foreground",
    },
    ai: {
      icon: Sparkles,
      label: tx("Análise com IA"),
      cls: "border-accent/30 bg-accent/10 text-accent-strong",
      title: providerLabel(provider, model),
    },
    configured: {
      icon: KeyRound,
      label: tx("Provider configurado"),
      cls: "border-success/30 bg-success/10 text-success-strong",
      title: providerLabel(provider, model),
    },
    analyzing: {
      icon: Loader2,
      label: tx("Analisando com IA"),
      cls: "border-accent/30 bg-accent/10 text-accent-strong",
      title: providerLabel(provider, model),
      spin: true,
    },
    fallback: {
      icon: TriangleAlert,
      label: tx("Fallback local"),
      cls: "border-warning/30 bg-warning/10 text-warning-strong",
    },
    disabled: {
      icon: WifiOff,
      label: tx("IA desativada"),
      cls: "border-border bg-muted/40 text-muted-foreground",
    },
    unconfigured: {
      icon: TriangleAlert,
      label: tx("Provider não configurado"),
      cls: "border-warning/30 bg-warning/10 text-warning-strong",
    },
    provider_error: {
      icon: TriangleAlert,
      label: tx("Limite/erro do provider"),
      cls: "border-destructive/30 bg-destructive/10 text-destructive-strong",
    },
    provider_timeout: {
      icon: TriangleAlert,
      label: tx("Timeout do provider"),
      cls: "border-warning/30 bg-warning/10 text-warning-strong",
    },
    invalid_key: {
      icon: KeyRound,
      label: tx("Chave inválida"),
      cls: "border-destructive/30 bg-destructive/10 text-destructive-strong",
    },
  }[effectiveMode];
  const Icon = cfg.icon;

  return (
    <span
      title={cfg.title}
      className={cn(
        "inline-flex items-center gap-1 rounded-full border px-2 py-0.5 text-xs font-medium",
        cfg.cls,
      )}
    >
      <Icon className={cn("h-3 w-3", "spin" in cfg && cfg.spin ? "animate-spin" : "")} />
      {cfg.label}
    </span>
  );
}

export function AnalysisStateNote({
  provider,
  mode,
  fallback,
  model,
  warnings,
  trace,
}: {
  provider?: string;
  mode?: AnalysisMode;
  fallback?: boolean;
  model?: string;
  warnings?: string[];
  trace?: AnalysisMeta;
}) {
  const warningText = (warnings ?? []).join(" ").toLowerCase();
  const state =
    warningText.includes("timeout") || warningText.includes("demor")
      ? "provider_timeout"
      : warningText.includes("invalid") ||
          warningText.includes("inválida") ||
          warningText.includes("inválido")
        ? "invalid_key"
        : warningText.includes("limit") ||
            warningText.includes("quota") ||
            warningText.includes("erro do provider")
          ? "provider_error"
          : warningText.includes("sem chave") || warningText.includes("not_configured")
            ? "unconfigured"
            : warningText.includes("ia desativada")
              ? "disabled"
              : undefined;
  const effectiveMode = fallback ? "fallback" : (mode ?? (provider === "local" ? "local" : "ai"));
  const sample = useApiMode().mode === "demo";
  const text = sample
    ? tx("Resultado de exemplo, igual para todos: nenhuma IA foi usada e o seu texto não foi lido.")
    : state === "provider_timeout"
      ? tx("A IA demorou para responder. O SotuHire usou a análise local.")
      : state === "provider_error"
        ? tx("O provider retornou limite ou erro. O fluxo continua com fallback local.")
        : state === "invalid_key"
          ? tx(
              "Chave inválida: confira Configurações -> IA e Providers. Nenhuma chave é exibida no frontend.",
            )
          : state === "unconfigured"
            ? tx(
                "Provider não configurado: configure uma chave em Configurações -> IA e Providers ou continue com análise local.",
              )
            : state === "disabled"
              ? tx("IA desativada: esta tela usa apenas regras internas locais.")
              : effectiveMode === "fallback"
                ? tx(
                    "Fallback: a IA falhou ou está indisponível, então o SotuHire usou análise local.",
                  )
                : effectiveMode === "ai"
                  ? tx(
                      "IA: análise enriquecida com provider configurado. Revise as sugestões antes de aplicar.",
                    )
                  : tx("Local: análise feita por regras internas.");

  return (
    <div className="mt-4 rounded-lg border border-border bg-muted/30 p-3 text-xs text-muted-foreground">
      <div className="flex flex-wrap items-center gap-2">
        <ProviderBadge
          provider={provider}
          mode={mode}
          fallback={fallback}
          model={model}
          state={state}
        />
        <span>{text}</span>
      </div>
      {trace?.prompt_id && (
        <details className="mt-3 border-t border-border pt-2">
          <summary className="cursor-pointer font-medium text-foreground">
            {tx("Rastreabilidade")}
          </summary>
          <dl className="mt-2 grid gap-x-4 gap-y-1 sm:grid-cols-2">
            <div>
              <dt className="inline font-medium">{tx("Provider:")} </dt>
              <dd className="inline">
                {trace.provider_requested || trace.requested_provider || "local"} →{" "}
                {trace.provider_used || "local"}
              </dd>
            </div>
            <div>
              <dt className="inline font-medium">{tx("Modelo:")} </dt>
              <dd className="inline">
                {trace.model_requested || "local"} → {trace.model_used || trace.model || "local"}
              </dd>
            </div>
            <div>
              <dt className="inline font-medium">{tx("Prompt:")} </dt>
              <dd className="inline font-mono">
                {trace.prompt_id}@{trace.prompt_version || "?"}
              </dd>
            </div>
            <div>
              <dt className="inline font-medium">{tx("Revisão:")} </dt>
              <dd className="inline">
                {trace.needs_user_review === false ? "opcional" : tx("necessária")}
              </dd>
            </div>
          </dl>
          {trace.fallback_reason && (
            <p className="mt-2 text-warning-strong">{tx`Fallback: ${trace.fallback_reason}`}</p>
          )}
          {trace.evidence_used && trace.evidence_used.length > 0 && (
            <div className="mt-2">
              <span className="font-medium text-foreground">{tx("Contexto usado:")} </span>
              {trace.evidence_used
                .slice(0, 5)
                .map((item) => `${item.title} (${item.confidence || "medium"})`)
                .join(" · ")}
            </div>
          )}
        </details>
      )}
    </div>
  );
}

function providerLabel(provider?: string, model?: string): string {
  if (!provider || provider === "local") return tx("Provider local");
  return model ? `${providerName(provider)} - ${model}` : providerName(provider);
}

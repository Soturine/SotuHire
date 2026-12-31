import { createFileRoute } from "@tanstack/react-router";
import { useMutation } from "@tanstack/react-query";
import {
  AlertTriangle,
  CheckCircle2,
  MinusCircle,
  PlayCircle,
  RotateCcw,
  Sparkles,
  ShieldAlert,
  XCircle,
} from "lucide-react";
import { useState } from "react";
import { AppShell } from "@/components/app-shell";
import { ActionableInsights } from "@/components/actionable-insights";
import { AnalysisStateNote, ProviderBadge } from "@/components/provider-badge";
import { SectionCard } from "@/components/section-card";
import { ProofLegend, ProofStrip } from "@/components/proof-strip";
import { ScoreMeter } from "@/components/score-meter";
import { ErrorState, LoadingState } from "@/components/states";
import { useApi } from "@/lib/api/hooks";
import type { MatchAnalysis, MatchAnalyzeResult, MatchRequirement } from "@/lib/api/types";
import { SAMPLE_JOB, SAMPLE_RESUME } from "@/mocks/samples";
import { toast } from "@/lib/notify";
import { tx } from "@/lib/i18n/tx";
import { profileTypeLabel } from "@/lib/profile-labels";

export const Route = createFileRoute("/match")({
  head: () => ({ meta: [{ title: tx("Análise de Compatibilidade — SotuHire") }] }),
  component: MatchPage,
});

function MatchPage() {
  const api = useApi();
  const [resume, setResume] = useState("");
  const [job, setJob] = useState("");

  const mut = useMutation({
    mutationFn: () => api.matchAnalyze({ resume_text: resume, job_text: job }),
    onError: (e: Error) => toast.error(e.message),
  });

  const a = mut.data?.analysis;

  const runDemo = () => {
    setResume(SAMPLE_RESUME);
    setJob(SAMPLE_JOB);
    setTimeout(() => mut.mutate(), 50);
  };

  return (
    <AppShell
      title={tx("Análise de Compatibilidade")}
      description={tx(
        "Compare currículo e vaga com base em requisitos, evidências, ATS, aderência e riscos.",
      )}
      actions={
        <>
          <button
            onClick={runDemo}
            className="inline-flex items-center gap-1.5 rounded-md border border-input bg-card px-3 py-1.5 text-xs font-medium hover:bg-muted"
          >
            <PlayCircle className="h-3.5 w-3.5" /> {tx("Rodar demo")}
          </button>
          <button
            onClick={() => {
              setResume("");
              setJob("");
              mut.reset();
            }}
            className="inline-flex items-center gap-1.5 rounded-md border border-input bg-card px-3 py-1.5 text-xs font-medium hover:bg-muted"
          >
            <RotateCcw className="h-3.5 w-3.5" /> {tx("Limpar")}
          </button>
        </>
      }
    >
      <div className="grid gap-6 lg:grid-cols-2">
        <SectionCard
          title={tx("Currículo")}
          description={tx("Texto bruto para análise")}
          actions={
            <button
              onClick={() => setResume(SAMPLE_RESUME)}
              className="rounded-md border border-input bg-card px-2.5 py-1 text-xs font-medium hover:bg-muted"
            >
              {tx("Usar exemplo")}
            </button>
          }
        >
          <textarea
            value={resume}
            onChange={(e) => setResume(e.target.value)}
            placeholder={tx("Cole seu currículo…")}
            className="h-44 w-full resize-none rounded-lg border border-input bg-card p-3 text-sm outline-none focus:border-accent/50 focus:ring-2 focus:ring-accent/20"
          />
        </SectionCard>
        <SectionCard
          title={tx("Vaga")}
          description={tx("Descrição completa")}
          actions={
            <button
              onClick={() => setJob(SAMPLE_JOB)}
              className="rounded-md border border-input bg-card px-2.5 py-1 text-xs font-medium hover:bg-muted"
            >
              {tx("Usar exemplo")}
            </button>
          }
        >
          <textarea
            value={job}
            onChange={(e) => setJob(e.target.value)}
            placeholder={tx("Cole a descrição da vaga…")}
            className="h-44 w-full resize-none rounded-lg border border-input bg-card p-3 text-sm outline-none focus:border-accent/50 focus:ring-2 focus:ring-accent/20"
          />
        </SectionCard>
      </div>

      <div className="mt-4 flex flex-wrap items-center justify-between gap-3">
        <p className="text-xs text-muted-foreground">
          {tx("Dica: clique em")} <strong>{tx("Rodar demo")}</strong>{" "}
          {tx("para ver o resultado completo sem digitar nada.")}
        </p>
        <button
          onClick={() => mut.mutate()}
          disabled={mut.isPending || !resume.trim() || !job.trim()}
          className="inline-flex items-center gap-1.5 rounded-md bg-primary px-4 py-2 text-sm font-semibold text-primary-foreground hover:opacity-90 disabled:opacity-50"
        >
          <Sparkles className="h-4 w-4" />
          {mut.isPending ? tx("Analisando…") : tx("Analisar compatibilidade")}
        </button>
      </div>

      <div className="mt-8">
        {mut.isPending ? (
          <LoadingState label={tx("Calculando pontuação de compatibilidade…")} />
        ) : mut.isError ? (
          <ErrorState error={mut.error} onRetry={() => mut.mutate()} />
        ) : a ? (
          <MatchResult a={a} meta={mut.data} />
        ) : (
          <SectionCard>
            <div className="grid gap-4 sm:grid-cols-3">
              {[
                {
                  t: tx("Pontuação de compatibilidade"),
                  d: tx("Score 0–100 com confiança e evidência."),
                },
                { t: tx("Alinhamento ATS"), d: tx("Keywords presentes, ausentes e adicionáveis.") },
                {
                  t: tx("Gaps explícitos"),
                  d: tx("Onde aplicar com cuidado ou priorizar estudo."),
                },
              ].map((p) => (
                <div key={p.t} className="rounded-lg border border-border bg-muted/30 p-4">
                  <div className="text-sm font-semibold">{p.t}</div>
                  <p className="mt-1 text-xs text-muted-foreground">{p.d}</p>
                </div>
              ))}
            </div>
            <p className="mt-4 text-center text-sm text-muted-foreground">
              {tx("Preencha currículo e vaga ou rode uma demo para ver a análise completa.")}
            </p>
          </SectionCard>
        )}
      </div>
    </AppShell>
  );
}

function MatchResult({ a, meta }: { a: MatchAnalysis; meta?: MatchAnalyzeResult }) {
  return (
    <div className="space-y-6">
      {/* Score grid */}
      <SectionCard
        title={tx("Pontuações")}
        description={tx("Visão consolidada da análise")}
        actions={
          meta ? (
            <ProviderBadge
              provider={meta.provider_used}
              mode={meta.analysis_mode}
              fallback={meta.fallback_used}
              model={meta.model}
            />
          ) : undefined
        }
      >
        <ProofStrip
          size="lg"
          label={tx("Requisitos da vaga")}
          proven={a.matched_requirements.length}
          pending={a.partial_requirements.length}
          missing={a.missing_requirements.length}
        />
        <ProofLegend className="mt-3" />
        <div className="mt-6 grid grid-cols-2 gap-x-6 gap-y-5 sm:grid-cols-3 lg:grid-cols-5">
          <ScoreMeter value={a.match_score} label={tx("Pontuação de compatibilidade")} />
          <ScoreMeter value={a.opportunity_fit_score} label={tx("Aderência à vaga")} />
          <ScoreMeter value={a.ats_score} label={tx("Alinhamento ATS")} />
          <ScoreMeter value={a.confidence_score * 100} label={tx("Confiança")} />
          <ScoreMeter value={a.risk_score} label={tx("Risco")} tone="warning" />
        </div>
        {a.recommendation && (
          <div className="mt-5 flex items-start gap-3 rounded-lg border border-accent/30 bg-accent/10 p-4">
            <ShieldAlert className="mt-0.5 h-4 w-4 shrink-0 text-accent-strong" />
            <div className="text-sm">
              <div className="font-medium">{tx`Recomendação: ${translate(a.recommendation)}`}</div>
              <div className="text-xs text-muted-foreground">
                {tx(
                  "Decisão baseada em evidências do currículo + vaga. Aplicar com calma e ajustes seguros.",
                )}
              </div>
            </div>
          </div>
        )}
        {meta && (
          <AnalysisStateNote
            provider={meta.provider_used}
            mode={meta.analysis_mode}
            fallback={meta.fallback_used}
            model={meta.model}
            trace={meta}
          />
        )}
      </SectionCard>

      <div className="grid gap-6 lg:grid-cols-3">
        <RequirementsList
          title={tx("Requisitos atendidos")}
          icon={<CheckCircle2 className="h-4 w-4 text-success-strong" />}
          items={a.matched_requirements}
          tone="success"
          showEvidence
        />
        <RequirementsList
          title={tx("Requisitos parciais")}
          icon={<MinusCircle className="h-4 w-4 text-warning-strong" />}
          items={a.partial_requirements}
          tone="warning"
        />
        <RequirementsList
          title={tx("Requisitos ausentes")}
          icon={<XCircle className="h-4 w-4 text-destructive-strong" />}
          items={a.missing_requirements}
          tone="destructive"
        />
      </div>

      {a.critical_gaps.length > 0 && (
        <SectionCard title={tx("Gaps críticos")}>
          <ul className="space-y-2">
            {a.critical_gaps.map((g) => (
              <li
                key={g.name}
                className="flex items-start gap-2 rounded-md border border-destructive/30 bg-destructive/5 p-3 text-sm"
              >
                <AlertTriangle className="mt-0.5 h-4 w-4 text-destructive-strong" />
                <div>
                  <div className="font-medium">{g.name}</div>
                  {g.reason && <div className="text-xs text-muted-foreground">{g.reason}</div>}
                </div>
              </li>
            ))}
          </ul>
        </SectionCard>
      )}

      <ActionableInsights
        title={tx("Assistente de ação para compatibilidade")}
        why={[
          tx(
            "A recomendação combina requisitos atendidos, lacunas, confiança, risco e evidências citadas.",
          ),
          tx("Score final e regras permanecem no backend/core; a UI apenas organiza o resultado."),
        ]}
        evidence={a.matched_requirements.flatMap((item) => item.evidence ?? []).slice(0, 6)}
        strengths={[
          ...a.matched_requirements.slice(0, 4).map((item) => item.name),
          ...(a.transferable_skills ?? []).slice(0, 2),
        ]}
        gaps={[
          ...a.partial_requirements.slice(0, 3).map((item) => item.name),
          ...a.missing_requirements.slice(0, 3).map((item) => item.name),
        ]}
        improveFirst={[
          a.partial_requirements[0]?.name
            ? tx`Fechar evidência de ${a.partial_requirements[0].name}, se for verdade.`
            : tx("Validar se os requisitos atendidos aparecem claramente no currículo."),
          a.missing_requirements[0]?.name
            ? tx`Tratar ${a.missing_requirements[0].name} como lacuna real até existir evidência.`
            : tx("Usar a Análise ATS para revisar keywords seguras."),
        ]}
        suggestions={a.safe_actions}
        risks={a.critical_gaps.map((item) => item.reason || item.name)}
        nextActions={[
          tx("Revisar evidências reais antes de editar o currículo."),
          tx("Rodar Análise ATS para separar keywords seguras das sem evidência."),
          tx("Salvar a oportunidade no tracker se a aderência fizer sentido."),
        ]}
        doNotAdd={a.missing_requirements.slice(0, 4).map((item) => item.name)}
        actions={[
          { label: tx("Enviar para ajustes"), to: "/tailor", icon: "send" },
          { label: tx("Salvar em candidatura"), to: "/tracker", icon: "save" },
        ]}
      />

      <div className="grid gap-6 lg:grid-cols-2">
        <SectionCard
          title={tx("Ações seguras")}
          description={tx("Sem inventar experiência ou credencial")}
        >
          <ul className="space-y-2 text-sm">
            {a.safe_actions.map((s, i) => (
              <li key={i} className="flex gap-2 rounded-md border border-border bg-muted/40 p-3">
                <CheckCircle2 className="mt-0.5 h-4 w-4 shrink-0 text-accent-strong" />
                <span>{s}</span>
              </li>
            ))}
          </ul>
        </SectionCard>

        <SectionCard title={tx("Competências transferíveis")}>
          {a.transferable_skills && a.transferable_skills.length > 0 ? (
            <ul className="space-y-2 text-sm">
              {a.transferable_skills.map((s, i) => (
                <li
                  key={i}
                  className="rounded-md border border-border bg-muted/40 p-3 text-muted-foreground"
                >
                  {s}
                </li>
              ))}
            </ul>
          ) : (
            <p className="text-sm text-muted-foreground">
              {tx("Nenhuma competência transferível identificada.")}
            </p>
          )}
        </SectionCard>
      </div>
    </div>
  );
}

function RequirementsList({
  title,
  icon,
  items,
  tone,
  showEvidence,
}: {
  title: string;
  icon: React.ReactNode;
  items: MatchRequirement[];
  tone: "success" | "warning" | "destructive";
  showEvidence?: boolean;
}) {
  const border = {
    success: "border-success/30",
    warning: "border-warning/30",
    destructive: "border-destructive/30",
  }[tone];
  return (
    <SectionCard
      title={
        <span className="flex items-center gap-2">
          {icon} {title}{" "}
          <span className="text-xs font-normal text-muted-foreground">({items.length})</span>
        </span>
      }
    >
      {items.length === 0 ? (
        <p className="text-sm text-muted-foreground">{tx("Nada por aqui.")}</p>
      ) : (
        <ul className="space-y-2">
          {items.map((r) => (
            <li key={r.name} className={`rounded-lg border ${border} bg-card p-3 text-sm`}>
              <div className="flex items-center justify-between">
                <span className="font-medium">{r.name}</span>
                {r.category && (
                  <span className="text-xs text-muted-foreground">
                    {profileTypeLabel(r.category)}
                  </span>
                )}
              </div>
              {r.reason && <p className="mt-1 text-xs text-muted-foreground">{r.reason}</p>}
              {showEvidence && r.evidence && (
                <ul className="mt-2 space-y-1 text-xs text-muted-foreground">
                  {r.evidence.map((e, i) => (
                    <li key={i}>· {e}</li>
                  ))}
                </ul>
              )}
            </li>
          ))}
        </ul>
      )}
    </SectionCard>
  );
}

function translate(r: string) {
  const map: Record<string, string> = {
    apply: tx("Aplicar"),
    apply_with_adjustments: tx("Aplicar com ajustes"),
    needs_more_evidence: tx("Precisa mais evidência"),
    do_not_apply: tx("Não aplicar"),
  };
  return map[r] ?? r;
}

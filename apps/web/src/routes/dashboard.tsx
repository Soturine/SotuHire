import { createFileRoute, Link } from "@tanstack/react-router";
import { useQuery } from "@tanstack/react-query";
import { ArrowRight } from "lucide-react";

import { AppShell } from "@/components/app-shell";
import { ProofLegend, ProofStrip } from "@/components/proof-strip";
import { ErrorState, LoadingState } from "@/components/states";
import { v2Api } from "@/features/career-copilot/api";
import { useApiMode } from "@/lib/api/mode";
import { usePreferences } from "@/lib/preferences";
import { actionCopy } from "@/lib/recommendations";
import { cn } from "@/lib/utils";
import { tx } from "@/lib/i18n/tx";

export const Route = createFileRoute("/dashboard")({ component: CareerCockpit });

type Locale = "pt-BR" | "en-US";

const copy = {
  "pt-BR": {
    title: tx("Cockpit de carreira"),
    description: tx("O que mudou, o que precisa de atenção e por quê."),
    eyebrow: tx("Seu estado profissional agora"),
    loading: tx("Lendo seu estado profissional…"),
    approvals: tx("aguardando sua aprovação"),
    facts: tx("Fatos do Perfil"),
    review: tx("Revisar fatos"),
    noFacts: tx(
      "Seu Perfil ainda não tem fatos. Comece por uma experiência, um curso ou um projeto.",
    ),
    addFirst: tx("Adicionar fatos"),
    active: tx("candidaturas ativas"),
    oneActive: tx("candidatura ativa"),
    interview: tx("entrevistas nos próximos 7 dias"),
    oneInterview: tx("entrevista nos próximos 7 dias"),
    gapsCount: tx("lacunas para revisar"),
    oneGap: tx("lacuna para revisar"),
    priorities: tx("Próximos passos"),
    prioritiesHint: tx("Ordenados por urgência. Nada é executado sem você."),
    nothingToDo: tx("Nada pede sua atenção agora."),
    urgencyLabel: tx("Urgência"),
    strengths: tx("Forças comprovadas"),
    gaps: tx("Lacunas para revisar"),
    none: tx("Nenhuma ainda."),
    noProvider: tx(
      "Calculado a partir dos seus dados; a confiança de provider de IA não entra na conta.",
    ),
    urgency: { low: "baixa", medium: tx("média"), high: "alta", critical: tx("crítica") },
  },
  "en-US": {
    title: "Career cockpit",
    description: "What changed, what needs attention, and why.",
    eyebrow: "Your career state now",
    loading: "Reading your career state…",
    approvals: "waiting for your approval",
    facts: "Profile facts",
    review: "Review facts",
    noFacts: "Your Profile has no facts yet. Start with an experience, a course or a project.",
    addFirst: "Add facts",
    active: "active applications",
    oneActive: "active application",
    interview: "interviews in the next 7 days",
    oneInterview: "interview in the next 7 days",
    gapsCount: "gaps to review",
    oneGap: "gap to review",
    priorities: "Next steps",
    prioritiesHint: "Ordered by urgency. Nothing runs without you.",
    nothingToDo: "Nothing needs your attention right now.",
    urgencyLabel: "Urgency:",
    strengths: "Confirmed strengths",
    gaps: "Gaps to review",
    none: "None yet.",
    noProvider: "Computed from your data; AI provider confidence is not part of it.",
    urgency: { low: "low", medium: "medium", high: "high", critical: "critical" },
  },
} satisfies Record<Locale, unknown>;

const one = (count: number) => count === 1;

function CareerCockpit() {
  const { mode, baseUrl } = useApiMode();
  const { locale } = usePreferences();
  const t = copy[locale];
  const state = useQuery({
    queryKey: ["v2", "career-state", mode, baseUrl],
    queryFn: () => v2Api(mode, baseUrl).careerState(),
  });
  const approvals = useQuery({
    queryKey: ["v2", "approvals", mode, baseUrl],
    queryFn: () => v2Api(mode, baseUrl).approvals(),
  });

  return (
    <AppShell title={t.title} description={t.description}>
      {state.isError ? (
        // Before: zeros rendered as if they were the person's data while the API was down.
        <ErrorState error={state.error} onRetry={() => state.refetch()} />
      ) : state.isLoading || !state.data ? (
        <LoadingState label={t.loading} />
      ) : (
        <Cockpit
          t={t}
          locale={locale}
          data={state.data}
          pendingApprovals={approvals.data?.filter((item) => item.status === "proposed").length}
        />
      )}
    </AppShell>
  );
}

type CareerState = Awaited<ReturnType<ReturnType<typeof v2Api>["careerState"]>>;

function Cockpit({
  t,
  locale,
  data,
  pendingApprovals,
}: {
  t: (typeof copy)[Locale];
  locale: Locale;
  data: CareerState;
  pendingApprovals: number | undefined;
}) {
  const facts = data.confirmed_facts + data.facts_to_review;
  const ledger = [
    { value: pendingApprovals, label: t.approvals, to: "/approvals", urgent: !!pendingApprovals },
    {
      value: data.upcoming_interviews,
      label: one(data.upcoming_interviews) ? t.oneInterview : t.interview,
      to: "/interviews",
    },
    {
      value: data.active_applications,
      label: one(data.active_applications) ? t.oneActive : t.active,
      to: "/tracker",
    },
    {
      value: data.evidence_gaps.length,
      label: one(data.evidence_gaps.length) ? t.oneGap : t.gapsCount,
      to: "/evidence",
    },
  ];
  return (
    <div className="max-w-6xl space-y-10">
      <section aria-label={t.eyebrow}>
        {facts ? (
          <>
            <ProofStrip
              size="lg"
              label={t.facts}
              proven={data.confirmed_facts}
              pending={data.facts_to_review}
            />
            <div className="mt-4 flex flex-wrap items-baseline justify-between gap-x-8 gap-y-2">
              <h2 className="text-display text-xl leading-snug md:text-2xl">
                {data.facts_to_review
                  ? tx`${data.confirmed_facts} [fato|fatos] com prova. ${data.facts_to_review} [espera|esperam] você confirmar.`
                  : tx`${data.confirmed_facts} [fato|fatos] com prova. Nada para confirmar.`}
              </h2>
              {data.facts_to_review ? (
                <Link
                  to="/evidence"
                  className="text-sm font-semibold text-accent-strong hover:underline"
                >
                  {t.review}
                </Link>
              ) : null}
            </div>
            <ProofLegend className="mt-2" />
          </>
        ) : (
          <div className="rounded-xl bg-surface-accent p-6">
            <h2 className="text-display max-w-prose text-xl">{t.noFacts}</h2>
            <Link
              to="/profile"
              className="mt-4 inline-flex rounded-lg bg-primary px-4 py-2 text-sm font-semibold text-primary-foreground hover:bg-primary/90"
            >
              {t.addFirst}
            </Link>
          </div>
        )}
        <ul className="mt-8 grid grid-cols-2 gap-x-6 gap-y-5 md:grid-cols-4">
          {ledger.map((row) => (
            <li key={row.to}>
              <Link
                to={row.to}
                className={cn(
                  "group block border-l-[3px] py-0.5 pl-4 transition-colors duration-(--duration-1) hover:border-accent",
                  row.urgent ? "border-seal" : "border-rule",
                )}
              >
                <span className={cn("text-metric text-3xl", row.urgent && "text-seal-strong")}>
                  {row.value ?? "—"}
                </span>
                <span className="mt-1 block text-sm leading-snug text-muted-foreground group-hover:text-foreground group-hover:underline">
                  {row.label}
                </span>
              </Link>
            </li>
          ))}
        </ul>
      </section>

      <div className="grid gap-x-12 gap-y-10 lg:grid-cols-[1fr_18rem]">
        <section>
          <h2 className="text-display text-xl">{t.priorities}</h2>
          <p className="mt-0.5 text-sm text-muted-foreground">{t.prioritiesHint}</p>
          {data.recommendation_candidates.length ? (
            <ol className="mt-4 divide-y border-y">
              {data.recommendation_candidates.map((action, index) => {
                const view = actionCopy(action.type, locale);
                const hot = action.urgency === "critical" || action.urgency === "high";
                return (
                  <li
                    key={action.action_id}
                    className="flex flex-col items-start gap-x-6 gap-y-3 py-5 sm:flex-row"
                  >
                    <div className="min-w-0 flex-1">
                      <h3 className="text-base font-semibold">{view.title}</h3>
                      <p className="mt-1 text-sm">{action.reason}</p>
                      <p className="mt-1 text-sm text-muted-foreground">{action.impact}</p>
                      <p className="mt-1.5 flex flex-wrap gap-x-4 text-xs text-muted-foreground">
                        <span className={cn(hot && "font-semibold text-seal-strong")}>
                          {t.urgencyLabel} {t.urgency[action.urgency]}
                        </span>
                        <span className="tabular">{action.estimated_effort}</span>
                      </p>
                    </div>
                    <Link
                      to={view.to}
                      className={cn(
                        "inline-flex shrink-0 items-center gap-1.5 rounded-lg px-3.5 py-2 text-sm font-semibold transition-colors duration-(--duration-1)",
                        index === 0
                          ? "bg-primary text-primary-foreground hover:bg-primary/90"
                          : "border hover:bg-secondary",
                      )}
                    >
                      {view.cta}
                      <ArrowRight aria-hidden className="h-4 w-4" />
                    </Link>
                  </li>
                );
              })}
            </ol>
          ) : (
            <p className="mt-4 border-y py-6 text-sm text-muted-foreground">{t.nothingToDo}</p>
          )}
          <p className="mt-3 text-xs text-muted-foreground">{t.noProvider}</p>
        </section>

        <aside className="space-y-8">
          <FactList title={t.strengths} items={data.confirmed_strengths} none={t.none} proven />
          <FactList title={t.gaps} items={data.evidence_gaps} none={t.none} />
        </aside>
      </div>
    </div>
  );
}

function FactList({
  title,
  items,
  none,
  proven = false,
}: {
  title: string;
  items: string[];
  none: string;
  proven?: boolean;
}) {
  return (
    <section>
      <h2 className="text-display text-base">{title}</h2>
      {items.length ? (
        <ul className="mt-3 space-y-2.5">
          {items.slice(0, 5).map((item) => (
            <li key={item} className="flex items-end gap-2.5 text-sm">
              <span aria-hidden className="proof-strip proof-strip-sm mb-1 w-1.5 shrink-0">
                <span data-kind={proven ? "proven" : "pending"} />
              </span>
              <span className="voice-document min-w-0">{item}</span>
            </li>
          ))}
        </ul>
      ) : (
        <p className="mt-2 text-sm text-muted-foreground">{none}</p>
      )}
    </section>
  );
}

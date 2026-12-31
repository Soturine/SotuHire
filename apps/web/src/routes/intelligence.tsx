import { createFileRoute } from "@tanstack/react-router";
import { useQuery } from "@tanstack/react-query";
import { SideScroll } from "@/components/ui/side-scroll";
import { AppShell } from "@/components/app-shell";
import { BarList, ColumnRow } from "@/components/bar-list";
import { SectionCard } from "@/components/section-card";
import { StatCard } from "@/components/stat-card";
import { ErrorState, LoadingState } from "@/components/states";
import { useApi } from "@/lib/api/hooks";
import { useApiMode } from "@/lib/api/mode";
import { fillWeeks } from "@/lib/weeks";
import { collectionLabel, levelLabel } from "@/lib/codes";
import { statusLabel } from "@/lib/labels";
import { usePreferences } from "@/lib/preferences";
import { tx } from "@/lib/i18n/tx";
import { cn } from "@/lib/utils";

export const Route = createFileRoute("/intelligence")({
  head: () => ({ meta: [{ title: tx("Inteligência de Candidaturas — SotuHire") }] }),
  component: IntelPage,
});

function IntelPage() {
  const api = useApi();
  const { mode } = useApiMode();
  const { locale } = usePreferences();
  const metricsQ = useQuery({ queryKey: ["metrics", mode], queryFn: () => api.trackerMetrics() });
  const funnelQ = useQuery({ queryKey: ["funnel", mode], queryFn: () => api.trackerFunnel() });
  const reqsQ = useQuery({ queryKey: ["reqs", mode], queryFn: () => api.trackerRequirements() });
  const srcQ = useQuery({ queryKey: ["sources", mode], queryFn: () => api.trackerSources() });

  const loading = metricsQ.isLoading || funnelQ.isLoading || reqsQ.isLoading || srcQ.isLoading;
  const err = metricsQ.error || funnelQ.error || reqsQ.error || srcQ.error;

  if (loading)
    return (
      <AppShell title={tx("Inteligência de Candidaturas")}>
        <LoadingState label={tx("Carregando inteligência…")} />
      </AppShell>
    );
  if (err)
    return (
      <AppShell title={tx("Inteligência de Candidaturas")}>
        <ErrorState error={err} />
      </AppShell>
    );

  const metrics = metricsQ.data!;
  const funnel = funnelQ.data!;
  const reqs = reqsQ.data!;
  const sources = srcQ.data!;

  const byStatus = Object.entries(metrics.by_status).filter(([, value]) => value > 0);
  const requiredByStatus = Object.entries(metrics.required_by_status);
  const met = requiredByStatus.reduce((sum, [, count]) => sum + count.met, 0);
  const asked = requiredByStatus.reduce((sum, [, count]) => sum + count.total, 0);
  const day = new Intl.DateTimeFormat(locale, {
    day: "2-digit",
    month: "2-digit",
    timeZone: "UTC",
  });
  const applied = funnel.stages[0]?.count ?? 0;
  const weeks = fillWeeks(metrics.weekly_applications ?? []);
  const gaps = reqs.critical_gaps ?? [];

  return (
    <AppShell
      title={tx("Inteligência de Candidaturas")}
      description={tx(
        "Aprenda com o seu próprio pipeline. Tudo calculado localmente, sobre seus dados.",
      )}
    >
      <div className="max-w-6xl space-y-12">
        <div className="grid grid-cols-2 gap-x-6 gap-y-5 lg:grid-cols-4">
          <StatCard
            label={tx("Taxa de resposta")}
            value={`${Math.round(metrics.response_rate * 100)}%`}
            tone="accent"
          />
          <StatCard
            label={tx("Taxa de entrevista")}
            value={`${Math.round(metrics.interview_rate * 100)}%`}
            tone="accent"
          />
          <StatCard
            label={tx("Taxa de oferta")}
            value={`${Math.round(metrics.offer_rate * 100)}%`}
            tone="accent"
          />
          <StatCard
            label={tx("Obrigatórios atendidos")}
            value={asked ? tx`${met} de ${asked}` : "—"}
          />
        </div>

        <div className="grid gap-x-14 gap-y-10 lg:grid-cols-2">
          <SectionCard
            title={tx("O que as vagas mais pedem")}
            description={tx("Quantas vagas pedem cada requisito, e se você já tem prova.")}
          >
            {reqs.top_requirements.length ? (
              <>
                <BarList
                  rows={reqs.top_requirements.map((row) => ({
                    key: row.name,
                    label: row.name,
                    value: row.count,
                    open: !row.candidate_has_evidence,
                  }))}
                />
                <p className="mt-4 flex flex-wrap gap-x-5 gap-y-1 text-xs text-muted-foreground">
                  <Key label={tx("Com evidência sua")} />
                  <Key label={tx("Sem evidência")} open />
                </p>
              </>
            ) : (
              <p className="text-sm text-muted-foreground">
                {tx("Salve vagas em Candidaturas para ver o que elas têm em comum.")}
              </p>
            )}
          </SectionCard>

          <SectionCard
            title={tx("Funil de candidaturas")}
            description={tx("Quantas chegaram a cada etapa.")}
          >
            <BarList
              rows={funnel.stages.map((stage) => ({
                key: stage.status,
                label: stage.label,
                value: stage.count,
                text: (
                  <>
                    {stage.count}
                    <span className="ml-1.5 inline-block w-12 font-normal text-muted-foreground">
                      {applied ? `${Math.round((stage.count / applied) * 100)}%` : ""}
                    </span>
                  </>
                ),
              }))}
            />
          </SectionCard>

          <SectionCard title={tx("Situação das candidaturas")}>
            <BarList
              rows={byStatus.map(([status, value]) => ({
                key: status,
                label: statusLabel(status),
                value,
              }))}
            />
          </SectionCard>

          <SectionCard
            title={tx("Obrigatórios atendidos por situação")}
            description={tx(
              "Soma dos requisitos obrigatórios das vagas que você preparou com um currículo. Poucas vagas não mostram uma tendência.",
            )}
          >
            {!requiredByStatus.length && (
              <p className="text-sm text-muted-foreground">
                {tx("Nenhuma vaga foi preparada com um currículo ainda.")}
              </p>
            )}
            <BarList
              max={100}
              rows={requiredByStatus.map(([status, count]) => ({
                key: status,
                label: statusLabel(status),
                value: (count.met / count.total) * 100,
                text: tx`${count.met} de ${count.total}`,
              }))}
            />
          </SectionCard>

          <SectionCard
            title={tx("Candidaturas por semana")}
            description={tx("Semana que começa em cada data.")}
          >
            {weeks.length ? (
              <ColumnRow
                rows={weeks.map((week) => ({
                  key: week.start.toISOString(),
                  label: day.format(week.start),
                  value: week.count,
                }))}
              />
            ) : (
              <p className="text-sm text-muted-foreground">
                {tx("As candidaturas que você marcar como aplicadas aparecem aqui.")}
              </p>
            )}
          </SectionCard>

          <SectionCard title={tx("Fontes com mais vagas")}>
            <SideScroll className="overflow-x-auto">
              <table className="w-full text-sm">
                <thead className="text-left text-muted-foreground">
                  <tr className="border-b border-rule">
                    <th scope="col" className="py-2 pr-3 font-medium">
                      {tx("Fonte")}
                    </th>
                    {[tx("Salvas"), tx("Aplicadas"), tx("Entrevistas"), tx("Obrigatórios")].map(
                      (label) => (
                        <th key={label} scope="col" className="px-2 py-2 text-right font-medium">
                          {label}
                        </th>
                      ),
                    )}
                  </tr>
                </thead>
                <tbody className="divide-y">
                  {sources.sources.map((source) => (
                    <tr key={source.name}>
                      <th scope="row" className="py-2.5 pr-3 text-left font-semibold">
                        {collectionLabel(source.name)}
                        <span className="block text-xs font-normal text-muted-foreground">
                          {source.top_requirements.join(", ")}
                        </span>
                      </th>
                      {[
                        source.saved,
                        source.applied,
                        source.interviews,
                        source.required
                          ? tx`${source.required.met} de ${source.required.total}`
                          : "—",
                      ].map((value, index) => (
                        <td
                          key={index}
                          className="tabular px-2 py-2.5 text-right whitespace-nowrap"
                        >
                          {value}
                        </td>
                      ))}
                    </tr>
                  ))}
                </tbody>
              </table>
            </SideScroll>
          </SectionCard>
        </div>

        <SectionCard
          title={tx("Lacunas que se repetem")}
          description={tx("Requisitos pedidos com frequência e sem prova no seu Perfil.")}
        >
          {gaps.length ? (
            <ul className="grid gap-x-10 gap-y-6 sm:grid-cols-2 lg:grid-cols-3">
              {gaps.map((gap) => (
                <li key={gap.name} className="border-l-[3px] border-warning pl-4">
                  <h3 className="font-semibold">{gap.name}</h3>
                  <p className="text-sm text-muted-foreground">
                    {tx`${gap.count} [vaga|vagas]. Importância ${levelLabel(gap.severity).toLowerCase()}.`}
                  </p>
                  <p className="mt-1.5 text-sm">{gap.safe_action}</p>
                </li>
              ))}
            </ul>
          ) : (
            <p className="text-sm text-muted-foreground">{tx("Nenhuma lacuna se repete ainda.")}</p>
          )}
        </SectionCard>
      </div>
    </AppShell>
  );
}

function Key({ label, open }: { label: string; open?: boolean }) {
  return (
    <span className="inline-flex items-center gap-1.5">
      <span aria-hidden className={cn("h-3 w-5 rounded-[3px]", open ? "bar-open" : "bg-accent")} />
      {label}
    </span>
  );
}

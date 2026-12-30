import { useQuery } from "@tanstack/react-query";
import { Link, createFileRoute, useNavigate } from "@tanstack/react-router";
import { ArrowUpRight, Columns3 } from "lucide-react";
import type { ReactNode } from "react";

import { AppShell } from "@/components/app-shell";
import { EmptyState, ErrorState, LoadingState } from "@/components/states";
import { useApi } from "@/lib/api/hooks";
import { useApiMode } from "@/lib/api/mode";
import type { AdherenceReport, ComparedJob } from "@/lib/api/types";
import { formatDate, formatNumber } from "@/lib/i18n";
import { pageLocale, tx } from "@/lib/i18n/tx";
import { cn } from "@/lib/utils";

const MOST = 4;

interface CompareSearch {
  jobs?: string;
}

export const Route = createFileRoute("/compare")({
  // The choice lives in the address, so it can be reopened and shared between tabs.
  validateSearch: (search: Record<string, unknown>): CompareSearch => ({
    jobs: typeof search.jobs === "string" && search.jobs ? search.jobs : undefined,
  }),
  head: () => ({ meta: [{ title: tx("Comparar vagas — SotuHire") }] }),
  component: ComparePage,
});

function ComparePage() {
  const api = useApi();
  const { mode, baseUrl } = useApiMode();
  const navigate = useNavigate({ from: "/compare" });
  const chosen = (Route.useSearch().jobs ?? "").split(",").filter(Boolean).slice(0, MOST);
  const saved = useQuery({
    queryKey: ["application-lab-jobs", mode, baseUrl, ""],
    queryFn: () => api.applicationLabJobs(),
  });
  const comparison = useQuery({
    queryKey: ["job-comparison", mode, baseUrl, chosen],
    queryFn: () => api.compareJobs(chosen),
    enabled: chosen.length >= 2,
    placeholderData: (previous) => previous,
  });
  const choose = (id: string, on: boolean) => {
    const next = on ? [...chosen, id] : chosen.filter((item) => item !== id);
    void navigate({ search: { jobs: next.join(",") || undefined }, replace: true });
  };
  const jobs = saved.data?.items ?? [];

  return (
    <AppShell
      title={tx("Comparar vagas")}
      description={tx("Veja lado a lado o que cada anúncio pede e o que você já comprova.")}
    >
      <div className="mx-auto max-w-6xl space-y-8">
        {saved.isPending ? (
          <LoadingState label={tx("Carregando vagas salvas…")} />
        ) : saved.isError ? (
          <ErrorState error={saved.error} onRetry={() => void saved.refetch()} />
        ) : jobs.length < 2 ? (
          <EmptyState
            icon={<Columns3 aria-hidden className="h-5 w-5" />}
            title={tx("Salve ao menos duas vagas para comparar")}
            description={tx("Cole um anúncio em Vagas ou salve um resultado do Radar.")}
            action={
              <Link to="/job" className="text-sm font-semibold text-accent-strong underline">
                {tx("Adicionar vaga")}
              </Link>
            }
          />
        ) : (
          <fieldset>
            <legend className="text-sm font-semibold">
              {tx`Escolha de 2 a ${MOST} vagas`}{" "}
              <span aria-live="polite" className="font-normal text-muted-foreground">
                {tx`· ${chosen.length} escolhida(s)`}
              </span>
            </legend>
            <ul className="mt-3 flex flex-wrap gap-2">
              {jobs.map((job) => {
                const on = chosen.includes(job.job_snapshot_id);
                return (
                  <li key={job.job_snapshot_id}>
                    <label
                      className={cn(
                        "flex min-h-11 cursor-pointer items-center gap-2.5 rounded-lg border px-3 py-1.5 text-sm transition-colors has-focus-visible:ring-2 has-focus-visible:ring-ring",
                        on ? "border-accent bg-surface-accent" : "border-input bg-card",
                        !on && chosen.length >= MOST && "cursor-not-allowed opacity-55",
                      )}
                    >
                      <input
                        type="checkbox"
                        checked={on}
                        disabled={!on && chosen.length >= MOST}
                        onChange={(event) => choose(job.job_snapshot_id, event.target.checked)}
                        className="h-4 w-4 accent-(--accent)"
                      />
                      <span>
                        <span className="block font-medium leading-tight">{job.title}</span>
                        {job.organization && (
                          <span className="block text-xs text-muted-foreground">
                            {job.organization}
                          </span>
                        )}
                      </span>
                    </label>
                  </li>
                );
              })}
            </ul>
          </fieldset>
        )}

        {chosen.length >= 2 &&
          (comparison.isError ? (
            <ErrorState error={comparison.error} onRetry={() => void comparison.refetch()} />
          ) : comparison.data ? (
            <Comparison jobs={comparison.data.jobs} resume={comparison.data.resume_title} />
          ) : (
            <LoadingState label={tx("Comparando vagas…")} />
          ))}
      </div>
    </AppShell>
  );
}

const MODALITY: Record<string, string> = {
  remote: tx("Remoto"),
  hybrid: tx("Híbrido"),
  onsite: tx("Presencial"),
};

const money = (value: number) =>
  formatNumber(value, pageLocale, { style: "currency", currency: "BRL", maximumFractionDigits: 0 });

function salary(job: ComparedJob): string {
  const values = [...new Set([job.salary_min, job.salary_max].filter((value) => value !== null))];
  return values.map((value) => money(value)).join(" – ");
}

function Comparison({ jobs, resume }: { jobs: ComparedJob[]; resume: string }) {
  const rows: { label: string; hint?: string; cell: (job: ComparedJob) => ReactNode }[] = [
    {
      label: tx("Requisitos obrigatórios"),
      hint: tx("O que o seu currículo ou o seu Perfil confirmado já mostram."),
      cell: (job) => <Coverage adherence={job.adherence} importance="required" />,
    },
    {
      label: tx("Falta ou precisa de confirmação"),
      cell: (job) => <Missing adherence={job.adherence} />,
    },
    {
      label: tx("Desejáveis"),
      cell: (job) => <Coverage adherence={job.adherence} importance="preferred" />,
    },
    { label: tx("Local"), cell: (job) => <Stated value={job.location} /> },
    { label: tx("Modalidade"), cell: (job) => <Stated value={MODALITY[job.modality] ?? ""} /> },
    { label: tx("Contrato"), cell: (job) => <Stated value={job.contract} /> },
    { label: tx("Salário"), cell: (job) => <Stated value={salary(job)} /> },
    {
      label: tx("Salva em"),
      cell: (job) => (
        <>
          {formatDate(job.captured_at, pageLocale)}
          {job.source_domain && (
            <span className="block text-muted-foreground">{job.source_domain}</span>
          )}
        </>
      ),
    },
  ];
  return (
    <section className="space-y-3" data-testid="job-comparison">
      <p className="text-sm text-muted-foreground">
        {resume
          ? tx`Comparado com “${resume}” e com os fatos confirmados do Perfil. Não há nota nem ranking: a escolha é sua.`
          : tx(
              "Comparado só com os fatos confirmados do Perfil, porque ainda não há Currículo Mestre. Não há nota nem ranking: a escolha é sua.",
            )}
      </p>
      <div
        role="region"
        aria-label={tx("Comparação das vagas")}
        tabIndex={0}
        className="relative overflow-x-auto rounded-xl border bg-card shadow-[var(--shadow-soft)]"
      >
        <table className="w-full table-fixed border-collapse text-left text-sm">
          <colgroup>
            {jobs.map((job) => (
              <col key={job.job_snapshot_id} className="w-52" />
            ))}
          </colgroup>
          <thead>
            <tr>
              {jobs.map((job) => (
                <th key={job.job_snapshot_id} scope="col" className="p-4 align-top md:p-5">
                  <span className="block text-display text-lg leading-snug">{job.title}</span>
                  {job.organization && (
                    <span className="mt-0.5 block font-normal text-muted-foreground">
                      {job.organization}
                    </span>
                  )}
                </th>
              ))}
            </tr>
          </thead>
          {rows.map((row) => (
            <tbody key={row.label} className="border-t">
              <tr>
                <th
                  scope="rowgroup"
                  colSpan={jobs.length}
                  className="px-4 pt-3 text-xs font-medium text-muted-foreground md:px-5"
                >
                  <span className="sticky left-4">{row.label}</span>
                </th>
              </tr>
              <tr>
                {jobs.map((job) => (
                  <td key={job.job_snapshot_id} className="px-4 pb-4 pt-1 align-top md:px-5">
                    {row.cell(job)}
                  </td>
                ))}
              </tr>
            </tbody>
          ))}
          <tfoot className="border-t bg-surface-muted/60">
            <tr>
              {jobs.map((job) => (
                <td key={job.job_snapshot_id} className="p-4 align-top md:p-5">
                  <Link
                    to="/application-lab"
                    search={{ novo: true, job_snapshot_id: job.job_snapshot_id }}
                    className="inline-flex min-h-10 items-center rounded-lg bg-primary px-3.5 text-sm font-semibold text-primary-foreground hover:opacity-90"
                  >
                    {tx("Preparar candidatura")}
                    <span className="sr-only">: {job.title}</span>
                  </Link>
                  {/^https?:/.test(job.source_url) && (
                    <a
                      href={job.source_url}
                      target="_blank"
                      rel="noreferrer noopener"
                      className="mt-2 flex items-center gap-1 text-sm text-accent-strong underline-offset-4 hover:underline"
                    >
                      {tx("Ver anúncio")} <ArrowUpRight aria-hidden className="h-3.5 w-3.5" />
                    </a>
                  )}
                </td>
              ))}
            </tr>
          </tfoot>
        </table>
      </div>
    </section>
  );
}

function Stated({ value }: { value: string }) {
  return value ? (
    <span>{value}</span>
  ) : (
    <span className="text-muted-foreground">{tx("O anúncio não diz")}</span>
  );
}

function Coverage({
  adherence,
  importance,
}: {
  adherence: AdherenceReport;
  importance: "required" | "preferred";
}) {
  const items = adherence.items.filter((item) => item.importance === importance);
  const assessed = items.filter((item) => !["unknown", "not_applicable"].includes(item.status));
  if (!assessed.length)
    return (
      <span className="text-muted-foreground">
        {items.length ? tx("Só você pode confirmar") : tx("O anúncio não diz")}
      </span>
    );
  const shown = assessed.filter((item) => ["met", "in_profile"].includes(item.status)).length;
  return (
    <div>
      <p className="text-display text-xl tabular-nums">{tx`${shown} de ${assessed.length}`}</p>
      <div aria-hidden className="mt-1.5 flex max-w-40 gap-1">
        {assessed.map((item, index) => (
          <span
            key={item.requirement}
            className={cn("h-1.5 flex-1 rounded-full", index < shown ? "bg-accent" : "bg-border")}
          />
        ))}
      </div>
    </div>
  );
}

function Missing({ adherence }: { adherence: AdherenceReport }) {
  const open = adherence.items.filter(
    (item) =>
      item.importance === "required" && ["missing", "partial", "unknown"].includes(item.status),
  );
  if (!open.length) return <span className="text-muted-foreground">{tx("Nada em aberto")}</span>;
  return (
    <ul className="space-y-1.5">
      {open.map((item) => (
        <li key={item.requirement} className="border-l-2 border-warning pl-2.5 leading-snug">
          {item.requirement}
          {item.status !== "missing" && (
            <span className="block text-xs text-muted-foreground">
              {item.status === "partial" ? tx("Em parte") : tx("Confirme você")}
            </span>
          )}
        </li>
      ))}
    </ul>
  );
}

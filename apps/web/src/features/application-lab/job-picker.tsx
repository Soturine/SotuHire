import { useQuery } from "@tanstack/react-query";
import { Link } from "@tanstack/react-router";
import { useId } from "react";

import { useApi } from "@/lib/api/hooks";
import { useApiMode } from "@/lib/api/mode";
import type { ApplicationLabJob } from "@/lib/api/types";
import { tx } from "@/lib/i18n/tx";

const describe = (job: ApplicationLabJob) =>
  [job.organization, job.location, job.source_domain].filter(Boolean).join(" · ");

/** Chooses a saved vacancy by what a person recognizes; the snapshot id is a technical detail. */
export function JobPicker({
  value,
  onChange,
}: {
  value: string;
  onChange: (jobSnapshotId: string) => void;
}) {
  const id = useId();
  const api = useApi();
  const { mode, baseUrl } = useApiMode();
  const jobsQ = useQuery({
    queryKey: ["application-lab-jobs", mode, baseUrl, value],
    queryFn: () => api.applicationLabJobs(value),
    placeholderData: (previous) => previous,
  });
  const jobs = jobsQ.data?.items ?? [];
  const selected = jobs.find((job) => job.job_snapshot_id === value);

  if (jobsQ.isPending) {
    return (
      <p role="status" className="text-sm text-muted-foreground">
        {tx("Carregando vagas salvas…")}
      </p>
    );
  }
  if (jobsQ.isError) {
    return (
      <div role="alert" className="text-sm">
        <p>{tx("Não foi possível listar as vagas salvas.")}</p>
        <button
          type="button"
          onClick={() => jobsQ.refetch()}
          className="mt-2 text-xs font-semibold underline"
        >
          {tx("Tentar de novo")}
        </button>
      </div>
    );
  }
  if (!jobs.length) {
    return (
      <div className="text-sm">
        <p>{tx("Nenhuma vaga salva ainda.")}</p>
        <Link to="/job" className="mt-2 inline-block text-xs font-semibold underline">
          {tx("Analisar uma vaga")}
        </Link>
      </div>
    );
  }
  return (
    <div data-testid="lab-job">
      <label className="text-xs font-medium" htmlFor={id}>
        {tx("Vaga salva")}
      </label>
      <select
        id={id}
        value={selected ? value : ""}
        onChange={(event) => onChange(event.target.value)}
        className="mt-2 h-9 w-full rounded-md border bg-background px-2 text-sm"
      >
        <option value="" disabled>
          {tx("Escolha a vaga")}
        </option>
        {jobs.map((job) => (
          <option key={job.job_snapshot_id} value={job.job_snapshot_id}>
            {[job.title, job.organization].filter(Boolean).join(" — ")}
          </option>
        ))}
      </select>
      {selected ? (
        <>
          <p className="mt-3 text-sm font-medium">{selected.title}</p>
          <p className="text-xs text-muted-foreground">{describe(selected)}</p>
          <details className="mt-2 text-xs text-muted-foreground">
            <summary className="cursor-pointer">{tx("Detalhe técnico")}</summary>
            <code className="break-all">{selected.job_snapshot_id}</code>
          </details>
        </>
      ) : (
        value && (
          <p role="status" className="mt-2 text-xs text-warning-strong">
            {tx("A vaga do link não está nos dados locais. Escolha outra da lista.")}
          </p>
        )
      )}
    </div>
  );
}

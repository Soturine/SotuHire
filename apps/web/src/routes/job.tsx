import { createFileRoute, Link } from "@tanstack/react-router";
import { useMutation, useQueryClient } from "@tanstack/react-query";
import { Briefcase, Sparkles } from "lucide-react";
import { useState } from "react";
import { AppShell } from "@/components/app-shell";
import { AnalysisStateNote, ProviderBadge } from "@/components/provider-badge";
import { TextField } from "@/components/field";
import { SectionCard } from "@/components/section-card";
import { EmptyState, ErrorState, LoadingState } from "@/components/states";
import { Button } from "@/components/ui/button";
import { useApi } from "@/lib/api/hooks";
import type { JobPosting } from "@/lib/api/types";
import { showError, toast } from "@/lib/notify";
import { tx } from "@/lib/i18n/tx";
import { modalityLabel, seniorityLabel } from "@/lib/labels";

export const Route = createFileRoute("/job")({
  head: () => ({ meta: [{ title: tx("Vaga — SotuHire") }] }),
  component: JobPage,
});

const sample = tx(
  "Cargo: Desenvolvedor Backend Python\nEmpresa: Fictícia Delta\nModalidade: Remoto · Pleno\n\nResponsabilidades\n- Desenvolver e manter APIs REST\n- Escrever testes automatizados\n- Apoiar observabilidade e monitoramento\n\nRequisitos\nPython, FastAPI, SQL, Pytest, APIs REST\n\nDiferenciais\nDocker, Cloud (AWS/GCP), CI/CD\n",
);

function JobPage() {
  const api = useApi();
  const [text, setText] = useState("");
  const [url, setUrl] = useState("");
  const [read, setRead] = useState({ text: "", url: "" });

  const mut = useMutation({
    mutationFn: () => api.jobExtract(text, url || undefined),
    // What is saved is the text that was read, even if the field changes afterwards.
    onMutate: () => setRead({ text, url }),
    onError: (e: Error) => toast.error(e.message),
    onSuccess: () => toast.success(tx("Vaga extraída")),
  });

  const job = mut.data?.job;

  return (
    <AppShell
      title={tx("Vaga")}
      description={tx("Cole a descrição da vaga para extrair requisitos, keywords ATS e contexto.")}
      actions={
        <>
          <button
            onClick={() => {
              setText(sample);
              setUrl("https://example.invalid/jobs/backend");
              setTimeout(() => mut.mutate(), 50);
            }}
            className="inline-flex items-center gap-1.5 rounded-md border border-input bg-card px-3 py-1.5 text-xs font-medium hover:bg-muted"
          >
            {tx("Rodar demo")}
          </button>
          <button
            onClick={() => {
              setText("");
              setUrl("");
              mut.reset();
            }}
            className="inline-flex items-center gap-1.5 rounded-md border border-input bg-card px-3 py-1.5 text-xs font-medium hover:bg-muted"
          >
            {tx("Limpar")}
          </button>
        </>
      }
    >
      <div className="grid gap-6 lg:grid-cols-5">
        <SectionCard
          className="lg:col-span-3"
          title={tx("Descrição da vaga")}
          actions={
            <button
              onClick={() => {
                setText(sample);
                setUrl("https://example.invalid/jobs/backend");
              }}
              className="rounded-md border border-input bg-card px-2.5 py-1 text-xs font-medium hover:bg-muted"
            >
              {tx("Usar exemplo")}
            </button>
          }
        >
          <input
            type="url"
            value={url}
            onChange={(e) => setUrl(e.target.value)}
            placeholder={tx("https://… (opcional)")}
            className="mb-3 w-full rounded-md border border-input bg-card px-3 py-1.5 text-sm outline-none focus:border-accent/50 focus:ring-2 focus:ring-accent/20"
          />
          <textarea
            value={text}
            onChange={(e) => setText(e.target.value)}
            placeholder={tx("Cole a descrição da vaga…")}
            className="h-72 w-full resize-none rounded-lg border border-input bg-card p-3 text-sm leading-relaxed outline-none focus:border-accent/50 focus:ring-2 focus:ring-accent/20"
          />
          <div className="mt-3 flex items-center justify-between text-xs text-muted-foreground">
            <span>{tx`${text.length} [caractere|caracteres]`}</span>
            <button
              onClick={() => mut.mutate()}
              disabled={!text.trim() || mut.isPending}
              className="inline-flex items-center gap-1.5 rounded-md bg-primary px-3.5 py-1.5 text-sm font-medium text-primary-foreground hover:opacity-90 disabled:opacity-50"
            >
              <Sparkles className="h-3.5 w-3.5" />
              {mut.isPending ? tx("Extraindo…") : tx("Extrair vaga")}
            </button>
          </div>
        </SectionCard>

        <SectionCard
          className="lg:col-span-2"
          title={tx("Vaga estruturada")}
          actions={
            mut.data ? (
              <ProviderBadge
                provider={mut.data.provider_used}
                mode={mut.data.analysis_mode}
                fallback={mut.data.fallback_used}
              />
            ) : undefined
          }
        >
          {mut.isPending ? (
            <LoadingState />
          ) : mut.isError ? (
            <ErrorState error={mut.error} onRetry={() => mut.mutate()} />
          ) : !job ? (
            <EmptyState
              icon={<Briefcase className="h-5 w-5" />}
              title={tx("Sem vaga ainda")}
              description={tx("Cole uma descrição e clique em Extrair vaga.")}
            />
          ) : (
            <div className="space-y-4 text-sm">
              <div>
                <div className="text-display text-xl">{job.title}</div>
                <div className="text-xs text-muted-foreground">
                  {[
                    job.company,
                    job.location,
                    modalityLabel(job.modality),
                    seniorityLabel(job.seniority),
                  ]
                    .filter(Boolean)
                    .join(", ")}
                </div>
              </div>
              <SkillBlock title={tx("Obrigatórios")} items={job.required_skills} tone="primary" />
              <SkillBlock
                title={tx("Diferenciais")}
                items={job.preferred_skills ?? job.desired_skills ?? []}
                tone="muted"
              />
              {!!job.responsibilities?.length && (
                <div>
                  <div className="mb-1.5 text-xs font-medium text-muted-foreground">
                    {tx("Responsabilidades")}
                  </div>
                  <ul className="space-y-1 text-xs text-muted-foreground">
                    {job.responsibilities.map((r, i) => (
                      <li key={i}>• {r}</li>
                    ))}
                  </ul>
                </div>
              )}
              <SaveJob key={read.text} job={job} text={read.text} url={read.url} />
              <AnalysisStateNote
                provider={mut.data?.provider_used}
                mode={mut.data?.analysis_mode}
                fallback={mut.data?.fallback_used}
                model={mut.data?.model_used || mut.data?.model}
                trace={mut.data}
              />
            </div>
          )}
        </SectionCard>
      </div>
    </AppShell>
  );
}

/**
 * Until here nothing was stored. Title and company are what identifies the vacancy in every other
 * screen, so the person can correct them before saving.
 */
function SaveJob({ job, text, url }: { job: JobPosting; text: string; url: string }) {
  const api = useApi();
  const client = useQueryClient();
  const [title, setTitle] = useState(job.title);
  const [company, setCompany] = useState(job.company ?? "");
  const save = useMutation({
    mutationFn: () =>
      api.trackerCreate({
        title: title.trim(),
        company: company.trim(),
        source: url || undefined,
        status: "found",
        modality: job.modality,
        seniority: job.seniority,
        requirements: job.required_skills,
        job_text: text,
      }),
    onError: showError,
    onSuccess: () => {
      toast.success(tx("Vaga salva"));
      return client.invalidateQueries({
        predicate: ({ queryKey }) => /tracker|lab|metrics|funnel|reqs/.test(String(queryKey[0])),
      });
    },
  });
  if (save.data) {
    const snapshot = save.data.job.job_snapshot_id;
    return (
      <div className="border-t pt-4" role="status">
        <p className="font-semibold">{tx("Vaga salva. O que fazer agora?")}</p>
        <div className="mt-3 flex flex-wrap gap-2">
          <Button asChild size="sm">
            <Link
              to="/application-lab"
              search={{ novo: true, job_snapshot_id: snapshot || undefined }}
            >
              {tx("Preparar candidatura")}
            </Link>
          </Button>
          <Button asChild size="sm" variant="outline">
            <Link to="/compare" search={{ jobs: snapshot || undefined }}>
              {tx("Comparar com outra vaga")}
            </Link>
          </Button>
          <Button asChild size="sm" variant="outline">
            <Link to="/tracker">{tx("Ver em Candidaturas")}</Link>
          </Button>
        </div>
      </div>
    );
  }
  return (
    <form
      className="space-y-3 border-t pt-4"
      onSubmit={(event) => {
        event.preventDefault();
        if (title.trim()) save.mutate();
      }}
    >
      <p className="font-semibold">{tx("Salvar esta vaga")}</p>
      <TextField label={tx("Cargo")} value={title} onChange={setTitle} required />
      <TextField label={tx("Empresa")} value={company} onChange={setCompany} />
      <Button type="submit" size="sm" disabled={save.isPending || !title.trim()}>
        {save.isPending ? tx("Salvando…") : tx("Salvar vaga")}
      </Button>
    </form>
  );
}

function SkillBlock({
  title,
  items,
  tone,
}: {
  title: string;
  items: string[];
  tone: "primary" | "muted";
}) {
  if (!items.length) return null;
  return (
    <div>
      <div className="mb-1.5 text-xs font-medium text-muted-foreground">{title}</div>
      <div className="flex flex-wrap gap-1.5">
        {items.map((s) => (
          <span
            key={s}
            className={`rounded-md px-2 py-0.5 text-xs ${
              tone === "primary"
                ? "bg-accent/15 text-accent-strong ring-1 ring-accent/25"
                : "bg-muted text-muted-foreground"
            }`}
          >
            {s}
          </span>
        ))}
      </div>
    </div>
  );
}

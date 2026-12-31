import { useMutation } from "@tanstack/react-query";
import { Link } from "@tanstack/react-router";
import { Check, Download, Loader2, Pencil, RotateCcw, X } from "lucide-react";
import { useState } from "react";

import { SectionCard } from "@/components/section-card";
import { Button } from "@/components/ui/button";
import { downloadResumeExport } from "@/features/resume-studio/resume-download";
import { useApi } from "@/lib/api/hooks";
import type { ApplicationSuggestion, ResumeVariant } from "@/lib/api/types";
import { suggestionLabel } from "@/lib/codes";
import { tx } from "@/lib/i18n/tx";
import { showError } from "@/lib/notify";
import { cn } from "@/lib/utils";
import { answered } from "./stages";

type Decision = "accept" | "edit" | "reject" | "undo";

/** What to change in the resume for this vacancy, and the resume that comes out of it. */
export function ResumeForJob({
  suggestions,
  variant,
  pending,
  onReview,
  onCreate,
}: {
  suggestions: ApplicationSuggestion[];
  variant: ResumeVariant | null;
  pending: boolean;
  onReview: (item: ApplicationSuggestion, action: Decision, value?: string) => void;
  onCreate: () => void;
}) {
  const changes = suggestions.filter((item) => item.after);
  const advice = suggestions.filter((item) => !item.after);
  const accepted = changes.filter((item) => answered(item.status));
  const applied = variant?.change_set.length ?? 0;
  return (
    <div className="space-y-8">
      {changes.length > 0 && (
        <SectionCard
          title={tx("O que dá para mostrar melhor")}
          description={tx("Cada mudança só entra no currículo desta vaga se você aceitar.")}
        >
          <ul className="space-y-3">
            {changes.map((item) => (
              <Change key={item.suggestion_id} item={item} pending={pending} onReview={onReview} />
            ))}
          </ul>
        </SectionCard>
      )}

      {advice.length > 0 && (
        <SectionCard
          title={tx("O que a vaga pede e você ainda não mostra")}
          actions={
            <Button variant="outline" size="sm" asChild>
              <Link to="/profile">{tx("Abrir o Perfil")}</Link>
            </Button>
          }
        >
          <ul className="divide-y text-sm">
            {advice.map((item) => (
              <li key={item.suggestion_id} className="max-w-prose py-2.5 first:pt-0">
                {item.reason}
              </li>
            ))}
          </ul>
        </SectionCard>
      )}

      <section className="rounded-xl bg-surface-accent p-5 sm:p-6">
        <h2 className="text-display text-xl">
          {variant ? variant.title : tx("Criar o currículo desta vaga")}
        </h2>
        <p className="mt-1 max-w-prose text-sm text-muted-foreground">
          {variant
            ? applied
              ? tx`${applied} [mudança|mudanças] em relação ao Currículo Mestre, que continua igual.`
              : tx("Igual ao Currículo Mestre: nenhuma mudança foi aceita.")
            : accepted.length
              ? tx`Uma cópia do Currículo Mestre com ${accepted.length} [mudança|mudanças] [aceita|aceitas]. O mestre não muda.`
              : tx("Uma cópia do Currículo Mestre, sem mudanças. O mestre não muda.")}
        </p>
        {variant ? (
          <VariantActions
            variant={variant}
            outdated={accepted.length !== applied}
            pending={pending}
            onCreate={onCreate}
          />
        ) : (
          <Button className="mt-4" onClick={onCreate} disabled={pending}>
            {tx("Criar currículo")}
          </Button>
        )}
      </section>
    </div>
  );
}

function VariantActions({
  variant,
  outdated,
  pending,
  onCreate,
}: {
  variant: ResumeVariant;
  outdated: boolean;
  pending: boolean;
  onCreate: () => void;
}) {
  const api = useApi();
  const download = useMutation({
    mutationFn: (format: "pdf" | "docx") =>
      api.resumeStudioExport(variant.resume_variant_id, format, "classic", "A4"),
    onSuccess: downloadResumeExport,
    onError: showError,
  });
  return (
    <>
      {variant.change_set.length > 0 && (
        <ul className="mt-4 divide-y border-y text-sm">
          {variant.change_set.map((change) => (
            <li key={change.change_id} className="grid gap-x-4 py-2.5 sm:grid-cols-[9.5rem_1fr]">
              <span className="text-muted-foreground">{change.section}</span>
              <div className="min-w-0 whitespace-pre-line">
                {change.before && (
                  <p>
                    <span className="sr-only">{tx("Antes")} </span>
                    <del className="text-muted-foreground">{change.before}</del>
                  </p>
                )}
                <p>
                  <span className="sr-only">{tx("Depois")} </span>
                  <ins className="font-medium no-underline">{change.after}</ins>
                </p>
              </div>
            </li>
          ))}
        </ul>
      )}
      <div className="mt-4 flex flex-wrap gap-2">
        <Button onClick={() => download.mutate("pdf")} disabled={download.isPending}>
          {download.isPending ? <Loader2 aria-hidden className="animate-spin" /> : <Download />}
          {tx("Baixar PDF")}
        </Button>
        <Button
          variant="outline"
          onClick={() => download.mutate("docx")}
          disabled={download.isPending}
        >
          <Download aria-hidden /> {tx("Baixar DOCX")}
        </Button>
        <Button variant="outline" asChild>
          <Link to="/resume-studio" search={{ curriculo: variant.resume_variant_id }}>
            {tx("Editar no Estúdio")}
          </Link>
        </Button>
        {outdated && (
          <Button variant="ghost" onClick={onCreate} disabled={pending}>
            <RotateCcw aria-hidden /> {tx("Refazer com as decisões atuais")}
          </Button>
        )}
      </div>
      {outdated && (
        <p className="mt-2 text-sm text-muted-foreground">
          {tx("Refazer descarta o que você editou neste currículo no Estúdio.")}
        </p>
      )}
    </>
  );
}

const DECISION: Record<ApplicationSuggestion["status"], string> = {
  pending: tx("Pendente"),
  accepted: tx("Aceita"),
  edited: tx("Aceita com o seu texto"),
  rejected: tx("Rejeitada"),
};

function Change({
  item,
  pending,
  onReview,
}: {
  item: ApplicationSuggestion;
  pending: boolean;
  onReview: (item: ApplicationSuggestion, action: Decision, value?: string) => void;
}) {
  const [draft, setDraft] = useState<string | null>(null);
  const proven = item.evidence_used.length > 0;
  const shown = item.status === "edited" ? item.edited_value : item.after;
  return (
    <li className="rounded-xl border bg-card p-4" aria-label={item.reason}>
      <p className="text-sm">{item.reason}</p>
      <div className="mt-3 grid gap-x-4 gap-y-1 text-sm sm:grid-cols-[9.5rem_1fr]">
        <span className="text-muted-foreground">
          {item.section}
          <span className="block text-xs">{suggestionLabel(item.suggestion_type)}</span>
        </span>
        {draft === null ? (
          <div className="min-w-0 whitespace-pre-line">
            {item.before && <del className="block text-muted-foreground">{item.before}</del>}
            <ins className={cn("font-medium no-underline", !proven && "text-muted-foreground")}>
              {shown}
            </ins>
          </div>
        ) : (
          <textarea
            aria-label={tx("Sua versão")}
            value={draft}
            onChange={(event) => setDraft(event.target.value)}
            rows={3}
            className="w-full rounded-md border border-input bg-card p-2.5 text-sm"
          />
        )}
      </div>
      {!proven && (
        <p className="mt-3 text-sm text-warning-strong">
          {tx("Nada confirmado no seu Perfil sustenta este texto, então ele não pode ser aceito.")}
        </p>
      )}
      <div className="mt-3 flex flex-wrap items-center gap-2">
        {draft !== null ? (
          <>
            <Button
              size="sm"
              disabled={pending || !draft.trim()}
              onClick={() => {
                onReview(item, "edit", draft);
                setDraft(null);
              }}
            >
              <Check aria-hidden /> {tx("Aceitar o meu texto")}
            </Button>
            <Button size="sm" variant="ghost" onClick={() => setDraft(null)}>
              {tx("Cancelar")}
            </Button>
          </>
        ) : item.status === "pending" ? (
          <>
            <Button
              size="sm"
              disabled={pending || !proven}
              onClick={() => onReview(item, "accept")}
            >
              <Check aria-hidden /> {tx("Aceitar")}
            </Button>
            <Button
              size="sm"
              variant="outline"
              disabled={pending || !proven}
              onClick={() => setDraft(item.after)}
            >
              <Pencil aria-hidden /> {tx("Editar")}
            </Button>
            <Button
              size="sm"
              variant="outline"
              disabled={pending}
              onClick={() => onReview(item, "reject")}
            >
              <X aria-hidden /> {tx("Rejeitar")}
            </Button>
          </>
        ) : (
          <>
            <span
              className={cn(
                "text-sm font-medium",
                item.status === "rejected" ? "text-muted-foreground" : "text-success-strong",
              )}
            >
              {DECISION[item.status]}
            </span>
            <Button
              size="sm"
              variant="ghost"
              disabled={pending}
              onClick={() => onReview(item, "undo")}
            >
              <RotateCcw aria-hidden /> {tx("Desfazer decisão")}
            </Button>
          </>
        )}
      </div>
    </li>
  );
}

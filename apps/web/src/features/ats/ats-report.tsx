import {
  AlertTriangle,
  CheckCircle2,
  CircleDashed,
  CircleHelp,
  CircleSlash2,
  IdCard,
  XCircle,
} from "lucide-react";
import type { LucideIcon } from "lucide-react";
import { SectionCard } from "@/components/section-card";
import { readingSummary } from "@/features/document-ingestion/readability-report";
import type {
  AdherenceItem,
  AdherenceReport,
  AtsReport,
  DocumentReadability,
  StructureReport,
} from "@/lib/api/types";
import { cn } from "@/lib/utils";

const TONE_TEXT = {
  ok: "text-success-strong",
  attention: "text-warning-strong",
  problem: "text-destructive-strong",
  none: "text-muted-foreground",
} as const;

const STATUS: Record<AdherenceItem["status"], { label: string; icon: LucideIcon; cls: string }> = {
  met: { label: "No currículo", icon: CheckCircle2, cls: "text-success-strong" },
  in_profile: { label: "Só no Perfil", icon: IdCard, cls: "text-accent-strong" },
  partial: { label: "Em parte", icon: CircleDashed, cls: "text-warning-strong" },
  missing: { label: "Não encontrado", icon: XCircle, cls: "text-destructive-strong" },
  unknown: { label: "Confirme você", icon: CircleHelp, cls: "text-muted-foreground" },
  not_applicable: { label: "Não avaliado", icon: CircleSlash2, cls: "text-muted-foreground" },
};
const ORDER = Object.keys(STATUS);

/** Three questions, three answers. They are never blended into one number. */
export function AtsAnswers({
  report,
  readability,
}: {
  report: AtsReport;
  readability: DocumentReadability | null;
}) {
  const reading = readability ? readingSummary(readability) : null;
  const { structure, adherence } = report;
  const required = adherence?.required;
  return (
    <section
      aria-label="Resultado da análise"
      className="grid overflow-hidden rounded-xl border border-border bg-card shadow-[var(--shadow-soft)] md:grid-cols-3 md:divide-x"
    >
      <Answer
        question="O arquivo foi lido?"
        answer={reading?.text ?? "Sem arquivo"}
        tone={reading?.tone ?? "none"}
        detail={
          readability
            ? `${readability.words} palavras, ${readability.pages_with_text} de ${readability.pages_total} página(s)`
            : "Você colou o texto. Envie o arquivo para conferir a leitura."
        }
      />
      <Answer
        question="Está bem montado?"
        answer={structure ? `${structure.passed} de ${structure.total}` : "Não avaliado"}
        tone={!structure ? "none" : structure.passed === structure.total ? "ok" : "attention"}
        detail="verificações de estrutura sem ressalva"
      />
      <Answer
        question="Atende a esta vaga?"
        answer={required?.assessed ? `${required.met} de ${required.assessed}` : "Não avaliado"}
        tone={
          !required?.assessed ? "none" : required.met === required.assessed ? "ok" : "attention"
        }
        detail={
          required?.assessed
            ? "requisitos obrigatórios visíveis no currículo"
            : "O anúncio não traz requisito obrigatório que dê para comparar."
        }
      />
    </section>
  );
}

function Answer({
  question,
  answer,
  detail,
  tone,
}: {
  question: string;
  answer: string;
  detail: string;
  tone: keyof typeof TONE_TEXT;
}) {
  return (
    <div className="border-b p-5 last:border-b-0 md:border-b-0">
      <h2 className="text-sm font-medium text-muted-foreground">{question}</h2>
      <p className={cn("mt-2 text-display text-2xl leading-tight", TONE_TEXT[tone])}>{answer}</p>
      <p className="mt-1 text-sm text-muted-foreground">{detail}</p>
    </div>
  );
}

export function AdherenceSection({ adherence }: { adherence: AdherenceReport }) {
  const groups = [
    { key: "required", title: "Obrigatórios", count: adherence.required },
    { key: "preferred", title: "Desejáveis", count: adherence.preferred },
  ] as const;
  return (
    <SectionCard
      title="Requisitos da vaga"
      description={
        adherence.source === "requirements_section"
          ? "Lidos do próprio anúncio e comparados com as frases do seu currículo."
          : "O anúncio não separa os requisitos. Comparei os termos do texto inteiro; confira se fazem sentido."
      }
    >
      <div className="space-y-7">
        {groups.map(({ key, title, count }) => {
          const items = adherence.items
            .filter((item) => item.importance === key)
            .sort((a, b) => ORDER.indexOf(a.status) - ORDER.indexOf(b.status));
          if (items.length === 0) return null;
          return (
            <section key={key} aria-labelledby={`adherence-${key}`}>
              <h3 id={`adherence-${key}`} className="text-sm font-semibold">
                {title}{" "}
                <span className="font-normal text-muted-foreground">
                  · {count.met} de {count.assessed} no currículo
                  {count.not_assessed > 0 && ` · ${count.not_assessed} fora da conta`}
                </span>
              </h3>
              <ul className="mt-2 divide-y">
                {items.map((item) => (
                  <AdherenceRow key={item.requirement} item={item} />
                ))}
              </ul>
            </section>
          );
        })}
      </div>
    </SectionCard>
  );
}

function AdherenceRow({ item }: { item: AdherenceItem }) {
  const status = STATUS[item.status];
  const Icon = status.icon;
  return (
    <li className="grid gap-x-4 gap-y-1 py-3 sm:grid-cols-[9.5rem_1fr]">
      <span className={cn("inline-flex items-center gap-1.5 text-sm font-medium", status.cls)}>
        <Icon aria-hidden className="h-4 w-4 shrink-0" />
        {status.label}
      </span>
      <div className="min-w-0 space-y-1 text-sm">
        <p className="font-medium">{item.requirement}</p>
        {item.evidence && (
          <p className="border-l-2 border-accent/40 pl-3 text-muted-foreground">{item.evidence}</p>
        )}
        {item.note && <p className="text-muted-foreground">{item.note}</p>}
      </div>
    </li>
  );
}

export function StructureSection({ structure }: { structure: StructureReport }) {
  const checks = [...structure.checks].sort(
    (a, b) => Number(a.status === "ok") - Number(b.status === "ok"),
  );
  return (
    <SectionCard
      title="Estrutura do currículo"
      description="Nome, foto, idade, estado civil e intervalos na carreira não entram na avaliação."
    >
      <ul className="divide-y">
        {checks.map((check) => {
          const passed = check.status === "ok";
          const Icon = passed ? CheckCircle2 : AlertTriangle;
          return (
            <li key={check.code} className="flex gap-3 py-3 text-sm first:pt-0 last:pb-0">
              <Icon
                aria-hidden
                className={cn("mt-0.5 h-4 w-4 shrink-0", TONE_TEXT[check.status])}
              />
              <div>
                <p>
                  <span className="sr-only">{passed ? "Sem ressalva: " : "Rever: "}</span>
                  {check.message}
                </p>
                {check.action && <p className="mt-0.5 text-muted-foreground">{check.action}</p>}
              </div>
            </li>
          );
        })}
      </ul>
    </SectionCard>
  );
}

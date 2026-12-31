import {
  AlertTriangle,
  CheckCircle2,
  CircleDashed,
  CircleHelp,
  CircleSlash2,
  Equal,
  IdCard,
  SearchX,
  XCircle,
} from "lucide-react";
import type { LucideIcon } from "lucide-react";
import { SectionCard } from "@/components/section-card";
import { Button } from "@/components/ui/button";
import { readingSummary } from "@/features/document-ingestion/readability-report";
import type {
  AdherenceItem,
  AdherenceReport,
  AtsReport,
  DocumentReadability,
  StructureReport,
} from "@/lib/api/types";
import { providerName } from "@/lib/api/provider-name";
import { cn } from "@/lib/utils";
import { tx } from "@/lib/i18n/tx";

const TONE_TEXT = {
  ok: "text-success-strong",
  attention: "text-warning-strong",
  problem: "text-destructive-strong",
  none: "text-muted-foreground",
} as const;

const STATUS: Record<AdherenceItem["status"], { label: string; icon: LucideIcon; cls: string }> = {
  met: { label: tx("No currículo"), icon: CheckCircle2, cls: "text-success-strong" },
  in_profile: { label: tx("Só no Perfil"), icon: IdCard, cls: "text-accent-strong" },
  similar: { label: tx("Parece atender"), icon: Equal, cls: "text-accent-strong" },
  partial: { label: tx("Em parte"), icon: CircleDashed, cls: "text-warning-strong" },
  missing: { label: tx("Não encontrado"), icon: SearchX, cls: "text-destructive-strong" },
  unknown: { label: tx("Confirme você"), icon: CircleHelp, cls: "text-muted-foreground" },
  not_applicable: { label: tx("Não avaliado"), icon: CircleSlash2, cls: "text-muted-foreground" },
};
const DENIED = { label: tx("O currículo diz que não"), icon: XCircle, cls: STATUS.missing.cls };
const ORDER = Object.keys(STATUS);

/** Three questions, three answers. They are never blended into one number. */
export function AtsAnswers({
  report,
  readability,
  unreadNote = tx("Você colou o texto. Envie o arquivo para conferir a leitura."),
}: {
  report: AtsReport;
  readability: DocumentReadability | null;
  /** Why there is no file to report on. */
  unreadNote?: string;
}) {
  const reading = readability ? readingSummary(readability) : null;
  const { structure, adherence } = report;
  const required = adherence?.required;
  return (
    <section
      aria-label={tx("Resultado da análise")}
      className="grid overflow-hidden rounded-xl border border-border bg-card md:grid-cols-3 md:divide-x"
    >
      <Answer
        question={tx("O arquivo foi lido?")}
        answer={reading?.text ?? tx("Sem arquivo")}
        tone={reading?.tone ?? "none"}
        detail={
          readability
            ? tx`${readability.words} [palavra|palavras], ${readability.pages_with_text} de ${readability.pages_total} [página|páginas]`
            : unreadNote
        }
      />
      <Answer
        question={tx("Está bem montado?")}
        answer={structure ? tx`${structure.passed} de ${structure.total}` : tx("Não avaliado")}
        tone={!structure ? "none" : structure.passed === structure.total ? "ok" : "attention"}
        detail={tx("verificações de estrutura sem ressalva")}
      />
      <Answer
        question={tx("Atende a esta vaga?")}
        answer={
          required?.assessed ? tx`${required.met} de ${required.assessed}` : tx("Não avaliado")
        }
        tone={
          !required?.assessed ? "none" : required.met === required.assessed ? "ok" : "attention"
        }
        detail={
          required?.assessed
            ? required.similar
              ? tx`requisitos obrigatórios visíveis no currículo. Mais ${required.similar} para você confirmar.`
              : tx("requisitos obrigatórios visíveis no currículo")
            : tx("O anúncio não traz requisito obrigatório que dê para comparar.")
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

export function AdherenceSection({
  adherence,
  onSame,
  pending = false,
}: {
  adherence: AdherenceReport;
  /** The person says that the line does answer the requirement. */
  onSame?: (item: AdherenceItem) => void;
  pending?: boolean;
}) {
  const { meaning } = adherence;
  const onlyNotFound = adherence.items.some((item) => item.status === "missing" && !item.denied);
  const groups = [
    { key: "required", title: tx("Obrigatórios"), count: adherence.required },
    { key: "preferred", title: tx("Desejáveis"), count: adherence.preferred },
  ] as const;
  return (
    <SectionCard
      title={tx("Requisitos da vaga")}
      description={
        adherence.source === "requirements_section"
          ? tx("Lidos do próprio anúncio e comparados com as frases do seu currículo.")
          : tx(
              "O anúncio não separa os requisitos. Comparei os termos do texto inteiro; confira se fazem sentido.",
            )
      }
    >
      <div className="space-y-7">
        {meaning && (
          <div className="max-w-prose space-y-1 text-sm" data-testid="meaning-use">
            {meaning.answered > 0 && (
              <p>
                {tx`${providerName(meaning.provider)} releu ${meaning.answered} [requisito|requisitos] e só apontou linhas do seu currículo. Quem decide se é a mesma coisa é você.`}
              </p>
            )}
            {meaning.note && <p className="text-warning-strong">{meaning.note}</p>}
          </div>
        )}
        {onlyNotFound && (
          <p className="max-w-prose text-sm text-muted-foreground">
            {tx(
              "“Não encontrado” fala do currículo, não de você: a experiência pode estar escrita de outro jeito.",
            )}
          </p>
        )}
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
                  {tx`· ${count.met} de ${count.assessed} no currículo`}
                  {count.not_assessed > 0 && tx` · ${count.not_assessed} fora da conta`}
                </span>
              </h3>
              <ul className="mt-2 divide-y">
                {items.map((item) => (
                  <AdherenceRow
                    key={item.requirement}
                    item={item}
                    onSame={onSame}
                    pending={pending}
                  />
                ))}
              </ul>
            </section>
          );
        })}
      </div>
    </SectionCard>
  );
}

function AdherenceRow({
  item,
  onSame,
  pending,
}: {
  item: AdherenceItem;
  onSame: ((item: AdherenceItem) => void) | undefined;
  pending: boolean;
}) {
  const status = item.denied ? DENIED : STATUS[item.status];
  const Icon = status.icon;
  return (
    <li className="grid gap-x-4 gap-y-1 py-3 sm:grid-cols-[9.5rem_1fr]">
      <span className={cn("inline-flex items-center gap-1.5 text-sm font-medium", status.cls)}>
        <Icon aria-hidden className="h-4 w-4 shrink-0" />
        {status.label}
      </span>
      <div className="min-w-0 space-y-1 text-sm">
        <p className="font-medium">{item.requirement}</p>
        {item.evidence && item.evidence.toLowerCase() !== item.requirement.toLowerCase() && (
          <p className="border-l-2 border-accent/40 pl-3 text-muted-foreground">{item.evidence}</p>
        )}
        {item.note && <p className="text-muted-foreground">{item.note}</p>}
        {item.status === "similar" && onSame && (
          <Button
            size="sm"
            variant="outline"
            disabled={pending}
            onClick={() => onSame(item)}
            aria-label={tx`É a mesma coisa: guardar ${item.requirement} no Perfil`}
          >
            {tx("É a mesma coisa: guardar no Perfil")}
          </Button>
        )}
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
      title={tx("Estrutura do currículo")}
      description={tx(
        "Nome, foto, idade, estado civil e intervalos na carreira não entram na avaliação.",
      )}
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
                  <span className="sr-only">{passed ? tx("Sem ressalva: ") : tx("Rever: ")}</span>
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

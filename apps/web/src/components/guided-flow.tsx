import { Link } from "@tanstack/react-router";
import { Briefcase, FileText, Github, Kanban, Save, ScanSearch, Target, Wand2 } from "lucide-react";
import type { ComponentType } from "react";
import { cn } from "@/lib/utils";
import { tx } from "@/lib/i18n/tx";

type GuidedStep = {
  n: number;
  to: string;
  label: string;
  desc: string;
  icon: ComponentType<{ className?: string }>;
};

const steps: GuidedStep[] = [
  {
    n: 1,
    to: "/resume",
    label: tx("Adicionar currículo"),
    desc: tx("Extraia o perfil de um texto fictício ou real local."),
    icon: FileText,
  },
  {
    n: 2,
    to: "/job",
    label: tx("Adicionar vaga"),
    desc: tx("Estruture requisitos, senioridade e keywords ATS."),
    icon: Briefcase,
  },
  {
    n: 3,
    to: "/match",
    label: tx("Rodar compatibilidade"),
    desc: tx("Compare evidências, aderência, confiança e risco."),
    icon: Target,
  },
  {
    n: 4,
    to: "/ats",
    label: tx("Melhorar ATS"),
    desc: tx("Veja keywords presentes, adicionáveis e sem evidência."),
    icon: ScanSearch,
  },
  {
    n: 5,
    to: "/tailor",
    label: tx("Ajustar currículo"),
    desc: tx("Gere bullets seguros sem inventar experiência."),
    icon: Wand2,
  },
  {
    n: 6,
    to: "/github",
    label: tx("Analisar GitHub/portfolio"),
    desc: tx("Use repositórios públicos como evidência técnica."),
    icon: Github,
  },
  {
    n: 7,
    to: "/tracker",
    label: tx("Salvar candidatura"),
    desc: tx("Registre origem, scores, notas e última análise."),
    icon: Save,
  },
  {
    n: 8,
    to: "/tracker",
    label: tx("Acompanhar no Kanban"),
    desc: tx("Mova cada vaga entre etapas até resposta final."),
    icon: Kanban,
  },
];

export function GuidedFlow({ compact = false }: { compact?: boolean }) {
  return (
    <ol
      data-testid="guided-flow"
      className={cn("grid gap-3", compact ? "sm:grid-cols-2 xl:grid-cols-4" : "lg:grid-cols-4")}
    >
      {steps.map((step) => {
        const Icon = step.icon;
        return (
          <li key={`${step.n}-${step.label}`}>
            <Link
              to={step.to}
              className="group flex h-full min-h-[132px] flex-col rounded-lg border border-border bg-card p-3 transition-all hover:border-accent/40 hover:bg-accent/5 hover:shadow-[var(--shadow-soft)]"
            >
              <div className="flex items-start justify-between gap-3">
                <span className="grid h-8 w-8 shrink-0 place-items-center rounded-md bg-muted text-xs font-bold text-muted-foreground group-hover:bg-accent group-hover:text-accent-foreground">
                  {step.n}
                </span>
              </div>
              <div className="mt-4 flex items-center gap-2">
                <Icon className="h-4 w-4 text-muted-foreground group-hover:text-accent-strong" />
                <span className="text-sm font-semibold">{step.label}</span>
              </div>
              <p className="mt-1.5 text-xs leading-relaxed text-muted-foreground">{step.desc}</p>
            </Link>
          </li>
        );
      })}
    </ol>
  );
}

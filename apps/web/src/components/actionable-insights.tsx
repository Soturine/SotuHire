import { ArrowRight, CheckCircle2, Clipboard, Lightbulb, Save, ShieldAlert } from "lucide-react";
import { Link } from "@tanstack/react-router";
import { toast } from "@/lib/notify";
import { SectionCard } from "@/components/section-card";
import { cn } from "@/lib/utils";
import { tx } from "@/lib/i18n/tx";

type InsightAction = {
  label: string;
  to?: string;
  onClick?: () => void;
  icon?: "send" | "save";
};

export function ActionableInsights({
  title = tx("Assistente de ação"),
  strengths,
  gaps,
  suggestions,
  risks,
  nextActions,
  doNotAdd,
  why,
  evidence,
  improveFirst,
  actions = [],
}: {
  title?: string;
  strengths?: string[];
  gaps?: string[];
  suggestions?: string[];
  risks?: string[];
  nextActions?: string[];
  doNotAdd?: string[];
  why?: string[];
  evidence?: string[];
  improveFirst?: string[];
  actions?: InsightAction[];
}) {
  const groups = [
    {
      title: tx("Por que essa recomendação apareceu?"),
      items: why ?? [],
      tone: "default" as const,
    },
    { title: tx("Evidências usadas"), items: evidence ?? [], tone: "success" as const },
    { title: tx("Pontos fortes"), items: strengths ?? [], tone: "success" as const },
    { title: tx("Lacunas"), items: gaps ?? [], tone: "warning" as const },
    { title: tx("O que melhorar primeiro"), items: improveFirst ?? [], tone: "accent" as const },
    { title: tx("Sugestões práticas"), items: suggestions ?? [], tone: "accent" as const },
    { title: tx("Riscos"), items: risks ?? [], tone: "destructive" as const },
    { title: tx("Próximas ações"), items: nextActions ?? [], tone: "default" as const },
    {
      title: tx("Não adicionar se não for verdade"),
      items: doNotAdd ?? [],
      tone: "integrity" as const,
    },
  ].filter((group) => group.items.length > 0);

  if (!groups.length) return null;

  const copyText = groups
    .map((group) => `${group.title}\n${group.items.map((item) => `- ${item}`).join("\n")}`)
    .join("\n\n");

  async function copy() {
    try {
      await navigator.clipboard.writeText(copyText);
      toast.success(tx("Sugestões copiadas."));
    } catch {
      toast.error(tx("Não foi possível copiar automaticamente."));
    }
  }

  async function copySuggestions() {
    const text = (suggestions ?? nextActions ?? []).map((item) => `- ${item}`).join("\n");
    try {
      await navigator.clipboard.writeText(text || copyText);
      toast.success(tx("Sugestões copiadas."));
    } catch {
      toast.error(tx("Não foi possível copiar automaticamente."));
    }
  }

  return (
    <SectionCard
      title={title}
      description={tx(
        "Organizado para agir sem fabricar experiência, certificação, métrica ou habilidade.",
      )}
      actions={
        <div className="flex flex-wrap gap-2">
          <button
            type="button"
            onClick={copySuggestions}
            className="inline-flex items-center gap-1.5 rounded-md border border-input bg-background px-2.5 py-1 text-[11px] font-medium hover:bg-muted"
          >
            <Clipboard className="h-3.5 w-3.5" />
            {tx("Copiar sugestões")}
          </button>
          <button
            type="button"
            onClick={copy}
            className="inline-flex items-center gap-1.5 rounded-md border border-input bg-background px-2.5 py-1 text-[11px] font-medium hover:bg-muted"
          >
            <Clipboard className="h-3.5 w-3.5" />
            {tx("Copiar plano de ação")}
          </button>
        </div>
      }
    >
      <div className="grid gap-3 lg:grid-cols-2">
        {groups.map((group) => (
          <InsightGroup
            key={group.title}
            title={group.title}
            items={group.items}
            tone={group.tone}
          />
        ))}
      </div>
      {actions.length > 0 && (
        <div className="mt-4 flex flex-wrap gap-2">
          {actions.map((action) =>
            action.to ? (
              <Link
                key={action.label}
                to={action.to}
                className="inline-flex items-center gap-1.5 rounded-md border border-input bg-background px-3 py-1.5 text-xs font-medium hover:bg-muted"
              >
                {action.icon === "save" ? (
                  <Save className="h-3.5 w-3.5" />
                ) : (
                  <ArrowRight className="h-3.5 w-3.5" />
                )}
                {action.label}
              </Link>
            ) : (
              <button
                key={action.label}
                type="button"
                onClick={action.onClick}
                className="inline-flex items-center gap-1.5 rounded-md border border-input bg-background px-3 py-1.5 text-xs font-medium hover:bg-muted"
              >
                {action.icon === "save" ? (
                  <Save className="h-3.5 w-3.5" />
                ) : (
                  <ArrowRight className="h-3.5 w-3.5" />
                )}
                {action.label}
              </button>
            ),
          )}
        </div>
      )}
    </SectionCard>
  );
}

function InsightGroup({
  title,
  items,
  tone,
}: {
  title: string;
  items: string[];
  tone: "success" | "warning" | "accent" | "destructive" | "default" | "integrity";
}) {
  const cfg = {
    success: {
      icon: CheckCircle2,
      cls: "border-success/30 bg-success/5",
      iconCls: "text-success-strong",
    },
    warning: {
      icon: Lightbulb,
      cls: "border-warning/30 bg-warning/5",
      iconCls: "text-warning-strong",
    },
    accent: { icon: Lightbulb, cls: "border-accent/30 bg-accent/5", iconCls: "text-accent-strong" },
    destructive: {
      icon: ShieldAlert,
      cls: "border-destructive/30 bg-destructive/5",
      iconCls: "text-destructive-strong",
    },
    default: {
      icon: ArrowRight,
      cls: "border-border bg-muted/30",
      iconCls: "text-muted-foreground",
    },
    integrity: {
      icon: ShieldAlert,
      cls: "border-warning/30 bg-warning/5",
      iconCls: "text-warning-strong",
    },
  }[tone];
  const Icon = cfg.icon;
  return (
    <div className={cn("rounded-lg border p-3", cfg.cls)}>
      <div className="mb-2 flex items-center gap-2 text-xs font-semibold uppercase tracking-wider">
        <Icon className={cn("h-3.5 w-3.5", cfg.iconCls)} />
        {title}
      </div>
      <ul className="space-y-1.5 text-sm">
        {items.map((item, index) => (
          <li key={`${title}-${index}`} className="leading-relaxed text-muted-foreground">
            {item}
          </li>
        ))}
      </ul>
    </div>
  );
}

import type { LucideIcon } from "lucide-react";
import { cn } from "@/lib/utils";
import type { ReactNode } from "react";

/** One figure and what it counts, beside a margin mark that carries the tone. */
export function StatCard({
  label,
  value,
  hint,
  icon: Icon,
  tone = "default",
  trend,
}: {
  label: string;
  value: ReactNode;
  hint?: ReactNode;
  icon?: LucideIcon;
  tone?: "default" | "accent" | "warning" | "destructive";
  trend?: ReactNode;
}) {
  const [mark, text] = {
    default: ["border-rule", "text-foreground"],
    accent: ["border-accent", "text-foreground"],
    warning: ["border-warning", "text-foreground"],
    destructive: ["border-destructive", "text-destructive-strong"],
  }[tone];
  return (
    <div className={cn("border-l-[3px] py-1 pl-4", mark)}>
      <p className={cn("text-metric text-3xl", text)}>{value}</p>
      <p className="mt-1.5 flex items-center gap-1.5 text-sm text-muted-foreground">
        {Icon && <Icon aria-hidden className="h-4 w-4 shrink-0" />}
        {label}
      </p>
      {(hint || trend) && (
        <p className="mt-0.5 flex flex-wrap gap-x-2 text-xs text-muted-foreground">
          {hint && <span>{hint}</span>}
          {trend && <span>{trend}</span>}
        </p>
      )}
    </div>
  );
}

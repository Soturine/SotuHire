import { cn } from "@/lib/utils";

/** A calculated score from 0 to 100: the figure, what it measures, and how far it goes. */
export function ScoreMeter({
  value,
  label,
  tone = "accent",
}: {
  value: number;
  label: string;
  tone?: "accent" | "warning";
}) {
  const clamped = Math.max(0, Math.min(100, Math.round(value)));
  return (
    <div>
      <p className="text-metric text-3xl">{clamped}</p>
      <div
        role="meter"
        aria-label={label}
        aria-valuenow={clamped}
        aria-valuemin={0}
        aria-valuemax={100}
        className="mt-2 h-1.5 overflow-hidden rounded-full bg-muted"
      >
        <div
          className={cn("h-full rounded-full", tone === "warning" ? "bg-warning" : "bg-accent")}
          style={{ width: `${clamped}%` }}
        />
      </div>
      <p className="mt-1.5 text-sm text-muted-foreground">{label}</p>
    </div>
  );
}

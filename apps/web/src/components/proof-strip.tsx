import { tx } from "@/lib/i18n/tx";
import { cn } from "@/lib/utils";

const MOST_MARKS = 48;

/**
 * One mark per fact or requirement, the same drawing on every screen: full and solid when proven,
 * half and hatched when the person still has to confirm it, a dot on the line when it is missing.
 * The shape says it too, so color is never the only cue. The counts are read out as one image.
 */
export function ProofStrip({
  proven,
  pending = 0,
  missing = 0,
  label,
  size = "md",
  className,
}: {
  proven: number;
  pending?: number;
  missing?: number;
  /** What is being counted, such as "Fatos do Perfil". */
  label: string;
  size?: "sm" | "md" | "lg";
  className?: string;
}) {
  const total = proven + pending + missing;
  // Past the limit one mark stands for several facts; a part that exists never disappears.
  const scale = total > MOST_MARKS ? MOST_MARKS / total : 1;
  const marks = (["proven", "pending", "missing"] as const).flatMap((kind) => {
    const count = { proven, pending, missing }[kind];
    return Array<typeof kind>(count ? Math.max(1, Math.round(count * scale)) : 0).fill(kind);
  });
  const said = [
    tx`${proven} de ${total} com prova`,
    pending ? tx`${pending} para confirmar` : "",
    missing ? tx`${missing} sem prova` : "",
  ].filter(Boolean);
  return (
    <div
      role="img"
      aria-label={total ? `${label}: ${said.join(", ")}` : tx`${label}: nada para mostrar ainda`}
      className={cn("proof-strip", `proof-strip-${size}`, className)}
    >
      {marks.length ? (
        marks.map((kind, index) => (
          <span
            key={index}
            data-kind={kind}
            style={{ animationDelay: `${Math.min(index * 14, 420)}ms` }}
          />
        ))
      ) : (
        <span data-kind="missing" />
      )}
    </div>
  );
}

/** The key to the marks, once per screen that uses them. */
export function ProofLegend({ className }: { className?: string }) {
  return (
    <ul className={cn("flex flex-wrap gap-x-5 gap-y-1 text-xs text-muted-foreground", className)}>
      {(
        [
          ["proven", tx("Com prova")],
          ["pending", tx("Falta confirmar")],
          ["missing", tx("Sem prova")],
        ] as const
      ).map(([kind, text]) => (
        <li key={kind} className="flex items-center gap-1.5">
          <span aria-hidden className="proof-strip proof-strip-sm w-2.5">
            <span data-kind={kind} />
          </span>
          {text}
        </li>
      ))}
    </ul>
  );
}

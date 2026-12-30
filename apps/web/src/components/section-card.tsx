import { cn } from "@/lib/utils";
import type { ReactNode } from "react";

/**
 * A part of the sheet: a heading and its content, set apart by space and not by a box. Boxes are kept
 * for things that open, move or are typed into.
 */
export function SectionCard({
  title,
  description,
  actions,
  children,
  className,
  padded = true,
  id,
}: {
  title?: ReactNode;
  description?: ReactNode;
  actions?: ReactNode;
  children: ReactNode;
  className?: string;
  padded?: boolean;
  id?: string;
}) {
  return (
    <section id={id} className={cn("min-w-0 scroll-mt-20 py-2", className)}>
      {(title || actions) && (
        <header className="flex flex-wrap items-start justify-between gap-x-4 gap-y-2">
          <div className="min-w-0 flex-1 basis-56">
            {title && <h2 className="text-display text-xl leading-snug">{title}</h2>}
            {description && (
              <p className="mt-0.5 max-w-prose text-sm text-muted-foreground">{description}</p>
            )}
          </div>
          {actions && <div className="max-w-full shrink-0">{actions}</div>}
        </header>
      )}
      <div className={cn((title || actions) && "mt-4", padded && "pb-1")}>{children}</div>
    </section>
  );
}

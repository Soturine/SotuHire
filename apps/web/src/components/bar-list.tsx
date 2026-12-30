import type { ReactNode } from "react";

import { cn } from "@/lib/utils";

export interface BarRow {
  key: string;
  label: string;
  value: number;
  /** What to print at the end of the bar; the value itself when absent. */
  text?: ReactNode;
  /** Hatched instead of solid: the same mark the proof strip uses for what is not proven. */
  open?: boolean;
}

/** Values compared by length: name, bar and figure on one line, so nothing has to be hovered. */
export function BarList({ rows, max }: { rows: BarRow[]; max?: number }) {
  const top = max ?? Math.max(1, ...rows.map((row) => row.value));
  return (
    <ul className="grid grid-cols-[minmax(5rem,auto)_1fr_auto] items-center gap-x-3 gap-y-2.5 text-sm">
      {rows.map((row) => (
        <li key={row.key} className="col-span-3 grid grid-cols-subgrid items-center">
          <span className="max-w-44 truncate" title={row.label}>
            {row.label}
          </span>
          <span aria-hidden className="h-4 border-l border-rule">
            <span
              className={cn("block h-full rounded-r-[4px]", row.open ? "bar-open" : "bg-accent")}
              style={{ width: `${Math.max(row.value ? 1 : 0, (row.value / top) * 100)}%` }}
            />
          </span>
          <span className="tabular text-right font-semibold">{row.text ?? row.value}</span>
        </li>
      ))}
    </ul>
  );
}

/** A count per period, oldest first. Every column is named and valued. */
export function ColumnRow({ rows }: { rows: { key: string; label: string; value: number }[] }) {
  const top = Math.max(1, ...rows.map((row) => row.value));
  return (
    <ol className="flex h-48 items-stretch gap-1.5 text-center text-xs">
      {rows.map((row) => (
        <li key={row.key} className="flex min-w-0 flex-1 flex-col justify-end">
          <span className="tabular text-sm font-semibold">{row.value}</span>
          <span
            aria-hidden
            className="mx-auto mt-1 w-full max-w-10 rounded-t-[4px] bg-accent"
            style={{ height: `${(row.value / top) * 68}%` }}
          />
          <span className="border-t border-rule pt-1.5 text-muted-foreground">{row.label}</span>
        </li>
      ))}
    </ol>
  );
}

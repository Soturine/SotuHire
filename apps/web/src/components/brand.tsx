import { cn } from "@/lib/utils";

/**
 * SotuHire mark: the proof strip in miniature. A missing point, one to confirm and one proven, read
 * from left to right as a climb. Decorative; the wordmark next to it carries the name.
 * The same drawing is public/favicon.svg.
 */
export function BrandMark({ className }: { className?: string }) {
  return (
    <svg
      viewBox="0 0 32 32"
      aria-hidden="true"
      focusable="false"
      className={cn("h-8 w-8 shrink-0", className)}
    >
      <rect width="32" height="32" rx="7" fill="#0e4f5c" />
      <rect x="7" y="21.5" width="4.5" height="3.5" rx="1" fill="#ffffff" />
      <rect x="13.75" y="15" width="4.5" height="10" rx="1" fill="#f2b84b" />
      <rect x="20.5" y="7" width="4.5" height="18" rx="1" fill="#ffffff" />
    </svg>
  );
}

export function BrandWordmark({ tagline }: { tagline?: string }) {
  return (
    <span className="flex items-center gap-2.5">
      <BrandMark />
      <span className="flex flex-col leading-none">
        <span className="text-display text-[19px] tracking-tight">SotuHire</span>
        {tagline ? <span className="mt-1 text-xs text-muted-foreground">{tagline}</span> : null}
      </span>
    </span>
  );
}

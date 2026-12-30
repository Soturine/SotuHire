import { clsx, type ClassValue } from "clsx";
import { extendTailwindMerge } from "tailwind-merge";

/** Our own text styles are not colors: without this, `text-metric` was dropped next to `text-accent`. */
const twMerge = extendTailwindMerge<"text-voice">({
  extend: { classGroups: { "text-voice": ["text-display", "text-metric"] } },
});

export function cn(...inputs: ClassValue[]) {
  return twMerge(clsx(inputs));
}

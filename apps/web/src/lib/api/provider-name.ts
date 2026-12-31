import type { AiProvider, LocalAiProviderId } from "./types";
import { tx } from "@/lib/i18n/tx";

const NAMES: Record<string, string> = {
  local: "Local",
  gemini: "Gemini",
  openai: "OpenAI",
  openai_future: "OpenAI",
  anthropic: "Claude",
  ollama: "Ollama",
  lm_studio: "LM Studio",
  openai_compatible: tx("Servidor local"),
} satisfies Record<AiProvider, string>;

export const providerName = (provider: string) => NAMES[provider] ?? provider;

/** A model server on this computer: nothing leaves the machine and there is no key. */
export const isLocalServer = (provider: string): provider is LocalAiProviderId =>
  provider === "ollama" || provider === "lm_studio" || provider === "openai_compatible";

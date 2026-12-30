import { tx } from "@/lib/i18n/tx";

// Centralized public-facing labels for SotuHire.
// Keep internal API enum values intact; this file translates them for the UI.

export const APP_VERSION = "2.2.0";
export const APP_NAME = "SotuHire";
export const APP_TAGLINE = tx("Copiloto de carreira · evidências · aprovação humana");
export const API_LOCAL_HOST = "127.0.0.1:8787";

export const APPLICATION_STATUS_LABELS: Record<string, string> = {
  found: tx("Encontrada"),
  saved: tx("Salva"),
  analyzed: tx("Salva"),
  good_fit: tx("Boa para aplicar"),
  ready_to_apply: tx("Boa para aplicar"),
  applied: tx("Aplicada"),
  message_sent: tx("Mensagem enviada"),
  follow_up: tx("Follow-up"),
  response: tx("Com resposta"),
  technical_test: tx("Teste técnico"),
  tech_test: tx("Teste técnico"),
  interview: tx("Entrevista"),
  offer: tx("Oferta"),
  rejected: tx("Rejeitada"),
  archived: tx("Arquivada"),
};

export function statusLabel(status?: string | null): string {
  if (!status) return "—";
  return APPLICATION_STATUS_LABELS[status] ?? status;
}

export const SCORE_LABELS = {
  compatibility: tx("Pontuação de compatibilidade"),
  compatibilityShort: tx("Compat."),
  confidence: tx("Confiança"),
  ats: tx("Alinhamento ATS"),
  opportunityFit: tx("Aderência à vaga"),
  risk: tx("Risco"),
} as const;

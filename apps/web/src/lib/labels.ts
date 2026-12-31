import { tx } from "@/lib/i18n/tx";

// Centralized public-facing labels for SotuHire.
// Keep internal API enum values intact; this file translates them for the UI.

export const APP_VERSION = "2.4.0";
export const APP_NAME = "SotuHire";
export const APP_TAGLINE = tx("Copiloto de carreira · evidências · aprovação humana");

/** The title the app gives follows the language; the one a person wrote stays as it is. */
export const masterTitle = (title: string) =>
  title === "Currículo Mestre" ? tx("Currículo Mestre") : title;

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

const MODALITY: Record<string, string> = {
  remote: tx("Remoto"),
  hybrid: tx("Híbrido"),
  onsite: tx("Presencial"),
};

/** Empty when the ad does not say, so the caller can leave it out. */
export function modalityLabel(modality?: string | null): string {
  return MODALITY[modality ?? ""] ?? "";
}

const SENIORITY: Record<string, string> = {
  estagio: tx("Estágio"),
  trainee: tx("Trainee"),
  junior: tx("Júnior"),
  pleno: tx("Pleno"),
  senior: tx("Sênior"),
  lead: tx("Liderança"),
  especialista: tx("Especialista"),
};

export function seniorityLabel(seniority?: string | null): string {
  return SENIORITY[seniority ?? ""] ?? seniority ?? "";
}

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

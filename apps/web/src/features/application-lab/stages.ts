import type { ApplicationLabDetail } from "@/lib/api/types";
import { tx } from "@/lib/i18n/tx";

export const STAGES = ["vaga", "analise", "curriculo", "textos", "guardar"] as const;
export type Stage = (typeof STAGES)[number];

export const STAGE_LABEL: Record<Stage, string> = {
  vaga: tx("Vaga e currículo"),
  analise: tx("Análise"),
  curriculo: tx("Currículo para a vaga"),
  textos: tx("Textos"),
  guardar: tx("Tracker"),
};

export interface StageState {
  done: boolean;
  /** What is really there, in a few words. */
  note: string;
}

/** An analysis of other inputs is history, not an answer. */
export function currentAnalysis(detail: ApplicationLabDetail) {
  const { session, analysis_bundle: bundle, report } = detail;
  const current = session.analysis_bundle_id && bundle?.status === "current" && report;
  return current ? { bundle, report } : null;
}

export const answered = (status: string) => status === "accepted" || status === "edited";

/**
 * The state of each stage, read from what exists. It used to be the furthest step visited, so
 * walking through the pages marked an analysis that never ran as complete.
 */
export function stageStates(detail: ApplicationLabDetail | undefined): Record<Stage, StageState> {
  const empty = { done: false, note: "" };
  if (!detail) {
    return { vaga: empty, analise: empty, curriculo: empty, textos: empty, guardar: empty };
  }
  const { session, suggestions, variant, kit, job } = detail;
  const analysis = currentAnalysis(detail);
  const required = analysis?.bundle.ats_result.report?.adherence?.required;
  const waiting = suggestions.filter((item) => item.after && item.status === "pending").length;
  const texts = kit?.items.filter((item) => item.content) ?? [];
  const approved = texts.filter((item) => answered(item.status)).length;
  const saved = session.status === "completed";
  return {
    vaga: { done: true, note: job?.title ?? "" },
    analise: {
      done: Boolean(analysis),
      note: !analysis
        ? tx("Por fazer")
        : required?.assessed
          ? tx`${required.met} de ${required.assessed} [obrigatório|obrigatórios]`
          : tx("Pronta"),
    },
    curriculo: {
      done: Boolean(variant),
      note: variant
        ? tx("Criado")
        : analysis && waiting
          ? tx`${waiting} para decidir`
          : tx("Por fazer"),
    },
    textos: {
      done: approved > 0,
      note: kit ? tx`${approved} de ${texts.length} [aprovado|aprovados]` : tx("Por fazer"),
    },
    guardar: { done: saved, note: saved ? tx("Guardada") : tx("Por fazer") },
  };
}

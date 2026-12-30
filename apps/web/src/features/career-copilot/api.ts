import { pairedApiFetch } from "@/features/local-security/api-pairing";
import { ApiHttpError } from "@/lib/api/client";
import type { ApiMode } from "@/lib/api/mode";
import { normalize } from "@/lib/search";
import { translateAnswer, tx } from "@/lib/i18n/tx";

export interface NextBestAction {
  action_id: string;
  type: string;
  priority: number;
  urgency: "low" | "medium" | "high" | "critical";
  reason: string;
  evidence_refs: string[];
  impact: string;
  estimated_effort: string;
  blocking: boolean;
}

export interface CareerState {
  profile_summary: string;
  career_goals: string[];
  current_focus: string[];
  confirmed_strengths: string[];
  evidence_gaps: string[];
  portfolio_gaps: string[];
  academic_strengths: string[];
  active_applications: number;
  upcoming_interviews: number;
  pending_followups: number;
  overdue_tasks: number;
  stale_artifacts: number;
  top_opportunities: Array<Record<string, unknown>>;
  provider_health: string;
  data_health: string;
  recommendation_candidates: NextBestAction[];
  confidence: {
    data_coverage: number;
    rule_confidence: number;
    provider_confidence: number | null;
  };
  dependency_hash: string;
  generated_at: string;
}

export interface EvidenceNode {
  node_id: string;
  node_type: string;
  title: string;
  summary: string;
  source_refs: string[];
  review_status: "candidate" | "confirmed" | "rejected" | "stale";
  confidence: number;
  sensitive: boolean;
  updated_at: string;
}

export interface PortfolioItem {
  portfolio_item_id: string;
  title: string;
  type: string;
  description: string;
  role: string;
  links: string[];
  skills: string[];
  tools: string[];
  evidence_refs: string[];
  review_status: string;
  visibility: string;
}

export interface ProposedAction {
  proposal_id: string;
  action_type: string;
  title: string;
  description: string;
  reason: string;
  evidence_refs: string[];
  affected_entities: string[];
  before_snapshot: Record<string, unknown>;
  after_preview: Record<string, unknown>;
  risk: string;
  reversible: boolean;
  undo_strategy: string;
  status: string;
  created_at: string;
}

export interface CopilotPlan {
  plan_id: string;
  intent: string;
  title: string;
  status: string;
  /** What the local rules understood; ``recognized`` is false for the general review list. */
  context_summary: { recognized: boolean; goals: string[]; topic: string };
  steps: Array<{
    step_id: string;
    title: string;
    payload: { action_type: string; why: string; route: string; evidence_refs: string[] };
  }>;
}

interface Envelope<T> {
  ok: boolean;
  data: T;
  error?: { message?: string };
}

const demoState: CareerState = {
  profile_summary: tx("12 evidências confirmadas e 3 para revisar."),
  career_goals: [tx("Engenharia de dados com impacto público")],
  current_focus: ["INTERVIEW_PREP_DUE", "PROFILE_REVIEW_REQUIRED"],
  confirmed_strengths: ["Python", tx("Pesquisa aplicada"), tx("Comunicação técnica")],
  evidence_gaps: [
    tx("Resultado do Projeto Aurora"),
    tx("Publicação em revisão"),
    tx("Mentoria voluntária"),
  ],
  portfolio_gaps: [tx("Transformar o Projeto Aurora em case study")],
  academic_strengths: [tx("Iniciação científica"), tx("Análise de dados")],
  active_applications: 4,
  upcoming_interviews: 1,
  pending_followups: 2,
  overdue_tasks: 1,
  stale_artifacts: 1,
  top_opportunities: [{ opportunity_id: "demo-1", fit_score: 86 }],
  provider_health: "explicit-check-required",
  data_health: "healthy",
  recommendation_candidates: [
    {
      action_id: "demo-action-1",
      type: "INTERVIEW_PREP_DUE",
      priority: 90,
      urgency: "high",
      reason: tx("Há entrevista agendada nos próximos sete dias."),
      evidence_refs: ["project-demo"],
      impact: tx("Cria espaço para preparação baseada em evidências."),
      estimated_effort: "30–60 min",
      blocking: true,
    },
    {
      action_id: "demo-action-2",
      type: "PROFILE_REVIEW_REQUIRED",
      priority: 82,
      urgency: "high",
      reason: tx("3 evidências aguardam confirmação."),
      evidence_refs: ["evidence-demo"],
      impact: tx("Melhora a cobertura sem transformar inferência em fato."),
      estimated_effort: "10–20 min",
      blocking: false,
    },
  ],
  confidence: { data_coverage: 0.8, rule_confidence: 1, provider_confidence: null },
  dependency_hash: "demo-fictitious",
  generated_at: "2026-08-10T12:00:00Z",
};

const demoEvidence: EvidenceNode[] = [
  {
    node_id: "project-demo",
    node_type: "project",
    title: tx("Projeto Aurora"),
    summary: tx("Pipeline fictício de dados públicos."),
    source_refs: ["manual:demo"],
    review_status: "confirmed",
    confidence: 1,
    sensitive: false,
    updated_at: "2026-08-10T12:00:00Z",
  },
  {
    node_id: "skill-demo",
    node_type: "skill",
    title: tx("Python"),
    summary: tx("Associada ao Projeto Aurora."),
    source_refs: ["portfolio:demo"],
    review_status: "confirmed",
    confidence: 1,
    sensitive: false,
    updated_at: "2026-08-10T12:00:00Z",
  },
  {
    node_id: "evidence-demo",
    node_type: "publication",
    title: tx("Resumo para congresso"),
    summary: tx("Extração candidata; requer confirmação."),
    source_refs: ["document:demo"],
    review_status: "candidate",
    confidence: 0.72,
    sensitive: false,
    updated_at: "2026-08-10T12:00:00Z",
  },
];

const demoPortfolio: PortfolioItem[] = [
  {
    portfolio_item_id: "portfolio-demo",
    title: tx("Projeto Aurora"),
    type: "data",
    description: tx("Case fictício de integração de dados com proveniência."),
    role: tx("Engenharia de dados"),
    links: ["https://example.org/demo"],
    skills: ["Python", "SQL"],
    tools: ["FastAPI"],
    evidence_refs: ["project-demo"],
    review_status: "confirmed",
    visibility: "private",
  },
];

const demoApprovals: ProposedAction[] = [
  {
    proposal_id: "proposal-demo",
    action_type: "create_task",
    title: tx("Preparar entrevista técnica"),
    description: tx("Cria uma tarefa local somente após aprovação."),
    reason: tx("Entrevista fictícia em três dias."),
    evidence_refs: ["project-demo"],
    affected_entities: ["career_tasks"],
    before_snapshot: {},
    after_preview: { title: tx("Preparar entrevista técnica"), priority: "high" },
    risk: "low",
    reversible: true,
    undo_strategy: tx("Remover a tarefa criada"),
    status: "proposed",
    created_at: "2026-08-10T12:00:00Z",
  },
];

/** Sample answer: it says it is a sample instead of interpreting the text. */
const demoPlan = (intent: string): CopilotPlan => ({
  plan_id: "plan-demo",
  intent,
  title: tx("Plano de exemplo"),
  status: "active",
  context_summary: { recognized: true, goals: ["interview"], topic: tx("exemplo fictício") },
  steps: [
    [
      "INTERVIEW_PREP_DUE",
      tx("Há entrevista agendada nos próximos sete dias."),
      tx("Cria espaço para preparação baseada em evidências."),
      "/interviews",
    ],
    [
      "interview_job",
      tx("Reler a vaga e as lacunas"),
      tx("As perguntas costumam mirar no que o currículo não mostra."),
      "/match",
    ],
  ].map(([action_type, title, why, route], index) => ({
    step_id: `demo-${index}`,
    title,
    payload: { action_type, why, route, evidence_refs: [] },
  })),
});

export type SearchResult = {
  entity_type: string;
  entity_id: string;
  title: string;
  subtitle?: string;
  route: string;
};

export type ApprovalAction = "approve" | "reject" | "execute" | "undo";

/**
 * Sample-mode decisions live for the page session and follow the API's state machine, so the
 * buttons behave as they do against the real API (before: the queue reloaded the static sample and
 * "Aprovar" seemed to do nothing).
 */
const demoDecisions = new Map<string, string>();
const demoCreated: ProposedAction[] = [];

function demoCreateProposal(payload: {
  tool_id: string;
  input: Record<string, unknown>;
  reason: string;
  evidence_refs?: string[];
}): ProposedAction {
  const proposal: ProposedAction = {
    proposal_id: `demo-proposal-${demoCreated.length + 1}`,
    action_type: payload.tool_id,
    title: String(payload.input.title ?? payload.tool_id),
    description: "",
    reason: payload.reason,
    evidence_refs: payload.evidence_refs ?? [],
    affected_entities: ["task"],
    before_snapshot: {},
    after_preview: payload.input,
    risk: "low",
    reversible: true,
    undo_strategy: tx("Remover a tarefa criada"),
    status: "proposed",
    created_at: new Date().toISOString(),
  };
  demoCreated.unshift(proposal);
  return proposal;
}
const DEMO_TRANSITIONS: Record<ApprovalAction, { from: string[]; to: string }> = {
  approve: { from: ["proposed", "reviewing"], to: "approved" },
  reject: { from: ["proposed", "reviewing"], to: "rejected" },
  execute: { from: ["approved"], to: "executed" },
  undo: { from: ["executed"], to: "undone" },
};

async function demoTransition(proposalId: string, action: ApprovalAction) {
  const item = [...demoCreated, ...demoApprovals].find(
    (candidate) => candidate.proposal_id === proposalId,
  );
  if (!item) throw new Error(tx("Proposta não encontrada."));
  const current = demoDecisions.get(proposalId) ?? item.status;
  const rule = DEMO_TRANSITIONS[action];
  if (!rule.from.includes(current) || (action === "undo" && !item.reversible))
    throw new Error(tx`Transição inválida: ${current} → ${rule.to}.`);
  demoDecisions.set(proposalId, rule.to);
  return { ...item, status: rule.to };
}

async function request<T>(baseUrl: string, path: string, init?: RequestInit): Promise<T> {
  const response = await pairedApiFetch(
    baseUrl,
    path,
    { ...init, headers: { "content-type": "application/json", ...(init?.headers ?? {}) } },
    { apiVersion: "v2" },
  );
  const envelope = translateAnswer(
    (await response.json().catch(() => ({ ok: false }))) as Envelope<T>,
  );
  if (!response.ok) {
    // Keep the status: callers and the retry policy tell "not found" from "server down".
    throw new ApiHttpError(response.status, envelope.error?.message || `HTTP ${response.status}`);
  }
  if (!envelope.ok) throw new Error(envelope.error?.message || tx("Resposta inválida da API."));
  return envelope.data;
}

export const v2Api = (mode: ApiMode, baseUrl: string) => ({
  careerState: () =>
    mode === "demo" ? Promise.resolve(demoState) : request<CareerState>(baseUrl, "/career-state"),
  evidence: () =>
    mode === "demo" ? Promise.resolve(demoEvidence) : request<EvidenceNode[]>(baseUrl, "/evidence"),
  reviewEvidence: (nodeId: string, review_status: EvidenceNode["review_status"]) =>
    mode === "demo"
      ? Promise.resolve({ ...demoEvidence.find((item) => item.node_id === nodeId)!, review_status })
      : request<EvidenceNode>(baseUrl, `/evidence/${encodeURIComponent(nodeId)}/review`, {
          method: "PATCH",
          body: JSON.stringify({ review_status }),
        }),
  portfolio: () =>
    mode === "demo"
      ? Promise.resolve(demoPortfolio)
      : request<PortfolioItem[]>(baseUrl, "/portfolio"),
  approvals: () =>
    mode === "demo"
      ? Promise.resolve(
          [...demoCreated, ...demoApprovals].map((item) => ({
            ...item,
            status: demoDecisions.get(item.proposal_id) ?? item.status,
          })),
        )
      : request<ProposedAction[]>(baseUrl, "/approvals"),
  transition: (proposalId: string, action: ApprovalAction) =>
    mode === "demo"
      ? demoTransition(proposalId, action)
      : request<ProposedAction | { proposal: ProposedAction; result: Record<string, unknown> }>(
          baseUrl,
          `/approvals/${encodeURIComponent(proposalId)}/${action}`,
          { method: "POST" },
        ),
  createProposal: (payload: {
    tool_id: string;
    input: Record<string, unknown>;
    reason: string;
    evidence_refs?: string[];
  }) =>
    mode === "demo"
      ? Promise.resolve(demoCreateProposal(payload))
      : request<ProposedAction>(baseUrl, "/approvals", {
          method: "POST",
          body: JSON.stringify(payload),
        }),
  /** Review steps for what the person wants to do; the API creates no proposal from it. */
  plan: (intent: string) =>
    mode === "demo"
      ? Promise.resolve(demoPlan(intent))
      : request<CopilotPlan>(baseUrl, "/copilot/plans", {
          method: "POST",
          body: JSON.stringify({ intent }),
        }),
  /** Accent-insensitive, every word must appear: the same rule as the API (copilot_v2/search.py). */
  search: (query: string, signal?: AbortSignal) => {
    if (mode !== "demo")
      return request<SearchResult[]>(baseUrl, `/search?query=${encodeURIComponent(query)}`, {
        signal,
      });
    const words = normalize(query).split(/\s+/).filter(Boolean);
    return Promise.resolve(
      [...demoEvidence, ...demoPortfolio]
        .filter((item) => words.every((word) => normalize(item.title).includes(word)))
        .map((item): SearchResult => ({
          entity_type: "node_id" in item ? "evidence" : "portfolio",
          entity_id: "node_id" in item ? item.node_id : item.portfolio_item_id,
          title: item.title,
          subtitle: "",
          route: "node_id" in item ? "/evidence" : "/portfolio",
        })),
    );
  },
});

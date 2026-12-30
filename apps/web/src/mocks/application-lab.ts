import type {
  ApplicationActionPlan,
  ApplicationAnalysisBundle,
  ApplicationKit,
  ApplicationLabAnalyzeResult,
  ApplicationLabDetail,
  AdherenceItem,
  AdherenceReport,
  ApplicationLabJob,
  ComparedJob,
  ApplicationLabSession,
  ApplicationReadinessReport,
  ApplicationSuggestion,
  MasterResume,
  ResumeTemplate,
  ResumeVariant,
} from "@/lib/api/types";
import { tx } from "@/lib/i18n/tx";

const now = "2026-07-28T12:00:00Z";
const kitFixtures = [
  ["headline", tx("Analista de Qualidade com foco em processos e indicadores.")],
  ["professional_summary", tx("Resumo profissional sustentado por evidência confirmada.")],
  ["about_section", tx("Sobre fictício para revisão manual.")],
  ["recruiter_message", tx("Mensagem curta e revisável para a pessoa recrutadora.")],
  ["cover_letter", tx("Carta curta baseada somente em fatos confirmados.")],
  ["job_rationale", tx("A vaga se conecta à experiência confirmada em qualidade.")],
  ["project_highlight", tx("Projeto de qualidade com checklist e indicadores.")],
  ["manual_checklist", tx("Revisar requisitos, documentos e canal oficial antes de enviar.")],
] as const;

const entry = {
  entry_id: "entry-demo-quality",
  entry_type: "item",
  title: tx("Projeto de qualidade"),
  subtitle: tx("Empresa Fictícia Aurora"),
  content: tx(
    "Estruturou checklist de qualidade e acompanhou indicadores em projeto supervisionado.",
  ),
  start_date: "2025-01",
  end_date: "2025-12",
  position: 0,
  enabled: true,
  source_profile_item_ids: ["profile-demo-quality"],
  source_refs: ["fixture://profile/quality"],
  confirmed_by_user: true,
  created_at: now,
  updated_at: now,
};

export const mockLabJobs: ApplicationLabJob[] = [
  {
    job_snapshot_id: "job-snapshot-demo",
    title: tx("Analista de Qualidade"),
    organization: tx("Empresa Fictícia Aurora"),
    location: "Recife, PE",
    source_domain: "vagas.exemplo.com.br",
    captured_at: now,
  },
  {
    job_snapshot_id: "job-snapshot-demo-2",
    title: tx("Assistente de Processos"),
    organization: tx("Empresa Fictícia Horizonte"),
    location: "Olinda, PE",
    source_domain: "carreiras.exemplo.com.br",
    captured_at: now,
  },
  {
    job_snapshot_id: "job-snapshot-demo-3",
    title: tx("Analista de Melhoria Contínua"),
    organization: tx("Indústria Exemplo"),
    location: "",
    source_domain: "exemplo.com.br",
    captured_at: now,
  },
];

type DemoRequirement = [string, AdherenceItem["status"], AdherenceItem["importance"]?];

function mockAdherence(...requirements: DemoRequirement[]): AdherenceReport {
  const items = requirements.map(
    ([requirement, status, importance = "required"]): AdherenceItem => ({
      requirement,
      importance,
      status,
      evidence: status === "met" ? tx("Projeto de qualidade com checklist e indicadores.") : "",
      note: "",
    }),
  );
  const count = (importance: AdherenceItem["importance"]) => {
    const of = (...statuses: AdherenceItem["status"][]) =>
      items.filter((item) => item.importance === importance && statuses.includes(item.status))
        .length;
    const [met, partial, missing] = [of("met"), of("partial"), of("missing", "in_profile")];
    return {
      met,
      partial,
      missing,
      assessed: met + partial + missing,
      not_assessed: of("unknown", "not_applicable"),
    };
  };
  return {
    source: "requirements_section",
    items,
    required: count("required"),
    preferred: count("preferred"),
  };
}

const [mockJob1, mockJob2, mockJob3] = mockLabJobs as [
  ApplicationLabJob,
  ApplicationLabJob,
  ApplicationLabJob,
];

export const mockComparedJobs: ComparedJob[] = [
  {
    ...mockJob1,
    source_url: "https://vagas.exemplo.com.br/1",
    modality: "hybrid",
    contract: "CLT",
    seniority: "",
    salary_min: 4500,
    salary_max: 5200,
    adherence: mockAdherence(
      [tx("Experiência com indicadores de qualidade"), "met"],
      [tx("Checklist e auditoria interna"), "in_profile"],
      ["ISO 9001", "missing"],
      [tx("Excel avançado"), "met", "preferred"],
    ),
  },
  {
    ...mockJob2,
    source_url: "https://carreiras.exemplo.com.br/2",
    modality: "onsite",
    contract: "CLT",
    seniority: "",
    salary_min: null,
    salary_max: null,
    adherence: mockAdherence(
      [tx("Mapeamento de processos"), "met"],
      [tx("Boa comunicação"), "unknown"],
      [tx("Inglês intermediário"), "missing", "preferred"],
    ),
  },
  {
    ...mockJob3,
    source_url: "",
    modality: "unknown",
    contract: "",
    seniority: "",
    salary_min: 6000,
    salary_max: null,
    adherence: mockAdherence(
      [tx("Dois anos em melhoria contínua"), "partial"],
      ["Lean Six Sigma", "missing"],
      [tx("Experiência com indicadores de qualidade"), "met"],
    ),
  },
];

export const mockMasterResume: MasterResume = {
  master_resume_id: "master-demo",
  profile_id: "profile-demo",
  title: tx("Currículo Mestre — Pessoa Fictícia"),
  target_role: tx("Analista de Qualidade"),
  summary: tx(
    "Profissional fictícia em transição, com prática confirmada em qualidade e processos.",
  ),
  raw_text: "",
  source_type: "profile",
  source_refs: ["fixture://profile/demo"],
  source_profile_item_ids: ["profile-demo-quality"],
  sections: [
    {
      section_id: "section-demo-experience",
      section_type: "experience",
      title: tx("Experiência e projetos"),
      position: 0,
      enabled: true,
      content: "",
      entries: [entry],
      created_at: now,
      updated_at: now,
    },
    {
      section_id: "section-demo-skills",
      section_type: "skills",
      title: tx("Competências"),
      position: 1,
      enabled: true,
      content: tx("Qualidade, indicadores, melhoria contínua"),
      entries: [],
      created_at: now,
      updated_at: now,
    },
  ],
  validation_warnings: [],
  created_at: now,
  updated_at: now,
};

export const mockLabSession: ApplicationLabSession = {
  session_id: "session-demo",
  profile_id: "profile-demo",
  master_resume_id: mockMasterResume.master_resume_id,
  job_id: "opportunity-demo",
  job_snapshot_id: "job-snapshot-demo",
  current_step: 6,
  status: "review",
  selected_context_refs: ["fixture://profile/quality", "fixture://job/demo"],
  evidence_scope: { purpose: "match", external_provider_allowed: false },
  dependency_hash: "demo-dependency-hash",
  analysis_bundle_id: "bundle-demo",
  analysis_run_ids: ["analysis-snapshot-demo"],
  readiness_report_id: "readiness-demo",
  resume_variant_id: "",
  application_kit_id: "",
  action_plan_id: "",
  tracker_application_id: "",
  invalidated_steps: [],
  warnings: [],
  created_at: now,
  updated_at: now,
  completed_at: null,
};

const dimensions = {
  resume: {
    dimension: "resume",
    label: tx("Currículo"),
    status: "partial" as const,
    coverage: 0.75,
    weight: 0.1,
    evidence_count: 2,
    explanation: tx("Estrutura presente; ainda há detalhes para revisar."),
  },
  experience: {
    dimension: "experience",
    label: tx("Experiência"),
    status: "met" as const,
    coverage: 1,
    weight: 0.15,
    evidence_count: 1,
    explanation: tx("Há experiência confirmada relevante."),
  },
  github: {
    dimension: "github",
    label: "GitHub",
    status: "not_applicable" as const,
    coverage: null,
    weight: 0,
    evidence_count: 0,
    explanation: tx("Não aplicável à vaga atual."),
  },
  requirements: {
    dimension: "requirements",
    label: tx("Requisitos da vaga"),
    status: "partial" as const,
    coverage: 0.67,
    weight: 0.15,
    evidence_count: 2,
    explanation: tx("2 de 3 requisitos tiveram evidência textual."),
  },
};

export const mockReadinessReport: ApplicationReadinessReport = {
  report_id: "readiness-demo",
  session_id: mockLabSession.session_id,
  readiness_score: 68.4,
  score_explanation: tx(
    "Média ponderada das dimensões aplicáveis. É cobertura de prontidão, não probabilidade de entrevista.",
  ),
  evidence_coverage: 0.76,
  requirement_coverage: 0.67,
  evidence_coverage_value: 0.76,
  requirement_coverage_value: 0.67,
  confidence_score: 0.82,
  risk_score: 24,
  assessment_status: "sufficient",
  unknown_dimension_count: 1,
  source_dimensions: dimensions,
  strengths: [tx("Experiência confirmada"), tx("Resumo claro")],
  top_blockers: [tx("Requisito sem evidência: ISO 9001"), tx("Certificações: informação ausente")],
  missing_information: [tx("Certificações")],
  unsupported_claim_risks: [],
  recommended_edits: [tx("Explicitar o resultado do projeto sem inventar métricas.")],
  copy_ready_snippets: [mockMasterResume.summary],
  action_plan_preview: [tx("Confirmar experiência com ISO 9001")],
  warnings: [tx("Readiness não é probabilidade de entrevista.")],
  provider_metadata: {
    analysis_mode: "deterministic_local",
    provider_used: "local",
    perspective_execution: tx("uma análise consolidada em três perspectivas"),
  },
  evidence_used: ["fixture://profile/quality", "fixture://job/demo"],
  perspectives: {
    structure_ats: {
      perspective_id: "structure_ats",
      label: tx("Estrutura e ATS"),
      summary: tx("Estrutura legível com cobertura parcial dos requisitos."),
      findings: [tx("Reordenar competências para refletir a vaga.")],
    },
    narrative_positioning: {
      perspective_id: "narrative_positioning",
      label: tx("Narrativa e posicionamento"),
      summary: tx("A transição está clara, mas pede contexto adicional."),
      findings: [tx("Conectar o projeto ao objetivo profissional.")],
    },
    evidence_differentiators: {
      perspective_id: "evidence_differentiators",
      label: tx("Evidências e diferenciais"),
      summary: tx("As afirmações principais possuem origem local."),
      findings: [tx("Não adicionar métricas sem fonte.")],
    },
  },
  dependency_hash: "demo-dependency-hash",
  stale_reason: "",
  created_at: now,
};

export const mockAnalysisBundle: ApplicationAnalysisBundle = {
  bundle_id: "bundle-demo",
  session_id: mockLabSession.session_id,
  evidence_scope: { purpose: "match", external_provider_allowed: false },
  dependency_hash: "demo-dependency-hash",
  match_result: {
    score_breakdown: {
      match_score: 72,
      assessed_match_score: 72,
      requirement_coverage: 0.67,
      confidence_score: 0.82,
      risk_score: 24,
      applicable_requirement_count: 3,
      unknown_requirement_count: 1,
      not_applicable_requirement_count: 1,
    },
    explanation: {
      summary: tx("Aderência sustentada por evidência confirmada, com um requisito desconhecido."),
      unknown_requirements: [tx("Certificação ISO 9001")],
      not_applicable_requirements: [tx("Portfólio GitHub")],
    },
    recommendation: "consider",
    fallback_used: false,
    provider_used: "local",
  },
  ats_result: {
    report: {
      version: "ats-report-1",
      structure: null,
      adherence: mockAdherence(
        [tx("Experiência com indicadores de qualidade"), "met"],
        ["ISO 9001", "missing"],
      ),
    },
    ats_score: 76,
    issues: [tx("ISO 9001 não aparece no currículo confirmado.")],
    present_keywords: ["qualidade", "indicadores"],
    missing_keywords: ["ISO 9001"],
    assessment_status: "sufficient",
  },
  readiness_result: mockReadinessReport,
  tailor_result: {
    target_role: tx("Analista de Qualidade"),
    target_company: tx("Empresa Fictícia Horizonte"),
    professional_summary: mockMasterResume.summary,
    improved_bullets: [tx("Projeto de qualidade com evidência confirmada.")],
    keywords_added: ["indicadores"],
    evidence_used: ["fixture://profile/quality"],
    warnings: [tx("Revisão humana obrigatória antes de exportar.")],
  },
  match_snapshot_id: "match-snapshot-demo",
  ats_snapshot_id: "ats-snapshot-demo",
  readiness_snapshot_id: "readiness-snapshot-demo",
  tailor_snapshot_id: "tailor-snapshot-demo",
  status: "current",
  stale_reason: "",
  created_at: now,
};

export const mockSuggestions: ApplicationSuggestion[] = [
  {
    suggestion_id: "suggestion-demo-evidence",
    session_id: mockLabSession.session_id,
    suggestion_type: "bullet",
    section: tx("Experiência e projetos"),
    before: entry.content,
    after: `${entry.title}: ${entry.content}`,
    reason: tx("Tornar a evidência confirmada mais explícita sem acrescentar fatos."),
    evidence_used: entry.source_refs,
    source_refs: entry.source_refs,
    warnings: [],
    status: "pending",
    edited_value: "",
    provider_run_id: "",
    created_at: now,
    reviewed_at: null,
  },
  {
    suggestion_id: "suggestion-demo-gap",
    session_id: mockLabSession.session_id,
    suggestion_type: "coverage",
    section: tx("Certificações"),
    before: "",
    after: "",
    reason: tx("Adicionar apenas se houver certificado confirmado."),
    evidence_used: [],
    source_refs: [],
    warnings: [tx("Requer evidência confirmada pelo usuário.")],
    status: "pending",
    edited_value: "",
    provider_run_id: "",
    created_at: now,
    reviewed_at: null,
  },
  {
    // Shows the interlock in sample mode: a new claim with no confirmed evidence cannot be
    // accepted (the API refuses it too: "Afirmações sem evidência não podem ser aceitas").
    suggestion_id: "suggestion-demo-unsupported-claim",
    session_id: mockLabSession.session_id,
    suggestion_type: "claim",
    section: tx("Resumo"),
    before: "",
    after: tx("Liderou a implantação de ISO 9001 na unidade (exemplo fictício)."),
    reason: tx("A vaga pede ISO 9001; o texto só pode entrar se houver evidência confirmada."),
    evidence_used: [],
    source_refs: [],
    warnings: [tx("Sem evidência confirmada; não aceitar como fato.")],
    status: "pending",
    edited_value: "",
    provider_run_id: "",
    created_at: now,
    reviewed_at: null,
  },
];

export const mockVariant: ResumeVariant = {
  resume_variant_id: "variant-demo",
  master_resume_id: mockMasterResume.master_resume_id,
  job_snapshot_id: mockLabSession.job_snapshot_id,
  title: tx("Variante — Analista de Qualidade"),
  target_role: tx("Analista de Qualidade"),
  sections: mockMasterResume.sections,
  source_profile_item_ids: mockMasterResume.source_profile_item_ids,
  change_set: [
    {
      change_id: "change-demo",
      change_type: "edited",
      section: tx("Experiência e projetos"),
      before: entry.content,
      after: `${entry.title}: ${entry.content}`,
      reason: tx("Evidência confirmada em destaque."),
      evidence_used: entry.source_refs,
      source_refs: entry.source_refs,
      warning: "",
      created_at: now,
    },
  ],
  validation_warnings: [],
  created_at: now,
  updated_at: now,
};

export const mockKit: ApplicationKit = {
  application_kit_id: "kit-demo",
  session_id: mockLabSession.session_id,
  title: tx("Kit de candidatura"),
  items: kitFixtures.map(([type, content], index) => ({
    item_id: `kit-item-demo-${index + 1}`,
    type,
    content,
    evidence_used: mockMasterResume.source_refs,
    warnings: [],
    provider_run_id: "",
    status: "pending",
    edited_content: "",
    created_at: now,
    updated_at: now,
  })),
  warnings: [tx("Nenhum item é enviado automaticamente.")],
  dependency_hash: "demo-kit-dependency-hash",
  stale_reason: "",
  created_at: now,
  updated_at: now,
};

export const mockPlan: ApplicationActionPlan = {
  action_plan_id: "plan-demo",
  session_id: mockLabSession.session_id,
  period_days: 7,
  title: tx("Plano de ação"),
  items: [
    {
      action_item_id: "action-demo",
      title: tx("Confirmar experiência com ISO 9001"),
      reason: tx("Gap encontrado na vaga fictícia."),
      priority: "high",
      due_at: "2026-08-02T12:00:00Z",
      related_gap: "ISO 9001",
      related_evidence: [],
      estimated_effort: "30–60 min",
      status: "pending",
      created_at: now,
      completed_at: null,
    },
  ],
  created_at: now,
  updated_at: now,
};

export const mockLabDetail: ApplicationLabDetail = {
  session: mockLabSession,
  analysis_bundle: mockAnalysisBundle,
  report: mockReadinessReport,
  suggestions: mockSuggestions,
  variant: null,
  kit: null,
  action_plan: null,
};

export const mockLabAnalyze: ApplicationLabAnalyzeResult = {
  ...mockLabDetail,
  analysis_snapshot_id: "analysis-snapshot-demo",
  analysis_snapshot_ids: {
    match: "match-snapshot-demo",
    ats: "ats-snapshot-demo",
    readiness: "readiness-snapshot-demo",
    tailor: "tailor-snapshot-demo",
  },
  progress_steps: [
    tx("Extraindo currículo"),
    tx("Carregando evidências"),
    tx("Estruturando vaga"),
    tx("Comparando requisitos"),
    tx("Validando afirmações"),
    tx("Gerando sugestões"),
    tx("Criando variante"),
    tx("Salvando snapshots"),
  ],
};

export const mockTemplates: ResumeTemplate[] = [
  {
    template_id: "classic",
    name: tx("Clássico"),
    description: tx("Hierarquia tradicional e ATS-safe."),
    ats_safe: true,
    page_sizes: ["A4", "Letter"],
    configuration: {},
    created_at: now,
    updated_at: now,
  },
  {
    template_id: "compact",
    name: tx("Compacto"),
    description: tx("Mais conteúdo com leitura limpa."),
    ats_safe: true,
    page_sizes: ["A4", "Letter"],
    configuration: {},
    created_at: now,
    updated_at: now,
  },
  {
    template_id: "technical",
    name: tx("Técnico"),
    description: tx("Projetos e competências em primeiro plano."),
    ats_safe: true,
    page_sizes: ["A4", "Letter"],
    configuration: {},
    created_at: now,
    updated_at: now,
  },
  {
    template_id: "academic",
    name: tx("Acadêmico"),
    description: tx("Formação e produção acadêmica em destaque."),
    ats_safe: true,
    page_sizes: ["A4", "Letter"],
    configuration: {},
    created_at: now,
    updated_at: now,
  },
];

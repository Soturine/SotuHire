import type {
  AtsReview,
  AiSettings,
  DocumentReadability,
  GithubReport,
  Health,
  JobPosting,
  MatchAnalysis,
  ResumeProfile,
  ResumeTailor,
  TrackerFunnel,
  TrackerJob,
  TrackerMetrics,
  TrackerRequirements,
  TrackerSources,
} from "@/lib/api/types";
import { tx } from "@/lib/i18n/tx";

export const mockHealth: Health = {
  status: "ok",
  version: "2.4.1",
  local_first: true,
  environment: "mock",
  capabilities: [
    "resume_extract",
    "job_extract",
    "match_analyze",
    "ats_analyze",
    "resume_tailor",
    "github_repo_analyze",
    "tracker_jobs",
    "application_intelligence",
    "ai_settings",
    "authenticated_browser_sources",
    "extension_bridge",
    "job_radar",
    "job_radar_wishlist_draft",
    "universal_career_profile",
    "public_exams_foundation",
    "safe_ai_traceability",
    "data_reliability",
  ],
};

export const mockAiSettings: AiSettings = {
  provider: "local",
  model: "local",
  configured: true,
  status: "ready",
  preset: "local_safe",
  use_ai: false,
  allow_profile: true,
  allow_lattes: true,
  allow_resume: true,
  allow_job: true,
  allow_public_exams: true,
  allow_match: true,
  allow_ats: true,
  allow_tailor: true,
  allow_github: true,
  allow_source_import: true,
  allow_extension: true,
  allow_radar: true,
  allow_notifications: true,
  allow_memory_context: false,
  warnings: [],
};

export const mockResume: ResumeProfile = {
  id: "profile_demo_backend_001",
  name: tx("Pessoa Fictícia"),
  headline: tx("Desenvolvedora Backend Python"),
  location: tx("Remoto · Brasil"),
  seniority: "pleno",
  summary: tx("Perfil fictício com experiência em APIs, testes e integrações."),
  skills: ["Python", "FastAPI", "SQL", "Pytest", tx("APIs REST"), "Git"],
  experience: [
    {
      role: tx("Desenvolvedor Backend"),
      company: tx("Empresa Exemplo Alpha"),
      period: "2022 — 2026",
      highlights: [
        tx("Construiu APIs internas com Python e testes automatizados."),
        tx("Participou de revisões de código e monitoramento de erros."),
      ],
    },
  ],
  education: [
    {
      name: tx("Tecnologia em Análise e Desenvolvimento de Sistemas"),
      institution: tx("Faculdade Fictícia Central"),
      status: "completed",
    },
  ],
  projects: [
    {
      name: "fictitious-api-lab",
      description: tx("API de estudo com FastAPI, SQL e testes."),
      links: ["https://github.com/example/fictitious-api-lab"],
    },
  ],
};

export const mockJob: JobPosting = {
  id: "job_demo_backend_001",
  title: tx("Desenvolvedor Backend Python"),
  company: tx("Empresa Fictícia Delta"),
  source: "LinkedIn",
  modality: "remote",
  seniority: "pleno",
  domain: "technology",
  required_skills: ["Python", "FastAPI", "SQL", tx("Testes automatizados")],
  preferred_skills: ["Docker", "Cloud", "CI/CD"],
  responsibilities: [
    tx("Desenvolver APIs REST."),
    tx("Escrever testes automatizados."),
    tx("Apoiar melhorias de observabilidade."),
  ],
};

export const mockMatch: MatchAnalysis = {
  analysis_version: "v2",
  match_score: 78,
  confidence_score: 0.66,
  evidence_score: 72,
  ats_score: 74,
  opportunity_fit_score: 81,
  risk_score: 18,
  domain: "technology",
  recommendation: "apply_with_adjustments",
  matched_requirements: [
    {
      name: "Python",
      category: "required_skill",
      evidence: [
        tx("Currículo cita Python em experiência backend."),
        tx("Repositório fictitious-api-lab usa Python."),
      ],
    },
    {
      name: "FastAPI",
      category: "required_skill",
      evidence: [tx("Projeto fictitious-api-lab cita FastAPI.")],
    },
    {
      name: tx("Testes automatizados"),
      category: "required_skill",
      evidence: [tx("Currículo cita Pytest e revisões de qualidade.")],
    },
  ],
  partial_requirements: [
    {
      name: "Docker",
      category: "preferred_skill",
      reason: tx("A vaga pede Docker, mas o currículo fictício não mostra experiência direta."),
    },
  ],
  missing_requirements: [
    {
      name: "Cloud",
      category: "preferred_skill",
      reason: tx("Nenhuma evidência explícita encontrada."),
    },
  ],
  critical_gaps: [],
  transferable_skills: [
    tx("Experiência com APIs pode apoiar onboarding em serviços cloud."),
    tx("Testes automatizados ajudam a demonstrar maturidade de engenharia."),
  ],
  safe_actions: [
    tx("Se tiver experiência real com Docker, descreva onde usou e qual problema resolveu."),
    tx("Não declare Cloud sem projeto, curso, certificação ou uso real verificável."),
  ],
};

export const mockAts: AtsReview = {
  ats_score: 74,
  present: ["Python", "FastAPI", "SQL", "Pytest", tx("APIs REST")],
  missing_but_safe_to_add_if_true: ["Docker", "CI/CD"],
  missing_without_evidence: ["Cloud", "Kubernetes"],
  warnings: [
    tx("Adicionar Docker somente se houver experiência real."),
    tx("Não declarar Kubernetes sem evidência."),
  ],
  report: {
    version: "ats-report-1",
    structure: {
      passed: 6,
      total: 8,
      checks: [
        {
          code: "contact",
          status: "problem",
          message: tx("Não encontrei e-mail nem telefone no texto."),
          action: tx(
            "Escreva o contato como texto no corpo do documento, não em imagem ou cabeçalho.",
          ),
        },
        {
          code: "length",
          status: "attention",
          message: tx("54 palavras: pouco texto para avaliar."),
          action: tx("Descreva o que você fez em cada experiência, curso ou projeto."),
        },
        ...[
          ["sections", tx("3 seções com título reconhecível.")],
          ["experience", tx("Há experiência ou projetos em seção própria.")],
          ["dates", tx("1 de 1 experiências têm período.")],
          ["long_paragraphs", tx("Nenhum parágrafo com mais de 80 palavras.")],
          ["repetition", tx("Nenhuma palavra repetida em excesso.")],
          ["unusual_characters", tx("Nenhum ícone ou símbolo ilegível no texto.")],
        ].map(([code, message]) => ({ code, message, status: "ok" as const, action: "" })),
      ],
    },
    adherence: {
      source: "requirements_section",
      required: { met: 5, partial: 0, missing: 0, assessed: 5, not_assessed: 0 },
      preferred: { met: 0, partial: 0, missing: 4, assessed: 4, not_assessed: 0 },
      items: [
        ...["Python", "FastAPI", "SQL", "Pytest", tx("APIs REST")].map((requirement) => ({
          requirement,
          importance: "required" as const,
          status: "met" as const,
          evidence: tx("Python, FastAPI, SQL, Pytest, APIs REST, Git"),
          note: "",
        })),
        {
          requirement: "Docker",
          importance: "preferred",
          status: "in_profile",
          evidence: tx("Projeto fictício com imagens Docker"),
          note: tx("Está confirmado no seu Perfil, mas o currículo não mostra."),
        },
        ...["AWS", "GCP", "CI/CD"].map((requirement) => ({
          requirement,
          importance: "preferred" as const,
          status: "missing" as const,
          evidence: "",
          note: "",
        })),
      ],
    },
  },
};

export const mockReadability: DocumentReadability = {
  parser: "exemplo",
  pages_total: 1,
  pages_with_text: 1,
  words: 54,
  links: [],
  omitted: [],
  findings: [
    {
      code: "demo",
      severity: "info",
      message: tx("Dados de exemplo: o arquivo não foi enviado nem lido."),
      pages: [],
    },
  ],
};

export const mockTailor: ResumeTailor = {
  safe_keywords: ["Python", "FastAPI", "SQL", "Pytest", tx("APIs REST")],
  suggested_bullets: [
    tx("Desenvolveu APIs REST em Python com FastAPI, SQL e testes automatizados."),
    tx("Apoiou melhorias de qualidade com Pytest, revisão de código e monitoramento de erros."),
    tx("Manteve documentação técnica para facilitar manutenção e onboarding."),
  ],
  conditional_suggestions: [
    {
      keyword: "Docker",
      text: tx(
        "Se tiver experiência real, cite ambiente, imagem, compose ou pipeline em que usou Docker.",
      ),
    },
    {
      keyword: "CI/CD",
      text: tx("Se tiver participado de pipelines, descreva ferramenta e impacto."),
    },
  ],
  warnings: [
    tx("Não inventar Cloud, Kubernetes, certificações ou cargos."),
    tx("Validar manualmente cada bullet antes de usar em candidatura real."),
  ],
  evidence_used: [
    tx("Currículo fictício"),
    tx("Repositório público fictício"),
    tx("Descrição de vaga fictícia"),
  ],
};

export const mockGithub: GithubReport = {
  repo: {
    owner: "example",
    name: "fictitious-api-lab",
    url: "https://github.com/example/fictitious-api-lab",
    visibility: "public",
  },
  quality_score: 81,
  evidence_score: 76,
  languages: [
    { name: "Python", percent: 86 },
    { name: "Markdown", percent: 10 },
    { name: "Dockerfile", percent: 4 },
  ],
  positive_signals: [
    tx("README com instalação e exemplos."),
    tx("Testes automatizados com Pytest."),
    tx("Estrutura clara de API e camada de serviços."),
  ],
  risks: [tx("Docker aparece no repositório, mas não no currículo fictício.")],
  portfolio_suggestions: [
    tx("Adicionar screenshot ou diagrama simples da arquitetura."),
    tx("Explicar tradeoffs técnicos no README."),
  ],
};

export const mockJobs: TrackerJob[] = [
  {
    id: "job_demo_001",
    title: tx("Desenvolvedor Backend Python"),
    company: tx("Empresa Fictícia Delta"),
    source: tx("Radar · Feed público"),
    status: "applied",
    required: { met: 2, total: 3 },
    created_at: "2026-06-01",
    updated_at: "2026-06-05",
    requirements: ["Python", "FastAPI", "Docker"],
  },
  {
    id: "job_demo_002",
    title: tx("Engenheiro de APIs"),
    company: tx("Produto Exemplo Beta"),
    source: "Gupy",
    status: "interview",
    required: { met: 3, total: 3 },
    created_at: "2026-06-04",
    updated_at: "2026-06-12",
    requirements: ["Python", "SQL", tx("Testes")],
  },
  {
    id: "job_demo_003",
    title: tx("Desenvolvedor de Plataforma"),
    company: tx("Serviço Fictício Orion"),
    source: tx("Página de carreira"),
    status: "good_fit",
    required: { met: 2, total: 3 },
    created_at: "2026-06-10",
    updated_at: "2026-06-10",
    requirements: ["APIs", "SQL", tx("Observabilidade")],
  },
  {
    id: "job_demo_004",
    title: tx("Engenheiro Python Sênior"),
    company: tx("Fictícia Cloud Co."),
    source: "LinkedIn",
    status: "analyzed",
    required: { met: 1, total: 3 },
    created_at: "2026-06-11",
    updated_at: "2026-06-13",
    requirements: ["Python", "AWS", "Kubernetes"],
  },
  {
    id: "job_demo_005",
    title: tx("Desenvolvedor Backend"),
    company: tx("Startup Fictícia Nova"),
    source: "Gupy",
    status: "found",
    required: { met: 0, total: 2 },
    created_at: "2026-06-14",
    updated_at: "2026-06-14",
    requirements: ["Node.js", "Postgres"],
  },
  {
    id: "job_demo_006",
    title: tx("Engenheiro Backend"),
    company: tx("Fictícia Healthtech"),
    source: tx("Página de carreira"),
    status: "offer",
    required: { met: 3, total: 3 },
    created_at: "2026-05-20",
    updated_at: "2026-06-15",
    requirements: ["Python", "FastAPI", "SQL"],
  },
  {
    id: "job_demo_007",
    title: tx("Backend Jr."),
    company: tx("Fictícia EdTech"),
    source: "LinkedIn",
    status: "rejected",
    required: { met: 0, total: 2 },
    created_at: "2026-05-15",
    updated_at: "2026-05-28",
    requirements: ["Java", "Spring"],
  },
  {
    id: "job_demo_008",
    title: tx("Engenheiro de Dados"),
    company: tx("Fictícia Analytics"),
    source: "LinkedIn",
    status: "follow_up",
    required: { met: 2, total: 3 },
    created_at: "2026-06-02",
    updated_at: "2026-06-10",
    requirements: ["Python", "Airflow", "SQL"],
  },
  {
    id: "job_demo_009",
    title: tx("Engenheiro DevOps"),
    company: tx("Fictícia Infra"),
    source: "Gupy",
    status: "technical_test",
    required: { met: 1, total: 3 },
    created_at: "2026-06-08",
    updated_at: "2026-06-13",
    requirements: ["Python", "Terraform", "AWS"],
  },
  {
    id: "job_demo_010",
    title: tx("Backend (Fintech)"),
    company: tx("Fictícia Pay"),
    source: "LinkedIn",
    status: "message_sent",
    required: { met: 1, total: 2 },
    created_at: "2026-06-09",
    updated_at: "2026-06-11",
    requirements: ["Python", "Kafka"],
  },
];

export const mockMetrics: TrackerMetrics = {
  total_saved: 18,
  total_applied: 9,
  by_status: { saved: 6, applied: 9, interview: 2, offer: 1, rejected: 3 },
  required_by_status: {
    saved: { met: 8, total: 17 },
    applied: { met: 17, total: 26 },
    interview: { met: 5, total: 6 },
    offer: { met: 3, total: 3 },
  },
  response_rate: 0.33,
  interview_rate: 0.22,
  offer_rate: 1 / 9,
  weekly_applications: [
    { week: "2026-W20", count: 1 },
    { week: "2026-W21", count: 2 },
    { week: "2026-W22", count: 2 },
    { week: "2026-W23", count: 3 },
    { week: "2026-W24", count: 4 },
    { week: "2026-W25", count: 3 },
  ],
};

export const mockFunnel: TrackerFunnel = {
  stages: [
    { status: "saved", label: tx("Salvas"), count: 18 },
    { status: "applied", label: tx("Aplicadas"), count: 9 },
    { status: "response", label: tx("Com resposta"), count: 3 },
    { status: "interview", label: tx("Entrevistas"), count: 2 },
    { status: "offer", label: tx("Oferta"), count: 1 },
  ],
  conversion_rates: [
    { from: "saved", to: "applied", rate: 0.5 },
    { from: "applied", to: "response", rate: 0.33 },
    { from: "response", to: "interview", rate: 0.66 },
    { from: "interview", to: "offer", rate: 0.5 },
  ],
};

export const mockRequirements: TrackerRequirements = {
  top_requirements: [
    { name: "Python", count: 12, sources: ["LinkedIn", "Gupy"], candidate_has_evidence: true },
    {
      name: "FastAPI",
      count: 8,
      sources: ["LinkedIn", tx("Página de carreira")],
      candidate_has_evidence: true,
    },
    { name: "Docker", count: 7, sources: ["Gupy", "LinkedIn"], candidate_has_evidence: false },
    { name: "SQL", count: 7, sources: ["Gupy"], candidate_has_evidence: true },
    { name: "Cloud", count: 6, sources: ["LinkedIn"], candidate_has_evidence: false },
    { name: "Kubernetes", count: 4, sources: ["LinkedIn"], candidate_has_evidence: false },
  ],
  critical_gaps: [
    {
      name: "Docker",
      count: 7,
      severity: "medium",
      safe_action: tx("Se tiver experiência real, evidencie no currículo."),
    },
    {
      name: "Cloud",
      count: 6,
      severity: "medium",
      safe_action: tx(
        "Tratar como gap real até existir projeto, curso ou experiência verificável.",
      ),
    },
    {
      name: "Kubernetes",
      count: 4,
      severity: "high",
      safe_action: tx("Não declarar sem evidência prática."),
    },
  ],
  requirements_by_source: [
    { source: "LinkedIn", requirement: "Python", count: 6 },
    { source: "LinkedIn", requirement: "Docker", count: 4 },
    { source: "Gupy", requirement: "SQL", count: 5 },
    { source: tx("Página de carreira"), requirement: "FastAPI", count: 3 },
  ],
  trend_over_time: [
    { month: "2026-04", requirement: "Docker", count: 3 },
    { month: "2026-05", requirement: "Docker", count: 5 },
    { month: "2026-06", requirement: "Docker", count: 7 },
  ],
};

export const mockSources: TrackerSources = {
  sources: [
    {
      name: "LinkedIn",
      saved: 8,
      applied: 4,
      interviews: 1,
      required: { met: 14, total: 23 },
      top_requirements: ["Python", "Docker", "SQL"],
    },
    {
      name: "Gupy",
      saved: 5,
      applied: 3,
      interviews: 1,
      required: { met: 11, total: 15 },
      top_requirements: ["SQL", "FastAPI", tx("Testes")],
    },
    {
      name: tx("Página de carreira"),
      saved: 5,
      applied: 2,
      interviews: 0,
      required: { met: 8, total: 14 },
      top_requirements: ["APIs", "Cloud", tx("Observabilidade")],
    },
  ],
};

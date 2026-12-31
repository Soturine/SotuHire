import { tx } from "@/lib/i18n/tx";

export const DEMO_PERSONA_STORAGE_KEY = "sotuhire-demo-persona";

export interface DemoPersona {
  id: string;
  label: string;
  headline: string;
  summary: string;
  domains: string[];
  careerMoments: string[];
  targetRoles: string[];
  seniority: string[];
  locations: string[];
  workModels: string[];
  contractTypes: string[];
  evidence: Array<{
    type: string;
    title: string;
    description: string;
    source: string;
    sourceRef?: string;
    skills: string[];
  }>;
  opportunity: {
    title: string;
    organization: string;
    source: string;
    requirements: string[];
    /** How many of them the evidence above proves. */
    met: number;
  };
  wishlist: { name: string; skills: string[] };
  notification: string;
  context: string;
}

export const DEMO_PERSONAS: DemoPersona[] = [
  {
    id: "engineering-student",
    label: tx("Estudante de Engenharia"),
    headline: tx("Estudante de engenharia com projetos acadêmicos"),
    summary: tx("Busca estágio técnico usando projetos, laboratório e relatórios como evidência."),
    domains: [tx("Engenharia"), tx("Tecnologia")],
    careerMoments: ["estudante", tx("estágio")],
    targetRoles: [tx("Estágio em Engenharia"), tx("Assistente Técnico")],
    seniority: [tx("estágio")],
    locations: [tx("São José dos Campos"), tx("Remoto")],
    workModels: [tx("híbrido"), "remoto"],
    contractTypes: [tx("estágio")],
    evidence: [
      {
        type: "higher_education",
        title: tx("Engenharia em andamento"),
        description: tx("Graduação fictícia com laboratório e projeto integrador."),
        source: "demo_resume",
        skills: [tx("relatórios técnicos"), "Excel", "Python"],
      },
    ],
    opportunity: {
      title: tx("Estágio em Engenharia de Processos"),
      organization: tx("Indústria Exemplo"),
      source: tx("Radar público"),
      requirements: ["Excel", "qualidade", tx("relatórios")],
      met: 2,
    },
    wishlist: { name: tx("Estágios de engenharia"), skills: ["Excel", "qualidade", "Python"] },
    notification: tx("Novo estágio alinhado ao projeto integrador."),
    context: tx("Formação em andamento e projeto acadêmico confirmados."),
  },
  {
    id: "nursing",
    label: tx("Profissional de Enfermagem"),
    headline: tx("Enfermeira assistencial com COREN confirmado"),
    summary: tx("Organiza experiência clínica, registro profissional e educação continuada."),
    domains: [tx("Saúde"), tx("Enfermagem")],
    careerMoments: [tx("experiência formal")],
    targetRoles: [tx("Enfermeira Assistencial"), tx("Enfermeira UTI")],
    seniority: ["pleno"],
    locations: [tx("São Paulo")],
    workModels: ["presencial"],
    contractTypes: ["CLT"],
    evidence: [
      {
        type: "professional_registry",
        title: tx("COREN ativo — exemplo fictício"),
        description: tx("Registro profissional fictício confirmado para a demonstração."),
        source: "demo_manual",
        sourceRef: "demo-coren-001",
        skills: [tx("segurança do paciente"), tx("prontuário")],
      },
    ],
    opportunity: {
      title: tx("Enfermeira UTI"),
      organization: tx("Hospital Exemplo"),
      source: tx("Página pública"),
      requirements: ["COREN", "UTI", tx("segurança do paciente")],
      met: 2,
    },
    wishlist: { name: tx("Enfermagem hospitalar"), skills: ["COREN", "UTI"] },
    notification: tx("Vaga hospitalar com COREN e escala a revisar."),
    context: tx(
      "Registro profissional confirmado; escala e experiência específica precisam de revisão.",
    ),
  },
  {
    id: "researcher",
    label: tx("Pesquisador com Lattes"),
    headline: tx("Pesquisador em dados ambientais e iniciação científica"),
    summary: tx("Conecta Lattes, publicação, projeto de pesquisa e produção técnica ao Perfil."),
    domains: [tx("Pesquisa"), tx("Dados")],
    careerMoments: [tx("iniciação científica"), tx("pós-graduação")],
    targetRoles: [tx("Pesquisador Júnior"), tx("Analista de Pesquisa")],
    seniority: [tx("júnior")],
    locations: [tx("Brasil"), tx("Remoto")],
    workModels: [tx("híbrido")],
    contractTypes: ["bolsa", "CLT"],
    evidence: [
      {
        type: "journal_article",
        title: tx("Artigo fictício sobre dados ambientais"),
        description: tx("Publicação demo importada do Lattes e confirmada manualmente."),
        source: "curriculum_lattes",
        sourceRef: "10.1234/sotuhire.demo",
        skills: ["Python", tx("análise de dados"), tx("escrita científica")],
      },
    ],
    opportunity: {
      title: tx("Bolsa de Pesquisa em Dados"),
      organization: tx("Instituto Exemplo"),
      source: tx("Chamada pública"),
      requirements: ["Python", "Lattes", tx("produção científica")],
      met: 3,
    },
    wishlist: { name: tx("Pesquisa aplicada"), skills: ["Python", "Lattes", tx("estatística")] },
    notification: tx("Chamada de pesquisa relacionada à publicação confirmada."),
    context: tx("Publicação com DOI e projeto de pesquisa confirmados pelo usuário."),
  },
  {
    id: "teacher",
    label: tx("Professor / Licenciatura"),
    headline: tx("Professora licenciada com docência e extensão"),
    summary: tx("Demonstra prática docente, projeto de extensão e formação continuada."),
    domains: [tx("Educação"), tx("Docência")],
    careerMoments: [tx("docência")],
    targetRoles: [tx("Professora de Ciências"), tx("Educadora de Projetos")],
    seniority: ["pleno"],
    locations: ["Campinas"],
    workModels: ["presencial", tx("híbrido")],
    contractTypes: ["CLT", tx("temporário")],
    evidence: [
      {
        type: "teaching_experience",
        title: tx("Projeto de ensino e extensão"),
        description: tx("Oficinas fictícias de ciências com planejamento e avaliação."),
        source: "curriculum_lattes",
        sourceRef: "demo-lattes-teaching",
        skills: [tx("planejamento de aula"), tx("extensão"), tx("avaliação")],
      },
    ],
    opportunity: {
      title: tx("Professora de Ciências"),
      organization: tx("Escola Exemplo"),
      source: tx("Portal público"),
      requirements: ["licenciatura", tx("docência"), "planejamento"],
      met: 2,
    },
    wishlist: { name: tx("Docência e extensão"), skills: ["licenciatura", "planejamento"] },
    notification: tx("Oportunidade docente relacionada ao projeto de extensão."),
    context: tx(
      "Docência e extensão são evidências acadêmicas, não cargos corporativos inventados.",
    ),
  },
  {
    id: "career-transition",
    label: tx("Transição de Carreira"),
    headline: tx("Pessoa em transição com experiência comunitária"),
    summary: tx("Valoriza experiência não formal e competências transferíveis sem criar cargos."),
    domains: [tx("Operações"), tx("Atendimento")],
    careerMoments: [tx("transição")],
    targetRoles: [tx("Assistente de Operações"), tx("Atendimento ao Cliente")],
    seniority: [tx("júnior")],
    locations: ["Recife", tx("Remoto")],
    workModels: ["remoto", tx("híbrido")],
    contractTypes: ["CLT"],
    evidence: [
      {
        type: "volunteer_work",
        title: tx("Organização de feira comunitária"),
        description: tx(
          "Coordenou agenda, comunicação e planilhas em atividade voluntária fictícia.",
        ),
        source: "demo_manual",
        skills: [tx("organização"), tx("comunicação"), "planilhas"],
      },
    ],
    opportunity: {
      title: tx("Assistente de Operações"),
      organization: tx("Serviço Exemplo"),
      source: tx("Importação manual"),
      requirements: [tx("organização"), "Excel", "atendimento"],
      met: 1,
    },
    wishlist: {
      name: tx("Primeira oportunidade formal"),
      skills: [tx("organização"), "atendimento"],
    },
    notification: tx("Vaga júnior com competências transferíveis para revisar."),
    context: tx("Experiência comunitária confirmada; nenhuma experiência formal presumida."),
  },
  {
    id: "public-exam",
    label: tx("Candidato a Concurso"),
    headline: tx("Candidato organizando edital e plano de estudo"),
    summary: tx("Usa Perfil, Exam Fit, checklist e estudo sem automatizar inscrição."),
    domains: [tx("Administração Pública")],
    careerMoments: [tx("concurso público")],
    targetRoles: [tx("Analista Administrativo")],
    seniority: [tx("nível superior")],
    locations: [tx("Brasília")],
    workModels: ["presencial"],
    contractTypes: [tx("estatutário")],
    evidence: [
      {
        type: "higher_education",
        title: tx("Graduação em Administração — demo"),
        description: tx("Formação fictícia confirmada para comparar requisitos do edital."),
        source: "demo_resume",
        skills: [tx("administração"), tx("português"), "Excel"],
      },
    ],
    opportunity: {
      title: tx("Edital 01/2026 — Analista Administrativo"),
      organization: tx("Órgão Exemplo"),
      source: tx("Edital público"),
      requirements: [tx("graduação"), tx("português"), tx("administração pública")],
      met: 2,
    },
    wishlist: {
      name: tx("Concursos administrativos"),
      skills: [tx("português"), tx("administração")],
    },
    notification: tx("Prazo do edital fictício se aproxima; confira a fonte oficial."),
    context: tx("Formação confirmada; documentos, prazos e elegibilidade exigem revisão oficial."),
  },
  {
    id: "designer",
    label: tx("Artista / Design"),
    headline: tx("Designer visual com portfólio público"),
    summary: tx("Organiza projetos visuais, processo criativo e entregas de portfólio."),
    domains: ["Design", tx("Artes")],
    careerMoments: [tx("portfólio")],
    targetRoles: [tx("Designer Visual"), tx("Ilustradora")],
    seniority: [tx("júnior")],
    locations: [tx("Rio de Janeiro"), tx("Remoto")],
    workModels: ["remoto", "freelance"],
    contractTypes: ["PJ", "freelance"],
    evidence: [
      {
        type: "portfolio",
        title: tx("Identidade visual para festival fictício"),
        description: tx("Projeto demo com pesquisa, sistema visual e peças digitais."),
        source: "portfolio_capture",
        sourceRef: "https://portfolio.example/festival",
        skills: [tx("identidade visual"), "Figma", tx("ilustração")],
      },
    ],
    opportunity: {
      title: tx("Designer Visual Júnior"),
      organization: tx("Estúdio Exemplo"),
      source: tx("Portfólio / página pública"),
      requirements: ["Figma", tx("identidade visual"), tx("portfólio")],
      met: 3,
    },
    wishlist: { name: tx("Design e ilustração"), skills: ["Figma", tx("identidade visual")] },
    notification: tx("Projeto de design alinhado a uma oportunidade de portfólio."),
    context: tx("Projeto visual confirmado e fonte pública preservada."),
  },
];

export function getActiveDemoPersona(): DemoPersona {
  if (typeof window === "undefined") return DEMO_PERSONAS[0]!;
  const selected = window.localStorage.getItem(DEMO_PERSONA_STORAGE_KEY);
  return DEMO_PERSONAS.find((persona) => persona.id === selected) ?? DEMO_PERSONAS[0]!;
}

export function setActiveDemoPersona(personaId: string): void {
  if (typeof window === "undefined") return;
  const valid = DEMO_PERSONAS.some((persona) => persona.id === personaId);
  window.localStorage.setItem(DEMO_PERSONA_STORAGE_KEY, valid ? personaId : DEMO_PERSONAS[0]!.id);
}

export function restoreDemoPersona(): void {
  setActiveDemoPersona(DEMO_PERSONAS[0]!.id);
}

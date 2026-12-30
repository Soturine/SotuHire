import { tx } from "@/lib/i18n/tx";
import type { EvidenceNode, PortfolioItem } from "./api";

/** The fictional person of the sample mode: every screen counts these same facts. */
type Row = [
  id: string,
  type: string,
  title: string,
  summary: string,
  source: string,
  status: EvidenceNode["review_status"],
];

const ROWS: Row[] = [
  [
    "aurora",
    "project",
    tx("Projeto Aurora"),
    tx("Painel de dados públicos de transporte, com atualização diária."),
    "portfolio:demo",
    "confirmed",
  ],
  [
    "python",
    "skill",
    "Python",
    tx("Usada no Projeto Aurora e no estágio."),
    "manual:demo",
    "confirmed",
  ],
  [
    "sql",
    "skill",
    tx("Modelagem em SQL"),
    tx("Consultas e modelos do painel de transporte."),
    "manual:demo",
    "confirmed",
  ],
  [
    "estagio",
    "experience",
    tx("Estágio em análise de dados"),
    tx("Relatórios semanais para a equipe de operações, 2024."),
    "resume:demo",
    "confirmed",
  ],
  [
    "graduacao",
    "education",
    tx("Engenharia de Produção"),
    tx("Graduação em andamento, sexto período."),
    "resume:demo",
    "confirmed",
  ],
  [
    "ic",
    "research",
    tx("Iniciação científica"),
    tx("Análise de demanda de ônibus com dados abertos."),
    "lattes:demo",
    "confirmed",
  ],
  [
    "monitoria",
    "teaching",
    tx("Monitoria de Estatística"),
    tx("Dois semestres, turmas de primeiro ano."),
    "lattes:demo",
    "confirmed",
  ],
  [
    "comunicacao",
    "skill",
    tx("Comunicação técnica"),
    tx("Relatórios do estágio e apresentações da pesquisa."),
    "manual:demo",
    "confirmed",
  ],
  [
    "curso-bi",
    "certification",
    tx("Curso de Power BI, 40 horas"),
    tx("Certificado com carga horária e data."),
    "certificate:demo",
    "confirmed",
  ],
  [
    "congresso",
    "publication",
    tx("Resumo para congresso"),
    tx("Lido do Lattes. Falta confirmar se foi aceito."),
    "lattes:demo",
    "candidate",
  ],
  [
    "ingles",
    "knowledge",
    tx("Inglês"),
    tx("O currículo cita inglês, sem o nível."),
    "resume:demo",
    "candidate",
  ],
  [
    "mentoria",
    "volunteering",
    tx("Mentoria voluntária"),
    tx("Lida do currículo, sem organização nem período."),
    "resume:demo",
    "candidate",
  ],
];

export const sampleEvidence: EvidenceNode[] = ROWS.map(
  ([node_id, node_type, title, summary, source, review_status]) => ({
    node_id,
    node_type,
    title,
    summary,
    source_refs: [source],
    review_status,
    confidence: review_status === "confirmed" ? 1 : 0.72,
    sensitive: false,
    updated_at: "2026-08-10T12:00:00Z",
  }),
);

export const samplePortfolio: PortfolioItem[] = [
  {
    portfolio_item_id: "portfolio-demo",
    title: tx("Projeto Aurora"),
    type: "data",
    description: tx("Painel de dados públicos de transporte, com a origem de cada número."),
    role: tx("Engenharia de dados"),
    links: ["https://example.org/aurora"],
    skills: ["Python", "SQL"],
    tools: [],
    evidence_refs: ["aurora", "python", "sql"],
    review_status: "confirmed",
    visibility: "exportable",
  },
  {
    portfolio_item_id: "portfolio-demo-2",
    title: tx("Demanda de ônibus em horário de pico"),
    type: "research",
    description: tx("Pesquisa de iniciação científica com dados abertos da cidade."),
    role: tx("Bolsista"),
    links: [],
    skills: [tx("Estatística")],
    tools: [],
    evidence_refs: ["ic"],
    review_status: "confirmed",
    visibility: "private",
  },
];

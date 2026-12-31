import { tx } from "@/lib/i18n/tx";

/**
 * Readable names for Universal Profile item types and sources. Academic types mirror
 * `_ACADEMIC_TYPE_LABELS` in modules/academic/lattes_parser.py; anything unknown is humanized
 * ("field_work" -> "Field work") instead of shown raw.
 */
const TYPE_LABEL: Record<string, string> = {
  academic_advising: tx("Orientação acadêmica"),
  academic_profile: tx("Perfil acadêmico"),
  artistic_production: tx("Produção artística"),
  application: tx("Candidatura"),
  application_signal: tx("Informação a revisar"),
  award: tx("Prêmio ou título"),
  book: tx("Livro"),
  book_chapter: tx("Capítulo de livro"),
  certificate: tx("Certificação"),
  certification: tx("Certificação"),
  career_goal: tx("Objetivo de carreira"),
  clinical_practice: tx("Prática clínica"),
  cnpq_area: tx("Área CNPq"),
  conference_paper: tx("Trabalho em anais"),
  constraint: tx("Restrição"),
  course: tx("Curso"),
  course_taught: tx("Curso ministrado"),
  curriculum_lattes: tx("Currículo Lattes informado"),
  dataset: tx("Dataset"),
  document: tx("Documento"),
  doctorate: tx("Doutorado"),
  education: tx("Formação"),
  event_participation: tx("Participação em evento"),
  exam_board: tx("Banca"),
  experience: tx("Experiência"),
  extension_activity: tx("Atividade de extensão"),
  extension_project: tx("Projeto de extensão"),
  field_work: tx("Trabalho de campo"),
  freelance_work: tx("Trabalho autônomo"),
  grant: tx("Fomento"),
  higher_education: tx("Formação superior"),
  interview: tx("Entrevista"),
  internship: tx("Estágio"),
  journal_article: tx("Artigo em periódico"),
  laboratory_practice: tx("Prática de laboratório"),
  knowledge: tx("Conhecimento"),
  language: tx("Idioma"),
  language_course: tx("Idioma"),
  lattes_identifier: tx("Identificador Lattes"),
  lecture: tx("Palestra"),
  license: tx("Registro profissional"),
  master_degree: tx("Mestrado"),
  mba: tx("MBA"),
  monitoring: tx("Monitoria"),
  opportunity: tx("Oportunidade"),
  orcid: tx("ORCID"),
  patent: tx("Patente"),
  person: tx("Pessoa"),
  portfolio: tx("Portfólio"),
  portfolio_item: tx("Projeto do portfólio"),
  portfolio_academic: tx("Portfólio acadêmico"),
  postdoc: tx("Pós-doutorado"),
  postgraduate_education: tx("Pós-graduação"),
  presentation: tx("Apresentação de trabalho"),
  professional_bio: tx("Apresentação profissional"),
  professional_registration: tx("Registro profissional"),
  professional_registry: tx("Registro profissional"),
  project: tx("Projeto"),
  publication: tx("Publicação"),
  repository: tx("Repositório"),
  requirement: tx("Requisito"),
  research: tx("Pesquisa"),
  residency: tx("Residência ou internato"),
  research_area: tx("Área ou linha de pesquisa"),
  research_project: tx("Projeto de pesquisa"),
  reviewer_activity: tx("Atividade de revisão"),
  scholarship: tx("Bolsa"),
  scientific_initiation: tx("Iniciação científica"),
  short_course: tx("Curso de curta duração"),
  skill: tx("Competência"),
  skills: tx("Competências"),
  soft_skill: tx("Competência comportamental"),
  software_registration: tx("Registro de software"),
  specialization: tx("Especialização"),
  standard_or_norm: tx("Norma ou NR"),
  target_role: tx("Cargo-alvo"),
  teaching: tx("Ensino"),
  teaching_assistant: tx("Assistência docente"),
  teaching_practice: tx("Prática docente"),
  teaching_experience: tx("Experiência docente"),
  teaching_project: tx("Projeto de docência"),
  technical_education: tx("Formação técnica"),
  technical_production: tx("Produção técnica"),
  technical_report: tx("Relatório técnico"),
  technical_skill: tx("Competência técnica"),
  tool: tx("Ferramenta"),
  volunteering: tx("Voluntariado"),
  volunteer: tx("Voluntariado"),
  volunteer_work: tx("Voluntariado"),
};

/** The areas `modules/profile/extraction.py` guesses, saved without accents. */
const AREA_LABEL: Record<string, string> = {
  Geral: tx("Geral"),
  Saude: tx("Saúde"),
  Direito: tx("Direito"),
  Engenharia: tx("Engenharia"),
  Educacao: tx("Educação"),
  "Artes e Design": tx("Artes e Design"),
  "Pesquisa e Laboratorio": tx("Pesquisa e Laboratório"),
  "Logistica e Transporte": tx("Logística e Transporte"),
  "Turismo e Servicos": tx("Turismo e Serviços"),
  "Administracao e Operacoes": tx("Administração e Operações"),
  "Tecnologia e Dados": tx("Tecnologia e Dados"),
};

const SOURCE_LABEL: Record<string, string> = {
  manual: tx("Informado por você"),
  manual_notes: tx("Notas manuais"),
  manual_text: tx("Texto informado por você"),
  resume: tx("Currículo importado"),
  local_upload: tx("Arquivo enviado"),
  curriculum_lattes: "Lattes",
  lattes: "Lattes",
  portfolio: tx("Portfólio"),
  portfolio_capture: tx("Captura de portfólio"),
  github_capture: "GitHub",
  extension_capture: tx("Extensão do navegador"),
  certificate: tx("Certificado"),
  document: tx("Documento importado"),
  profile: tx("Perfil"),
  ai: tx("Sugestão de IA"),
  fallback: tx("Extração local"),
  demo: tx("Exemplo"),
  demo_resume: tx("Currículo de exemplo"),
  demo_manual: tx("Exemplo informado"),
};

export function humanize(value: string): string {
  const text = value.replaceAll("_", " ").trim();
  return text ? text.charAt(0).toUpperCase() + text.slice(1) : value;
}

export function profileAreaLabel(area: string | null | undefined): string {
  return AREA_LABEL[area ?? ""] ?? area ?? "";
}

export function profileTypeLabel(type: string): string {
  return TYPE_LABEL[type] ?? humanize(type);
}

export function profileSourceLabel(source: string | null | undefined): string {
  if (!source) return tx("Informado por você");
  return SOURCE_LABEL[source] ?? humanize(source);
}

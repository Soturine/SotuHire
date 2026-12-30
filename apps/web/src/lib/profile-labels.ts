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
  award: tx("Prêmio ou título"),
  book: tx("Livro"),
  book_chapter: tx("Capítulo de livro"),
  certificate: tx("Certificação"),
  certification: tx("Certificação"),
  clinical_practice: tx("Prática clínica"),
  cnpq_area: tx("Área CNPq"),
  conference_paper: tx("Trabalho em anais"),
  constraint: tx("Restrição"),
  course: tx("Curso"),
  course_taught: tx("Curso ministrado"),
  curriculum_lattes: tx("Currículo Lattes informado"),
  dataset: tx("Dataset"),
  doctorate: tx("Doutorado"),
  education: tx("Formação"),
  event_participation: tx("Participação em evento"),
  exam_board: tx("Banca"),
  experience: tx("Experiência"),
  extension_project: tx("Projeto de extensão"),
  field_work: tx("Trabalho de campo"),
  grant: tx("Fomento"),
  higher_education: tx("Formação superior"),
  internship: tx("Estágio"),
  journal_article: tx("Artigo em periódico"),
  laboratory_practice: tx("Prática de laboratório"),
  language: tx("Idioma"),
  lattes_identifier: tx("Identificador Lattes"),
  lecture: tx("Palestra"),
  license: tx("Registro profissional"),
  master_degree: tx("Mestrado"),
  mba: tx("MBA"),
  monitoring: tx("Monitoria"),
  orcid: tx("ORCID"),
  patent: tx("Patente"),
  portfolio: tx("Portfólio"),
  portfolio_academic: tx("Portfólio acadêmico"),
  postdoc: tx("Pós-doutorado"),
  postgraduate_education: tx("Pós-graduação"),
  presentation: tx("Apresentação de trabalho"),
  professional_bio: tx("Apresentação profissional"),
  professional_registry: tx("Registro profissional"),
  project: tx("Projeto"),
  publication: tx("Publicação"),
  research_area: tx("Área ou linha de pesquisa"),
  research_project: tx("Projeto de pesquisa"),
  reviewer_activity: tx("Atividade de revisão"),
  scholarship: tx("Bolsa"),
  scientific_initiation: tx("Iniciação científica"),
  short_course: tx("Curso de curta duração"),
  skill: tx("Competência"),
  skills: tx("Competências"),
  software_registration: tx("Registro de software"),
  specialization: tx("Especialização"),
  target_role: tx("Cargo-alvo"),
  teaching_assistant: tx("Assistência docente"),
  teaching_experience: tx("Experiência docente"),
  teaching_project: tx("Projeto de docência"),
  technical_education: tx("Formação técnica"),
  technical_production: tx("Produção técnica"),
  technical_report: tx("Relatório técnico"),
  technical_skill: tx("Competência técnica"),
  volunteer: tx("Voluntariado"),
  volunteer_work: tx("Voluntariado"),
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
  ai: tx("Sugestão de IA"),
  fallback: tx("Extração local"),
  demo: tx("Exemplo"),
  demo_resume: tx("Currículo de exemplo"),
  demo_manual: tx("Exemplo informado"),
};

function humanize(value: string): string {
  const text = value.replaceAll("_", " ").trim();
  return text ? text.charAt(0).toUpperCase() + text.slice(1) : value;
}

export function profileTypeLabel(type: string): string {
  return TYPE_LABEL[type] ?? humanize(type);
}

export function profileSourceLabel(source: string | null | undefined): string {
  if (!source) return tx("Informado por você");
  return SOURCE_LABEL[source] ?? humanize(source);
}

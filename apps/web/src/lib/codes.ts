import { tx } from "@/lib/i18n/tx";
import { humanize } from "@/lib/profile-labels";

/**
 * Words for the codes the API returns. The API contract stays in codes; a person never reads one.
 * An unknown code is written as words ("in_analysis" -> "In analysis"), so a new one still reads.
 */
const STATE: Record<string, string> = {
  accepted: tx("Aceita"),
  active: tx("Em uso"),
  analyzed: tx("Comparada"),
  archived: tx("Arquivada"),
  captured: tx("Salva"),
  tracked: tx("No Tracker"),
  blocked: tx("Bloqueada"),
  cancelled: tx("Cancelada"),
  candidate: tx("Para confirmar"),
  completed: tx("Concluída"),
  confirmed: tx("Confirmada"),
  current: tx("Atual"),
  dismissed: tx("Dispensada"),
  draft: tx("Rascunho"),
  edited: tx("Editada"),
  error: tx("Com erro"),
  failed: tx("Falhou"),
  ignored: tx("Ignorada"),
  in_progress: tx("Em andamento"),
  needs_review: tx("Revisar"),
  new: tx("Nova"),
  offline: tx("Fora do ar"),
  online: tx("Conectada"),
  partial: tx("Parcial"),
  partial_success: tx("Concluída em parte"),
  pending: tx("Pendente"),
  planned: tx("Planejada"),
  preparing: tx("Em preparação"),
  ready: tx("Pronta"),
  rejected: tx("Rejeitada"),
  copied: tx("Copiada"),
  reviewed: tx("Revisada"),
  running: tx("Em execução"),
  sent_manually: tx("Enviada por você"),
  scheduled: tx("Agendada"),
  skipped: tx("Pulada"),
  stale: tx("Desatualizada"),
  success: tx("Concluída"),
};

const LEVEL: Record<string, string> = {
  critical: tx("Crítica"),
  error: tx("Erro"),
  high: tx("Alta"),
  info: tx("Informação"),
  low: tx("Baixa"),
  medium: tx("Média"),
  success: tx("Concluído"),
  warning: tx("Atenção"),
};

const TASK: Record<string, string> = {
  application: tx("Candidatura"),
  certification: tx("Certificação"),
  custom: tx("Outra"),
  document: tx("Documento"),
  follow_up: tx("Retorno"),
  interview: tx("Entrevista"),
  networking: tx("Contatos"),
  project: tx("Projeto"),
  study: tx("Estudo"),
};

const VISIBILITY: Record<string, string> = {
  private: tx("Só para você"),
  exportable: tx("Pode ser compartilhado"),
  "public-link": tx("Tem link público"),
};

const PORTFOLIO: Record<string, string> = {
  academic: tx("Acadêmico"),
  architecture: tx("Arquitetura"),
  audio: tx("Áudio"),
  case_study: tx("Estudo de caso"),
  custom: tx("Outro"),
  data: tx("Dados"),
  design: tx("Design"),
  electronics: tx("Eletrônica"),
  engineering: tx("Engenharia"),
  hardware: tx("Hardware"),
  presentation: tx("Apresentação"),
  publication: tx("Publicação"),
  research: tx("Pesquisa"),
  software: tx("Software"),
  teaching: tx("Ensino"),
  video: tx("Vídeo"),
  visual_art: tx("Arte visual"),
  volunteering: tx("Voluntariado"),
  writing: tx("Escrita"),
};

export const PORTFOLIO_TYPES = Object.keys(PORTFOLIO);

const ACTION: Record<string, string> = {
  create_task: tx("Criar tarefa"),
  archive_evidence: tx("Arquivar evidência"),
  draft_follow_up: tx("Rascunho de retorno"),
  draft_interview_prep: tx("Preparação de entrevista"),
  draft_resume_variant: tx("Variante de currículo"),
};

const SUGGESTION: Record<string, string> = {
  added: tx("texto novo"),
  bullet: tx("frase do currículo"),
  claim: tx("afirmação"),
  coverage: tx("requisito da vaga"),
  edited: tx("texto alterado"),
  profile_fact: tx("fato do Perfil"),
  project_description: tx("descrição de projeto"),
  summary: tx("resumo"),
};

/** The texts of an application, by the name a person would call them. */
const KIT_TEXT: Record<string, string> = {
  headline: tx("Título profissional"),
  professional_summary: tx("Resumo profissional"),
  about_section: tx("Sobre você (LinkedIn)"),
  recruiter_message: tx("Mensagem para quem recruta"),
  cover_letter: tx("Carta de apresentação"),
  why_this_role: tx("Por que esta vaga"),
  project_highlight: tx("Projeto em destaque"),
  manual_checklist: tx("Antes de enviar"),
};

/** How a vacancy got here, shown when its site is not known. */
const COLLECTION: Record<string, string> = {
  browser_assisted_capture: tx("Navegador autorizado"),
  companion_capture: tx("Extensão do navegador"),
  company_career_page: tx("Página de carreira"),
  csv_import: tx("Arquivo CSV"),
  demo_fixture: tx("Dados de exemplo"),
  extension_capture: tx("Extensão do navegador"),
  json_import: tx("Arquivo JSON"),
  manual_text: tx("Colada por você"),
  manual_url: tx("Colada por você"),
  official_api: tx("API oficial"),
  public_exam_manual: tx("Edital / concurso"),
  public_scraping: tx("Página pública"),
  rss: tx("Feed público"),
};

const FIELD: Record<string, string> = {
  body: tx("Texto"),
  description: tx("Descrição"),
  due_at: tx("Prazo"),
  priority: tx("Prioridade"),
  review_status: tx("Situação"),
  status: tx("Situação"),
  summary: tx("Resumo"),
  task_type: tx("Tipo"),
  title: tx("Título"),
};

const read = (map: Record<string, string>) => (code: string | null | undefined) =>
  code ? (map[code] ?? humanize(code)) : "—";

/** Where something is in its life: a task, an interview, a draft, a review. */
export const stateLabel = read(STATE);
/** How much something matters: priority, severity, confidence. */
export const levelLabel = read(LEVEL);
export const visibilityLabel = read(VISIBILITY);
export const portfolioTypeLabel = read(PORTFOLIO);
export const actionLabel = read(ACTION);
/** What a suggestion or a change touches, to go after the name of the section. */
export const kitTextLabel = read(KIT_TEXT);
export const suggestionLabel = read(SUGGESTION);
/** A site address stays as it is; only the known codes become words. */
export const collectionLabel = (name: string) => COLLECTION[name] ?? name;
export const fieldLabel = read(FIELD);

/** A value inside a change preview: known codes become words, anything else stays as written. */
export function valueLabel(field: string, value: string): string {
  if (field === "priority") return levelLabel(value);
  if (field === "status" || field === "review_status") return stateLabel(value);
  if (field === "task_type") return TASK[value] ?? humanize(value);
  return value;
}

const TEMPLATE: Record<string, string> = {
  classic: tx("Clássico"),
  compact: tx("Compacto"),
};

export const templateLabel = (template: { template_id: string; name: string }): string =>
  TEMPLATE[template.template_id] ?? template.name;

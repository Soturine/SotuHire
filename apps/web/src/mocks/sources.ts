// Mock data para a tela "Fontes e Captura" — apenas UI, sem efeitos reais.
import {
  ClipboardPaste,
  Link2,
  FileSpreadsheet,
  Puzzle,
  Radar,
  Plug,
  Monitor,
  type LucideIcon,
} from "lucide-react";
import { tx } from "@/lib/i18n/tx";

export type SourceStatus = "available" | "demo" | "planned" | "future" | "extension" | "api";

export const SOURCE_STATUS_LABEL: Record<SourceStatus, string> = {
  available: tx("Disponível"),
  demo: tx("Demo"),
  planned: tx("Planejado"),
  future: tx("Futuro"),
  extension: tx("Requer extensão local"),
  api: tx("Requer API oficial"),
};

export type SourceCard = {
  id: string;
  title: string;
  description: string;
  cta: string;
  status: SourceStatus;
  icon: LucideIcon;
  to?: string;
  anchor?: string;
  disabled?: boolean;
};

export const SOURCE_CARDS: SourceCard[] = [
  {
    id: "paste",
    title: tx("Colar vaga manualmente"),
    description: tx("Cole o texto da vaga para análise imediata."),
    cta: tx("Colar vaga"),
    status: "available",
    icon: ClipboardPaste,
    to: "/job",
  },
  {
    id: "link",
    title: tx("Colar link da vaga"),
    description: tx("Salve o link junto da vaga para referência e rastreamento."),
    cta: tx("Adicionar link"),
    status: "available",
    icon: Link2,
    to: "/job",
  },
  {
    id: "import",
    title: tx("Importar CSV/JSON"),
    description: tx("Importe listas de vagas exportadas manualmente."),
    cta: tx("Importar arquivo"),
    status: "available",
    icon: FileSpreadsheet,
  },
  {
    id: "authenticated-browser",
    title: tx("Navegador autenticado autorizado"),
    description: tx(
      "Use o Chromium dedicado do SotuHire para uma sessão autorizada, com login manual e limites explícitos.",
    ),
    cta: tx("Ver fluxo local"),
    status: "available",
    icon: Monitor,
    anchor: "#authenticated-browser",
  },
  {
    id: "extension",
    title: tx("Captura assistida via extensão"),
    description: tx(
      "Use a extensão/local companion para capturar informações visíveis da página, com ação manual do usuário.",
    ),
    cta: tx("Ver extensão"),
    status: "extension",
    icon: Puzzle,
  },
  {
    id: "radar",
    title: tx("Radar de vagas públicas"),
    description: tx(
      "Buscar oportunidades em fontes públicas e páginas abertas, respeitando limites e regras.",
    ),
    cta: tx("Configurar radar"),
    status: "available",
    icon: Radar,
    to: "/radar",
  },
  {
    id: "apis",
    title: tx("APIs oficiais e integrações"),
    description: tx("Conectar integrações oficiais quando disponíveis."),
    cta: tx("Ver integrações"),
    status: "api",
    icon: Plug,
    disabled: true,
  },
];

export const SOURCE_FLOW = [
  tx("Capturar ou importar vaga"),
  tx("Extrair requisitos"),
  tx("Comparar com currículo"),
  tx("Salvar em Candidaturas"),
  tx("Acompanhar métricas em Inteligência"),
];

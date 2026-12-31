import { useQuery } from "@tanstack/react-query";
import { useApi } from "@/lib/api/hooks";
import { useApiMode } from "@/lib/api/mode";
import { isLocalServer, providerName } from "@/lib/api/provider-name";
import { tx } from "@/lib/i18n/tx";

/** The model the person turned on and allowed for ATS, or null when only the rules answer. */
export function useAiReader(): { name: string; onThisComputer: boolean } | null {
  const api = useApi();
  const { mode, baseUrl } = useApiMode();
  const settings = useQuery({
    queryKey: ["ai-settings", mode, baseUrl],
    queryFn: () => api.aiSettings(),
    retry: false,
  }).data;
  if (!settings?.use_ai || !settings.allow_ats || !settings.configured) return null;
  if (settings.provider === "local") return null;
  return {
    name: providerName(settings.provider),
    onThisComputer: isLocalServer(settings.provider),
  };
}

export const whatIsSent = (reader: NonNullable<ReturnType<typeof useAiReader>>) =>
  reader.onThisComputer
    ? tx`As linhas do currículo, sem as de contato, e os requisitos em aberto vão para ${reader.name}, neste computador.`
    : tx`As linhas do currículo, sem as de contato, e os requisitos em aberto são enviados para ${reader.name}.`;

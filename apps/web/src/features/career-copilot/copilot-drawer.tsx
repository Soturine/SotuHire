import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { Link } from "@tanstack/react-router";
import { ArrowRight, Bot, CheckCircle2, Compass, Eye, ShieldCheck } from "lucide-react";
import { useState } from "react";

import { Button } from "@/components/ui/button";
import {
  Sheet,
  SheetContent,
  SheetDescription,
  SheetHeader,
  SheetTitle,
  SheetTrigger,
} from "@/components/ui/sheet";
import { v2Api, type NextBestAction } from "./api";
import { IntentPlan } from "./intent-plan";
import { useApiMode } from "@/lib/api/mode";
import { ErrorState } from "@/components/states";
import { entryFor } from "@/lib/navigation";
import { toast } from "@/lib/notify";
import { usePreferences } from "@/lib/preferences";
import { actionCopy } from "@/lib/recommendations";
import { tx } from "@/lib/i18n/tx";

export function CopilotDrawer({ pathname }: { pathname: string }) {
  const { mode, baseUrl } = useApiMode();
  const { locale, t } = usePreferences();
  const pt = locale === "pt-BR";
  const entry = entryFor(pathname);
  const [proposed, setProposed] = useState<Set<string>>(new Set());
  const client = useQueryClient();
  const [open, setOpen] = useState(false);
  const state = useQuery({
    queryKey: ["v2", "career-state", mode, baseUrl],
    queryFn: () => v2Api(mode, baseUrl).careerState(),
    enabled: open,
  });
  const propose = useMutation({
    // The task says what to do and how much it matters, so it still makes sense weeks later.
    mutationFn: (action: NextBestAction) =>
      v2Api(mode, baseUrl).createProposal({
        tool_id: "create_task",
        input: {
          title: actionCopy(action.type, locale).title,
          task_type: "custom",
          priority: action.urgency === "critical" ? "high" : action.urgency,
        },
        reason: action.reason,
      }),
    onSuccess: (_data, action) => {
      setProposed((current) => new Set(current).add(action.action_id));
      toast.success(
        pt
          ? "Proposta criada. Ela espera sua decisão em Aprovações; nada foi executado."
          : "Proposal created. It waits for your decision in Approvals; nothing ran.",
      );
      return client.invalidateQueries({ queryKey: ["v2", "approvals", mode, baseUrl] });
    },
    onError: (error: Error) => toast.error(error.message),
  });
  return (
    <Sheet open={open} onOpenChange={setOpen}>
      <SheetTrigger asChild>
        <Button
          variant="outline"
          size="sm"
          aria-label={pt ? "Abrir Copilot contextual" : "Open contextual Copilot"}
        >
          <Bot /> <span className="hidden md:inline">{tx("Copilot")}</span>
        </Button>
      </SheetTrigger>
      <SheetContent className="w-full overflow-y-auto sm:max-w-lg">
        <SheetHeader>
          <SheetTitle className="flex items-center gap-2">
            <Compass className="text-accent-strong" />
            {pt ? "Copilot sob sua aprovação" : "Human-approved Copilot"}
          </SheetTitle>
          <SheetDescription>
            {pt
              ? `Contexto: ${entry ? t(entry.label) : pathname}. Ele propõe; você decide e executa.`
              : `Context: ${entry ? t(entry.label) : pathname}. It proposes; you decide and run.`}
          </SheetDescription>
        </SheetHeader>
        <div className="mt-6 space-y-5 px-4 pb-6">
          {state.isError ? (
            <ErrorState error={state.error} onRetry={() => state.refetch()} />
          ) : null}
          <IntentPlan onNavigate={() => setOpen(false)} />
          <div className="rounded-xl border bg-surface-accent/60 p-4">
            <div className="flex items-center gap-2 text-sm font-medium">
              <Eye className="h-4 w-4 text-accent-strong" />
              {pt ? "O que foi considerado" : "What was considered"}
            </div>
            <p className="mt-2 text-xs text-muted-foreground">
              {state.data
                ? tx`${state.data.confirmed_facts} [fato confirmado|fatos confirmados] e ${state.data.facts_to_review} para revisar.`
                : tx("Carregando contexto mínimo…")}
            </p>
            <p className="mt-2 text-xs text-muted-foreground">
              <ShieldCheck className="mr-1 inline h-3.5 w-3.5" />
              {pt
                ? "Dados sensíveis e claims não confirmados não são enviados externamente por padrão."
                : "Sensitive data and unconfirmed claims are not externally shared by default."}
            </p>
          </div>
          <div>
            <h3 className="mb-3 font-semibold">
              {pt ? "Sugestões no contexto" : "Contextual suggestions"}
            </h3>
            {state.data?.recommendation_candidates.length === 0 && (
              <p className="text-sm text-muted-foreground">
                {pt ? "Nada pede sua atenção agora." : "Nothing needs your attention now."}
              </p>
            )}
            <div className="space-y-3">
              {state.data?.recommendation_candidates.slice(0, 4).map((action) => (
                <article key={action.action_id} className="rounded-xl border bg-card p-4">
                  <div className="flex items-start gap-3">
                    <CheckCircle2 className="mt-0.5 h-4 w-4 shrink-0 text-accent-strong" />
                    <div className="min-w-0 flex-1">
                      <h4 className="text-sm font-semibold">
                        {actionCopy(action.type, locale).title}
                      </h4>
                      <p className="mt-1 text-xs text-muted-foreground">{action.reason}</p>
                      <p className="mt-2 text-xs">
                        <strong>{pt ? "Impacto" : "Impact"}:</strong> {action.impact}
                      </p>
                      {proposed.has(action.action_id) ? (
                        <Link
                          to="/approvals"
                          onClick={() => setOpen(false)}
                          className="mt-3 inline-flex items-center gap-1 text-xs font-medium text-accent-strong underline-offset-4 hover:underline"
                        >
                          {pt ? "Ver em Aprovações" : "See in Approvals"}
                          <ArrowRight aria-hidden className="h-3.5 w-3.5" />
                        </Link>
                      ) : (
                        <Button
                          className="mt-3"
                          size="sm"
                          variant="outline"
                          onClick={() => propose.mutate(action)}
                          disabled={propose.isPending}
                        >
                          {pt ? "Criar proposta" : "Create proposal"}
                        </Button>
                      )}
                    </div>
                  </div>
                </article>
              ))}
            </div>
          </div>
        </div>
      </SheetContent>
    </Sheet>
  );
}

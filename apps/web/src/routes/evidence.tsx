import { createFileRoute } from "@tanstack/react-router";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { Check, X } from "lucide-react";

import { AppShell } from "@/components/app-shell";
import { PageTabs } from "@/components/page-tabs";
import { ProofStrip } from "@/components/proof-strip";
import { ErrorState, LoadingState } from "@/components/states";
import { Button } from "@/components/ui/button";
import { v2Api, type EvidenceNode } from "@/features/career-copilot/api";
import { useApiMode } from "@/lib/api/mode";
import { tx } from "@/lib/i18n/tx";
import { toast } from "@/lib/notify";
import { profileSourceLabel, profileTypeLabel } from "@/lib/profile-labels";
import { cn } from "@/lib/utils";

export const Route = createFileRoute("/evidence")({ component: EvidenceInbox });

const GROUPS: { status: EvidenceNode["review_status"]; label: string; empty: string }[] = [
  {
    status: "candidate",
    label: tx("Para confirmar"),
    empty: tx("Nada para confirmar. O que for lido de um arquivo novo aparece aqui."),
  },
  {
    status: "confirmed",
    label: tx("Confirmadas"),
    empty: tx("Nenhuma confirmada ainda. Só as confirmadas entram no currículo."),
  },
  {
    status: "stale",
    label: tx("Desatualizadas"),
    empty: tx("Nenhuma desatualizada. Uma evidência vem para cá quando a origem dela muda."),
  },
  {
    status: "rejected",
    label: tx("Rejeitadas"),
    empty: tx("Nenhuma rejeitada."),
  },
];

function EvidenceInbox() {
  const { mode, baseUrl } = useApiMode();
  const queryClient = useQueryClient();
  const evidence = useQuery({
    queryKey: ["v2", "evidence", mode, baseUrl],
    queryFn: () => v2Api(mode, baseUrl).evidence(),
  });
  const review = useMutation({
    mutationFn: ({ id, status }: { id: string; status: EvidenceNode["review_status"] }) =>
      v2Api(mode, baseUrl).reviewEvidence(id, status),
    onSuccess: () => queryClient.invalidateQueries({ queryKey: ["v2"] }),
    onError: (error: Error) => toast.error(error.message),
  });
  const items = evidence.data ?? [];
  const inGroup = (status: string) => items.filter((item) => item.review_status === status);
  return (
    <AppShell
      title={tx("Evidências")}
      description={tx(
        "O que foi lido dos seus arquivos e páginas só vira fato depois que você confirma.",
      )}
    >
      {evidence.isError ? (
        <ErrorState error={evidence.error} onRetry={() => evidence.refetch()} />
      ) : evidence.isLoading ? (
        <LoadingState label={tx("Abrindo suas evidências…")} />
      ) : (
        <div className="max-w-4xl space-y-8">
          <ProofStrip
            size="lg"
            label={tx("Evidências")}
            proven={inGroup("confirmed").length}
            pending={inGroup("candidate").length + inGroup("stale").length}
          />
          <PageTabs
            label={tx("Situação das evidências")}
            tabs={GROUPS.map((group) => {
              const list = inGroup(group.status);
              return {
                id: group.status,
                label: group.label,
                count: list.length,
                content: list.length ? (
                  <ul className="divide-y">
                    {list.map((item) => (
                      <EvidenceRow
                        key={item.node_id}
                        item={item}
                        busy={review.isPending}
                        onReview={(status) => review.mutate({ id: item.node_id, status })}
                      />
                    ))}
                  </ul>
                ) : (
                  <p className="max-w-prose py-4 text-muted-foreground">{group.empty}</p>
                ),
              };
            })}
          />
        </div>
      )}
    </AppShell>
  );
}

function EvidenceRow({
  item,
  busy,
  onReview,
}: {
  item: EvidenceNode;
  busy: boolean;
  onReview: (status: EvidenceNode["review_status"]) => void;
}) {
  const source = item.source_refs[0];
  return (
    <li className="flex flex-col gap-x-8 gap-y-3 py-5 first:pt-0 sm:flex-row sm:items-start">
      <article
        className={cn(
          "min-w-0 flex-1 border-l-[3px] pl-4",
          item.review_status === "confirmed"
            ? "border-accent"
            : item.review_status === "rejected"
              ? "border-rule"
              : "border-warning",
        )}
      >
        <p className="text-sm text-muted-foreground">{profileTypeLabel(item.node_type)}</p>
        <h2 className="voice-document mt-0.5 text-lg font-semibold">{item.title}</h2>
        <p className="mt-1 max-w-prose text-sm">
          {item.summary || (
            <span className="text-muted-foreground">{tx("Sem resumo na origem.")}</span>
          )}
        </p>
        <p className="mt-2 flex flex-wrap gap-x-5 gap-y-1 text-xs text-muted-foreground">
          {source ? (
            <span>{tx`Origem: ${profileSourceLabel(source.split(":")[0])}`}</span>
          ) : (
            <span>{tx("Origem não registrada")}</span>
          )}
          {item.review_status === "candidate" ? (
            <span>{tx`Leitura automática com ${Math.round(item.confidence * 100)}% de certeza`}</span>
          ) : null}
        </p>
      </article>
      {item.review_status === "candidate" ? (
        <div className="flex shrink-0 gap-2">
          <Button
            size="sm"
            disabled={busy}
            aria-label={tx`Confirmar ${item.title}`}
            onClick={() => onReview("confirmed")}
          >
            <Check aria-hidden /> {tx("Confirmar")}
          </Button>
          <Button
            size="sm"
            variant="outline"
            disabled={busy}
            aria-label={tx`Rejeitar ${item.title}`}
            onClick={() => onReview("rejected")}
          >
            <X aria-hidden /> {tx("Rejeitar")}
          </Button>
        </div>
      ) : null}
    </li>
  );
}

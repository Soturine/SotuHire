import { Check, ClipboardCopy, Download, Pencil, RefreshCw, RotateCcw } from "lucide-react";
import { useState } from "react";

import { SectionCard } from "@/components/section-card";
import { Button } from "@/components/ui/button";
import type { ApplicationKit, ApplicationKitItem } from "@/lib/api/types";
import { kitTextLabel } from "@/lib/codes";
import { tx } from "@/lib/i18n/tx";
import { toast } from "@/lib/notify";
import { cn } from "@/lib/utils";
import { answered } from "./stages";

const STATUS_LABEL: Record<ApplicationKitItem["status"], string> = {
  pending: tx("Rascunho"),
  accepted: tx("Aprovado"),
  edited: tx("Aprovado com o seu texto"),
  rejected: tx("Descartado"),
  stale: tx("Desatualizado"),
};

type Review = (
  item: ApplicationKitItem,
  status: ApplicationKitItem["status"],
  editedContent?: string,
) => void;

export const kitText = (item: ApplicationKitItem) => item.edited_content || item.content;

export function ApplicationKitReview({
  kit,
  pending,
  onRegenerate,
  onReview,
}: {
  kit: ApplicationKit;
  pending: boolean;
  onRegenerate: () => void;
  onReview: Review;
}) {
  const approved = kit.items.filter((item) => answered(item.status));

  function save(): void {
    const text = approved.map((item) => `${kitTextLabel(item.type)}\n\n${kitText(item)}`);
    const href = URL.createObjectURL(
      new Blob([text.join("\n\n\n")], { type: "text/plain;charset=utf-8" }),
    );
    const link = document.createElement("a");
    link.href = href;
    link.download = "sotuhire-textos.txt";
    link.click();
    window.setTimeout(() => URL.revokeObjectURL(href), 0);
  }

  return (
    <SectionCard
      title={tx("Textos para esta candidatura")}
      description={tx(
        "Rascunhos montados com frases que você já confirmou. Revise, ajuste ao seu jeito e copie. Nada é enviado.",
      )}
      actions={
        <div className="flex flex-wrap gap-2">
          <Button size="sm" variant="outline" onClick={save} disabled={!approved.length}>
            <Download aria-hidden /> {tx("Baixar aprovados")}
          </Button>
          <Button size="sm" variant="ghost" onClick={onRegenerate} disabled={pending}>
            <RefreshCw aria-hidden className={cn(pending && "animate-spin")} />
            {tx("Refazer rascunhos")}
          </Button>
        </div>
      }
    >
      {kit.stale_reason && (
        <p className="mb-4 text-sm text-warning-strong">
          {tx("A vaga ou o currículo mudou depois destes textos. Refaça os rascunhos.")}
        </p>
      )}
      <ul className="divide-y" data-testid="application-kit-review">
        {kit.items.map((item) => (
          <KitText key={item.item_id} item={item} pending={pending} onReview={onReview} />
        ))}
      </ul>
    </SectionCard>
  );
}

function KitText({
  item,
  pending,
  onReview,
}: {
  item: ApplicationKitItem;
  pending: boolean;
  onReview: Review;
}) {
  const [draft, setDraft] = useState<string | null>(null);
  const label = kitTextLabel(item.type);
  const approved = answered(item.status);
  const reminder = item.type === "manual_checklist";
  const text = kitText(item);

  async function copy(): Promise<void> {
    await navigator.clipboard.writeText(text);
    toast.success(tx`${label}: copiado.`);
  }

  return (
    <li className="grid gap-x-8 gap-y-3 py-6 first:pt-1 lg:grid-cols-[13rem_1fr]">
      <div>
        <h3 className="font-semibold">{label}</h3>
        {text && !reminder && (
          <p className={cn("text-sm text-muted-foreground", approved && "text-success-strong")}>
            {STATUS_LABEL[item.status]}
          </p>
        )}
      </div>
      <div className="min-w-0 space-y-3">
        {draft !== null ? (
          <textarea
            aria-label={tx`Editar: ${label}`}
            value={draft}
            onChange={(event) => setDraft(event.target.value)}
            rows={Math.min(16, draft.split("\n").length + 3)}
            className="w-full max-w-prose rounded-lg border border-input bg-card p-3 leading-7"
          />
        ) : (
          text && (
            <p
              className={cn(
                "max-w-prose whitespace-pre-line leading-7",
                item.status === "rejected" && "text-muted-foreground line-through",
              )}
            >
              {text}
            </p>
          )
        )}
        {item.warnings.map((warning) => (
          <p key={warning} className="max-w-prose text-sm text-muted-foreground">
            {warning}
          </p>
        ))}
        {draft !== null ? (
          <div className="flex flex-wrap gap-2">
            <Button
              size="sm"
              disabled={!draft.trim() || pending}
              onClick={() => {
                onReview(item, "edited", draft);
                setDraft(null);
              }}
            >
              <Check aria-hidden /> {tx("Aprovar o meu texto")}
            </Button>
            <Button size="sm" variant="ghost" onClick={() => setDraft(null)}>
              {tx("Cancelar")}
            </Button>
          </div>
        ) : (
          text &&
          !reminder && (
            <div className="flex flex-wrap gap-2">
              {approved ? (
                <Button size="sm" onClick={() => void copy()}>
                  <ClipboardCopy aria-hidden /> {tx("Copiar")}
                </Button>
              ) : (
                <Button size="sm" disabled={pending} onClick={() => onReview(item, "accepted")}>
                  <Check aria-hidden /> {tx("Aprovar")}
                </Button>
              )}
              <Button size="sm" variant="outline" disabled={pending} onClick={() => setDraft(text)}>
                <Pencil aria-hidden /> {tx("Editar")}
              </Button>
              {item.status === "pending" ? (
                <Button
                  size="sm"
                  variant="ghost"
                  disabled={pending}
                  onClick={() => onReview(item, "rejected")}
                >
                  {tx("Descartar")}
                </Button>
              ) : (
                <Button
                  size="sm"
                  variant="ghost"
                  disabled={pending}
                  onClick={() => onReview(item, "pending")}
                >
                  <RotateCcw aria-hidden /> {tx("Desfazer")}
                </Button>
              )}
            </div>
          )
        )}
      </div>
    </li>
  );
}

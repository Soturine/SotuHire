import { createFileRoute } from "@tanstack/react-router";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { ExternalLink, Loader2, Pencil, Plus, Trash2 } from "lucide-react";
import { useState } from "react";

import { AppShell } from "@/components/app-shell";
import { Field, controlClass, textareaClass } from "@/components/field";
import { ProofStrip } from "@/components/proof-strip";
import { EmptyState, ErrorState, LoadingState } from "@/components/states";
import {
  AlertDialog,
  AlertDialogAction,
  AlertDialogCancel,
  AlertDialogContent,
  AlertDialogDescription,
  AlertDialogFooter,
  AlertDialogHeader,
  AlertDialogTitle,
  AlertDialogTrigger,
} from "@/components/ui/alert-dialog";
import { Button } from "@/components/ui/button";
import {
  Dialog,
  DialogContent,
  DialogDescription,
  DialogFooter,
  DialogHeader,
  DialogTitle,
} from "@/components/ui/dialog";
import { v2Api, type PortfolioItem } from "@/features/career-copilot/api";
import { useApiMode } from "@/lib/api/mode";
import { PORTFOLIO_TYPES, portfolioTypeLabel, visibilityLabel } from "@/lib/codes";
import { tx } from "@/lib/i18n/tx";
import { toast } from "@/lib/notify";
import { cn } from "@/lib/utils";

export const Route = createFileRoute("/portfolio")({ component: PortfolioPage });

function PortfolioPage() {
  const { mode, baseUrl } = useApiMode();
  const [form, setForm] = useState<PortfolioItem | "new" | null>(null);
  const add = () => setForm("new");
  const items = useQuery({
    queryKey: ["v2", "portfolio", mode, baseUrl],
    queryFn: () => v2Api(mode, baseUrl).portfolio(),
  });
  const list = items.data ?? [];
  const proven = list.filter((item) => item.evidence_refs.length).length;
  const open = list.filter((item) => item.visibility !== "private").length;
  return (
    <AppShell
      title={tx("Portfólio")}
      description={tx("Projetos, pesquisa, design, ensino e produção, cada um com sua prova.")}
      actions={
        <Button onClick={add}>
          <Plus aria-hidden /> {tx("Adicionar projeto")}
        </Button>
      }
    >
      {form && (
        <ProjectDialog item={form === "new" ? undefined : form} onClose={() => setForm(null)} />
      )}
      {items.isError ? (
        <ErrorState error={items.error} onRetry={() => items.refetch()} />
      ) : items.isLoading ? (
        <LoadingState label={tx("Abrindo seu portfólio…")} />
      ) : !list.length ? (
        <EmptyState
          title={tx("Nenhum projeto no portfólio")}
          description={tx(
            "Adicione um trabalho seu e ligue as evidências que o comprovam. Vale pesquisa, aula, design ou código.",
          )}
          action={<Button onClick={add}>{tx("Adicionar projeto")}</Button>}
        />
      ) : (
        <div className="max-w-5xl space-y-8">
          <div>
            <ProofStrip
              size="lg"
              label={tx("Projetos do portfólio")}
              proven={proven}
              pending={list.length - proven}
            />
            <p className="mt-3 text-base">
              {tx`${proven} de ${list.length} com evidência ligada. ${open} podem ser compartilhados.`}
            </p>
          </div>
          <ul className="grid gap-x-12 gap-y-10 md:grid-cols-2">
            {list.map((item) => (
              <li key={item.portfolio_item_id}>
                <Project item={item} onEdit={() => setForm(item)} />
              </li>
            ))}
          </ul>
        </div>
      )}
    </AppShell>
  );
}

const EMPTY = { title: "", type: "software", role: "", description: "", link: "", skills: "" };

function ProjectDialog({ item, onClose }: { item?: PortfolioItem; onClose: () => void }) {
  const { mode, baseUrl } = useApiMode();
  const client = useQueryClient();
  const [form, setForm] = useState(
    item ? { ...item, link: item.links[0] ?? "", skills: item.skills.join(", ") } : EMPTY,
  );
  const [proofs, setProofs] = useState<string[]>(item?.evidence_refs ?? []);
  const [shareable, setShareable] = useState(Boolean(item && item.visibility !== "private"));
  const [touched, setTouched] = useState(false);
  const evidence = useQuery({
    queryKey: ["v2", "evidence", mode, baseUrl],
    queryFn: () => v2Api(mode, baseUrl).evidence(),
  });
  const confirmed = (evidence.data ?? []).filter(
    (item) => item.review_status === "confirmed" && !item.sensitive,
  );
  const save = useMutation({
    mutationFn: () => {
      const draft = {
        title: form.title.trim(),
        type: form.type,
        role: form.role.trim(),
        description: form.description.trim(),
        links: [form.link.trim(), ...(item?.links.slice(1) ?? [])].filter(Boolean),
        skills: form.skills
          .split(",")
          .map((skill) => skill.trim())
          .filter(Boolean),
        evidence_refs: proofs,
        visibility: !shareable
          ? "private"
          : item && item.visibility !== "private"
            ? item.visibility
            : "exportable",
      };
      const api = v2Api(mode, baseUrl);
      return item
        ? api.updatePortfolioItem(item.portfolio_item_id, draft)
        : api.addPortfolioItem(draft);
    },
    onSuccess: () => {
      toast.success(item ? tx("Projeto atualizado.") : tx("Projeto adicionado ao portfólio."));
      onClose();
      void client.invalidateQueries({ queryKey: ["v2"] });
    },
    onError: (error: Error) => toast.error(error.message),
  });
  const titleError = touched && !form.title.trim() ? tx("Dê um nome ao projeto.") : null;
  const linkError =
    form.link.trim() && !/^https?:\/\/[^\s.]+\.[^\s]+$/.test(form.link.trim())
      ? tx("Use o endereço completo, com https://")
      : null;
  const set = (key: keyof typeof EMPTY) => (event: { target: { value: string } }) =>
    setForm({ ...form, [key]: event.target.value });
  return (
    <Dialog open onOpenChange={(open) => !open && onClose()}>
      <DialogContent className="max-h-[92vh] overflow-y-auto sm:max-w-xl">
        <DialogHeader>
          <DialogTitle>{item ? tx("Editar projeto") : tx("Adicionar projeto")}</DialogTitle>
          <DialogDescription>
            {tx("Diga o que foi feito e marque as evidências que comprovam.")}
          </DialogDescription>
        </DialogHeader>
        <form
          className="grid gap-4"
          noValidate
          onSubmit={(event) => {
            event.preventDefault();
            setTouched(true);
            if (form.title.trim() && !linkError) save.mutate();
          }}
        >
          <div className="grid gap-4 sm:grid-cols-[2fr_1fr]">
            <Field label={tx("Nome do projeto")} error={titleError}>
              {(control) => (
                <input
                  {...control}
                  value={form.title}
                  onChange={set("title")}
                  className={controlClass}
                  autoFocus
                />
              )}
            </Field>
            <Field label={tx("Tipo")}>
              {(control) => (
                <select
                  {...control}
                  value={form.type}
                  onChange={set("type")}
                  className={controlClass}
                >
                  {PORTFOLIO_TYPES.map((type) => (
                    <option key={type} value={type}>
                      {portfolioTypeLabel(type)}
                    </option>
                  ))}
                </select>
              )}
            </Field>
          </div>
          <Field label={tx("Seu papel")} optional>
            {(control) => (
              <input
                {...control}
                value={form.role}
                onChange={set("role")}
                className={controlClass}
              />
            )}
          </Field>
          <Field label={tx("O que você fez")}>
            {(control) => (
              <textarea
                {...control}
                value={form.description}
                onChange={set("description")}
                className={textareaClass}
                rows={3}
              />
            )}
          </Field>
          <div className="grid gap-4 sm:grid-cols-2">
            <Field label={tx("Link")} optional error={linkError}>
              {(control) => (
                <input
                  {...control}
                  type="url"
                  value={form.link}
                  onChange={set("link")}
                  className={controlClass}
                />
              )}
            </Field>
            <Field label={tx("Competências usadas")} hint={tx("Separe por vírgulas.")} optional>
              {(control) => (
                <input
                  {...control}
                  value={form.skills}
                  onChange={set("skills")}
                  className={controlClass}
                />
              )}
            </Field>
          </div>
          <fieldset>
            <legend className="text-sm font-medium">{tx("Evidências que comprovam")}</legend>
            {confirmed.length ? (
              <ul className="mt-2 max-h-44 space-y-1 overflow-y-auto rounded-lg border p-2">
                {confirmed.map((item) => (
                  <li key={item.node_id}>
                    <label className="flex items-center gap-2.5 rounded-md px-2 py-1.5 text-sm hover:bg-surface-muted">
                      <input
                        type="checkbox"
                        checked={proofs.includes(item.node_id)}
                        onChange={(event) =>
                          setProofs((current) =>
                            event.target.checked
                              ? [...current, item.node_id]
                              : current.filter((id) => id !== item.node_id),
                          )
                        }
                      />
                      <span className="voice-document">{item.title}</span>
                    </label>
                  </li>
                ))}
              </ul>
            ) : (
              <p className="mt-1 text-sm text-muted-foreground">
                {tx(
                  "Você ainda não tem fatos confirmados. Confirme em Evidências para poder ligar aqui.",
                )}
              </p>
            )}
          </fieldset>
          <label className="flex items-center gap-2.5 text-sm">
            <input
              type="checkbox"
              checked={shareable}
              onChange={(event) => setShareable(event.target.checked)}
            />
            {tx("Pode ser compartilhado")}
          </label>
          <DialogFooter>
            <Button type="button" variant="outline" onClick={onClose}>
              {tx("Cancelar")}
            </Button>
            <Button type="submit" disabled={save.isPending}>
              {save.isPending ? <Loader2 aria-hidden className="animate-spin" /> : null}
              {item ? tx("Salvar") : tx("Adicionar projeto")}
            </Button>
          </DialogFooter>
        </form>
      </DialogContent>
    </Dialog>
  );
}

function Project({ item, onEdit }: { item: PortfolioItem; onEdit: () => void }) {
  const { mode, baseUrl } = useApiMode();
  const client = useQueryClient();
  const remove = useMutation({
    mutationFn: async () => {
      await v2Api(mode, baseUrl).removePortfolioItem(item.portfolio_item_id);
    },
    onSuccess: () => {
      toast.success(tx("Projeto removido do portfólio."));
      void client.invalidateQueries({ queryKey: ["v2"] });
    },
    onError: (error: Error) => toast.error(error.message),
  });
  return (
    <article
      className={cn(
        "border-l-[3px] pl-4",
        item.evidence_refs.length ? "border-accent" : "border-warning",
      )}
    >
      <p className="text-sm text-muted-foreground">{portfolioTypeLabel(item.type)}</p>
      <h2 className="voice-document mt-0.5 text-xl font-semibold">{item.title}</h2>
      {item.role ? <p className="text-sm text-muted-foreground">{item.role}</p> : null}
      <p className="mt-3 text-base">{item.description}</p>
      {item.skills.length ? (
        <ul className="mt-3 flex flex-wrap gap-1.5" aria-label={tx("Competências")}>
          {item.skills.map((skill) => (
            <li key={skill} className="rounded-md bg-surface-accent px-2 py-0.5 text-sm">
              {skill}
            </li>
          ))}
        </ul>
      ) : null}
      <div className="mt-3 flex flex-wrap items-center gap-x-5 gap-y-1 text-sm text-muted-foreground">
        <span>
          {item.evidence_refs.length
            ? tx`${item.evidence_refs.length} [evidência|evidências]`
            : tx("Sem evidência ligada")}
        </span>
        <span>{visibilityLabel(item.visibility)}</span>
        {item.links.map((link) => (
          <a
            key={link}
            href={link}
            target="_blank"
            rel="noreferrer"
            className="inline-flex items-center gap-1 font-medium text-accent-strong hover:underline"
          >
            {hostOf(link)} <ExternalLink aria-hidden className="h-3.5 w-3.5" />
          </a>
        ))}
      </div>
      <div className="mt-2 flex gap-1">
        <Button size="sm" variant="ghost" onClick={onEdit} aria-label={tx`Editar “${item.title}”`}>
          <Pencil aria-hidden /> {tx("Editar")}
        </Button>
        <AlertDialog>
          <AlertDialogTrigger asChild>
            <Button
              size="sm"
              variant="ghost"
              disabled={remove.isPending}
              aria-label={tx`Remover “${item.title}”`}
              className="text-destructive-strong hover:bg-destructive/10 hover:text-destructive-strong"
            >
              <Trash2 aria-hidden /> {tx("Remover")}
            </Button>
          </AlertDialogTrigger>
          <AlertDialogContent>
            <AlertDialogHeader>
              <AlertDialogTitle>{tx`Remover “${item.title}” do portfólio?`}</AlertDialogTitle>
              <AlertDialogDescription>
                {tx("As evidências ligadas a ele continuam no seu Perfil.")}
              </AlertDialogDescription>
            </AlertDialogHeader>
            <AlertDialogFooter>
              <AlertDialogCancel>{tx("Manter")}</AlertDialogCancel>
              <AlertDialogAction
                onClick={() => remove.mutate()}
                className="bg-destructive text-destructive-foreground hover:bg-destructive/90"
              >
                {tx("Remover")}
              </AlertDialogAction>
            </AlertDialogFooter>
          </AlertDialogContent>
        </AlertDialog>
      </div>
    </article>
  );
}

function hostOf(link: string): string {
  try {
    return new URL(link).hostname.replace(/^www\./, "");
  } catch {
    return link;
  }
}

import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { createFileRoute } from "@tanstack/react-router";
import { CalendarCheck, MessageSquareText, Plus, Sparkles } from "lucide-react";
import { useState, type FormEvent } from "react";

import { AppShell } from "@/components/app-shell";
import { ErrorState } from "@/components/states";
import { showError } from "@/lib/notify";
import { SectionCard } from "@/components/section-card";
import { useCareerWorkflowApi } from "@/lib/api/career-workflows";
import { useApiMode } from "@/lib/api/mode";
import { usePreferences } from "@/lib/preferences";
import { TextField } from "@/components/field";
import { stateLabel } from "@/lib/codes";
import { tx } from "@/lib/i18n/tx";

export const Route = createFileRoute("/interviews")({
  head: () => ({ meta: [{ title: tx("Entrevistas — SotuHire") }] }),
  component: InterviewsPage,
});

function InterviewsPage() {
  const { t, format } = usePreferences();
  const { mode, baseUrl } = useApiMode();
  const api = useCareerWorkflowApi();
  const queryClient = useQueryClient();
  const interviews = useQuery({
    queryKey: ["interviews", mode, baseUrl],
    queryFn: api.interviews,
  });
  const stories = useQuery({
    queryKey: ["star-stories", mode, baseUrl],
    queryFn: api.starStories,
  });
  const followUps = useQuery({
    queryKey: ["follow-ups", mode, baseUrl],
    queryFn: api.followUps,
  });
  const [organization, setOrganization] = useState("");
  const [role, setRole] = useState("");
  const [storyTitle, setStoryTitle] = useState("");
  const [storyEvidence, setStoryEvidence] = useState("");
  const [followSubject, setFollowSubject] = useState("");
  const [followBody, setFollowBody] = useState("");

  const saveInterview = useMutation({
    onError: showError,
    mutationFn: () =>
      api.saveInterview({ organization, role, interview_type: "other", status: "draft" }),
    onSuccess: async () => {
      setOrganization("");
      setRole("");
      await queryClient.invalidateQueries({ queryKey: ["interviews", mode, baseUrl] });
    },
  });
  const saveStory = useMutation({
    onError: showError,
    mutationFn: () =>
      api.saveStarStory({
        title: storyTitle,
        evidence_refs: storyEvidence ? [storyEvidence] : [],
      }),
    onSuccess: async () => {
      setStoryTitle("");
      setStoryEvidence("");
      await queryClient.invalidateQueries({ queryKey: ["star-stories", mode, baseUrl] });
    },
  });
  const saveFollowUp = useMutation({
    onError: showError,
    mutationFn: () =>
      api.saveFollowUp({
        interview_session_id: interviews.data?.[0]?.session_id ?? "",
        follow_up_type: "interview_follow_up",
        subject: followSubject,
        body: followBody,
      }),
    onSuccess: async () => {
      setFollowSubject("");
      setFollowBody("");
      await queryClient.invalidateQueries({ queryKey: ["follow-ups", mode, baseUrl] });
    },
  });

  return (
    <AppShell title={t("route.interviews.title")} description={t("route.interviews.description")}>
      <div className="grid gap-6 xl:grid-cols-2">
        <SectionCard
          title={tx("Entrevistas")}
          description={tx("Registre o encontro antes de preparar perguntas e respostas.")}
        >
          <form
            className="grid gap-3 sm:grid-cols-2"
            onSubmit={(event: FormEvent) => {
              event.preventDefault();
              saveInterview.mutate();
            }}
          >
            <TextField
              label={tx("Organização")}
              value={organization}
              onChange={setOrganization}
              required
            />
            <TextField label={tx("Cargo")} value={role} onChange={setRole} required />
            <button
              type="submit"
              disabled={saveInterview.isPending}
              className="inline-flex items-center justify-center gap-2 rounded-md bg-primary px-3 py-2 text-sm font-medium text-primary-foreground sm:col-span-2"
            >
              <Plus className="h-4 w-4" /> {tx("Nova entrevista")}
            </button>
          </form>
          {interviews.isError && (
            <ErrorState error={interviews.error} onRetry={() => interviews.refetch()} />
          )}
          <div className="mt-5 grid gap-3">
            {interviews.data?.map((interview) => (
              <article key={interview.session_id} className="rounded-lg border border-border p-3">
                <div className="flex items-center justify-between gap-3">
                  <strong className="text-sm">{interview.role || tx("Cargo a confirmar")}</strong>
                  <span className="rounded-full bg-muted px-2 py-1 text-xs">
                    {stateLabel(interview.status)}
                  </span>
                </div>
                <p className="mt-1 text-sm text-muted-foreground">{interview.organization}</p>
                {interview.scheduled_at && (
                  <p className="mt-2 flex items-center gap-1 text-xs text-muted-foreground">
                    <CalendarCheck className="h-3.5 w-3.5" />
                    {format.date(interview.scheduled_at, {
                      dateStyle: "medium",
                      timeStyle: "short",
                    })}
                  </p>
                )}
              </article>
            ))}
          </div>
        </SectionCard>

        <SectionCard
          title={tx("Histórias STAR")}
          description={tx("Resultados e números só devem ser usados com evidências verificáveis.")}
        >
          <form
            className="grid gap-3"
            onSubmit={(event) => {
              event.preventDefault();
              saveStory.mutate();
            }}
          >
            <TextField label={tx("Título")} value={storyTitle} onChange={setStoryTitle} required />
            <TextField
              label={tx("Referência da evidência")}
              value={storyEvidence}
              onChange={setStoryEvidence}
              placeholder="profile-item://..."
            />
            <button className="inline-flex items-center justify-center gap-2 rounded-md border border-input px-3 py-2 text-sm font-medium hover:bg-muted">
              <Sparkles className="h-4 w-4" /> {tx("Salvar rascunho STAR")}
            </button>
          </form>
          {stories.isError && (
            <ErrorState error={stories.error} onRetry={() => stories.refetch()} />
          )}
          <div className="mt-5 grid gap-2">
            {stories.data?.map((story) => (
              <article key={story.story_id} className="rounded-lg bg-muted/60 p-3 text-sm">
                <strong>{story.title}</strong>
                <p className="mt-1 text-xs text-muted-foreground">{tx`${story.evidence_refs.length} [evidência|evidências] · ${story.review_status}`}</p>
              </article>
            ))}
          </div>
        </SectionCard>

        <SectionCard
          className="xl:col-span-2"
          title={tx("Follow-up")}
          description={tx(
            "O SotuHire cria e salva rascunhos; você revisa, copia e envia manualmente.",
          )}
        >
          <form
            className="grid gap-3"
            onSubmit={(event) => {
              event.preventDefault();
              saveFollowUp.mutate();
            }}
          >
            <TextField
              label={tx("Assunto")}
              value={followSubject}
              onChange={setFollowSubject}
              required
            />
            <label className="grid gap-1.5 text-sm font-medium">
              {tx("Mensagem")}
              <textarea
                value={followBody}
                onChange={(event) => setFollowBody(event.target.value)}
                required
                rows={4}
                className="rounded-md border border-input bg-card px-3 py-2 text-sm"
              />
            </label>
            <button className="inline-flex w-fit items-center gap-2 rounded-md bg-primary px-3 py-2 text-sm font-medium text-primary-foreground">
              <MessageSquareText className="h-4 w-4" /> {tx("Salvar rascunho")}
            </button>
          </form>
          {followUps.isError && (
            <ErrorState error={followUps.error} onRetry={() => followUps.refetch()} />
          )}
          <div className="mt-5 grid gap-2 md:grid-cols-2">
            {followUps.data?.map((draft) => (
              <article key={draft.follow_up_id} className="rounded-lg border border-border p-3">
                <strong className="text-sm">{draft.subject || tx("Sem assunto")}</strong>
                <p className="mt-1 line-clamp-2 text-sm text-muted-foreground">{draft.body}</p>
                <span className="mt-2 inline-block text-xs text-muted-foreground">{tx`${stateLabel(draft.status)}. O envio é seu.`}</span>
              </article>
            ))}
          </div>
        </SectionCard>
      </div>
    </AppShell>
  );
}

import { useMutation } from "@tanstack/react-query";
import { Link } from "@tanstack/react-router";
import { ArrowRight } from "lucide-react";
import { useState } from "react";

import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { useAiReader } from "@/features/ats/ai-reader";
import { useApiMode } from "@/lib/api/mode";
import { showError } from "@/lib/notify";
import { usePreferences } from "@/lib/preferences";
import { actionCopy, ACTIONS } from "@/lib/recommendations";
import { v2Api, type CopilotPlan } from "./api";

const GOALS: Record<string, [pt: string, en: string]> = {
  interview: ["preparar entrevista", "prepare for an interview"],
  public_exam: ["concurso público", "public service exam"],
  academic: ["carreira acadêmica", "academic career"],
  transition: ["mudar de área", "change careers"],
  application: ["preparar candidatura", "prepare an application"],
  resume: ["melhorar o currículo", "improve the resume"],
  portfolio: ["mostrar projetos", "show projects"],
  follow_up: ["acompanhar retornos", "follow up"],
  search: ["encontrar vagas", "find openings"],
  learning: ["desenvolver uma competência", "develop a skill"],
};

/** English copy of the steps in modules/copilot_v2/planning.py; the API answers in Portuguese. */
const STEPS_EN: Record<string, [title: string, why: string]> = {
  interview_stories: [
    "Prepare real stories for the interview",
    "Each answer starts from a fact you confirmed.",
  ],
  interview_job: [
    "Reread the job and the gaps",
    "Questions tend to aim at what the resume does not show.",
  ],
  exam_notice: [
    "Read the notice; check requirements and dates",
    "What counts is the notice itself, not a summary.",
  ],
  academic_facts: [
    "Check education, publications and projects",
    "Academic selections ask for proof of each item.",
  ],
  transition_market: [
    "Compare openings in the field with what you can prove",
    "Shows the real gaps before you pick a course.",
  ],
  transition_resume: [
    "Create a resume variant for the new field",
    "The Master Resume stays the same; only the variant changes focus.",
  ],
  application_lab: [
    "Build the application in the Application Lab",
    "Job, evidence, resume and review in a single sequence.",
  ],
  resume_studio: ["Review the Master Resume", "Every variant starts from it."],
  resume_read: [
    "Check how the file is read",
    "A good-looking PDF can come out of order in other readers.",
  ],
  portfolio_item: [
    "Pick a project and describe your role in it",
    "Role and result say more than a list of tools.",
  ],
  follow_up: [
    "Review applications without an answer",
    "You decide if and when to write; nothing is sent from here.",
  ],
  search_radar: [
    "Set what to look for in the Radar",
    "Role, place and requirements make the search repeatable.",
  ],
  learning_gaps: [
    "Pick the gap that shows up most in openings",
    "Studying what openings ask for beats following a list.",
  ],
  topic_known: ["Start from what you can already prove", "You have confirmed facts about this."],
  topic_unknown: [
    "Record what you have done on this, if anything",
    "No confirmed fact mentions it. Courses, projects and volunteering count.",
  ],
};

export function IntentPlan({ onNavigate }: { onNavigate: () => void }) {
  const { mode, baseUrl } = useApiMode();
  const { locale } = usePreferences();
  const pt = locale === "pt-BR";
  const [intent, setIntent] = useState("");
  const reader = useAiReader((settings) => settings.allow_profile && settings.allow_tailor);
  const plan = useMutation({
    mutationFn: ({ text, useAi = false }: { text: string; useAi?: boolean }) =>
      v2Api(mode, baseUrl).plan(text, useAi),
  });
  const discard = useMutation({
    mutationFn: (planId: string) => v2Api(mode, baseUrl).cancelPlan(planId),
    onSuccess: () => {
      plan.reset();
      setIntent("");
      document.getElementById("copilot-intent")?.focus();
    },
    onError: showError,
  });
  const asked = plan.variables;

  return (
    <div className="space-y-3">
      <form
        className="space-y-2"
        onSubmit={(event) => {
          event.preventDefault();
          if (intent.trim()) plan.mutate({ text: intent.trim() });
        }}
      >
        <label htmlFor="copilot-intent" className="block font-semibold">
          {pt ? "O que você quer fazer agora?" : "What do you want to do now?"}
        </label>
        <div className="flex gap-2">
          <Input
            id="copilot-intent"
            value={intent}
            maxLength={300}
            onChange={(event) => setIntent(event.target.value)}
            placeholder={
              pt ? "Ex.: migrar para gestão de projetos" : "E.g. move into project management"
            }
          />
          <Button type="submit" disabled={plan.isPending || !intent.trim()}>
            {pt ? "Montar plano" : "Make a plan"}
          </Button>
        </div>
      </form>
      <div aria-live="polite">
        {plan.isError && (
          <p role="alert" className="text-sm text-destructive-strong">
            {plan.error.message}
          </p>
        )}
        {plan.data && <PlanSteps plan={plan.data} pt={pt} onNavigate={onNavigate} />}
        {plan.data?.context_summary.note && (
          <p role="status" className="mt-2 text-sm">
            {plan.data.context_summary.note}
          </p>
        )}
        {plan.data && (
          <div className="mt-3 space-y-2">
            {!plan.data.context_summary.recognized && reader && asked && !asked.useAi && (
              <>
                <Button
                  type="button"
                  variant="outline"
                  disabled={plan.isPending}
                  onClick={() => plan.mutate({ text: asked.text, useAi: true })}
                >
                  {pt ? `Perguntar ao ${reader.name}` : `Ask ${reader.name}`}
                </Button>
                <p className="text-xs text-muted-foreground">
                  {reader.onThisComputer
                    ? pt
                      ? "Só a frase que você escreveu é lida, neste computador."
                      : "Only the sentence you wrote is read, on this computer."
                    : pt
                      ? `Só a frase que você escreveu é enviada para ${reader.name}.`
                      : `Only the sentence you wrote is sent to ${reader.name}.`}
                </p>
              </>
            )}
            <Button
              type="button"
              variant="ghost"
              disabled={discard.isPending}
              onClick={() => discard.mutate(plan.data.plan_id)}
            >
              {pt ? "Descartar plano" : "Discard plan"}
            </Button>
          </div>
        )}
      </div>
    </div>
  );
}

function PlanSteps({
  plan,
  pt,
  onNavigate,
}: {
  plan: CopilotPlan;
  pt: boolean;
  onNavigate: () => void;
}) {
  const { recognized, goals, topic } = plan.context_summary;
  const understood = goals.map((goal) => GOALS[goal]?.[pt ? 0 : 1] ?? goal);
  return (
    <div className="space-y-3" data-testid="copilot-plan">
      <p className="text-sm text-muted-foreground">
        {recognized
          ? `${pt ? "Entendi" : "Understood"}: ${[...understood, topic].filter(Boolean).join(" · ")}.`
          : pt
            ? "Não reconheci um objetivo nesse texto. Esta é a sua revisão geral."
            : "I did not recognize a goal in that text. This is your general review."}
      </p>
      {plan.steps.length === 0 ? (
        <p className="text-sm">
          {pt
            ? "Nada pendente agora. Descreva um objetivo, como “preparar uma entrevista”."
            : "Nothing pending now. Describe a goal, such as “prepare for an interview”."}
        </p>
      ) : (
        <ol className="space-y-1">
          {plan.steps.map((step, index) => {
            const { action_type: code, why, route } = step.payload;
            const english =
              STEPS_EN[code] ??
              (code in ACTIONS ? [actionCopy(code, "en-US").title, ""] : [step.title, why]);
            const [title, reason] = pt ? [step.title, why] : english;
            return (
              <li key={step.step_id}>
                <Link
                  to={route}
                  onClick={onNavigate}
                  className="group flex gap-3 rounded-lg p-2 hover:bg-muted"
                >
                  <span
                    aria-hidden
                    className="w-4 shrink-0 text-right text-sm tabular-nums text-muted-foreground"
                  >
                    {index + 1}
                  </span>
                  <span className="min-w-0 flex-1 text-sm">
                    <span className="font-medium">{title}</span>
                    {reason && <span className="block text-muted-foreground">{reason}</span>}
                  </span>
                  <ArrowRight
                    aria-hidden
                    className="mt-0.5 h-4 w-4 shrink-0 text-muted-foreground group-hover:text-accent-strong"
                  />
                </Link>
              </li>
            );
          })}
        </ol>
      )}
    </div>
  );
}

import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { createFileRoute } from "@tanstack/react-router";
import { Bell, CalendarPlus, Download, Plus } from "lucide-react";
import { useState, type FormEvent } from "react";

import { AppShell } from "@/components/app-shell";
import { showError, toast } from "@/lib/notify";
import { SectionCard } from "@/components/section-card";
import { ErrorState } from "@/components/states";
import { Checkbox } from "@/components/ui/checkbox";
import { useCareerWorkflowApi, type CareerTask, type Reminder } from "@/lib/api/career-workflows";
import { useApiMode } from "@/lib/api/mode";
import { usePreferences } from "@/lib/preferences";
import { TextField } from "@/components/field";
import { levelLabel, stateLabel } from "@/lib/codes";
import { tx } from "@/lib/i18n/tx";
import { saveFile } from "@/lib/save-file";
import { cn } from "@/lib/utils";

export const Route = createFileRoute("/career")({
  head: () => ({ meta: [{ title: tx("Plano de carreira — SotuHire") }] }),
  component: CareerPage,
});

/** Open tasks first, the closest deadline on top; finished ones stay below as a record. */
function inOrder(tasks: CareerTask[]): CareerTask[] {
  const rank = (task: CareerTask) =>
    `${task.status === "completed" ? 1 : 0}${task.due_at ?? "9999"}`;
  return [...tasks].sort((a, b) => rank(a).localeCompare(rank(b)));
}

function CareerPage() {
  const { t, format } = usePreferences();
  const { mode, baseUrl } = useApiMode();
  const api = useCareerWorkflowApi();
  const queryClient = useQueryClient();
  const tasks = useQuery({ queryKey: ["career-tasks", mode, baseUrl], queryFn: api.tasks });
  const reminders = useQuery({
    queryKey: ["career-reminders", mode, baseUrl],
    queryFn: api.reminders,
  });
  const plans = useQuery({ queryKey: ["career-plans", mode, baseUrl], queryFn: api.plans });
  const [taskTitle, setTaskTitle] = useState("");
  const [dueAt, setDueAt] = useState("");
  const [reminderTitle, setReminderTitle] = useState("");
  const [remindAt, setRemindAt] = useState("");
  // Explicit choice: a reminder is linked to a task only when the user picks one.
  const [reminderTaskId, setReminderTaskId] = useState("");
  const [planTitle, setPlanTitle] = useState("");

  const saveTask = useMutation({
    onError: showError,
    mutationFn: () =>
      api.saveTask({
        title: taskTitle,
        task_type: "custom",
        // datetime-local has no zone; send the user's local wall time as an explicit instant.
        due_at: dueAt ? new Date(dueAt).toISOString() : null,
      }),
    onSuccess: async () => {
      setTaskTitle("");
      setDueAt("");
      await queryClient.invalidateQueries({ queryKey: ["career-tasks", mode, baseUrl] });
    },
  });
  // Finishing a task is also what stops the Cockpit from asking for it once it is overdue.
  const finishTask = useMutation({
    mutationFn: (task: CareerTask) => {
      const done = task.status === "completed";
      const at = new Date().toISOString();
      return api.saveTask({
        ...task,
        status: done ? "pending" : "completed",
        completed_at: done ? null : at,
        updated_at: at,
      });
    },
    onSuccess: async () => {
      await queryClient.invalidateQueries({ queryKey: ["career-tasks", mode, baseUrl] });
      await queryClient.invalidateQueries({ queryKey: ["v2", "career-state", mode, baseUrl] });
    },
    onError: showError,
  });
  const saveReminder = useMutation({
    onError: showError,
    mutationFn: () =>
      api.saveReminder({
        task_id: reminderTaskId,
        title: reminderTitle,
        remind_at: new Date(remindAt).toISOString(),
      }),
    onSuccess: async () => {
      setReminderTitle("");
      setRemindAt("");
      setReminderTaskId("");
      await queryClient.invalidateQueries({ queryKey: ["career-reminders", mode, baseUrl] });
    },
  });
  const moveReminder = useMutation({
    onError: showError,
    mutationFn: ({ reminder, status }: { reminder: Reminder; status: string }) =>
      api.saveReminder({ ...reminder, status }),
    onSuccess: async (_saved, { reminder, status }) => {
      await queryClient.invalidateQueries({ queryKey: ["career-reminders", mode, baseUrl] });
      if (status !== "dismissed") return;
      toast.success(tx`Lembrete dispensado: ${reminder.title}`, {
        action: {
          label: tx("Desfazer"),
          onClick: () => moveReminder.mutate({ reminder, status: reminder.status }),
        },
      });
    },
  });
  const waiting = reminders.data?.filter(
    (reminder) => reminder.status !== "dismissed" && reminder.status !== "cancelled",
  );
  const savePlan = useMutation({
    onError: showError,
    mutationFn: () => api.savePlan({ title: planTitle }),
    onSuccess: async () => {
      setPlanTitle("");
      await queryClient.invalidateQueries({ queryKey: ["career-plans", mode, baseUrl] });
    },
  });

  async function downloadTaskCalendar(taskId: string, title: string, startsAt: string) {
    const result = await api.exportCalendar({
      entity_type: "career_task",
      entity_id: taskId,
      title,
      starts_at: startsAt,
    });
    saveFile(new Blob([result.content], { type: result.media_type }), result.file_name);
  }

  return (
    <AppShell title={t("route.career.title")} description={t("route.career.description")}>
      <div className="grid gap-6 xl:grid-cols-2">
        <SectionCard
          title={tx("Próximas ações")}
          description={tx("Tarefas locais e explicitamente revisáveis.")}
        >
          <form
            className="grid gap-3 sm:grid-cols-[1fr_auto]"
            onSubmit={(event: FormEvent) => {
              event.preventDefault();
              saveTask.mutate();
            }}
          >
            <TextField label={tx("Tarefa")} value={taskTitle} onChange={setTaskTitle} required />
            <TextField
              label={tx("Prazo opcional")}
              value={dueAt}
              onChange={setDueAt}
              type="datetime-local"
            />
            <button className="inline-flex items-center justify-center gap-2 rounded-md bg-primary px-3 py-2 text-sm font-medium text-primary-foreground sm:col-span-2">
              <Plus className="h-4 w-4" /> {tx("Adicionar tarefa")}
            </button>
          </form>
          {tasks.isError && <ErrorState error={tasks.error} onRetry={() => tasks.refetch()} />}
          <ul className="mt-5 divide-y border-y" aria-label={tx("Tarefas")}>
            {inOrder(tasks.data ?? []).map((task) => (
              <li key={task.task_id} className="flex items-start gap-3 py-3">
                <Checkbox
                  className="mt-0.5"
                  aria-label={tx`Concluir ${task.title}`}
                  checked={task.status === "completed"}
                  disabled={finishTask.isPending}
                  onCheckedChange={() => finishTask.mutate(task)}
                />
                <div className="min-w-0 flex-1">
                  <strong
                    className={cn(
                      "text-sm",
                      task.status === "completed" &&
                        "font-normal text-muted-foreground line-through",
                    )}
                  >
                    {task.title}
                  </strong>
                  <p className="text-xs text-muted-foreground">
                    {tx`Prioridade ${levelLabel(task.priority).toLowerCase()}, ${stateLabel(task.status).toLowerCase()}`}
                    {task.due_at ? `, ${format.date(task.due_at)}` : ""}
                  </p>
                </div>
                {task.due_at && task.status !== "completed" && (
                  <button
                    type="button"
                    onClick={() => downloadTaskCalendar(task.task_id, task.title, task.due_at!)}
                    className="grid h-8 w-8 place-items-center rounded-md border border-input hover:bg-muted"
                    aria-label={tx("Baixar evento ICS")}
                    title={tx("Baixar ICS; nenhuma agenda é alterada automaticamente")}
                  >
                    <Download className="h-4 w-4" />
                  </button>
                )}
              </li>
            ))}
          </ul>
        </SectionCard>

        <SectionCard
          title={tx("Lembretes")}
          description={tx("Salvos localmente; sem adicionar eventos automaticamente.")}
        >
          <form
            className="grid gap-3"
            onSubmit={(event) => {
              event.preventDefault();
              saveReminder.mutate();
            }}
          >
            <TextField
              label={tx("Título")}
              value={reminderTitle}
              onChange={setReminderTitle}
              required
            />
            <TextField
              label={tx("Data e hora")}
              value={remindAt}
              onChange={setRemindAt}
              type="datetime-local"
              required
            />
            <label className="grid gap-1 text-sm">
              <span className="font-medium">{tx("Tarefa relacionada (opcional)")}</span>
              <select
                value={reminderTaskId}
                onChange={(event) => setReminderTaskId(event.target.value)}
                className="rounded-md border border-input bg-card px-3 py-2 text-sm"
              >
                <option value="">{tx("Nenhuma tarefa")}</option>
                {tasks.data?.map((task) => (
                  <option key={task.task_id} value={task.task_id}>
                    {task.title}
                  </option>
                ))}
              </select>
            </label>
            <button className="inline-flex items-center justify-center gap-2 rounded-md border border-input px-3 py-2 text-sm font-medium hover:bg-muted">
              <Bell className="h-4 w-4" /> {tx("Agendar lembrete local")}
            </button>
          </form>
          {reminders.isError && (
            <ErrorState error={reminders.error} onRetry={() => reminders.refetch()} />
          )}
          <div className="mt-5 grid gap-2">
            {waiting?.map((reminder) => (
              <article key={reminder.reminder_id} className="rounded-lg bg-muted/60 p-3">
                <div className="flex items-start justify-between gap-2">
                  <strong className="min-w-0 break-words text-sm">{reminder.title}</strong>
                  <button
                    type="button"
                    disabled={moveReminder.isPending}
                    onClick={() => moveReminder.mutate({ reminder, status: "dismissed" })}
                    aria-label={tx`Dispensar o lembrete ${reminder.title}`}
                    className="min-h-6 shrink-0 rounded-md px-2 text-xs font-medium text-muted-foreground hover:bg-muted hover:text-foreground"
                  >
                    {tx("Dispensar")}
                  </button>
                </div>
                <p className="mt-1 flex items-center gap-1 text-xs text-muted-foreground">
                  <CalendarPlus className="h-3.5 w-3.5" />
                  {format.date(reminder.remind_at, { dateStyle: "medium", timeStyle: "short" })}
                </p>
              </article>
            ))}
          </div>
        </SectionCard>

        <SectionCard
          className="xl:col-span-2"
          title={tx("Planos de carreira")}
          description={tx(
            "Metas, certificações e projetos de lacuna permanecem candidatos até sua revisão.",
          )}
        >
          <form
            className="flex flex-col gap-3 sm:flex-row sm:items-end"
            onSubmit={(event) => {
              event.preventDefault();
              savePlan.mutate();
            }}
          >
            <div className="flex-1">
              <TextField
                label={tx("Nome do plano")}
                value={planTitle}
                onChange={setPlanTitle}
                required
              />
            </div>
            <button className="rounded-md bg-primary px-4 py-2 text-sm font-medium text-primary-foreground">
              {tx("Criar plano")}
            </button>
          </form>
          {plans.isError && <ErrorState error={plans.error} onRetry={() => plans.refetch()} />}
          <div className="mt-5 grid gap-3 md:grid-cols-2 xl:grid-cols-3">
            {plans.data?.map((plan) => (
              <article key={plan.plan_id} className="rounded-lg border border-border p-4">
                <strong className="text-sm">{plan.title}</strong>
                <p className="mt-1 text-xs text-muted-foreground">{tx`${stateLabel(plan.status)}. ${plan.goals.length} [meta|metas], ${plan.gap_projects.length} [projeto|projetos]`}</p>
              </article>
            ))}
          </div>
        </SectionCard>
      </div>
    </AppShell>
  );
}

import type { QueryClient, QueryKey } from "@tanstack/react-query";

import { keepSaved } from "@/lib/api/keep";
import type { TrackerJob, TrackerJobsResult, TrackerStatus } from "@/lib/api/types";

/** Show a just-created application at once, then reconcile the list with the source of truth.
 *
 * SH-NEW-041: a list request already in flight when the application was saved answered with the
 * list as it was before, and that answer replaced the cache: the new application vanished. The
 * invalidation cancels that request (``cancelRefetch``) and asks again, so the answer that lands
 * last already contains it. */
export function addCreatedJob(qc: QueryClient, key: QueryKey, job: TrackerJob): Promise<void> {
  qc.setQueryData<TrackerJobsResult>(key, (current) => ({
    context_summary: current?.context_summary ?? "",
    job_contexts: current?.job_contexts ?? {},
    jobs: [job, ...(current?.jobs ?? []).filter((item) => item.id !== job.id)],
  }));
  return qc.invalidateQueries({ queryKey: key }, { cancelRefetch: true });
}

function changeJob(id: string, change: (job: TrackerJob) => TrackerJob) {
  return (current: TrackerJobsResult | undefined): TrackerJobsResult => ({
    context_summary: current?.context_summary ?? "",
    job_contexts: current?.job_contexts ?? {},
    jobs: (current?.jobs ?? []).map((job) => (job.id === id ? change(job) : job)),
  });
}

/** Show the card in its new stage before the server answers; returns the list as it was. */
export async function showMovedJob(
  qc: QueryClient,
  key: QueryKey,
  id: string,
  status: TrackerStatus,
): Promise<TrackerJobsResult | undefined> {
  await qc.cancelQueries({ queryKey: key });
  const previous = qc.getQueryData<TrackerJobsResult>(key);
  const today = new Date().toISOString().slice(0, 10);
  qc.setQueryData<TrackerJobsResult>(
    key,
    changeJob(id, (job) => ({ ...job, status, updated_at: today })),
  );
  return previous;
}

/** Put the server's answer about the moved card in the list. */
export function keepMovedJob(qc: QueryClient, key: QueryKey, saved: TrackerJob): Promise<void> {
  return keepSaved<TrackerJobsResult>(
    qc,
    key,
    changeJob(saved.id, () => saved),
  );
}

/** Read the list again once the last move is over.
 *
 * ``showMovedJob`` cancels a reading that was on its way. When that was the reading asked for after
 * a creation, the board had only the new card: every other application was gone until the page was
 * opened again. While another move is still being saved, the answer would undo it on screen, so
 * only the last one asks. The move's mutation must carry ``key`` as its ``mutationKey``. */
export async function askAgainAfterMove(qc: QueryClient, key: QueryKey): Promise<void> {
  if (qc.isMutating({ mutationKey: key }) > 1) return;
  await qc.invalidateQueries({ queryKey: key });
}

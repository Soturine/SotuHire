import { QueryClient, QueryObserver } from "@tanstack/react-query";
import { describe, expect, it } from "vitest";

import type { TrackerJob, TrackerJobsResult } from "@/lib/api/types";

import { addCreatedJob, askAgainAfterMove, keepMovedJob, showMovedJob } from "./jobs-cache";

const job = (id: string, title: string): TrackerJob => ({
  id,
  title,
  company: "Empresa Fictícia",
  status: "found",
});

const list = (...jobs: TrackerJob[]): TrackerJobsResult => ({
  jobs,
  context_summary: "",
  job_contexts: {},
});

function deferred<T>() {
  let resolve!: (value: T) => void;
  const promise = new Promise<T>((r) => (resolve = r));
  return { promise, resolve };
}

describe("addCreatedJob (SH-NEW-041)", () => {
  it("keeps an application created while the list request is still in flight", async () => {
    const qc = new QueryClient({ defaultOptions: { queries: { retry: false } } });
    const key = ["tracker-jobs", "test"];
    const seed = job("seed", "Vaga de exemplo");
    const created = job("new", "Backend Python");
    const stale = deferred<TrackerJobsResult>();
    // The server: the first request was asked before the creation, every later one after it.
    let requests = 0;
    const queryFn = () => {
      requests += 1;
      return requests === 1 ? stale.promise : Promise.resolve(list(created, seed));
    };
    const observer = new QueryObserver<TrackerJobsResult>(qc, { queryKey: key, queryFn });
    const unsubscribe = observer.subscribe(() => undefined); // the board is mounted

    await addCreatedJob(qc, key, created); // the creation answers first
    stale.resolve(list(seed)); // then the older list request answers
    await new Promise((r) => setTimeout(r, 0));
    await qc.getQueryCache().find({ queryKey: key })?.promise;

    const ids = qc.getQueryData<TrackerJobsResult>(key)?.jobs.map((item) => item.id);
    unsubscribe();
    expect(ids).toEqual(["new", "seed"]);
  });

  it("shows the application before the list is asked again", async () => {
    const qc = new QueryClient();
    const key = ["tracker-jobs", "test"];
    qc.setQueryData(key, list(job("seed", "Vaga de exemplo")));
    void addCreatedJob(qc, key, job("new", "Backend Python"));
    expect(qc.getQueryData<TrackerJobsResult>(key)?.jobs.map((item) => item.id)).toEqual([
      "new",
      "seed",
    ]);
  });
});

describe("moving an application", () => {
  /** A server that keeps what it is told, and a board that is on screen. */
  function board(saved: TrackerJob[]) {
    const qc = new QueryClient({ defaultOptions: { queries: { retry: false } } });
    const key = ["tracker-jobs", "test"];
    const answers: Array<() => void> = [];
    const observer = new QueryObserver<TrackerJobsResult>(qc, {
      queryKey: key,
      queryFn: () => {
        const asked = list(...saved);
        return new Promise((resolve) => answers.push(() => resolve(asked)));
      },
    });
    const leave = observer.subscribe(() => undefined);
    const settle = async () => {
      for (let i = 0; i < 5; i += 1) {
        answers.splice(0).forEach((answer) => answer());
        await new Promise((r) => setTimeout(r, 0));
      }
    };
    const shown = () =>
      qc.getQueryData<TrackerJobsResult>(key)?.jobs.map((item) => `${item.id} ${item.status}`);
    return { qc, key, leave, settle, shown };
  }

  it("does not lose the others when the list had not arrived yet", async () => {
    const saved = [job("seed", "Vaga de exemplo")];
    const { qc, key, leave, settle, shown } = board(saved);
    const created = job("new", "Backend Python");
    saved.unshift(created);
    void addCreatedJob(qc, key, created);

    // moved before the list was read again
    await showMovedJob(qc, key, "new", "interview");
    expect(shown()).toEqual(["new interview"]);
    saved[0] = { ...created, status: "interview" };
    await keepMovedJob(qc, key, saved[0]);
    void askAgainAfterMove(qc, key);
    await settle();

    leave();
    expect(shown()).toEqual(["new interview", "seed found"]);
  });

  it("waits for the last of two quick moves before asking again", async () => {
    const saved = [job("a", "A"), job("b", "B")];
    const { qc, key, leave, settle, shown } = board(saved);
    await settle();
    const move = (id: string, done: Promise<void>) =>
      qc
        .getMutationCache()
        .build(qc, {
          mutationKey: key,
          mutationFn: () => done,
          onMutate: () => showMovedJob(qc, key, id, "applied"),
          onSettled: () => void askAgainAfterMove(qc, key),
        })
        .execute(undefined);
    const second = deferred<void>();
    const first = move("a", Promise.resolve());
    const last = move("b", second.promise);
    saved[0] = { ...saved[0]!, status: "applied" };
    await first;
    await settle();
    expect(shown()).toEqual(["a applied", "b applied"]); // the server still says "b found"

    saved[1] = { ...saved[1]!, status: "applied" };
    second.resolve();
    void last;
    await settle();
    leave();
    expect(shown()).toEqual(["a applied", "b applied"]);
  });
});

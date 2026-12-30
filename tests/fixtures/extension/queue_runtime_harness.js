const assert = require("assert");
const path = require("path");

require(path.resolve(process.argv[2], "queue_runtime.js"));

const queue = globalThis.SotuHireQueue;

(async () => {
  const firstDate = new Date("2026-01-01T00:00:00.000Z");
  const secondDate = new Date("2026-01-01T00:01:00.000Z");
  let pending = queue.upsert(
    [],
    {
      path: "/capture/job",
      body: {
        capture_id: "capture-one",
        url: "https://jobs.example/vaga/42?utm_source=mail&ref=home&a=1",
      },
      label: "Vaga",
    },
    firstDate,
  );
  pending = queue.upsert(
    pending,
    {
      path: "/capture/job",
      body: {
        capture_id: "capture-two",
        url: "https://jobs.example/vaga/42?a=1&utm_campaign=social#details",
        api_key: "must-not-be-stored",
      },
      label: "Vaga atualizada",
    },
    secondDate,
  );

  assert.strictEqual(pending.length, 1);
  assert.strictEqual(pending[0].body.capture_id, "capture-two");
  assert(!Object.hasOwn(pending[0].body, "api_key"));
  assert.strictEqual(pending[0].queued_at, firstDate.toISOString());
  assert.strictEqual(
    pending[0].identity,
    "/capture/job|https://jobs.example/vaga/42?a=1",
  );

  let calls = 0;
  const fail = async () => {
    calls += 1;
    throw new Error("Companion offline");
  };
  const start = Date.parse("2026-01-01T01:00:00.000Z");
  let retried = await queue.retry(pending, fail, { force: true, now: start });
  assert.strictEqual(retried.remaining[0].retry_count, 1);
  assert.strictEqual(
    Date.parse(retried.remaining[0].next_retry_at) - start,
    queue.BACKOFF_MS,
  );

  const skipped = await queue.retry(retried.remaining, fail, {
    force: false,
    now: start + queue.BACKOFF_MS - 1,
  });
  assert.strictEqual(calls, 1);
  assert.strictEqual(skipped.remaining[0].retry_count, 1);

  let current = skipped.remaining;
  for (let attempt = 2; attempt <= queue.MAX_ATTEMPTS; attempt += 1) {
    retried = await queue.retry(current, fail, {
      force: true,
      now: start + attempt * 100000,
    });
    current = retried.remaining;
    assert.strictEqual(current[0].retry_count, attempt);
  }
  assert.strictEqual(current[0].state, "failed");
  const callsAtLimit = calls;
  await queue.retry(current, fail, { force: true, now: start + 9999999 });
  assert.strictEqual(calls, callsAtLimit);

  // The person asks again: what had given up gets a new chance.
  const delivered = await queue.retry(current, async () => {}, { restart: true });
  assert.deepStrictEqual([delivered.sent, delivered.remaining.length], [1, 0]);

  // SotuHire closed or not paired: opening the popup ten times must not give up on a capture.
  let closed = pending;
  let knocks = 0;
  for (let opening = 0; opening < 10; opening += 1) {
    const answer = await queue.retry(
      [...closed, { ...closed[0], identity: "second" }],
      async () => {
        knocks += 1;
        throw Object.assign(new Error("O SotuHire está fechado."), { code: "offline" });
      },
      { force: true, now: start + opening * 1e9 },
    );
    assert.strictEqual(answer.unreachable, "offline");
    assert.strictEqual(answer.remaining.length, 2);
    closed = answer.remaining.slice(0, 1);
  }
  assert.deepStrictEqual([closed[0].retry_count, closed[0].state], [0, "pending"]);
  assert.strictEqual(knocks, 10); // and one refusal is enough to stop knocking

  const geminiLike = "AIza" + "A".repeat(28);
  const modernGeminiLike =
    "AQ." + "Ab3dEf6hJk9mNp2Qr5St8VwXyZ0_";
  const openAiLike = "sk-" + "B".repeat(28);
  const exported = queue.exportPayload([
    {
      identity: "unsafe",
      path: "/capture/job",
      body: {
        url: "https://jobs.example/vaga/99",
        apiKey: "field-secret",
        nested: { Authorization: "Bearer field-secret", token: "field-secret" },
        visible_text: `Gemini API key: ${modernGeminiLike}; outros ${geminiLike} e ${openAiLike}`,
        ordinary_text: "A sigla AQ. aparece em um relatório normal.",
      },
    },
  ]);
  const serialized = JSON.stringify(exported);
  assert(!serialized.includes(geminiLike));
  assert(!serialized.includes(modernGeminiLike));
  assert(!serialized.includes(openAiLike));
  assert(serialized.includes("AQ. aparece"));
  assert.strictEqual(queue.sanitize(modernGeminiLike), "[secret]");
  assert(!Object.hasOwn(exported.items[0].body, "apiKey"));
  assert.deepStrictEqual(exported.items[0].body.nested, {});

  const imported = queue.importPayload({
    format: "sotuhire-extension-queue",
    version: 1,
    items: [
      {
        identity: "forged-one",
        path: "/capture/job",
        body: {
          url: "https://jobs.example/vaga/7?utm_source=a",
          api_key: "remove-me",
        },
      },
      {
        identity: "forged-two",
        path: "/capture/job",
        body: { url: "https://jobs.example/vaga/7?ref=other" },
      },
      {
        identity: "unsafe-path",
        path: "/admin/delete",
        body: { url: "https://jobs.example/vaga/8" },
      },
    ],
  });
  assert.strictEqual(imported.length, 1);
  assert.strictEqual(
    imported[0].identity,
    "/capture/job|https://jobs.example/vaga/7",
  );
  assert(!Object.hasOwn(imported[0].body, "api_key"));

  const firstKey = queue.idempotencyKey("/capture/job", {
    url: "https://jobs.example/vaga/42",
    description: "Python",
  });
  const repeatedKey = queue.idempotencyKey("/capture/job", {
    url: "https://jobs.example/vaga/42",
    description: "Python",
  });
  const changedKey = queue.idempotencyKey("/capture/job", {
    url: "https://jobs.example/vaga/42",
    description: "Python e SQL",
  });
  assert.strictEqual(firstKey, repeatedKey);
  assert.notStrictEqual(firstKey, changedKey);

  process.stdout.write(
    JSON.stringify({
      deduplicated: pending.length,
      retryCount: current[0].retry_count,
      state: current[0].state,
      safeExport: true,
      safeImport: true,
      stableIdempotency: true,
      closedCostsNoAttempt: true,
      personRestartsAGivenUpItem: true,
    }),
  );
})().catch((error) => {
  console.error(error);
  process.exitCode = 1;
});

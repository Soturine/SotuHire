(() => {
  const MAX_ATTEMPTS = 5;
  const BACKOFF_MS = 30000;
  const TRACKING_PARAMETERS = new Set([
    "fbclid",
    "gclid",
    "gh_src",
    "isinternal",
    "jobboardsource",
    "lever-origin",
    "lever-source",
    "mc_cid",
    "mc_eid",
    "ref_",
    "referrer",
    "tracking",
    "tracking_id",
    "trackingid",
    "trk",
  ]);
  // "?ref=newsletter" says where the visit came from; "?ref=48213" is the vacancy itself.
  const AMBIGUOUS_PARAMETERS = new Set(["from", "ref", "source"]);
  const isTracking = (key, value) =>
    AMBIGUOUS_PARAMETERS.has(key)
      ? !/\d{5}|[-_]\d+$|^[a-z]{0,4}\d+$/i.test(value)
      : key.startsWith("utm_") || TRACKING_PARAMETERS.has(key);
  const SECRET_FIELD =
    /(api.?key|authorization|access.?token|refresh.?token|token|cookie|secret|password|passphrase|private.?key|credential)/i;
  const SECRET_VALUE_PATTERNS = [
    /AIza[0-9A-Za-z_-]{20,}/g,
    /sk-(?:proj-)?[0-9A-Za-z_-]{20,}/g,
  ];
  const MODERN_GEMINI_CANDIDATE = /AQ\.[0-9A-Za-z_-]{24,128}/g;

  // LinkedIn and Indeed open one vacancy in several addresses; the number in them is the same.
  const vacancyPage = (url) => {
    const query = new Map([...url.searchParams].map(([key, value]) => [key.toLowerCase(), value]));
    if (/(^|\.)linkedin\.com$/.test(url.hostname)) {
      const number =
        url.pathname.match(/^(?:\/comm)?\/jobs\/view\/(?:[^/]*-)?(\d{6,})\/?$/)?.[1] || query.get("currentjobid");
      if (/^\d+$/.test(number || "")) return new URL(`https://www.linkedin.com/jobs/view/${number}`);
    }
    if (/(^|\.)indeed\.com(\.\w+)?$/.test(url.hostname)) {
      const key = query.get("jk") || query.get("vjk");
      if (key) return new URL(`https://${url.hostname}/viewjob?jk=${encodeURIComponent(key)}`);
    }
    return url;
  };

  const normalizeUrl = (value) => {
    try {
      const parsed = vacancyPage(new URL(value));
      for (const key of [...parsed.searchParams.keys()]) {
        if (isTracking(key.toLowerCase(), parsed.searchParams.get(key) || "")) {
          parsed.searchParams.delete(key);
        }
      }
      parsed.searchParams.sort();
      // "#/job/12" is the address of the vacancy in many career sites; an anchor is not.
      if (!/^#[/!]/.test(parsed.hash)) parsed.hash = "";
      return parsed.toString().replace(/\/$/, "");
    } catch (_error) {
      return String(value || "");
    }
  };

  const stableHash = (value) => {
    const input = JSON.stringify(value);
    let hash = 2166136261;
    for (let index = 0; index < input.length; index += 1) {
      hash ^= input.charCodeAt(index);
      hash = Math.imul(hash, 16777619);
    }
    return (hash >>> 0).toString(16).padStart(8, "0");
  };

  const identityFor = (path, body) => {
    const reference =
      body?.url || body?.capture?.url || body?.source_url || body?.capture_id || "";
    // Several vacancies of one list may share its address: the name keeps them apart.
    const name = [body?.job_title, body?.company].filter(Boolean).join("|").toLowerCase();
    const identity = reference
      ? [normalizeUrl(reference), name].filter(Boolean).join("|")
      : `payload:${stableHash(body || {})}`;
    return `${path}|${identity}`;
  };

  const idempotencyKey = (path, body) =>
    `sotuhire-ext-v1-${stableHash({ path, body: sanitize(body || {}) })}`;

  const upsert = (pending, { path, body, label }, now = new Date()) => {
    const safeBody = sanitize(body);
    const identity = identityFor(path, safeBody);
    const previous = pending.find(
      (item) => identityFor(item.path, item.body) === identity,
    );
    const result = pending.filter(
      (item) => identityFor(item.path, item.body) !== identity,
    );
    result.push({
      identity,
      path,
      body: safeBody,
      label: sanitize(label),
      queued_at: previous?.queued_at || previous?.queuedAt || now.toISOString(),
      retry_count: 0,
      last_error: "",
      next_retry_at: now.toISOString(),
      state: "pending",
      max_attempts: MAX_ATTEMPTS,
    });
    return result;
  };

  // SotuHire closed or not paired yet: nothing is wrong with the item, so it costs no attempt.
  const NOT_THE_ITEMS_FAULT = new Set(["offline", "unpaired"]);

  // `restart`: the person pressed the button, so an item that had given up gets a new chance.
  const retry = async (
    pending,
    sender,
    { force = true, restart = false, now = Date.now() } = {},
  ) => {
    const remaining = [];
    let sent = 0;
    let unreachable = "";
    let slow = 0;
    for (const item of pending) {
      if (unreachable) {
        remaining.push(item);
        continue;
      }
      const rawAttempts = Number(item.retry_count);
      const attempts = !restart && Number.isFinite(rawAttempts)
        ? Math.max(0, Math.trunc(rawAttempts))
        : 0;
      const rawMaxAttempts = Number(item.max_attempts);
      const maxAttempts = Number.isFinite(rawMaxAttempts)
        ? Math.min(MAX_ATTEMPTS, Math.max(1, Math.trunc(rawMaxAttempts)))
        : MAX_ATTEMPTS;
      if (attempts >= maxAttempts) {
        remaining.push({ ...item, state: "failed" });
        continue;
      }
      if (!force && item.next_retry_at && new Date(item.next_retry_at).getTime() > now) {
        remaining.push(item);
        continue;
      }
      try {
        await sender(item.path, item.body);
        sent += 1;
        slow = 0;
      } catch (error) {
        if (NOT_THE_ITEMS_FAULT.has(error?.code)) {
          unreachable = error.code;
          remaining.push(item);
          continue;
        }
        // One slow item must not hold the others; two in a row, and it is SotuHire that is stuck.
        slow = error?.code === "timeout" ? slow + 1 : 0;
        if (slow === 2) unreachable = "timeout";
        const retryCount = attempts + 1;
        remaining.push({
          ...item,
          retry_count: retryCount,
          last_error: sanitize(
            String(error?.message || "Falha de conexão").slice(0, 300),
          ),
          next_retry_at: new Date(
            now + BACKOFF_MS * 2 ** Math.max(0, retryCount - 1),
          ).toISOString(),
          state: retryCount >= maxAttempts ? "failed" : "pending",
          max_attempts: maxAttempts,
        });
      }
    }
    return { remaining, sent, unreachable };
  };

  /* What stays stored after a send: `current` is read again then, because sending takes time, and
     meanwhile the person may have captured something else or discarded what was waiting. */
  const settle = (current, tried, remaining) => {
    const byIdentity = (items) =>
      new Map(items.map((item) => [identityFor(item.path, item.body), item]));
    const before = byIdentity(tried);
    const after = byIdentity(remaining);
    return current.flatMap((item) => {
      const identity = identityFor(item.path, item.body);
      const known = before.get(identity);
      const changed =
        !known || idempotencyKey(item.path, item.body) !== idempotencyKey(known.path, known.body);
      return changed ? [item] : after.has(identity) ? [after.get(identity)] : [];
    });
  };

  const sanitize = (value) => {
    if (Array.isArray(value)) return value.map(sanitize);
    if (typeof value === "string") {
      const legacyRedacted = SECRET_VALUE_PATTERNS.reduce(
        (result, pattern) => result.replace(pattern, "[secret]"),
        value,
      );
      return legacyRedacted.replace(
        MODERN_GEMINI_CANDIDATE,
        (candidate) => {
          return looksLikeModernGeminiSecret(candidate) ? "[secret]" : candidate;
        },
      );
    }
    if (!value || typeof value !== "object") return value;
    return Object.fromEntries(
      Object.entries(value)
        .filter(([key]) => !SECRET_FIELD.test(key))
        .map(([key, item]) => [key, sanitize(item)]),
    );
  };

  const looksLikeModernGeminiSecret = (candidate) => {
    const payload = String(candidate || "").slice(3);
    const unique = new Set(payload);
    if (payload.length < 24 || payload.length > 128 || unique.size < 12) return false;
    if (!/[A-Za-z]/.test(payload) || !/[0-9]/.test(payload)) return false;
    const counts = new Map();
    for (const character of payload) {
      counts.set(character, (counts.get(character) || 0) + 1);
    }
    const entropy = [...counts.values()].reduce((total, count) => {
      const probability = count / payload.length;
      return total - probability * Math.log2(probability);
    }, 0);
    return entropy >= 3.25;
  };

  const exportPayload = (items, now = new Date()) => ({
    format: "sotuhire-extension-queue",
    version: 1,
    exported_at: now.toISOString(),
    items: items.map(sanitize),
  });

  const importPayload = (payload, current = []) => {
    if (payload?.format !== "sotuhire-extension-queue" || !Array.isArray(payload.items)) {
      throw new Error("Arquivo de fila incompatível.");
    }
    const byIdentity = new Map();
    for (const item of current) {
      if (typeof item?.path !== "string" || !item?.body) continue;
      const safe = sanitize(item);
      const identity = identityFor(safe.path, safe.body);
      byIdentity.set(identity, { ...safe, identity });
    }
    for (const item of payload.items.slice(0, 500)) {
      if (typeof item?.path !== "string" || !item.path.startsWith("/capture/")) {
        continue;
      }
      if (!item?.body || typeof item.body !== "object" || Array.isArray(item.body)) {
        continue;
      }
      const safe = sanitize(item);
      const identity = identityFor(safe.path, safe.body);
      const rawRetryCount = Number(safe.retry_count);
      const retryCount = Math.trunc(Math.min(
        MAX_ATTEMPTS,
        Math.max(0, Number.isFinite(rawRetryCount) ? rawRetryCount : 0),
      ));
      const nextRetry = Date.parse(safe.next_retry_at);
      byIdentity.set(identity, {
        ...safe,
        identity,
        retry_count: retryCount,
        max_attempts: MAX_ATTEMPTS,
        next_retry_at: Number.isFinite(nextRetry)
          ? new Date(nextRetry).toISOString()
          : new Date().toISOString(),
        state: retryCount >= MAX_ATTEMPTS ? "failed" : "pending",
      });
    }
    return [...byIdentity.values()];
  };

  globalThis.SotuHireQueue = {
    MAX_ATTEMPTS,
    BACKOFF_MS,
    normalizeUrl,
    identityFor,
    idempotencyKey,
    upsert,
    retry,
    settle,
    sanitize,
    looksLikeModernGeminiSecret,
    exportPayload,
    importPayload,
  };
})();

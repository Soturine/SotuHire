import { tx } from "@/lib/i18n/tx";

const MUTATING_METHODS = new Set(["POST", "PUT", "PATCH", "DELETE"]);
const PAIRING_FRAGMENT_KEY = "sotuhire-pairing";

interface OriginPairingState {
  csrfToken: string;
  pairingPromise: Promise<void> | null;
  renewal: Promise<boolean> | null;
}

const pairingByOrigin = new Map<string, OriginPairingState>();
let bootstrapRead = false;
let pairingBootstrap = "";

export function normalizeLocalApiBaseUrl(value: string): string {
  let parsed: URL;
  try {
    parsed = new URL(value.trim());
  } catch {
    throw new Error(tx("Informe uma URL válida para a API local."));
  }
  const host = parsed.hostname.toLowerCase();
  if (
    !["http:", "https:"].includes(parsed.protocol) ||
    !["127.0.0.1", "localhost", "[::1]", "::1"].includes(host) ||
    parsed.username ||
    parsed.password ||
    parsed.search ||
    parsed.hash
  ) {
    throw new Error(tx("A API Real deve usar uma URL HTTP(S) de loopback sem credenciais."));
  }
  const pathname = parsed.pathname.replace(/\/+$/, "");
  if (pathname && pathname !== "/api/v1") {
    throw new Error(tx("A URL da API local deve terminar em /api/v1."));
  }
  return `${parsed.origin}/api/v1`;
}

/**
 * Fetch from the paired Local API. `baseUrl` is always the configured `/api/v1` URL (pairing,
 * session and CSRF belong to the origin); `apiVersion: "v2"` sends the request to `/api/v2` on
 * the same origin. Before this option, the Career Copilot layer passed an `/api/v2` URL here, the
 * normalizer rejected it, and every v2 call failed in API mode without reaching the network.
 */
export async function pairedApiFetch(
  baseUrl: string,
  path: string,
  init: RequestInit = {},
  { apiVersion = "v1" }: { apiVersion?: "v1" | "v2" } = {},
): Promise<Response> {
  const normalized = normalizeLocalApiBaseUrl(baseUrl);
  const target = apiVersion === "v2" ? normalized.replace(/\/api\/v1$/, "/api/v2") : normalized;
  // the exchange started when the app opened: asking before it ends would only be refused
  await stateFor(normalized).pairingPromise?.catch(() => undefined);
  // the code lives only in memory: after a reload, ask for it before a write that would be refused
  if (MUTATING_METHODS.has(methodOf(init)) && !stateFor(normalized).csrfToken) {
    await refreshCsrf(normalized).catch(() => false);
  }
  // Each renewal makes the previous code worthless, here and in other tabs, so requests that fail
  // together share one renewal, and a request sent with an old code first tries the current one.
  for (let attempt = 0; attempt < 3; attempt += 1) {
    const sent = stateFor(normalized).csrfToken;
    const answer = await fetchWithSession(normalized, target, path, init);
    if (answer.status !== 401) return answer;
    if (stateFor(normalized).csrfToken !== sent) continue;
    if (!(await refreshCsrf(normalized))) break;
  }
  await pairLocalApi(normalized);
  return fetchWithSession(normalized, target, path, init);
}

export function pairLocalApi(baseUrl: string): Promise<void> {
  const normalized = normalizeLocalApiBaseUrl(baseUrl);
  const state = stateFor(normalized);
  state.pairingPromise ??= exchangePairing(normalized).finally(() => {
    state.pairingPromise = null;
  });
  return state.pairingPromise;
}

/**
 * The launcher opens the app with a one-use code in the address. It is taken as soon as the app
 * starts: left for the first request that needs it, the code was lost by a reload or by the first
 * navigation, and the person was told to open the launcher again.
 */
export function openedByLauncher(): boolean {
  return Boolean(readPairingBootstrap());
}

export function clearInMemoryPairing(): void {
  pairingByOrigin.clear();
  pairingBootstrap = "";
  bootstrapRead = false;
}

async function exchangePairing(baseUrl: string): Promise<void> {
  const bootstrap = readPairingBootstrap();
  if (!bootstrap) {
    throw new Error(tx("Reabra o SotuHire pelo launcher local para autorizar esta janela."));
  }
  const apiRoot = apiOrigin(baseUrl);
  const start = await fetch(`${apiRoot}/api/v1/security/pairing/start`, {
    method: "POST",
    credentials: "include",
    headers: {
      "content-type": "application/json",
      "X-SotuHire-Pairing-Bootstrap": bootstrap,
    },
    body: JSON.stringify({ client_kind: "web", client_name: tx("SotuHire Web") }),
  });
  const challenge = await responseData(start);
  const complete = await fetch(`${apiRoot}/api/v1/security/pairing/complete`, {
    method: "POST",
    credentials: "include",
    headers: { "content-type": "application/json" },
    body: JSON.stringify({
      challenge_id: challenge.challenge_id,
      proof: challenge.proof,
      client_kind: "web",
    }),
  });
  const paired = await responseData(complete);
  const csrfToken = String(paired.csrf_token || "");
  if (!csrfToken) throw new Error(tx("O pareamento local não retornou proteção CSRF."));
  stateFor(baseUrl).csrfToken = csrfToken;
  pairingBootstrap = "";
}

function refreshCsrf(baseUrl: string): Promise<boolean> {
  const state = stateFor(baseUrl);
  state.renewal ??= renewCsrf(baseUrl).finally(() => {
    state.renewal = null;
  });
  return state.renewal;
}

async function renewCsrf(baseUrl: string): Promise<boolean> {
  const response = await fetch(`${apiOrigin(baseUrl)}/api/v1/security/csrf`, {
    method: "GET",
    credentials: "include",
  });
  if (!response.ok) return false;
  const paired = await responseData(response);
  const csrfToken = String(paired.csrf_token || "");
  if (!csrfToken) return false;
  stateFor(baseUrl).csrfToken = csrfToken;
  return true;
}

const methodOf = (init: RequestInit) => String(init.method || "GET").toUpperCase();

async function fetchWithSession(
  baseUrl: string,
  target: string,
  path: string,
  init: RequestInit,
): Promise<Response> {
  const method = methodOf(init);
  const csrfToken = stateFor(baseUrl).csrfToken;
  return fetch(`${target.replace(/\/+$/, "")}${path}`, {
    ...init,
    credentials: "include",
    headers: {
      ...(MUTATING_METHODS.has(method) && csrfToken ? { "X-SotuHire-CSRF": csrfToken } : {}),
      ...(init.headers ?? {}),
    },
  });
}

function stateFor(baseUrl: string): OriginPairingState {
  const origin = apiOrigin(baseUrl);
  let state = pairingByOrigin.get(origin);
  if (!state) {
    state = { csrfToken: "", pairingPromise: null, renewal: null };
    pairingByOrigin.set(origin, state);
  }
  return state;
}

function apiOrigin(baseUrl: string): string {
  return new URL(normalizeLocalApiBaseUrl(baseUrl)).origin;
}

function readPairingBootstrap(): string {
  if (bootstrapRead || typeof window === "undefined") return pairingBootstrap;
  bootstrapRead = true;
  const fragment = new URLSearchParams(window.location.hash.replace(/^#/, ""));
  pairingBootstrap = fragment.get(PAIRING_FRAGMENT_KEY)?.trim() || "";
  if (pairingBootstrap) {
    window.history.replaceState(
      window.history.state,
      document.title,
      `${window.location.pathname}${window.location.search}`,
    );
  }
  return pairingBootstrap;
}

async function responseData(response: Response): Promise<Record<string, unknown>> {
  const payload = (await response.json()) as {
    data?: Record<string, unknown>;
    error?: { message?: string };
  };
  if (!response.ok || !payload.data) {
    throw new Error(payload.error?.message || tx`Pareamento local: HTTP ${response.status}`);
  }
  return payload.data;
}

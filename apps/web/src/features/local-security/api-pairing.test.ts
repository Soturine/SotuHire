import { afterEach, describe, expect, it, vi } from "vitest";

import { clearInMemoryPairing, normalizeLocalApiBaseUrl, pairedApiFetch } from "./api-pairing";

const BASE = "http://127.0.0.1:8787/api/v1";

afterEach(() => {
  clearInMemoryPairing();
  vi.restoreAllMocks();
});

describe("local API pairing", () => {
  it("exchanges a one-use proof, keeps credentials out of storage and retries with CSRF", async () => {
    const calls: Array<[string, RequestInit]> = [];
    const responses = [
      response(401, { error: { message: "session missing" } }),
      response(401, { error: { message: "pairing required" } }),
      response(401, { error: { message: "session missing" } }),
      response(200, { data: { challenge_id: "challenge-id-1234", proof: "proof-123456789012" } }),
      response(200, { data: { paired: true, csrf_token: "csrf-memory-only" } }),
      response(200, { data: { saved: true } }),
    ];
    vi.stubGlobal(
      "fetch",
      vi.fn(async (url: string, init: RequestInit = {}) => {
        calls.push([url, init]);
        return responses.shift() as Response;
      }),
    );
    const storageSpy = vi.spyOn(Storage.prototype, "setItem");
    window.location.hash = "sotuhire-pairing=bootstrap-memory-only";

    const result = await pairedApiFetch(BASE, "/profile/import-text", {
      method: "POST",
      headers: { "content-type": "application/json" },
      body: JSON.stringify({ text: "fixture" }),
    });

    expect(result.status).toBe(200);
    expect(calls.map(([url]) => url)).toEqual([
      "http://127.0.0.1:8787/api/v1/security/csrf",
      `${BASE}/profile/import-text`,
      "http://127.0.0.1:8787/api/v1/security/csrf",
      "http://127.0.0.1:8787/api/v1/security/pairing/start",
      "http://127.0.0.1:8787/api/v1/security/pairing/complete",
      `${BASE}/profile/import-text`,
    ]);
    expect(calls[3][1].headers).toMatchObject({
      "X-SotuHire-Pairing-Bootstrap": "bootstrap-memory-only",
    });
    expect(calls[5][1].credentials).toBe("include");
    expect(calls[5][1].headers).toMatchObject({ "X-SotuHire-CSRF": "csrf-memory-only" });
    expect(storageSpy).not.toHaveBeenCalled();
    expect(window.location.hash).toBe("");
  });

  it("sends Career Copilot (v2) requests to /api/v2 with the v1 pairing session", async () => {
    // Before the apiVersion option the v2 layer passed an /api/v2 base here and the normalizer
    // threw "deve terminar em /api/v1": no v2 request ever left the browser in API mode.
    const calls: string[] = [];
    vi.stubGlobal(
      "fetch",
      vi.fn(async (url: string) => {
        calls.push(url);
        return response(200, { ok: true, data: [] });
      }),
    );
    const result = await pairedApiFetch(BASE, "/career-state", {}, { apiVersion: "v2" });
    expect(result.status).toBe(200);
    expect(calls).toEqual(["http://127.0.0.1:8787/api/v2/career-state"]);
  });

  it("accepts only loopback API roots", () => {
    expect(normalizeLocalApiBaseUrl("http://localhost:8787/api/v1/")).toBe(
      "http://localhost:8787/api/v1",
    );
    expect(() => normalizeLocalApiBaseUrl("https://api.example.com/api/v1")).toThrow(/loopback/);
    expect(() => normalizeLocalApiBaseUrl("http://user:secret@127.0.0.1:8787/api/v1")).toThrow(
      /loopback/,
    );
  });

  it("two writes right after a reload both go through", async () => {
    // As the server does: each renewal makes the previous code worthless.
    let valid = "";
    let renewals = 0;
    let refused = 0;
    const wait = () => new Promise((done) => setTimeout(done, 5 * ++renewals));
    vi.stubGlobal(
      "fetch",
      vi.fn(async (url: string, init: RequestInit = {}) => {
        if (url.endsWith("/security/csrf")) {
          valid = `code-${renewals + 1}`;
          const mine = valid;
          await wait();
          return response(200, { data: { csrf_token: mine } });
        }
        const sent = (init.headers as Record<string, string>)["X-SotuHire-CSRF"];
        if (sent === valid && valid) return response(200, { data: {} });
        refused += 1;
        return response(401, {});
      }),
    );

    const base = "http://127.0.0.1:8787/api/v1";
    const both = await Promise.all([
      pairedApiFetch(base, "/profile/items", { method: "POST" }),
      pairedApiFetch(base, "/tracker", { method: "POST" }),
    ]);

    expect(both.map((answer) => answer.status)).toEqual([200, 200]);
    expect(renewals).toBe(1);
    expect(refused).toBe(0);
  });
});

function response(status: number, payload: unknown): Response {
  return {
    status,
    ok: status >= 200 && status < 300,
    json: async () => payload,
  } as Response;
}

import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";

import { clearInMemoryPairing, pairedApiFetch } from "@/features/local-security/api-pairing";
import { leaveLocalhost, onPageHost, startFromLauncher } from "./mode";

const BASE = "http://127.0.0.1:8787/api/v1";
const answer = (data: unknown) => new Response(JSON.stringify({ ok: true, data }));

describe("opening SotuHire by its launcher", () => {
  const calls: string[] = [];

  beforeEach(() => {
    calls.length = 0;
    localStorage.clear();
    clearInMemoryPairing();
    vi.stubGlobal(
      "fetch",
      vi.fn(async (url: string) => {
        calls.push(new URL(url).pathname);
        await Promise.resolve();
        return answer({ challenge_id: "c", proof: "p", csrf_token: "csrf" });
      }),
    );
    window.location.hash = "sotuhire-pairing=one-use-code";
  });
  afterEach(() => {
    window.location.hash = "";
    vi.unstubAllGlobals();
  });

  it("uses the code at once, and requests wait for it", async () => {
    startFromLauncher();
    expect(window.location.hash).toBe("");
    expect(localStorage.getItem("sotuhire.api-mode")).toBe("real");
    expect(JSON.stringify({ ...localStorage })).not.toContain("one-use-code");
    await pairedApiFetch(onPageHost(BASE), "/profile");
    expect(calls).toEqual([
      "/api/v1/security/pairing/start",
      "/api/v1/security/pairing/complete",
      "/api/v1/profile",
    ]);
  });

  it("keeps the choice of sample data made in Settings, and the code for later", () => {
    localStorage.setItem("sotuhire.api-mode", "demo");
    startFromLauncher();
    expect(localStorage.getItem("sotuhire.api-mode")).toBe("demo");
    expect(window.location.hash).toBe("");
    expect(calls).toEqual([]);
  });

  it("changes nothing when the app is opened by its plain address", () => {
    window.location.hash = "";
    startFromLauncher();
    expect(localStorage.getItem("sotuhire.api-mode")).toBeNull();
    expect(calls).toEqual([]);
  });
});

describe("opening SotuHire at localhost", () => {
  it("moves to the address of the launcher and the extension, keeping the page and the code", () => {
    const replace = vi.fn();
    const href = "http://localhost:5173/application-lab?job=1#sotuhire-pairing=code";
    expect(leaveLocalhost({ hostname: "localhost", href, replace })).toBe(true);
    expect(replace).toHaveBeenCalledWith(href.replace("localhost", "127.0.0.1"));
  });

  it("stays when already there", () => {
    const replace = vi.fn();
    const href = "http://127.0.0.1:5173/";
    expect(leaveLocalhost({ hostname: "127.0.0.1", href, replace })).toBe(false);
    expect(replace).not.toHaveBeenCalled();
  });
});

describe("the API is called by the same host name as the page", () => {
  it("so the browser keeps the session cookie", () => {
    expect(onPageHost(BASE, "localhost")).toBe("http://localhost:8787/api/v1");
    expect(onPageHost("http://localhost:9000/api/v1", "127.0.0.1")).toBe(
      "http://127.0.0.1:9000/api/v1",
    );
    expect(onPageHost(BASE, "127.0.0.1")).toBe(BASE);
  });

  it("and any other address is left alone", () => {
    expect(onPageHost("http://[::1]:8787/api/v1", "localhost")).toBe("http://[::1]:8787/api/v1");
    expect(onPageHost(BASE, "sotuhire.example")).toBe(BASE);
  });
});

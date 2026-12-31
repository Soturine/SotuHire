import { createContext, useContext, useState, type ReactNode } from "react";

import {
  normalizeLocalApiBaseUrl,
  openedByLauncher,
  pairLocalApi,
} from "@/features/local-security/api-pairing";
import { ONLINE_DEMO } from "@/lib/online-demo";

export type ApiMode = "demo" | "real";

export const DEFAULT_API_URL = "http://127.0.0.1:8787/api/v1";
const ENV_API_URL = import.meta.env.VITE_SOTUHIRE_API_URL?.trim() || DEFAULT_API_URL;
const MODE_KEY = "sotuhire.api-mode";
const URL_KEY = "sotuhire.api-url";

interface Ctx {
  mode: ApiMode;
  setMode: (m: ApiMode) => void;
  baseUrl: string;
  setBaseUrl: (u: string) => void;
}

const ApiModeContext = createContext<Ctx | null>(null);

const LOOPBACK = ["localhost", "127.0.0.1"];

/**
 * To the browser `localhost` and `127.0.0.1` are different sites, each with its own session and
 * choices: opened by the extension at one and by the launcher at the other, the same app showed
 * sample data in one of them. The launcher and the extension use 127.0.0.1, the address the pages
 * are served at, and whoever arrives by an old favorite is taken there, with the pairing code.
 */
export function leaveLocalhost(page: Pick<Location, "href" | "hostname" | "replace"> = location) {
  if (page.hostname !== "localhost") return false;
  const url = new URL(page.href);
  url.hostname = "127.0.0.1";
  page.replace(url.toString());
  return true;
}

/**
 * The session cookie of the API (SameSite=Strict) is only kept within one site, so the API is
 * called by the name the page was opened with.
 */
export function onPageHost(apiUrl: string, pageHost = window.location.hostname): string {
  const url = new URL(apiUrl);
  if (!LOOPBACK.includes(pageHost) || !LOOPBACK.includes(url.hostname)) return apiUrl;
  url.hostname = pageHost;
  return url.toString();
}

const savedUrl = () =>
  onPageHost(safeLocalApiUrl(localStorage.getItem(URL_KEY)?.trim() || ENV_API_URL));

/**
 * Called once, before the first render. Whoever opens SotuHire by its launcher wants their own data,
 * so sample data is not the starting point then; a choice made before in Settings is kept.
 */
export function startFromLauncher(): void {
  if (ONLINE_DEMO || !openedByLauncher()) return;
  if (!localStorage.getItem(MODE_KEY)) localStorage.setItem(MODE_KEY, "real");
  // a failure here shows in the first request, which tries again with the same code
  if (localStorage.getItem(MODE_KEY) === "real") pairLocalApi(savedUrl()).catch(() => undefined);
}

export function ApiModeProvider({ children }: { children: ReactNode }) {
  const [mode, setModeState] = useState<ApiMode>(() => {
    const saved = localStorage.getItem(MODE_KEY);
    return saved === "real" && !ONLINE_DEMO ? "real" : "demo";
  });
  const [baseUrl, setBaseUrlState] = useState<string>(savedUrl);

  const setMode = (m: ApiMode) => {
    if (ONLINE_DEMO) return;
    setModeState(m);
    localStorage.setItem(MODE_KEY, m);
  };
  const setBaseUrl = (u: string) => {
    const normalized = onPageHost(normalizeLocalApiBaseUrl(u));
    setBaseUrlState(normalized);
    localStorage.setItem(URL_KEY, normalized);
  };

  return (
    <ApiModeContext.Provider value={{ mode, setMode, baseUrl, setBaseUrl }}>
      {children}
    </ApiModeContext.Provider>
  );
}

function safeLocalApiUrl(value: string): string {
  try {
    return normalizeLocalApiBaseUrl(value);
  } catch {
    localStorage.removeItem(URL_KEY);
    return DEFAULT_API_URL;
  }
}

export function useApiMode() {
  const ctx = useContext(ApiModeContext);
  if (!ctx) throw new Error("useApiMode must be used inside ApiModeProvider");
  return ctx;
}

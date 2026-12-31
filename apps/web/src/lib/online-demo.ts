/**
 * The copy of the app on the public site (`npm run build:online`). It has only the sample data: no
 * way to reach an API, and the page's own policy refuses every connection (see `vite.config.ts`).
 */
export const ONLINE_DEMO = import.meta.env.VITE_SOTUHIRE_ONLINE === "1";

export const INSTALL_GUIDE = "https://soturine.github.io/SotuHire/05-user-guide/getting-started/";

/** An address inside the app, wherever it is served from. */
export const appPath = (path: string) => import.meta.env.BASE_URL.replace(/\/$/, "") + path;

/** Folders of a static site end in "/", and the menu knows the screens without it. */
export function dropFinalSlash(): void {
  const { pathname, search, hash } = window.location;
  if (!ONLINE_DEMO || !pathname.endsWith("/") || pathname === import.meta.env.BASE_URL) return;
  window.history.replaceState(null, "", pathname.slice(0, -1) + search + hash);
}

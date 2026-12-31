import { RouterProvider } from "@tanstack/react-router";
import React from "react";
import ReactDOM from "react-dom/client";

import { getRouter } from "./router";
import { leaveLocalhost, startFromLauncher } from "./lib/api/mode";
import { dropFinalSlash } from "./lib/online-demo";
import { applyStoredAppearance } from "./lib/preferences";
import "@fontsource-variable/atkinson-hyperlegible-next";
import "@fontsource-variable/source-serif-4/opsz.css";
import "@fontsource-variable/atkinson-hyperlegible-mono";
import "./styles.css";

applyStoredAppearance();
dropFinalSlash();
const router = getRouter();

declare module "@tanstack/react-router" {
  interface Register {
    router: typeof router;
  }
}

const root = document.getElementById("root");

if (!root) {
  throw new Error("SotuHire web root element not found.");
}

if (!leaveLocalhost()) {
  startFromLauncher();
  ReactDOM.createRoot(root).render(
    <React.StrictMode>
      <RouterProvider router={router} />
    </React.StrictMode>,
  );
}

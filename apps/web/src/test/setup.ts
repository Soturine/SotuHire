import "@testing-library/jest-dom/vitest";

import { afterAll, afterEach, beforeAll } from "vitest";

import { server } from "./server";

// Tests read the interface in Portuguese, its source language, whatever the machine is set to.
window.localStorage.setItem("sotuhire.ui-preferences.v1", JSON.stringify({ locale: "pt-BR" }));

beforeAll(() => server.listen({ onUnhandledRequest: "error" }));
afterEach(() => server.resetHandlers());
afterAll(() => server.close());

import { defineConfig } from "@playwright/test";

const address = "http://127.0.0.1:4180/SotuHire/demo/";

/** The demonstration of the public site, built and served under the same address as there. */
export default defineConfig({
  testDir: "./tests/online",
  timeout: 30_000,
  expect: { timeout: 8_000 },
  fullyParallel: true,
  reporter: "list",
  use: { baseURL: address, locale: "pt-BR", viewport: { width: 1440, height: 1000 } },
  projects: [{ name: "chromium", use: { browserName: "chromium" } }],
  webServer: {
    command:
      "npm run build:online && npx vite preview --mode online --host 127.0.0.1 --port 4180 --strictPort",
    url: address,
    reuseExistingServer: false,
    timeout: 120_000,
  },
});

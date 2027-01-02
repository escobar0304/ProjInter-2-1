import { defineConfig, devices } from "@playwright/test"

/**
 * Testes funcionais de ponta a ponta (US_C013). Correm contra a aplicação já a funcionar, com os
 * dados de exemplo: por omissão, a do `docker compose up`. Outro endereço: E2E_BASE_URL.
 */
export default defineConfig({
  testDir: "./e2e",
  outputDir: "./test-results",
  forbidOnly: Boolean(process.env.CI),
  // Sem repetições: um teste que só passa à segunda é um defeito ou um teste mal feito.
  retries: 0,
  reporter: process.env.CI ? [["list"], ["html", { open: "never" }]] : "list",
  use: {
    baseURL: process.env.E2E_BASE_URL ?? "http://localhost:8080",
    // Sem sessão, a interface segue o idioma do browser (US_C019).
    locale: "pt-PT",
    timezoneId: "Europe/Lisbon",
    screenshot: "only-on-failure",
    trace: "retain-on-failure",
  },
  projects: [{ name: "chromium", use: { ...devices["Desktop Chrome"], locale: "pt-PT" } }],
})

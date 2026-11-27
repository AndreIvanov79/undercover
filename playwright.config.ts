import { defineConfig } from "@playwright/test";

// The tests run their own servers on their own ports and database, so they
// never touch a claims queue that is in use.
const BACKEND_PORT = "8100";
const DASHBOARD_PORT = "5273";

export default defineConfig({
  testDir: "e2e",
  outputDir: "e2e/test-results",
  reporter: "list",
  use: { baseURL: `http://localhost:${DASHBOARD_PORT}` },
  webServer: [
    {
      command: `uv run -m backend.reset && uv run -m uvicorn backend.main:app --port ${BACKEND_PORT}`,
      url: `http://127.0.0.1:${BACKEND_PORT}/api/health`,
      env: { UNDERCOVER_DB: "e2e/.db/e2e.db" },
      reuseExistingServer: false,
    },
    {
      command: `npx vite dashboard --port ${DASHBOARD_PORT} --strictPort`,
      url: `http://localhost:${DASHBOARD_PORT}`,
      env: { BACKEND_PORT },
      reuseExistingServer: false,
    },
  ],
});

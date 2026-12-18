import { defineConfig } from "@playwright/test";

export default defineConfig({
  testDir: "e2e",
  timeout: 60_000,
  workers: 1,
  use: { baseURL: "http://localhost:5173", headless: true, viewport: { width: 1280, height: 800 } },
  webServer: [
    {
      command: "../backend/.venv/bin/uvicorn app.main:app --port 8000",
      cwd: "../backend",
      url: "http://localhost:8000/state",
      env: { MOCK_TIME_SCALE: "20" },
      reuseExistingServer: false,
    },
    {
      command: "npx vite --port 5173 --strictPort",
      url: "http://localhost:5173",
      reuseExistingServer: false,
    },
  ],
});

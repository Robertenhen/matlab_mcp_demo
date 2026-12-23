import { defineConfig } from "@playwright/test";

export default defineConfig({
  testDir: "./tests",
  fullyParallel: false,
  workers: 1,
  reporter: "line",
  use: {
    baseURL: "http://127.0.0.1:8771",
    channel: "chrome",
    viewport: { width: 1440, height: 960 },
    screenshot: "only-on-failure",
  },
  webServer: {
    command:
      "uv run model-iteration-ui --home .model-iteration-e2e --backend fake --port 8771 --no-browser",
    url: "http://127.0.0.1:8771/api/meta",
    cwd: "..",
    reuseExistingServer: true,
    timeout: 30_000,
  },
});

import { defineConfig, devices } from '@playwright/test';

/**
 * P7-S1 live smoke against a locally running MAINTiDOC web server (loopback only).
 *
 * Required environment (nothing secret is stored in the repo):
 *   MAINTIDOC_SMOKE_RUN_DIR  run folder created by scripts/phase5/prepare_s4.py (holds private/credentials.json)
 * Optional:
 *   MAINTIDOC_SMOKE_ORIGIN   default http://127.0.0.1:18506
 *   MAINTIDOC_SMOKE_USER     default demo-tech-a (fictional TEST_ONLY account)
 *   MAINTIDOC_SMOKE_REPORT   JSON report path (default: test-results/p7s1-live-smoke.json)
 *   PLAYWRIGHT_CHROMIUM_EXECUTABLE  explicit local Chromium binary
 */
const origin = process.env.MAINTIDOC_SMOKE_ORIGIN ?? 'http://127.0.0.1:18506';

export default defineConfig({
  testDir: './e2e',
  testMatch: '**/*.spec.ts',
  fullyParallel: false,
  workers: 1,
  retries: 0,
  // Real model inference: cold start + two turns can take several minutes.
  timeout: 15 * 60 * 1000,
  reporter: [['list']],
  use: {
    ...devices['Desktop Chrome'],
    baseURL: origin,
    headless: true,
    trace: 'off',
    screenshot: 'only-on-failure',
    launchOptions: process.env.PLAYWRIGHT_CHROMIUM_EXECUTABLE
      ? { executablePath: process.env.PLAYWRIGHT_CHROMIUM_EXECUTABLE }
      : {},
  },
});

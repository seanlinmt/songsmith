import { defineConfig, devices } from '@playwright/test';
import 'dotenv/config';

export default defineConfig({
  testDir: './tests',
  fullyParallel: false,
  timeout: 180000,
  expect: {
    timeout: 30000,
  },
  reporter: [
    ['list'],
    ['@midscene/web/playwright-reporter', { mode: 'merged' }],
    ['html', { open: 'never' }],
  ],
  use: {
    baseURL: process.env.APP_URL || 'http://127.0.0.1:8788',
    headless: true,
    viewport: { width: 1280, height: 800 },
    trace: 'on-first-retry',
    screenshot: 'only-on-failure',
  },
  projects: [
    {
      name: 'chromium',
      use: { ...devices['Desktop Chrome'], viewport: { width: 1280, height: 800 } },
    },
  ],
});

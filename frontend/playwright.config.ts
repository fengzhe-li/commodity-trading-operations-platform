import { defineConfig } from '@playwright/test';
const ci = !!process.env.CI;
const databaseUrl = process.env.DATABASE_URL;
if (!databaseUrl) throw new Error('Set DATABASE_URL to a real PostgreSQL database before running Playwright.');
export default defineConfig({
  testDir: './e2e',
  reporter: 'list',
  use: { baseURL: 'http://127.0.0.1:4173', headless: true },
  webServer: [
    { command: 'python -m uvicorn app.main:app --host 127.0.0.1 --port 8000', cwd: '../backend', url: 'http://127.0.0.1:8000/health', reuseExistingServer: !ci, env: { DATABASE_URL: databaseUrl } },
    { command: 'npm run dev -- --host 127.0.0.1 --port 4173', url: 'http://127.0.0.1:4173', reuseExistingServer: !ci },
  ],
  timeout: 60_000,
});

import { defineConfig } from '@playwright/test'

export default defineConfig({
  testDir: 'tests',
  fullyParallel: false,
  workers: 1,
  timeout: 45_000,
  use: {
    baseURL: 'http://127.0.0.1:8000',
    channel: process.env.CI ? 'chromium' : 'chrome',
    viewport: {width:1440,height:900},
    trace: 'retain-on-failure',
  },
  webServer: {
    command: process.platform === 'win32'
      ? '..\\.venv\\Scripts\\python.exe -m uvicorn codeatlas.api:app --app-dir .. --port 8000'
      : '../.venv/bin/python -m uvicorn codeatlas.api:app --app-dir .. --port 8000',
    url: 'http://127.0.0.1:8000/health',
    reuseExistingServer: !process.env.CI,
    env: {CODEATLAS_STATE: process.env.CODEATLAS_STATE ?? '../.codeatlas/workbench.sqlite3'},
    timeout: 25_000,
  },
})

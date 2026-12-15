const { defineConfig, devices } = require('@playwright/test');

module.exports = defineConfig({
  testDir: './tests',
  timeout: 60_000,
  expect: { timeout: 15_000 },
  fullyParallel: false,
  workers: 1,
  retries: 0,
  reporter: [['list'], ['html', { open: 'never', outputFolder: 'report' }]],
  use: {
    baseURL: 'http://127.0.0.1:4173',
    trace: 'retain-on-failure',
    screenshot: 'only-on-failure',
    // the site draws a WebGL map; software GL keeps it deterministic in headless
    launchOptions: { args: ['--use-gl=swiftshader', '--enable-unsafe-swiftshader', '--no-sandbox'] },
  },
  projects: [
    {
      name: 'desktop',
      use: { ...devices['Desktop Chrome'], viewport: { width: 1280, height: 800 } },
    },
    {
      name: 'phone',
      use: { ...devices['Desktop Chrome'], viewport: { width: 390, height: 844 } },
      testMatch: /phone|a11y|edge/,
    },
  ],
  webServer: {
    command: 'node serve.js ../web 4173',
    port: 4173,
    reuseExistingServer: true,
    timeout: 20_000,
  },
});

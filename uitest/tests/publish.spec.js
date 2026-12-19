// What the published site has to be, not just what the page has.
//
// The site ships as a directory: the page at the root and data/ beside it. The
// pages under web/ and the CSVs under data/ are only correct together, and the
// failure when they are apart is silent - Cloudflare Pages answers a path it does
// not have with the page HTML at status 200, so every /data/ request parses to
// nothing and the dashboard loads with no cities, no worst-air list and no scored
// accuracy for Karnal. That is exactly what happened on 2026-12-18 when the site
// moved to publishing from the repository.
//
// These tests stage the output the way the Pages build does, serve it the way
// Pages serves it, and fail if the page is published without its data.
const { test, expect } = require('@playwright/test');
const http = require('http');
const fs = require('fs');
const path = require('path');
const { execFileSync } = require('child_process');

const REPO = path.resolve(__dirname, '..', '..');
const DIST = path.join(REPO, 'dist-uitest');
const DATA_FILES = ['per_city_model.csv', 'cities.csv', 'cities_global.csv', 'forecast_today.csv'];
const FETCHED = [...DATA_FILES, 'fires-viirs375.json'];

const TYPES = {
  '.html': 'text/html; charset=utf-8',
  '.js': 'text/javascript; charset=utf-8',
  '.css': 'text/css; charset=utf-8',
  '.csv': 'text/csv; charset=utf-8',
  '.json': 'application/json; charset=utf-8',
  '.svg': 'image/svg+xml',
  '.png': 'image/png',
  '.jpg': 'image/jpeg',
};

function stage() {
  fs.rmSync(DIST, { recursive: true, force: true });
  fs.mkdirSync(path.join(DIST, 'data'), { recursive: true });
  fs.cpSync(path.join(REPO, 'web'), DIST, { recursive: true });
  fs.cpSync(path.join(REPO, 'data'), path.join(DIST, 'data'), { recursive: true });
}

// The same server Cloudflare runs: a file if it exists, otherwise the page.
function servePagesLike() {
  const server = http.createServer((req, res) => {
    const rel = decodeURIComponent((req.url || '/').split('?')[0]).replace(/^\/+/, '');
    const file = path.join(DIST, rel === '' ? 'index.html' : rel);
    if (!file.startsWith(DIST)) { res.writeHead(403).end(); return; }
    let body;
    try { body = fs.readFileSync(file); } catch {
      // Pages' behaviour that hid the bug: unknown paths get the page, with 200.
      body = fs.readFileSync(path.join(DIST, 'index.html'));
      res.writeHead(200, { 'content-type': TYPES['.html'] }).end(body);
      return;
    }
    res.writeHead(200, { 'content-type': TYPES[path.extname(file)] || 'application/octet-stream' }).end(body);
  });
  return new Promise((resolve) => server.listen(0, '127.0.0.1', () => resolve(server)));
}

test.beforeAll(() => stage());
test.afterAll(() => fs.rmSync(DIST, { recursive: true, force: true }));

test('the staged output carries the page and every file it fetches', async () => {
  expect(fs.existsSync(path.join(DIST, 'index.html'))).toBe(true);
  for (const name of FETCHED) {
    const file = path.join(DIST, 'data', name);
    expect(fs.existsSync(file), `dist/data/${name} is missing from the published output`).toBe(true);
    expect(fs.statSync(file).size, `dist/data/${name} is empty`).toBeGreaterThan(0);
  }
});

test('the build guard refuses an output without its data', async () => {
  // Run the real guard against a directory that has the page and nothing else, which
  // is the shape that published broken on 2026-12-18.
  const broken = path.join(DIST, 'broken');
  fs.mkdirSync(broken, { recursive: true });
  fs.copyFileSync(path.join(DIST, 'index.html'), path.join(broken, 'index.html'));
  let failed = false;
  let message = '';
  try {
    execFileSync('sh', [path.join(REPO, 'scripts', 'verify_dist.sh'), broken], { encoding: 'utf8' });
  } catch (error) {
    failed = true;
    message = String(error.stderr || error.message);
  }
  fs.rmSync(broken, { recursive: true, force: true });
  expect(failed, 'the guard passed an output with no data/ in it').toBe(true);
  expect(message).toContain('missing or empty');
});

test('every data URL serves data, not the page', async ({ page }) => {
  const server = await servePagesLike();
  const base = `http://127.0.0.1:${server.address().port}`;
  try {
    for (const name of DATA_FILES) {
      const res = await page.request.get(`${base}/data/${name}`);
      expect(res.status(), `${name} should be served`).toBe(200);
      const type = res.headers()['content-type'] || '';
      expect(type, `${name} came back as HTML: the page was published without its data`).toContain('text/csv');
      const body = await res.text();
      expect(body.slice(0, 40).toLowerCase(), `${name} contains the page`).not.toContain('<!doctype');
      expect(body.split('\n').length, `${name} looks empty`).toBeGreaterThan(1);
    }
  } finally {
    await new Promise((resolve) => server.close(resolve));
  }
});

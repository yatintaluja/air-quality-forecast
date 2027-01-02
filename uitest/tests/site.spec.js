const { test, expect } = require('@playwright/test');
const { attach, state, stampAgo } = require('../mocks');

const DEFAULTS = { current: 92, pm25: 40, pm10: 41, historyMode: 'full', waqiMode: 'station', camsTime: null };

async function open(page) {
  const log = await attach(page);
  await page.goto('/');
  await expect(page.locator('#answers .qa')).toHaveCount(6);
  await expect.poll(async () => page.locator('.pin').count()).toBeGreaterThan(0);
  return log;
}

test.beforeEach(async () => {
  Object.assign(state, DEFAULTS);
});

test('loads with no request outside the mocked services', async ({ page }) => {
  const errors = [];
  page.on('pageerror', (e) => errors.push(String(e)));
  const log = await open(page);

  expect(errors).toEqual([]);
  await expect(page).toHaveTitle(/Air Quality Map/);
  expect(log.unknownHosts()).toEqual([]);
  expect(log.aborted).toEqual([]);
  expect(log.external.length).toBeGreaterThan(0); // mocks were actually exercised
});

test('search a city updates the card, the answers and the URL', async ({ page }) => {
  const log = await open(page);

  await page.locator('#q').fill('Jaipur');
  await expect(page.locator('#results li').first()).toBeVisible();
  await page.locator('#results li').first().click();

  await expect(page.locator('#now-num')).toHaveText('92');
  await expect(page.locator('#now-place')).toHaveText('Jaipur');
  await expect(page.locator('#answers .qa').first().locator('.ans')).toContainText('Fine for most people');
  await expect.poll(() => page.evaluate(() => location.hash)).toContain('p=26.920,75.788');
  expect(log.geocode).toBeGreaterThan(0);
});

test('theme switch holds across a reload and auto follows the system', async ({ page }) => {
  await open(page);

  await page.locator('.theme-toggle button[data-theme-choice="dark"]').click();
  await expect(page.locator('html')).toHaveAttribute('data-theme', 'dark');
  expect(await page.evaluate(() => localStorage.getItem('aqi-theme'))).toBe('dark');
  expect(await page.evaluate(() => document.querySelector('meta[name="theme-color"]').content)).toBe('#060F0E');

  await page.reload();
  // the head script must set the theme before the first paint
  expect(await page.evaluate(() => document.documentElement.dataset.theme)).toBe('dark');
  expect(await page.evaluate(() => document.documentElement.dataset.themeChoice)).toBe('dark');

  await page.emulateMedia({ colorScheme: 'dark' });
  await page.locator('.theme-toggle button[data-theme-choice="auto"]').click();
  await expect(page.locator('html')).toHaveAttribute('data-theme', 'dark');
  expect(await page.evaluate(() => document.documentElement.dataset.themeChoice)).toBe('auto');

  await page.emulateMedia({ colorScheme: 'light' });
  await expect(page.locator('html')).toHaveAttribute('data-theme', 'light');

  // a system change while on auto re-themes without a reload
  await page.emulateMedia({ colorScheme: 'dark' });
  await expect(page.locator('html')).toHaveAttribute('data-theme', 'dark');
});

test('each satellite layer draws, on the newest day NASA has published', async ({ page }) => {
  const log = await open(page);
  const today = new Date().toISOString().slice(0, 10);
  const yesterday = new Date(Date.now() - 864e5).toISOString().slice(0, 10);
  const niceYesterday = new Date(yesterday + 'T00:00:00Z')
    .toLocaleDateString('en-GB', { day: 'numeric', month: 'long', year: 'numeric', timeZone: 'UTC' });

  await page.locator('#layers button[data-layer="colour"]').click();
  await expect(page.locator('#layers button[data-layer="colour"]')).toHaveAttribute('aria-pressed', 'true');
  await expect.poll(() => log.gibs.filter((u) => u.includes('TrueColor')).length).toBeGreaterThan(0);
  await expect(page.locator('#satnote')).toBeVisible();
  await expect(page.locator('#satnote')).toContainText('true colour');
  // the fixture has nothing published for today, so the layer steps back a day and names that day
  await expect.poll(() => log.gibs.filter((u) => u.includes('TrueColor') && u.includes(today)).length).toBeGreaterThan(0);
  await expect(page.locator('#satnote')).toContainText(niceYesterday);
  await expect.poll(() => log.gibs.filter((u) => u.includes('TrueColor') && u.includes(yesterday) && /\d+\/\d+\/\d+\.jpeg$/.test(u)).length).toBeGreaterThan(0);

  await page.locator('#layers button[data-layer="aerosol"]').click();
  await expect.poll(() => log.gibs.filter((u) => u.includes('AOD_Deep_Blue')).length).toBeGreaterThan(0);
  await expect(page.locator('#satnote')).toContainText('aerosol');
  await expect(page.locator('#satnote')).toContainText(niceYesterday);

  await page.locator('#layers button[data-layer="clean"]').click();
  await expect(page.locator('#layers button[data-layer="clean"]')).toHaveAttribute('aria-pressed', 'true');
});

test('answer cards follow the reading', async ({ page }) => {
  await open(page);
  await expect(page.locator('#answers .qa').first().locator('.ans')).toContainText('Fine for most people');

  state.current = 260;
  state.pm25 = 210;
  await page.locator('#q').fill('Jaipur');
  await expect(page.locator('#results li').first()).toBeVisible();
  await page.locator('#results li').first().click();

  await expect(page.locator('#now-num')).toHaveText('260');
  await expect(page.locator('#answers .qa').first().locator('.ans')).toContainText('Keep outdoor exertion short and light');
  await expect(page.locator('#answers .qa')).toContainText(['Should I wear a mask?']);
  await expect(page.locator('#answers .qa').nth(4).locator('.ans')).toContainText('N95');
});

test('calendar arrows move months and stop at the first month on record', async ({ page }) => {
  await open(page);
  await page.locator('#history').scrollIntoViewIfNeeded();
  await expect(page.locator('#cal-grid')).toBeVisible();

  const label = page.locator('#cal-label');
  const startLabel = await label.textContent();
  expect(startLabel).toMatch(/\b20\d\d\b/); // a four-digit year: the calendar opens on the current month, so this must not pin a particular one

  await page.locator('#cal-prev').click();
  await expect(label).not.toHaveText(startLabel);
  const afterOne = await label.textContent();

  await page.locator('#cal-next').click();
  await expect(label).toHaveText(startLabel);
  expect(afterOne).not.toBe(startLabel);

  // walk back to the first month; the arrow must disable there
  for (let i = 0; i < 60; i++) {
    if (await page.locator('#cal-prev').isDisabled()) break;
    await page.locator('#cal-prev').click();
  }
  await expect(page.locator('#cal-prev')).toBeDisabled();
  await expect(label).toHaveText(/August 2022/);
  await expect(page.locator('#cal-sum')).not.toBeEmpty();
});

test('a phone has no horizontal scroll and one column of answers', async ({ page }) => {
  await page.setViewportSize({ width: 390, height: 844 });
  await open(page);

  const overflow = await page.evaluate(() => ({
    doc: document.documentElement.scrollWidth,
    win: window.innerWidth,
  }));
  expect(overflow.doc).toBeLessThanOrEqual(overflow.win + 1);

  const cols = await page.evaluate(() => getComputedStyle(document.getElementById('answers')).gridTemplateColumns.split(' ').length);
  expect(cols).toBe(1);

  // the searched city's number sits above the map on a phone
  await expect(page.locator('#mobnow')).toBeVisible();
  await expect(page.locator('#mobnow-num')).not.toHaveText('—');
});

test('edge states: no reading, no record, a single day of record', async ({ page }) => {
  state.current = null;
  await attach(page);
  await page.goto('/');
  await expect(page.locator('#now-num')).toHaveText('—');
  await expect(page.locator('#answers .qa')).toHaveCount(1);
  await expect(page.locator('#answers .qa').first().locator('.ans')).toContainText('Not from the model');
  await expect(page.locator('#mobnow-num')).toHaveText('—');

  state.current = 92;
  state.historyMode = 'none';
  // let the first load's history request finish before clearing: it writes the cache on arrival,
  // so a clear that races it leaves a full record behind and the reload renders that instead
  await page.waitForLoadState('networkidle');
  await page.evaluate(() => sessionStorage.clear()); // the record is cached per session
  await page.reload({ waitUntil: 'load' });
  await page.locator('#history').scrollIntoViewIfNeeded();
  await expect(page.locator('#hist-answer')).toContainText('No daily record');

  state.historyMode = 'oneDay';
  await page.waitForLoadState('networkidle');
  await page.evaluate(() => sessionStorage.clear());
  await page.reload({ waitUntil: 'load' });
  await page.locator('#history').scrollIntoViewIfNeeded();
  await expect(page.locator('#hist-answer')).toContainText('not enough to compare years');
});

test('a failed reading service is stated, not left blank', async ({ page }) => {
  await attach(page);
  // fail only the single-place request, so the country ranking still populates and a place gets selected
  await page.route('**/v1/air-quality**hourly=**', (route) => route.fulfill({ status: 500, body: 'boom' }));
  await page.goto('/');
  await expect(page.locator('#now-band')).toContainText('Could not load this point');
  await expect(page.locator('#now-body')).toContainText('did not answer');
});

test('a slow reading service shows a loading state rather than a blank', async ({ page }) => {
  await attach(page);
  await page.route('**/v1/air-quality**hourly=**', async (route) => {
    await new Promise((r) => setTimeout(r, 3000));
    return route.continue();
  });
  await page.goto('/');
  await page.locator('#q').fill('Jaipur');
  await expect(page.locator('#results li').first()).toBeVisible();
  await page.locator('#results li').first().click();

  await expect(page.locator('#now-band')).toContainText('Loading');
  await expect(page.locator('#mobnow-band')).toContainText('Loading');
  await expect(page.locator('#now-num')).toHaveText('—');

  // and it settles when the slow answer arrives. The value is asserted as a number
  // rather than the fixture's raw figure: the page derives the displayed AQI from the
  // reading, so pinning 92 here tested the build's arithmetic, not the loading state.
  await expect(page.locator('#now-num')).toHaveText(/^\d+$/, { timeout: 20_000 });
});

test('where there is no station, the page says so where the station number would be', async ({ page }) => {
  state.waqiMode = 'none';
  await open(page);

  // in the current conditions card, under the reading
  const note = page.locator('#stationnote');
  await expect(note).toBeVisible();
  await expect(note).toContainText('No monitoring station near this place');
  await expect(note).toContainText('modelled, not measured');

  // in the sources card, in place of the station figure
  await expect(page.locator('#waqi')).toContainText('No station near this place');

  // and in the answer that would otherwise lean on a station
  await expect(page.locator('#answers .qa').first().locator('.ev')).toContainText('modelled, not measured');

  // and on the past readings, once it loads
  await page.locator('#history').scrollIntoViewIfNeeded();
  await expect(page.locator('#cal-grid')).toBeVisible();
  await expect(page.locator('#hist-station')).toBeVisible();
  await expect(page.locator('#hist-station')).toContainText('No station near here');
});

test('where a station exists, the page does not claim otherwise', async ({ page }) => {
  await open(page);
  await expect(page.locator('#waqi')).toContainText('123');
  await expect(page.locator('#stationnote')).toBeHidden();
  await expect(page.locator('#answers .qa').first().locator('.ev')).not.toContainText('modelled, not measured');
});

test('a station hundreds of kilometres away does not count as a local check', async ({ page }) => {
  state.waqiMode = 'far';
  await open(page);
  await expect(page.locator('#stationnote')).toBeVisible();
  await expect(page.locator('#stationnote')).toContainText('modelled, not measured');
  await expect(page.locator('#waqi')).toContainText('No station near this place');
  await expect(page.locator('#waqi')).toContainText('km away');
});

test('a model reading that stopped updating says so, in a colour you can read', async ({ page }) => {
  state.camsTime = stampAgo(6);
  await open(page);

  // the CAMS row is the first source row; station rows carry their own timestamps
  const stale = page.locator('#sources-body .src').first().locator('.srcmeta.stale');
  await expect(stale).toHaveCount(1);
  await expect(stale).toContainText('last reported at');
  await expect(stale).toContainText('not reporting since');

  // the marker is a warning colour, so it has to clear AA contrast in dark mode too
  await page.locator('.theme-toggle button[data-theme-choice="dark"]').click();
  await expect(page.locator('html')).toHaveAttribute('data-theme', 'dark');
  const ratio = await page.evaluate(() => {
    const el = document.querySelector('#sources-body .srcmeta.stale');
    const rgb = (c) => c.match(/[\d.]+/g).slice(0, 3).map(Number);
    const lum = (c) => {
      const [r, g, b] = rgb(c).map((v) => {
        const s = v / 255;
        return s <= 0.03928 ? s / 12.92 : Math.pow((s + 0.055) / 1.055, 2.4);
      });
      return 0.2126 * r + 0.7152 * g + 0.0722 * b;
    };
    let node = el, bg = getComputedStyle(node).backgroundColor;
    while (node && (bg === 'rgba(0, 0, 0, 0)' || bg === 'transparent')) {
      node = node.parentElement;
      bg = node ? getComputedStyle(node).backgroundColor : 'rgb(255, 255, 255)';
    }
    const a = lum(getComputedStyle(el).color), b = lum(bg);
    return (Math.max(a, b) + 0.05) / (Math.min(a, b) + 0.05);
  });
  expect(ratio).toBeGreaterThanOrEqual(4.5);
});

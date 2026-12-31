const { test, expect } = require('@playwright/test');
const { attach, state } = require('../mocks');

async function open(page, theme) {
  await attach(page);
  await page.goto('/');
  await expect(page.locator('#answers .qa')).toHaveCount(6);
  if (theme) {
    await page.locator(`.theme-toggle button[data-theme-choice="${theme}"]`).click();
    await expect(page.locator('html')).toHaveAttribute('data-theme', theme);
  }
}

test.beforeEach(async () => {
  Object.assign(state, { current: 92, pm25: 40, pm10: 41, historyMode: 'full' });
});

for (const theme of ['light', 'dark']) {
  test(`axe finds no serious or critical violations (${theme})`, async ({ page }) => {
    await open(page, theme);
    await page.addScriptTag({ path: require.resolve('axe-core/axe.min.js') });
    const result = await page.evaluate(async () => {
      return await window.axe.run(document, {
        resultTypes: ['violations'],
        runOnly: { type: 'tag', values: ['wcag2a', 'wcag2aa', 'wcag21a', 'wcag21aa'] },
      });
    });
    const bad = result.violations.filter((v) => v.impact === 'serious' || v.impact === 'critical');
    const summary = bad.map((v) => ({ id: v.id, impact: v.impact, nodes: v.nodes.length, help: v.help }));
    expect(summary, JSON.stringify(summary, null, 2)).toEqual([]);
  });
}

test('keyboard: skip link first, visible focus, everything reachable', async ({ page }) => {
  await open(page);

  await page.keyboard.press('Tab');
  const first = await page.evaluate(() => {
    const el = document.activeElement;
    return { text: el.textContent.trim(), left: el.getBoundingClientRect().left };
  });
  expect(first.text).toMatch(/Skip to current conditions/i);
  expect(first.left).toBeGreaterThanOrEqual(0); // skip link becomes visible on focus

  const seen = [];
  for (let i = 0; i < 12; i++) {
    await page.keyboard.press('Tab');
    const info = await page.evaluate(() => {
      const el = document.activeElement;
      const cs = getComputedStyle(el);
      return {
        label: (el.getAttribute('aria-label') || el.textContent || el.tagName).trim().slice(0, 40),
        outline: cs.outlineStyle !== 'none' && parseFloat(cs.outlineWidth) > 0,
      };
    });
    seen.push(info);
    expect(info.outline, `no visible focus on: ${info.label}`).toBe(true);
  }
  // the theme control must be in the first dozen stops
  expect(seen.map((s) => s.label).join(' | ')).toMatch(/Light|Dark|Auto/);
});

test('tap targets are at least 40px on a phone', async ({ page }) => {
  await page.setViewportSize({ width: 390, height: 844 });
  await open(page);
  await page.locator('#history').scrollIntoViewIfNeeded();

  const small = await page.evaluate(() => {
    const out = [];
    const els = document.querySelectorAll('button, a, input, select, [role="button"]');
    els.forEach((el) => {
      const r = el.getBoundingClientRect();
      if (!r.width || !r.height) return; // hidden
      const inline = el.tagName === 'A' && (el.closest('p, li') || el.closest('.maplibregl-ctrl-attrib'));
      if (inline) return; // links inside prose, and the map attribution line, are text-sized by design
      if (Math.round(r.width) < 40 || Math.round(r.height) < 40) {
        out.push({ tag: el.tagName, label: (el.getAttribute('aria-label') || el.textContent || '').trim().slice(0, 40), w: Math.round(r.width), h: Math.round(r.height) });
      }
    });
    return out;
  });
  expect(small, JSON.stringify(small, null, 2)).toEqual([]);
});

for (const theme of ['light', 'dark']) {
  test(`text meets AA contrast (${theme})`, async ({ page }) => {
    await open(page, theme);
    await page.locator('#history').scrollIntoViewIfNeeded();

    const rows = await page.evaluate(() => {
      const parse = (c) => {
        const m = c.match(/rgba?\(([^)]+)\)/);
        if (!m) return null;
        const p = m[1].split(',').map(Number);
        return { r: p[0], g: p[1], b: p[2], a: p.length > 3 ? p[3] : 1 };
      };
      const lum = ({ r, g, b }) => {
        const f = (v) => { v /= 255; return v <= 0.03928 ? v / 12.92 : Math.pow((v + 0.055) / 1.055, 2.4); };
        return 0.2126 * f(r) + 0.7152 * f(g) + 0.0722 * f(b);
      };
      const ratio = (a, b) => { const la = lum(a), lb = lum(b); const hi = Math.max(la, lb), lo = Math.min(la, lb); return (hi + 0.05) / (lo + 0.05); };
      const bgOf = (el) => {
        let n = el;
        while (n) {
          const c = parse(getComputedStyle(n).backgroundColor);
          if (c && c.a > 0.5) return c;
          n = n.parentElement;
        }
        return parse(getComputedStyle(document.body).backgroundColor) || { r: 255, g: 255, b: 255, a: 1 };
      };
      const targets = [
        ['body copy', document.querySelector('header.hero .sub')],
        ['hero heading', document.querySelector('header.hero h1')],
        ['muted meta', document.querySelector('#now-asof')],
        ['answer text', document.querySelector('#answers .qa .ans')],
        ['answer evidence', document.querySelector('#answers .qa .ev')],
        ['question label', document.querySelector('#answers .qa h3')],
        ['year value', document.querySelector('.hist .yrval')],
        ['calendar legend', document.querySelector('.hist .callegend')],
        ['layer button', document.querySelector('#layers button')],
        ['worst-city value', document.querySelector('.chipcard .val')],
      ];
      return targets.map(([name, el]) => {
        if (!el) return { name, ratio: null, note: 'missing' };
        const cs = getComputedStyle(el);
        const fg = parse(cs.color);
        const bg = bgOf(el);
        return { name, ratio: +ratio(fg, bg).toFixed(2), size: parseFloat(cs.fontSize) };
      });
    });

    const failures = rows.filter((r) => r.ratio != null && r.ratio < (r.size >= 24 ? 3 : 4.5));
    expect(failures, JSON.stringify(rows, null, 2)).toEqual([]);
  });
}

test('screen readers: the map, the pins and the calendar are named', async ({ page }) => {
  await open(page);

  await expect(page.locator('#map')).toHaveAttribute('aria-label', /Air quality map/);
  await expect(page.locator('.theme-toggle')).toHaveAttribute('aria-label', /Colour theme/);

  const pins = page.locator('.pin');
  const n = await pins.count();
  expect(n).toBeGreaterThan(0);
  for (let i = 0; i < Math.min(n, 5); i++) {
    const label = await pins.nth(i).getAttribute('aria-label');
    expect(label).toMatch(/AQI \d+/);
  }

  await page.locator('#history').scrollIntoViewIfNeeded();
  await expect(page.locator('#cal-grid')).toHaveAttribute('role', 'list');
  const dayCells = page.locator('#cal-grid [role="listitem"]');
  expect(await dayCells.count()).toBeGreaterThan(20);
  await expect(dayCells.first()).toHaveAttribute('aria-label', /average|no reading/);
  await expect(page.locator('#cal-grid')).toHaveAttribute('aria-label', /Daily readings/);
  // the answers are a polite live region; the history card is not, so it does not talk over them
  await expect(page.locator('#answers')).toHaveAttribute('aria-live', 'polite');
  await expect(page.locator('#history')).not.toHaveAttribute('aria-live', /.+/);
});

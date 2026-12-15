# UI tests for the air quality site

Playwright suite for `aqi.yatintaluja.com`. It runs against a local copy of the site and answers
every external service from fixtures, so a run needs no network and gives the same result each time.

## Run it

```
npm install
npx playwright test              # everything
npx playwright test --project=desktop tests/site.spec.js
npx playwright test --project=phone -g "tap targets"
```

The config starts its own static server on port 4173 serving `../web`, the pages in this repository,
and maps their `data/*` requests onto the repository's `data/`. Point it at another copy by editing
the `webServer.command` in `playwright.config.js`.

Playwright's own Chromium is used, so run `npx playwright install chromium` once after `npm ci`.
CI runs exactly this (`.github/workflows/ci.yml`, job `ui`).

## What this suite has already caught

It is here because it found real defects that a review of screenshots and code did not:

- map pins with no accessible name, so a screen reader announced nothing for any reading on the map;
- band colours used as text in dark mode at 1.48:1 contrast, which passes a visual glance and fails
  anyone reading it.

Both were fixed in the site. The point of the suite is that the next one is caught before a user
finds it.

## What is covered

`tests/site.spec.js`, behaviour:

- loads with no request outside the mocked services, and no page errors
- search a city: results, selection, headline number, answer cards, URL hash
- theme: dark survives a reload with no flash, auto follows the system and re-themes live
- each satellite layer draws (the request to NASA GIBS is asserted, not just the button state)
- answer cards follow the reading, including the mask line at a high band
- calendar arrows move months, wrap correctly, and stop at the first month on record
- phone viewport: no horizontal scroll, one column of answers, the strip above the map
- edge states: no reading, no record, a single day of record
- a failed reading service is stated on the page, not left blank
- a slow reading service shows a loading state and settles

`tests/a11y.spec.js`, accessibility and usability:

- axe (WCAG 2.1 A and AA) in both themes, failing on any serious or critical violation
- keyboard: skip link first and visible on focus, visible focus on every stop, theme control reachable
- tap targets at least 40 px on a phone (text links inside prose and the map attribution excepted)
- computed contrast for the main text pairs in both themes, at AA
- accessible names for the map, every pin, and every calendar day

## How the mocks work

`mocks.js` intercepts every request. Localhost is passed through to the static server; the known
hosts are answered from fixtures; anything else is aborted and recorded, and the first test fails
if any request was aborted. That is the guard against a test quietly starting to depend on the
network.

The fixtures are deterministic: the reading series is a fixed seasonal curve, so year averages and
the calendar are stable run to run. `state` in `mocks.js` is what a test changes to set up a case:

```js
const { state } = require('../mocks');
state.current = 260;        // headline AQI
state.historyMode = 'none'; // 'full' | 'none' | 'oneDay'
```

MapLibre is served in place of the unpkg copy, so the map is real but the run stays offline:
`vendor/maplibre-gl.css` is committed and the JS comes from the `maplibre-gl` dev dependency unless
`vendor/maplibre-gl.js` is present.

The repository ships no WAQI token, so `mocks.js` answers the page's `data/waqi-config.js` request
with a fixture token. That is what lets the station cases exercise the real code path without a
secret in the repository.

## Adding a test

Most new cases need one of two things: a change to `state`, or a route override registered after
`attach(page)` (later routes win, which is how the failed and slow service cases are written). Keep
assertions on what the page shows, not on internal variables, and keep every external call mocked.

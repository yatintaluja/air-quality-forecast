// Deterministic stand-ins for every external service the page talks to.
// Nothing here reaches the network: each host is answered from a fixture,
// and anything not listed is aborted and reported so a stray dependency fails loudly.
const fs = require('fs');
const path = require('path');

const VENDOR = path.join(__dirname, 'vendor');
// vendor/ carries the MapLibre build so a run needs no network. If it is not there
// (a clone that did not vendor it), use the copy npm installed.
const VENDOR_FALLBACK = path.join(__dirname, 'node_modules', 'maplibre-gl', 'dist');
function vendorFile(name) {
  const local = path.join(VENDOR, name);
  return fs.existsSync(local) ? local : path.join(VENDOR_FALLBACK, name);
}
const PNG_1PX = Buffer.from(
  'iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJAAAADUlEQVR42mP8z8BQDwAEhQGAhKmMIQAAAABJRU5ErkJggg==',
  'base64');

// GIBS answers a date it has not published yet with a valid but empty tile. The
// fixtures mirror that: one 256x256 tile with imagery in it, one with nothing.
const PNG_TILE = Buffer.from(
  'iVBORw0KGgoAAAANSUhEUgAAAQAAAAEACAYAAABccqhmAAAC/0lEQVR4nO3UQQGAMADEsBvDv2UQ0jxiIWfbd3cG9Lx7zjagSAAQJgAIEwCECQDCBABhAoAwAUCYACBMABAmAAgTAIQJAMIEAGECgDABQJgAIEwAECYACBMAhAkAwgQAYQKAMAFAmAAgTAAQJgAIEwCECQDCBABhAoAwAUCYACBMABAmAAgTAIQJAMIEAGECgDABQJgAIEwAECYACBMAhAkAwgQAYQKAMAFAmAAgTAAQJgAIEwCECQDCBABhAoAwAUCYACBMABAmAAgTAIQJAMIEAGECgDABQJgAIEwAECYACBMAhAkAwgQAYQKAMAFAmAAgTAAQJgAIEwCECQDCBABhAoAwAUCYACBMABAmAAgTAIQJAMIEAGECgDABQJgAIEwAECYACBMAhAkAwgQAYQKAMAFAmAAgTAAQJgAIEwCECQDCBABhAoAwAUCYACBMABAmAAgTAIQJAMIEAGECgDABQJgAIEwAECYACBMAhAkAwgQAYQKAMAFAmAAgTAAQJgAIEwCECQDCBABhAoAwAUCYACBMABAmAAgTAIQJAMIEAGECgDABQJgAIEwAECYACBMAhAkAwgQAYQKAMAFAmAAgTAAQJgAIEwCECQDCBABhAoAwAUCYACBMABAmAAgTAIQJAMIEAGECgDABQJgAIEwAECYACBMAhAkAwgQAYQKAMAFAmAAgTAAQJgAIEwCECQDCBABhAoAwAUCYACBMABAmAAgTAIQJAMIEAGECgDABQJgAIEwAECYACBMAhAkAwgQAYQKAMAFAmAAgTAAQJgAIEwCECQDCBABhAoAwAUCYACBMABAmAAgTAIQJAMIEAGECgDABQJgAIEwAECYACBMAhAkAwgQAYQKAMAFAmAAgTAAQJgAIEwCECQDCBABhAoAwAUCYACBMABAmAAgTAIQJAMIEAGECgDABQJgAIEwAECYACBMAhAkAwgQAYQKAMAFAmAAgTAAQJgAIEwCECQDCBABhAoAwAUCYACBMABAmAAgTAIQJAMIEAGECgLAfIQYKBi5vFrwAAAAASUVORK5CYII=',
  'base64');
const PNG_BLANK = Buffer.from(
  'iVBORw0KGgoAAAANSUhEUgAAAQAAAAEACAYAAABccqhmAAABFUlEQVR4nO3BMQEAAADCoPVP7WsIoAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAeAMBPAABPO1TCQAAAABJRU5ErkJggg==',
  'base64');

// The state a test can change between runs.
const state = {
  current: 92,            // headline US AQI the model returns
  pm25: 40,
  pm10: 41,
  historyMode: 'full',    // 'full' | 'none' | 'oneDay'
  waqiMode: 'station',    // 'station' | 'none' | 'far' | 'error'
  historyStart: '2022-08-01',
  today: new Date().toISOString().slice(0, 10),
  camsTime: null,         // pin the model reading's timestamp; null keeps it current
};

const KNOWN_HOSTS = [
  'air-quality-api.open-meteo.com',
  'api.open-meteo.com',
  'geocoding-api.open-meteo.com',
  'api.bigdatacloud.net',
  'api.waqi.info',
  'api.openaq.org',
  'tiles.openfreemap.org',
  'gibs.earthdata.nasa.gov',
  'unpkg.com',
  'raw.githubusercontent.com',
];

function pad(n) { return String(n).padStart(2, '0'); }
// A wall-clock stamp the page will read as `hours` old in the model's +05:30 zone.
function stampAgo(hours, offsetSec = 19800) {
  const t = Date.now() + (offsetSec || 0) * 1000 - hours * 3600000;
  return new Date(t).toISOString().slice(0, 16);
}
function isoDate(d) { return d.toISOString().slice(0, 10); }
function addDays(iso, n) {
  const d = new Date(iso + 'T00:00:00Z');
  d.setUTCDate(d.getUTCDate() + n);
  return isoDate(d);
}
function dayIndex(iso, start) {
  return Math.round((new Date(iso + 'T00:00:00Z') - new Date(start + 'T00:00:00Z')) / 86400000);
}
// Deterministic seasonal + monthly curve, so year comparisons are stable run to run.
function dayMean(iso, start) {
  const i = dayIndex(iso, start);
  return 85 + 42 * Math.sin((2 * Math.PI * i) / 365.25) + 9 * Math.sin((2 * Math.PI * i) / 31);
}
function hourValue(iso, hour, start) {
  const base = dayMean(iso, start);
  return Math.max(3, Math.round(base + 18 * Math.sin((2 * Math.PI * (hour - 6)) / 24)));
}

// The archive fixture carries both columns the page has ever read: us_aqi and the
// PM2.5 the page converts itself now. One mapping, so the two stay consistent.
function pm25FromAqi(usAqi) { return usAqi.map((v) => (v == null ? null : v * 0.45)); }

function historySeries(startIso, endIso, mode) {
  const time = [], us_aqi = [];
  let day = startIso;
  let firstDay = null;
  while (day <= endIso) {
    if (mode === 'none') {
      for (let h = 0; h < 24; h++) { time.push(day + 'T' + pad(h) + ':00'); us_aqi.push(null); }
    } else if (mode === 'oneDay') {
      if (!firstDay) firstDay = day;
      for (let h = 0; h < 24; h++) {
        time.push(day + 'T' + pad(h) + ':00');
        us_aqi.push(day === firstDay ? hourValue(day, h, state.historyStart) : null);
      }
    } else {
      for (let h = 0; h < 24; h++) {
        time.push(day + 'T' + pad(h) + ':00');
        us_aqi.push(hourValue(day, h, state.historyStart));
      }
    }
    day = addDays(day, 1);
  }
  return { time, us_aqi };
}

function aqResponse(url) {
  const latParam = url.searchParams.get('latitude') || '';
  if (latParam.includes(',')) {
    // the country ranking asks for many points at once: always give it a number
    const lats = latParam.split(','), lons = (url.searchParams.get('longitude') || '').split(',');
    return lats.map((lat, i) => ({
      latitude: +lat, longitude: +(lons[i] || 0),
      current: { time: state.today + 'T18:00', us_aqi: 60 + ((i * 37) % 180) },
    }));
  }
  const start = url.searchParams.get('start_date');
  const end = url.searchParams.get('end_date');
  const tz = url.searchParams.get('timezone') || 'auto';
  if (start && end && start < addDays(state.today, -3)) {
    const s = historySeries(start, end, state.historyMode);
    // The page computes its past readings from the archive's hourly PM2.5 (it reads
    // hourly.pm2_5 and converts with the EPA table), so the archive fixture answers
    // with that field as well. Leaving it out makes the history look empty to the page.
    return {
      latitude: 26.9, longitude: 75.8, elevation: 430, timezone: 'Asia/Kolkata',
      utc_offset_seconds: 19800,
      hourly_units: { time: 'iso8601', us_aqi: 'USAQI', pm2_5: 'ug/m3' },
      hourly: { time: s.time, us_aqi: s.us_aqi, pm2_5: pm25FromAqi(s.us_aqi) },
    };
  }
  // live window: five days back, five ahead, hourly
  const from = addDays(state.today, -5);
  const to = addDays(state.today, 5);
  const s = historySeries(from, to, 'full');
  // The page calls a model reading stale after two hours, so this clock stays current
  // whatever time the suite runs at. A test pins an old one with state.camsTime.
  const camsTime = state.camsTime || stampAgo(0);
  return {
    latitude: 26.9, longitude: 75.8, elevation: 430, timezone: 'Asia/Kolkata',
    utc_offset_seconds: 19800,
    current_units: { us_aqi: 'USAQI', pm2_5: 'ug/m3' },
    current: state.current == null ? { time: camsTime, us_aqi: null } : {
      time: camsTime,
      us_aqi: state.current,
      pm2_5: state.pm25, pm10: state.pm10, carbon_monoxide: 704,
      nitrogen_dioxide: 34, sulphur_dioxide: 17, ozone: 80,
    },
    hourly_units: { time: 'iso8601', us_aqi: 'USAQI', pm2_5: 'ug/m3' },
    hourly: { time: s.time, us_aqi: s.us_aqi, pm2_5: pm25FromAqi(s.us_aqi) },
  };
}

function style() {
  return {
    version: 8,
    name: 'test-style',
    sources: {},
    layers: [{ id: 'bg', type: 'background', paint: { 'background-color': '#e7e3d6' } }],
  };
}

// Attach the mock layer. Returns the request log so tests can assert on it.
async function attach(page) {
  const log = { external: [], aborted: [], gibs: [], waqi: 0, history: 0, geocode: 0 };

  await page.route('**/*', async (route) => {
    const req = route.request();
    const url = new URL(req.url());
    const host = url.hostname;

    // The repository ships no WAQI token (data/waqi-config.js is gitignored, only the
    // example is committed). The page only looks up a station when a token exists, so
    // the station cases need one: a fixture token, answered by the mocked WAQI host.
    if (url.pathname.endsWith('/data/waqi-config.js')) {
      return route.fulfill({ status: 200, contentType: 'text/javascript',
        body: "window.WAQI_TOKEN = 'test-token-not-a-secret';" });
    }

    if (host === '127.0.0.1' || host === 'localhost') return route.continue();

    log.external.push(url.href);

    if (host === 'unpkg.com') {
      const file = url.pathname.endsWith('.css') ? 'maplibre-gl.css' : 'maplibre-gl.js';
      const body = fs.readFileSync(vendorFile(file));
      return route.fulfill({
        status: 200,
        headers: { 'content-type': file.endsWith('.css') ? 'text/css' : 'text/javascript' },
        body,
      });
    }
    if (host === 'tiles.openfreemap.org') {
      return route.fulfill({ status: 200, contentType: 'application/json', body: JSON.stringify(style()) });
    }
    if (host === 'gibs.earthdata.nasa.gov') {
      log.gibs.push(url.href);
      const day = (url.pathname.match(/\/default\/(\d{4}-\d{2}-\d{2})\//) || [])[1];
      const published = day && day !== new Date().toISOString().slice(0, 10);
      return route.fulfill({ status: 200, contentType: 'image/png', body: published ? PNG_TILE : PNG_BLANK });
    }
    if (host === 'air-quality-api.open-meteo.com') {
      if (url.searchParams.get('start_date')) log.history++;
      return route.fulfill({ status: 200, contentType: 'application/json', body: JSON.stringify(aqResponse(url)) });
    }
    if (host === 'api.open-meteo.com') {
      return route.fulfill({
        status: 200, contentType: 'application/json', body: JSON.stringify({
          current: { temperature_2m: 19, relative_humidity_2m: 60, wind_speed_10m: 3, wind_direction_10m: 20, precipitation: 0 },
        }),
      });
    }
    if (host === 'geocoding-api.open-meteo.com') {
      log.geocode++;
      return route.fulfill({
        status: 200, contentType: 'application/json', body: JSON.stringify({
          results: [
            { name: 'Jaipur', latitude: 26.9196, longitude: 75.7878, admin1: 'Rajasthan', country: 'India' },
            { name: 'Jaipur', latitude: 26.5, longitude: 76.0, admin1: 'Rajasthan', country: 'India' },
          ],
        }),
      });
    }
    if (host === 'api.bigdatacloud.net') {
      return route.fulfill({
        status: 200, contentType: 'application/json',
        body: JSON.stringify({ city: 'Jaipur', principalSubdivision: 'Rajasthan', countryName: 'India' }),
      });
    }
    if (host === 'api.waqi.info') {
      log.waqi++;
      if (state.waqiMode === 'error') {
        return route.fulfill({ status: 200, contentType: 'application/json', body: JSON.stringify({ status: 'error', data: 'unknown station' }) });
      }
      if (state.waqiMode === 'far') {
        // a monitor on another island, 900 km away: not a local check
        return route.fulfill({
          status: 200, contentType: 'application/json', body: JSON.stringify({
            status: 'ok',
            data: { aqi: 41, city: { name: 'Rambergan, Tromso, Norway', geo: [26.92 + 8.1, 75.79] }, time: { s: stampAgo(0, 3600).replace('T', ' ') + ':00', tz: '+01:00' }, iaqi: { pm10: { v: 20 } }, dominentpol: 'pm10' },
          }),
        });
      }
      if (state.waqiMode === 'none') {
        // a point with no monitor anywhere near it: WAQI answers, but with no station and no index
        return route.fulfill({
          status: 200, contentType: 'application/json', body: JSON.stringify({
            status: 'ok', data: { aqi: -1, city: {}, time: {}, iaqi: {} },
          }),
        });
      }
      const geo = /geo:(-?[\d.]+);(-?[\d.]+)/.exec(url.pathname) || [];
      return route.fulfill({
        status: 200, contentType: 'application/json', body: JSON.stringify({
          status: 'ok',
          data: {
            aqi: 123,
            city: { name: 'Jaipur, India', geo: [geo[1] ? +geo[1] : 26.92, geo[2] ? +geo[2] : 75.79] },
            time: { s: stampAgo(0).replace('T', ' ') + ':00', tz: '+05:30' },
            iaqi: { pm25: { v: 44 }, pm10: { v: 80 } },
            dominentpol: 'pm25',
          },
        }),
      });
    }
    if (host === 'api.openaq.org') {
      return route.fulfill({ status: 200, contentType: 'application/json', body: JSON.stringify({ results: [] }) });
    }
    if (host === 'raw.githubusercontent.com') {
      // The page prefers the copy published at the repository's raw URL for the fire snapshot and
      // the daily feed, and falls back to the copy shipped beside the page. Serve the repository's
      // own data files so the suite exercises the same path a reader's browser takes, without
      // reaching the network.
      const file = (url.pathname.split('/data/')[1] || '').replace(/\.\./g, '');
      const local = path.join(__dirname, '..', 'data', file);
      if (file && fs.existsSync(local)) {
        const type = file.endsWith('.csv') ? 'text/csv; charset=utf-8' : 'application/json; charset=utf-8';
        return route.fulfill({ status: 200, contentType: type, body: fs.readFileSync(local) });
      }
      return route.fulfill({ status: 404, contentType: 'text/plain', body: 'not found' });
    }

    log.aborted.push(url.href);
    return route.abort();
  });

  log.unknownHosts = () => [...new Set(log.aborted.map(u => new URL(u).hostname))];
  return log;
}

module.exports = { attach, state, KNOWN_HOSTS, stampAgo };

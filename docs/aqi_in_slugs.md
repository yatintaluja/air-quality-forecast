# aqi.in dashboard slugs for the modelled cities

Used by the daily feed run. The dashboard URL is
`https://www.aqi.in/dashboard/india/<slug>?t=<epoch>` with a cache-busting `t`, and the hourly series
is read from the page text (lines of the form `H:MMam<TAB>value`).

| city | slug |
|---|---|
| karnal | haryana/karnal |
| ludhiana | punjab/ludhiana |
| amritsar | punjab/amritsar |
| jalandhar | punjab/jalandhar |
| patiala | punjab/patiala |
| panipat | haryana/panipat |
| delhi | delhi/new-delhi |
| gurgaon | haryana/gurgaon |
| noida | uttar-pradesh/noida |
| greater-noida | uttar-pradesh/greater-noida |
| ghaziabad | uttar-pradesh/ghaziabad |
| faridabad | haryana/faridabad |

Note on Delhi: `delhi/delhi` returns the site's "The Wind Blew This Page Away" not-found page. The
working slug is `delhi/new-delhi`. This cost a failed read on 2026-12-15 and is recorded so it does not
cost another.

## Reading the published daily averages (found 2026-12-18)

The city dashboard carries a month calendar of **published daily averages**, which is the number
`observed_daily.csv` wants. It is in the page's innerText as alternating label/value lines:

```
14 Dec. | 214 | 15 Dec. | 223 | 16 Dec. | 327 | 17 Dec. | 292 | 18 Dec. | --
```

Extraction (cloud browser, after the page loads):

```js
const L = document.body.innerText.split("\n").map(s => s.trim()).filter(s => s);
const out = [];
L.forEach((s, i) => { if (/^\d{1,2} Dec\.$/.test(s)) out.push(L.slice(i, i + 4).join(" | ")); });
return JSON.stringify(out);
```

`--` means the day is not published yet. The same page also carries a monthly series
(`Dec 2025 | 331 | Dec 2026 | 239`), useful for context but not for scoring.

Why this matters: on 2026-12-18 the tracker supplied 217 for 15 December as "the mean of that day's
33 hourly slots" because it could not see a published average. The published average is **223**, and
the calendar was readable all along from the same dashboard. Use the calendar first, and treat a
slot mean as a labelled fallback, never as the observed value.

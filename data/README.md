# data/

## Station log

One file per day: `data/station_log-YYYY-MM-DD.csv` holds that day's hourly passes, append-only.

- A new day's file starts at that day's first pass.
- If a day's file gets close to 48,000 characters, the next pass starts the following day's file
  early instead, so the file never reaches the 50,001-character ceiling of the editing path.
- `data/station_log-2026-12.csv` is the December 2026 history from before the per-day files began.
  It is kept as it is and is never appended to again.
- Rows are never trimmed, rewritten or reordered.

`data/station_latest.csv` is rebuilt from the log files each pass and is the only station file the
page reads, so starting a new day's file never changes what the page shows.

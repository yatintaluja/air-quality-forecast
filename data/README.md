# data/

## Station log

Roll-numbered files: `data/station_log-NNN.csv`, append-only, never reordered. The number is a roll
index, not a date. It says nothing about what is inside a file, and every row's `observed_at` is the
truth about when the reading was taken.

- The store appends to the highest-numbered file while it is under 45,000 bytes, and starts the next
  index when that file is full, so a full pass can open a new file at any hour.
- The ceiling sits below the 50,001-character limit of the editing path, so a file never reaches it.
- The names were changed on 24 December 2026 from date-style names that drifted ahead of their
  contents. The rows were not touched: `001` was `station_log-2026-12.csv` and the rest follow in
  order of each file's first `observed_at`. `001` is the earliest history and is over the ceiling,
  so it is never appended to again.
- Rows are never trimmed, rewritten or reordered.

`data/station_latest.csv` is rebuilt from the log files each pass and is the only station file the
page reads, so starting a new file never changes what the page shows.

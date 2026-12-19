# data/

## Station log rotation

`station_log.csv` is the month in progress. `station_log-YYYY-MM.csv` holds a closed month's rows.

Rows are append-only and are never trimmed, rewritten or reordered. At the start of a month the
previous month's file is renamed to `station_log-YYYY-MM.csv` and `station_log.csv` restarts with the
header row. When a month's file approaches the size the editing path can carry (about 50,000
characters), the accumulated rows move to the archive file and the current file restarts from the
newest pass, so no row is lost.

`station_latest.csv` is rebuilt from the current file each pass and is the only station file the page
reads, so a rotation never changes what the page shows.

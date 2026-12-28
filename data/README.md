# data/

## The station log roll is not stored here

`data/station_log-NNN.csv` was an append-only roll of every aqi.in station pass, in this directory from
18 to 28 December 2026. It was removed on 28 December 2026: aqi.in's terms do not allow redistributing
an extracted archive of their readings, which is what `docs/DATA.md` already said and what D5 in
`docs/DECISIONS.md` says about the earlier dataset. `.gitignore` lists the roll's names and a CI check
fails the build if one appears in the tree. The roll belongs in the private data repository
(`air-quality-forecast-data`), which keeps the history of these readings.

`data/station_latest.csv` stays, and stays the only station file the page reads. It holds one current
reading per city, with the reading's own timestamp, the scale its publisher uses and a link back to
their dashboard, and it is rebuilt in place each pass rather than appended to. So it shows what aqi.in
publishes now; it is not a record of what they published. That is the whole of the rule here: the
archive is not ours to redistribute, the current reading, credited and timestamped, is.

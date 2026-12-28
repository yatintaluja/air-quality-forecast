# data/

## Station readings are not stored here

`data/station_latest.csv` and the `data/station_log-NNN.csv` roll were in this directory from 18 to
28 December 2026: an hourly snapshot of 35 cities' aqi.in readings, rebuilt each pass from an
append-only roll of every pass before it. They were removed on 28 December 2026. aqi.in's terms do not
allow redistributing an extracted archive of their readings, which is what `docs/DATA.md` already said
and what D5 in `docs/DECISIONS.md` says about the earlier dataset. The pass that wrote them is stopped,
`.gitignore` lists the names so a stray run cannot commit one, and a CI check fails the build if either
name appears in the tree.

The readings themselves belong in the private data repository (`air-quality-forecast-data`), not in
this public one. The page does not read a station file: where a station network publishes its own
reading under its own licence, the page asks that network live and shows the number with its owner and
its scale.

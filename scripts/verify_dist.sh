#!/bin/sh
# Build guard for the published page.
#
# The page fetches its data from /data/ at runtime. When the output directory is
# published without data/, those requests do not 404: they come back as the page
# HTML with status 200, the fetches parse to nothing, and the dashboard loads with
# no cities, no worst-air list and no scored accuracy. That is a silent, plausible
# failure, so the build refuses to publish without the files.
#
# Usage: sh scripts/verify_dist.sh <output-dir>
set -eu
out="${1:-dist}"

fail() { echo "build guard: $1" >&2; exit 1; }

[ -d "$out" ] || fail "output directory $out does not exist"
[ -s "$out/index.html" ] || fail "$out/index.html is missing or empty"

for f in per_city_model.csv cities.csv cities_global.csv forecast_today.csv fires-viirs375.json; do
  [ -s "$out/data/$f" ] || fail "$out/data/$f is missing or empty"
done

# A CSV that is really the page in disguise is the failure this guard exists for.
for f in per_city_model.csv cities.csv cities_global.csv forecast_today.csv; do
  head -c 15 "$out/data/$f" | grep -qi '<!doctype\|<html' && fail "$out/data/$f contains HTML, not data"
done

echo "build guard: page and $(ls "$out/data" | wc -l | tr -d ' ') data files present"

#!/usr/bin/env bash
# One day's work, in the order RUNBOOK.md describes. Every step either succeeds or stops the job.
#
# The guarantee this script exists for: a run that fails part way through leaves the feed exactly as
# it found it, and says which step failed. It never publishes after a failure, and it never publishes
# a feed built from anything other than today's aqi.in reads.
#
# Usage: job.sh [label]
set -euo pipefail

LABEL="${1:-daily}"
APP_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$APP_DIR"

: "${STATE_DIR:=/state}"
: "${PUBLISH:=0}"
: "${TZ:=Asia/Kolkata}"
mkdir -p "$STATE_DIR"

export TZ
TODAY="$(date +%F)"
STARTED="$(date -u +%Y-%m-%dT%H:%M:%SZ)"
FEED="data/forecast_today.csv"
FEED_LOG="data/forecast_log.csv"

state() { python3 docker/state.py set --date "$TODAY" --label "$LABEL" --started "$STARTED" "$@"; }

# The two published files are backed up before anything can touch them, and put back if a later step
# fails. On the very first run there is nothing to put back, and a failed first run leaves no feed.
BACKUP="$STATE_DIR/backup-$TODAY-$LABEL"
mkdir -p "$BACKUP"
for f in "$FEED" "$FEED_LOG"; do
  [ -f "$f" ] && cp -p "$f" "$BACKUP/$(basename "$f")"
done
restore() {
  for f in "$BACKUP"/*.csv; do
    [ -e "$f" ] || continue
    cp -p "$f" "data/$(basename "$f")"
  done
}

fail() {
  local step="$1"; shift
  restore
  state --status failed --step "$step" --detail "$*"
  echo "JOB FAILED at $step: $*"
  exit 1
}

state --status running --step start --detail ""
echo "=== $LABEL run for $TODAY ==="

if [ -n "${FROM_DIR:-}" ]; then
  INPUT_SOURCE="saved"
  echo "--- step 1/3 inputs: saved pages in $FROM_DIR ---"
  python3 fetch_inputs.py --out inputs --from-dir "$FROM_DIR" || fail inputs "no usable readings in $FROM_DIR"
else
  INPUT_SOURCE="live"
  echo "--- step 1/3 inputs: live aqi.in ---"
  python3 fetch_inputs.py --out inputs || fail inputs "aqi.in could not be read with the browser from this address"
fi

echo "--- step 2/3 model, feed, checks ---"
python3 run_daily.py --no-fetch || fail model "run_daily.py --no-fetch"

echo "--- step 3/3 publish ---"
if [ "$PUBLISH" = "1" ]; then
  if [ "$INPUT_SOURCE" != "live" ]; then
    fail publish "PUBLISH=1 but the readings came from saved pages; a feed built from anything but today's aqi.in reads is not published"
  fi
  docker/publish.sh || fail publish "git push failed"
else
  echo "PUBLISH=0: the feed is written and not pushed. Set PUBLISH=1 to publish."
fi

state --status ok --step done --detail "inputs=$INPUT_SOURCE publish=$PUBLISH"
echo "JOB OK $TODAY (inputs=$INPUT_SOURCE, publish=$PUBLISH)"

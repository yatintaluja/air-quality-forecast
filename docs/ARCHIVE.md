# Archive policy and log

Nothing is deleted from this repository. This page is the policy and the record of what has moved.

## The rule

- **A superseded file is archived, not deleted.** It moves to `archive/<YYYY-MM-DD>/<original path>`,
  where the date is the day it was replaced, not the day it was created.
- **Every archived file comes with a note.** `archive/<YYYY-MM-DD>/NOTE.md` says what moved, why, and
  what replaced it. The move and the note land in the same pull request.
- **Archived files are kept for the record, not maintained.** Nothing in the live tree imports, links
  to or reads anything under `archive/`. Code that no longer runs stays archived with a note saying so.
- **The live tree points at the new file.** A reader following the documentation never lands in
  `archive/` unless they are looking for history.

## The one exception: station readings are not published

Per-station daily PM2.5 readings are not in this repository at all, so they cannot be archived here
either. The licence position for CPCB data reached through OpenAQ is unresolved (see
[DATA.md](DATA.md)), so the readings stay in the project and out of the repository:

- `data/dataset.csv` and the five parts it used to ship as, and `data/dataset_v3.csv`, are held outside
  this repository. The commit history before v1.0.0 also contains them, because they were part of the
  initial import; that is why the public history starts at v1.0.0.
- `dataload.py` and `validate.py` read a dataset you build yourself, and `build_dataset.py`,
  `build_season_dataset.py` and `forecast.py` fetch their inputs on your machine.
- The published tables in [RESULTS.md](RESULTS.md) were computed on that dataset and stay in the
  repository as results.

Nothing under `archive/` may carry readings, a rebuilt dataset or a run log.

## How to archive a file

```bash
mkdir -p archive/2026-12-15/data/models
git mv data/models/old-name.json archive/2026-12-15/data/models/old-name.json
# then add the line to archive/2026-12-15/NOTE.md in the same commit
```

One commit, so the move and its reason never separate.

## Log

| Date | File (now under `archive/`) | Replaced by | Why |
|---|---|---|---|
| 2026-12-15 | `archive/2026-12-15/data/models/s01.json` | `data/models/karnal.json` | The repository briefly named the tracked city by an internal site id, including its model file. The city is named like every other city now. |

## Held outside the repository by design

| File | Why it is not here | Where it lives |
|---|---|---|
| `data/dataset.csv`, `data/dataset.csv.part1` ... `part5` | Per-station readings; CPCB via OpenAQ licence unresolved | The project's own copy, outside the repository |
| `data/dataset_v3.csv` | Per-station readings extracted from aqi.in, whose terms do not allow redistributing the archive | The project's own copy, outside the repository |
| `data/validation_log.csv`, `data/v4_log.csv`, `data/iqair_log.csv` | Runtime output of whoever ran the forecast | Gitignored, wherever the job ran |
| `data/waqi-config.js` | A token, which is gitignored by design | Whoever runs the map |

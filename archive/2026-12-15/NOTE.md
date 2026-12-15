# 2026-12-15

- `data/models/s01.json` moved here from `data/models/s01.json`.
  - **Replaced by:** `data/models/karnal.json`.
  - **Why:** for part of the day the repository named the tracked city by an internal site id (`s01`)
    across its model file, its dataset columns, its identifiers and its dashboard slug. That gave one
    city a mechanism no other city has. The city is now named the way every other city is, so this
    file was superseded. It is kept because the site-id pass happened and its shape is part of the
    record. Nothing references it.

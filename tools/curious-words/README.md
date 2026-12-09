# Curious words

Adds rare, evocative words (apricity, petrichor, ultracrepidarian, …) to the pack and gathers
them in the "Curious words" collection (`c:topic-curious`, its own Library folder, playable).

- `include.txt`: 447 curated words that were missing; definitions from English Wiktionary
  (kaikki.org per-word Wiktextract), stored in `kaikki_source.json`.
- `present.txt`: 401 curious words already in the pack; the build puts them in runs.
- `overrides.json`: game-sense picks (`match`, `pos`) and rewritten riddle glosses, keyed by
  word (new) or word id (present).
- Skipped on purpose: words with no English Wiktionary entry (fernweh, komorebi, tsundoku,
  toska, treppenwitz, latibule, uhtceare, apricus, …), plain words, vulgar senses, alt spellings.

Run `python3 tools/curious-words/build.py` (idempotent; `--dry` writes only `report.txt`).
Run it **after** `tools/word-review/apply_review.py`, which would otherwise switch some present
words back out of runs.

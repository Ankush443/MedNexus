# Design Notes

## Pipeline

```
four synthetic CSVs (folder argument)
        |
        v
ingest (DuckDB read_csv all_varchar + 1-based _row, header check)
        |
        v
normalize + validate (blanks -> dates -> duplicates -> orphans -> drugs -> units)
        |                                   |
        |                                   +--> ledger.csv + ledger_summary.csv (no identifiers)
        v
deidentify (HMAC-SHA256 16 hex, distinct-count collision check, age at first metformin,
            drop all identifier columns + birth/death dates)
        |
        v
store (temporary DuckDB file -> atomic rename to mednexus.duckdb)
        |
        +--> query.py (fixed filters, <10 suppressed, query_log.csv)
        +--> research.py (one fixed question; checked by tests/crosscheck.py on raw CSVs)
```

## Choices and why

- **DuckDB**: reads 326 MB of CSVs as text with one vectorized engine, supports window functions
  for duplicate detection, and gives a single-file store with no server.
- **Fixed query interface**: `diagnosis`, `drug`, `lab` + `above`, `age_min`, `age_max`,
  `after_first_drug`; no user SQL reaches DuckDB, preventing injection and keeping privacy auditable.
- **Keyed HMAC-SHA256, 16 hex**: deterministic pseudonyms with no join table; ~1e-13 collision
  probability at 3,539 IDs, plus a runtime distinct-count check that aborts before writing
  (`docs/ID_PROFILE.md`).
- **Birth dates dropped**: age at first metformin is computed and stored as an integer; raw birth
  dates never enter the store, ledger, or logs.
- **`SSN`, `DRIVERS`, `PASSPORT` removed, not replaced**: no query or research rule needs them.
- **Atomic store write**: temp file renamed only after all checks succeed.

## Limits

- Dates are kept as written, so a date plus a made-up ID could still be linked to outside data.
  Whole-day per-patient date shifting is the deferred bonus fix (not in the core).
- No differential privacy or noise injection.
- Phase 1 query control only: small-count refusal (< 10) and logging, no budget accounting.
- Synthetic data only; no real patient data may be used.
- No web interface or deployment (out of scope for this hackathon).
- Counts are not rounded in phase 1 (intentional: exact integer counts for cohorts >= 10).
- Non-numeric observation values (`TYPE='text'`) are rejected as `VALUE_NOT_NUMERIC` because the
  clean store has a single numeric `value` column; see `docs/RULES.md`.

## What was left out and why

- Free-text notes, encounter IDs, payer/cost fields, and all patient identifier/address columns:
  unneeded for the fixed filters and research question, and they raise re-identification risk.
- Sequential IDs (guessable, expose counts and row order) and random mapping tables (a second
  protected source of truth).
- Bad-input coverage: three bad-input tests (unit conversion, impossible date, unknown patient)
  plus the query refusal test (count below 10). Developer bonus: deferred to Stage 2+.

## Multi-query risk and planned defences

Even with a minimum count of 10, overlapping fixed-filter queries can isolate one person by
subtraction, and rare codes or high lab thresholds can shrink a cohort before suppression.
Planned defences: a per-query privacy budget (epsilon accounting), overlap-aware suppression,
coarse rounding, and k-anonymity on filter combinations. In the core build, every query is logged
and any result below 10 is refused; the other defences are described here, not coded.

# Design Notes

## Pipeline

```
four synthetic CSVs (folder argument)
        |
        v
ingest (DuckDB read_csv all_varchar + 1-based _row, header check)
        |
        v
normalize + validate (fixed order: blanks -> dates -> duplicates -> orphans -> drugs -> units)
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

- **DuckDB**: reads the 326 MB of CSVs as text with one engine, supports vectorized SQL checks and
  window functions for duplicate detection, and provides a single-file clean store with no server.
- **Fixed query interface**: only `diagnosis`, `drug`, `lab` + `above`, `age_min`, `age_max`, and
  `after_first_drug` are accepted; no user SQL reaches DuckDB. This prevents injection and keeps
  the privacy surface auditable.
- **Keyed HMAC-SHA256, 16 hex characters**: deterministic pseudonyms across all four files with no
  join table; 64 bits has ~1e-13 birthday-bound collision probability at 3,539 IDs, and a runtime
  distinct-count check aborts before writing any store if a collision ever occurs (`docs/ID_PROFILE.md`).
- **Birth dates dropped**: age at first metformin is computed during normalization and stored as an
  integer; raw birth dates never enter the clean store, ledger, or logs.
- **`SSN`, `DRIVERS`, `PASSPORT` removed, not replaced**: no query or research rule needs these
  fields, so keeping even pseudonymized versions would add linkability without utility. Although
  the brief says "replace", these three fields are **removed** from the clean store.
- **Atomic store write**: the clean database is written to a temporary file and renamed only after
  all rules and the collision check succeed, so a failed run never leaves a half-written store.

## Limits

- Dates are kept as written, so a date plus a made-up ID could still be linked to outside data.
  Whole-day per-patient date shifting is the deferred bonus fix (not in the core).
- No differential privacy or noise injection.
- Phase 1 query control only: small-count refusal (< 10) and logging, no budget accounting.
- Synthetic data only; no real patient data may be used.
- No web interface or deployment (out of scope for this hackathon).
- Counts are not rounded in phase 1 (intentional: exact integer counts for cohort sizes >= 10).
- Non-numeric observation values (`TYPE='text'`) are rejected as `VALUE_NOT_NUMERIC` because the
  clean store has a single numeric `value` column; see `docs/RULES.md`.

## What was left out and why

- Free-text notes, encounter IDs, payer and cost fields, and all patient identifier/address columns:
  not needed for the fixed filters or the research question, and they increase re-identification risk.
- Sequential IDs: guessable, expose record counts and row order, and change when input is re-sorted.
- Random mapping table: a second source of truth that must be backed up and protected.
- Custom bad input (fourth bad-input test) and developer bonus feature: deferred to Stage 2+ per
  the manual; the placeholder test is skipped in the core.

## Multi-query risk and planned defences

Even with a minimum count of 10, repeated overlapping fixed-filter queries can narrow down a single
person by subtraction (differencing), and attribute values such as a rare code or a high lab threshold
can isolate a small cohort before suppression. Planned defences beyond phase 1: a per-query privacy
budget (epsilon accounting), overlap-aware suppression across logged queries, rounding to a coarse
bucket, and k-anonymity on filter combinations. In the core build, every query is logged and any
result below 10 is refused; multi-query defence beyond logging and small-count refusal is described
here rather than coded.

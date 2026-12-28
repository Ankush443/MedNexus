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
deidentify (HMAC-SHA256 16 hex, collision check, age at first metformin,
            drop all identifier columns + birth/death dates)
        |
        v
store (temp DuckDB file -> atomic rename to mednexus.duckdb)
        |
        +--> query.py (<10 suppressed, differencing check, --round-5, query_log.csv)
        +--> research.py (fixed question; tests/crosscheck.py checks raw CSVs)
```

## Choices and why

- **DuckDB**: reads 326 MB of CSVs as text with one vectorized engine, supports window functions,
  and gives a single-file store with no server.
- **Fixed query interface**: `diagnosis`, `drug`, `lab` + `above`, `age_min`, `age_max`,
  `after_first_drug`; no user SQL reaches DuckDB.
- **Keyed HMAC-SHA256, 16 hex**: deterministic pseudonyms with no join table; ~1e-13 collision
  probability at 3,539 IDs, plus a runtime distinct-count check that aborts before writing
  (`docs/ID_PROFILE.md`).
- **Birth dates dropped**: age at first metformin is an integer; raw birth dates never enter outputs.
- **`SSN`, `DRIVERS`, `PASSPORT` removed, not replaced**: unneeded by any rule.
- **Atomic store write**: temp file renamed only after all checks succeed.
- **Differencing check (developer's own feature)**: exact answered counts are kept in a DuckDB table
  inside `mednexus.duckdb` (never in `query_log.csv`); a query is refused when one answered query
  differs by exactly one filter key and 1..9 people. The idea comes from the differencing attack in
  the query auditing and disclosure control literature, where two counts that each look safe reveal
  one person when subtracted.

## Limits

- Dates are kept as written, so a date plus a made-up ID could still be linked to outside data;
  whole-day date shifting is deferred.
- No differential privacy or noise injection; `--round-5` is off by default.
- **Differencing check limits, plainly**: it covers only one-filter differences, only queries in
  the same log/store, and does not cover combinations of several queries. It is not a full privacy
  budget.
- Synthetic data only; no web interface or deployment (out of scope).
- Non-numeric observation values (`TYPE='text'`) are rejected as `VALUE_NOT_NUMERIC` because the
  clean store has one numeric `value` column; see `docs/RULES.md`.

## What was left out and why

- Free-text notes, encounter/payer/cost fields, and all patient identifier/address columns:
  unneeded and raise re-identification risk.
- Sequential IDs (guessable, expose counts) and random mapping tables (a second protected truth).
- Developer bonus beyond the differencing check: deferred.

## Multi-query risk and planned defences

Even with a minimum count of 10, overlapping queries can isolate one person by subtraction, and rare
codes or high lab thresholds shrink cohorts before suppression. Implemented: every query is logged,
counts below 10 are refused, and one-filter differences of 1..9 are refused. Planned defences not
coded: a per-query privacy budget (epsilon accounting), overlap-aware suppression across logged
queries, coarse rounding by default, and k-anonymity on filter combinations.

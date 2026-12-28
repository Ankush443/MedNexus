# Open Issues

1. **Privacy scan on real output (Task 2, step 5): BIRTHDATE substring matches in `mednexus.duckdb`
   table text.** Counts per column type: `Id` 0, `SSN` 0, `DRIVERS` 0, `PASSPORT` 0, `FIRST` 0,
   `LAST` 0, `ADDRESS` 0, `BIRTHDATE` 57254. No matches in `ledger.csv`, `ledger_summary.csv`, or
   `query_log.csv`. The `patient` table has no birth-date column; the matches are clinical dates in
   `condition`, `medication`, and `observation` that happen to equal some birth-date string because
   dates are kept as written (`docs/RULES.md`). Per the task instruction, no values are recorded and
   no code or rule was changed to suppress these matches.
   Stage 4 re-scan of the same output folder for real `Id`, `FIRST`, `LAST`, `ADDRESS`, `SSN`,
   `DRIVERS`, and `PASSPORT` values found 0 matches in 4 output files and 5 DuckDB tables.

2. **Stage 4 (this session): none.** All six steps completed; no unfinished work.

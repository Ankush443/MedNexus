# Test Report

## Task 1 — placeholder removal

- Removed `test_custom_badinput_placeholder` from `tests/test_bad_inputs.py`.
- Remaining bad-input tests: `4 passed` (three bad-input tests plus the query refusal test).

## Task 2 — full test run

1. **pytest -q**: 24 passed, 0 skipped, 0 failed.
2. **Fixture run**: `mednexus run` on the tiny fixture into a temp output folder, then
   `mednexus research`. All four outputs exist: `mednexus.duckdb`, `ledger.csv`,
   `ledger_summary.csv`, `query_log.csv` (created by a fixed-filter query). Research result: `12`.
   The clean fixture ledger has only its header (0 rejected rows). A separate fixture containing
   bad rows confirmed `ledger.csv` lists rejected rows with rule names (`DATE_IMPOSSIBLE`,
   `ORPHAN_PATIENT`, `UNIT_CONVERTED`, `UNIT_UNKNOWN`) and identifier-free reasons.
3. **Real data run**: `mednexus run <DATA_DIR> --out <PROJECT_DIR>/../mednexus-out`, then
   `mednexus research`. Number printed: **66**.
4. **Cross-check**: `python tests/crosscheck.py <DATA_DIR>`. Number printed: **66**. Matches step 3
   (difference 0).
5. **Privacy scan on real output**: 4 files checked (`ledger.csv`, `ledger_summary.csv`,
   `query_log.csv`, and the text of the DuckDB tables). Matches per column type against every real
   value in `patients.csv`: `Id` 0, `SSN` 0, `DRIVERS` 0, `PASSPORT` 0, `FIRST` 0, `LAST` 0,
   `ADDRESS` 0, `BIRTHDATE` 57254. **Failed**: the only matches are `BIRTHDATE` values in
   `mednexus.duckdb` table text (clinical dates that coincide with some birth-date string; no
   birth-date column exists in the store). No values are reported; see `docs/OPEN_ISSUES.md`.
   Step 5 stopped the privacy check; no code or rules were changed.
6. **Fresh install**: clone into a new temp folder (no data, no `secret.key`), install per README,
   run the fixture demo. Initial attempt failed at two README steps: `python` was not on PATH and
   bare `mednexus` was not on PATH (the README did not activate `.venv`). Fixed README by adding
   `. .venv/bin/activate` and an explicit one-command pipeline invocation. Re-run from a clean
   clone passed: setup, fixture generation, `mednexus run`, `mednexus research` (`12`),
   `mednexus query` (`12`), `mednexus badinput demo_out` (`4 passed`), and `pytest -q`
   (`24 passed`).

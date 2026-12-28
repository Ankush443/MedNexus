# AI Log

Entries record where the agent (opencode) used AI assistance, what it got wrong, and what changed.

## Stage 0 — Manual reading, environment, profiling

- **Used for**: reading `MEDNEXUS_MANUAL.md`, creating the project skeleton, installing DuckDB/pytest
  in `.venv`, and profiling the four CSVs with aggregate-only DuckDB queries for `docs/DATA_PROFILE.md`
  and `docs/RULES.md`.
- **Got wrong**: first profiling script used relation `.fetchone()` (removed in DuckDB 2.0) and had an
  f-string syntax error; fixed by using `con.execute(...).fetchone()`. Initial draft of `docs/RULES.md`
  predated the manual's revision adding §4.2a and the 16-hex HMAC / removed-identifier rules.
- **Changed / rejected**: regenerated `docs/RULES.md` after re-reading the revised manual to record
  HMAC-SHA256 with 16 hex characters, the runtime collision check, and `SSN`/`DRIVERS`/`PASSPORT`
  removal; added privacy-scan fields (`SSN`, `DRIVERS`, `PASSPORT`, birth dates). Chose to reject all
  non-numeric observation values as safer than storing mixed types, and wrote that choice into `docs/RULES.md`.

## Stage 1a — Core modules

- **Used for**: writing `config.py`, `ingest.py`, `validate.py`, `normalize.py`, `deidentify.py`,
  `store.py`, `ledger.py`, `query.py`, `research.py`, `cli.py`, and `tests/crosscheck.py`.
- **Got wrong**: `OTHER_COLUMNS` initially omitted primary key columns (`Id`, `START`, `DATE`, `PATIENT`),
  so `DUPLICATE_EXACT` flagged non-duplicates; fixed by defining `ALL_COLUMNS` with every original CSV
  column and using it for exact-duplicate signatures. Initial exact-duplicate check used a correlated
  subquery (O(n^2)); replaced with an `md5(to_json(list_value(...)))` signature and window function.
  `tests/crosscheck.py` initially passed a DOUBLE into `list_value` with VARCHAR values; fixed by
  casting every duplicate-signature column to VARCHAR.
- **Changed / rejected**: kept all rule checks vectorized in DuckDB SQL to handle 1.88 million rows;
  rejected storing row-level patient identifiers or reasons containing them.

## Stage 1b — Tests and privacy scan

- **Used for**: writing `tests/fixtures.py` and all test modules, plus running the privacy scan and
  cross-check.
- **Got wrong**: two test mistakes — a "blank lab value" test blanked the optional `UNITS` column
  instead of `VALUE`, and a duplicate test expected both `DUPLICATE_PATIENT` and `DUPLICATE_EXACT` on
  the same row even though `DUPLICATE_PATIENT` removes it first; fixed the tests and added a separate
  exact-duplicate condition row. `test_query_aimed_at_one_person` called the CLI from the project root
  instead of the output folder; fixed with `monkeypatch.chdir(out_dir)`.
- **Changed / rejected**: none of the pipeline rules were changed to make tests pass; only test
  fixtures and expectations were corrected. `pytest -q` is green (24 passed, 1 skipped), privacy scan
  finds no fixture identifiers, and the research number matches (66 clean store, 66 raw CSVs).

## Stage 2 — Code freeze

- **Used for**: final `pytest` and `mednexus run`, committing the core and creating the `core-freeze`
  tag. No core bug fixes were needed after the tag.

## Stage 3 — Final verification and docs

- **Used for**: removing the skipped placeholder test, running the full test report (pytest, fixture
  run, real-data run, cross-check, privacy scan, fresh install), writing `docs/DEMO.md` and
  `docs/TEST_REPORT.md`, and checking the final git state.
- **Got wrong**: the README omitted virtual-environment activation, so `python` and `mednexus`
  commands failed on a fresh install; `docs/DESIGN.md` was 620 words (over the one-page target).
- **Changed / rejected**: added `. .venv/bin/activate` and the one-command pipeline invocation to
  `README.md`, shortened `docs/DESIGN.md` to 498 words while keeping the Limits section, updated
  `docs/RULES.md` and `docs/DESIGN.md` to describe the three bad-input tests plus the query refusal
  test, and recorded the real-output birth-date-string collision in `docs/OPEN_ISSUES.md` without
  changing any rule, threshold, or pipeline code.

## Stage 4 — 4th bad-input test, differencing check, and `--round-5`

- **Used for**: confirming `DATE_ORDER` was already implemented, adding `test_stop_before_start`,
  implementing the differencing check and `--round-5`, writing `tests/test_differencing.py` and
  rounding tests, running the real-data check (run, research, cross-check, privacy scan, differencing
  example), and updating all five docs.
- **Got wrong**: the first differencing implementation kept exact counts in an in-memory dict, so
  separate `mednexus query` processes could not see earlier queries and the fixture demo did not
  refuse; fixed by using an internal `_query_counts` table inside `mednexus.duckdb` as allowed by
  the task. The first real-data differencing attempt assumed a single `age_min` on the
  diagnosis-only cohort would remove 1..9 patients; it does not on this data, so the example runs
  `diagnosis`, then `diagnosis + age_min 18`, then `diagnosis + age_min 18 + age_max 51` to show a
  genuine refusal. A SQL typo in the real-data privacy scan (`SELECT col_type, DISTINCT`) was fixed.
- **Changed / rejected**: no existing rule, threshold, or research question was changed; `query_log.csv`
  now records decisions (`answered`, `suppressed`, `refused`) instead of exact counts, and exact
  counts live only in the internal audit table. `docs/DESIGN.md` was trimmed to stay under 500 words
  while adding the differencing feature (credited to the query auditing / disclosure control
  differencing attack) and its plain limits.

## Stage 5 — Performance fix

- **Used for**: timing each `mednexus run` stage on the real CSVs and fixing the slow step.
- **Got wrong**: `_drop_rows` in `normalize.py` inserted rejected row numbers with `executemany`
  one row at a time; dropping 108,308 `VALUE_NOT_NUMERIC` rows took ~67 s of an ~82 s run, which
  led to the run appearing stuck and being interrupted.
- **Changed / rejected**: replaced the row-by-row insert with one bulk `SELECT CAST(unnest(?) AS BIGINT)`
  statement. The full run now takes ~8 s, `pytest -q` stays green (35 passed), and the ledger,
  summary, and research number (66) are byte-for-byte identical. No rules or thresholds changed.

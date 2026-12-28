# MedNexus

MedNexus reads four synthetic clinical CSV files as raw text.
It checks dates, blanks, duplicates, patient links, drugs, and lab units.
Every rejected, removed, converted, or flagged row is written to an identifier-free ledger.
Patients get keyed HMAC-SHA256 pseudonyms, and all identifiers and birth dates are dropped.
Fixed-filter counts and one fixed research question are served from a clean DuckDB file.

## Setup

Requires Python 3.11+.

```sh
python3 -m venv .venv
.venv/bin/pip install -e ".[test]"
. .venv/bin/activate
mednexus --help
```

All commands below assume the virtual environment is activated. To run the pipeline on
any folder containing the four CSVs (`patients.csv`, `conditions.csv`, `medications.csv`,
`observations.csv`):

```sh
mednexus run <data_folder> --out <output_folder>
```

The made-up ID key comes from `MEDNEXUS_KEY`, or from a git-ignored `secret.key` in the project root
(a random 32-byte key is created and announced on first run, never printed).
The four CSVs are never included in this repository; pass your synthetic data folder to `run`.

## Example commands and sample output (tiny synthetic fixture)

```sh
PYTHONPATH=tests python -c "from fixtures import write_fixture; write_fixture('demo_data')"
mednexus run demo_data --out demo_out
```

```
Store: demo_out/mednexus.duckdb
Ledger: demo_out/ledger.csv
Summary: demo_out/ledger_summary.csv
  DATE_FORMAT: 0
  DATE_IMPOSSIBLE: 0
  DATE_ORDER: 0
  DUPLICATE_CONFLICT: 0
  DUPLICATE_EXACT: 0
  DUPLICATE_PATIENT: 0
  INGREDIENT_METFORMIN: 12
  ORPHAN_PATIENT: 0
  REQUIRED_BLANK: 0
  UNIT_CONVERTED: 0
  UNIT_UNKNOWN: 0
  VALUE_NOT_NUMERIC: 0
  VALUE_RANGE: 0
```

Run fixed-filter queries and the research question from the output folder
(where `mednexus.duckdb` lives, by default the current folder):

```sh
cd demo_out
mednexus research
```

```
Adults (>=18 at first metformin) with diabetes 44054006 and HbA1c > 5.7 strictly after first metformin.
12
```

```sh
mednexus query --diagnosis 44054006 --drug metformin --lab 4548-4 --above 5.7 --age-min 18
```

```
12
```

A query whose count is below 10 prints `suppressed: fewer than 10` and exits with code `2`.
A query that could reveal one person by differencing an answered query (one extra/dropped filter
key and a count difference of 1..9) prints `refused: differencing risk` and exits with code `2`.
Add `--round-5` to round a published count to the nearest 5 (off by default).

## Outputs

| File | Contents |
|---|---|
| `mednexus.duckdb` | Clean tables: `patient(pid, age_at_first_metformin)`, `condition(pid, code, description, start_date, stop_date)`, `medication(pid, rxnorm_code, ingredient, description, start_date, stop_date)`, `observation(pid, loinc_code, value, unit, obs_date)`. Written via a temporary file and renamed on success. |
| `ledger.csv` | `file, row, rule, reason` for every rejected, removed, converted, or flagged row. No identifiers. Row is the 1-based CSV data row (header excluded). |
| `ledger_summary.csv` | `rule, count` summary of ledger entries. |
| `query_log.csv` | Timestamp, fixed filter names/values, and decision (`answered`, `suppressed`, or `refused`) for every query. No exact counts or identifiers. |
| `secret.key` | Random 32-byte HMAC key in the project root (git-ignored), or `MEDNEXUS_KEY` from the environment. |

## Demo script

```sh
pytest -q                                # unit tests, privacy scan, bad-input tests
python tests/crosscheck.py <data_folder>  # independent raw-CSV research number (66 on the provided CSVs)
mednexus badinput demo_out               # runs each bad-input test on fixture copies
```

`mednexus badinput <folder>` creates `<folder>/badinput_runs` and runs `tests/test_bad_inputs.py` there,
showing the ledger response for converted/unknown units, impossible dates, unknown patients, and the
stop-before-start date, unknown patient, and suppressed single-person query.

## Design, rules, and logs

- `docs/DATA_PROFILE.md` — column headers, blank counts, date formats, code/unit lists, duplicates, orphan counts.
- `docs/ID_PROFILE.md` — identifier shape and HMAC truncation decision basis.
- `docs/RULES.md` — every rule decision and the cross-check numbers.
- `docs/DESIGN.md` — pipeline diagram, choices, limits, and multi-query risk.
- `docs/AI_LOG.md` — where AI was used, what it got wrong, and what changed.
- `docs/OPEN_ISSUES.md` — any unresolved test failures.

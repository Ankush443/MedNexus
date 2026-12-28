# Demo Script (tiny synthetic fixture, no real data)

Run from the project root after the README setup (venv created, installed, activated).

## 1. Create the fixture

```sh
PYTHONPATH=tests python -c "from fixtures import write_fixture; write_fixture('demo_data')"
```

Expected output: none. Four tiny CSVs are written to `demo_data/`.

## 2. Run the pipeline

```sh
mednexus run demo_data --out demo_out
```

Expected output:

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

`ledger.csv` contains only its header (`file,row,rule,reason`) because this fixture has no bad rows.

## 3. Run the fixed research question

```sh
cd demo_out
mednexus research
```

Expected output:

```
Adults (>=18 at first metformin) with diabetes 44054006 and HbA1c > 5.7 strictly after first metformin.
12
```

## 4. Run a fixed-filter query

```sh
mednexus query --diagnosis 44054006 --drug metformin --lab 4548-4 --above 5.7 --age-min 18
```

Expected output:

```
12
```

Each query appends an identifier-free decision (`answered` or `refused`) to `query_log.csv`, never
an exact count.

## 5. Show the differencing refusal

From the `demo_out` folder:

```sh
mednexus query --diagnosis 44054006
mednexus query --diagnosis 44054006 --age-min 59
```

Expected output:

```
12
refused: differencing risk
```

The second query has one extra filter key (`age_min`) and an exact count 1 lower than the first
(11 vs 12), so it is refused with exit code 2 and no number. Neither count is logged; only
`answered` and `refused` appear in `query_log.csv`. To round a published count to the nearest 5,
add `--round-5` (default off; the differencing check still uses exact counts).

## 6. Show the bad-input tests

```sh
cd ..
mednexus badinput demo_out
```

Expected result: `5 passed` (four bad-input tests plus the query refusal test).
What each one shows on screen:

- `test_hba1c_wrong_unit` — `UNIT_CONVERTED` and `UNIT_UNKNOWN` appear in the ledger; the converted
  HbA1c value is stored as `%` (0.09148 × 50 + 2.152).
- `test_impossible_date` — `DATE_IMPOSSIBLE` appears in the ledger with count 1.
- `test_stop_before_start` — `DATE_ORDER` appears in the ledger with count 1, and the bad condition
  row (STOP before START) is absent from `mednexus.duckdb`.
- `test_unknown_patient` — `ORPHAN_PATIENT` appears in the ledger with count 1.
- `test_query_aimed_at_one_person` — prints `suppressed: fewer than 10` and returns exit code 2.

All four tests build their own tiny fake fixtures and ledger rows contain only file, row, rule,
and reason — never an identifier.

# Rules

Decisions for the MedNexus pipeline, derived from `docs/DATA_PROFILE.md` and the build manual.
If a data rule was ambiguous, the safer option was chosen and noted here.

## Scope and inputs

- Only the four synthetic CSV files in the folder passed to `mednexus run <data_folder>` are used:
  `patients.csv`, `conditions.csv`, `medications.csv`, `observations.csv`.
- Expected headers must match `docs/DATA_PROFILE.md` exactly; missing files or header mismatches are input errors (exit code 1).
- Row numbers in the ingestion stage and ledger are 1-based data row numbers (header excluded), named `_row`.
- Every rejected or removed row is logged in `ledger.csv` with `file, row, rule, reason` and no identifiers in any column.
- Implemented rules (all enforced in `src/mednexus/validate.py` and applied in `src/mednexus/normalize.py`):
  `REQUIRED_BLANK`, `DATE_FORMAT`, `DATE_IMPOSSIBLE`, `DATE_ORDER`, `DUPLICATE_PATIENT`,
  `DUPLICATE_EXACT`, `DUPLICATE_CONFLICT`, `ORPHAN_PATIENT`, `UNIT_UNKNOWN`,
  `VALUE_NOT_NUMERIC`, `VALUE_RANGE`, `UNIT_CONVERTED`.
- Privacy scan (manual §7.3) also checks that no `SSN`, `DRIVERS`, `PASSPORT`, or birth-date value from
  the fixture appears in any output file, DuckDB table, or captured console output.
- A rule's `reason` text never contains patient IDs, names, addresses, or dates of birth; it points to the file and row number only.

## Date formats and parsing (`DATE_FORMAT`, `DATE_IMPOSSIBLE`, `DATE_ORDER`)

- Accepted input formats: `YYYY-MM-DD`, or `YYYY-MM-DD` followed by `T` or a space and a time
  (profile shows `YYYY-MM-DD` in `patients.csv` and `conditions.csv`, and `YYYY-MM-DDTHH:MM:SSZ`
  in `medications.csv` and `observations.csv`). Anything else is rejected with `DATE_FORMAT`.
- Keep the calendar date as written; do not convert time zones; drop the time part.
- Reject impossible calendar dates (e.g. `2026-02-30`) with `DATE_IMPOSSIBLE`.
- Reject a stop date earlier than the start date with `DATE_ORDER`, comparing the calendar dates as written.
  Profile: 70 rows in `medications.csv` trigger this rule, 0 in `conditions.csv`.
- A blank stop date is valid and means the record is ongoing.
- A blank birth date keeps the patient but excludes them from age queries (`age_at_first_metformin` is NULL).

## Duplicates (`DUPLICATE_EXACT`, `DUPLICATE_CONFLICT`)

- Fully identical rows (all original columns equal, ignoring `_row`): keep the first occurrence by row number,
  log every other occurrence with `DUPLICATE_EXACT`. Profile: 1249 such rows in `observations.csv`, 0 elsewhere.
- Same patient, same code, same start date and time (calendar date where the file has no time),
  but different other values: keep both, flag with `DUPLICATE_CONFLICT`, and report the count in the summary.
- Repeat events on different dates are real events: keep them.

## Required fields (`REQUIRED_BLANK`)

- Blank patient ID, blank code, blank start/observation date, or blank lab value: reject with `REQUIRED_BLANK`.
- Blank optional descriptive fields (including stop dates, encounter, payer, units where allowed): keep.

## Patient linkage (`ORPHAN_PATIENT`, `DUPLICATE_PATIENT`)

- Every row in the three event files must match an `Id` in `patients.csv`, otherwise reject with `ORPHAN_PATIENT`.
  Profile: 0 orphan rows in the provided data.
- A patient appearing twice in `patients.csv`: keep the first by row number, reject the rest with `DUPLICATE_PATIENT`.
  Profile: 0 duplicate patient IDs.

## Drugs (`metformin`)

- Store RxNorm code and drug description, plus derived `ingredient`.
- Small mapping table in `normalize.py` with `metformin` as the required entry: any drug whose description
  contains `metformin` (case-insensitive) maps to ingredient `metformin`.
- Profile: RxNorm `860975` matches, 28065 rows.

## Lab units and values (`UNIT_CONVERTED`, `UNIT_UNKNOWN`, `VALUE_NOT_NUMERIC`, `VALUE_RANGE`)

- HbA1c: LOINC `4548-4`, expected unit `%`.
- Unit `mmol/mol` is converted with `% = 0.09148 * value + 2.152`; each converted row is logged with `UNIT_CONVERTED`.
- Any other non-blank unit for HbA1c is rejected with `UNIT_UNKNOWN`.
- Lab values must be numeric; non-numeric values are rejected with `VALUE_NOT_NUMERIC`.
  - **Decision from profile:** apply `VALUE_NOT_NUMERIC` to every observation row, not only HbA1c.
    The clean store has a single numeric `value` column for all observations, and all 108308 non-numeric
    rows in the profile are `TYPE='text'` rows (with 1539 literal `null` values in `UNITS`). Rejecting them
    avoids storing unusable mixed types; the safer option is to drop and log them.
- Negative lab values are rejected with `VALUE_RANGE`.
- Profile: HbA1c has 31234 rows, all with unit `%`, all numeric and non-negative; 0 `UNIT_UNKNOWN` rows.

## Conditions

- Diabetes is SNOMED `44054006`; match on code, not description. Profile: 382 rows.

## De-identification and age

- **Identifier decision (from `docs/ID_PROFILE.md`, manual §4.2a):** made-up patient ID is
  `"P_" + first 16 hex characters of HMAC-SHA256(KEY, real_id)`. Use HMAC, never plain SHA-256.
  `KEY` comes from `MEDNEXUS_KEY` or the git-ignored `secret.key` file (random 32 bytes generated
  if neither exists). Same key gives the same ID on every run.
  - Profile basis: every `Id` is a unique 36-character UUID, every clinical `PATIENT` value matches an `Id`
    exactly (0 orphans, 0 case/whitespace mismatches), and the profile's plain SHA-256 collision check
    found 0 collisions at 8, 12, and 16 hex characters for all 3539 IDs. 16 hex chars (64 bits) is the
    chosen length; birthday-bound collision probability is about 1e-13.
  - **Runtime collision check (manual §6.5):** verify that the number of distinct made-up IDs equals
    the number of distinct real IDs. If not, exit with an error and never write a partial store.
- **`SSN`, `DRIVERS` and `PASSPORT` are removed from the clean store, not replaced**, because no query
  or research rule needs them (manual §6.5). The design write-up must state that these fields were
  *removed* rather than *replaced*, even though the brief says "replace".
- Every other identifier column from `patients.csv` (names, address, city, state, county, ZIP,
  coordinates, birthplace, birth and death dates) is dropped, never entering the clean store, ledger, or logs.
- Birth dates are not stored. Age at first metformin date is computed from `BIRTHDATE` and the earliest
  metformin `START` calendar date as completed whole years, stored in `patient.age_at_first_metformin`.
  NULL if birth date is blank or there is no metformin row.
- Dates are kept as written (no shifting in the core build; date shifting is deferred to a bonus branch).

## Clean store and ledger

- `mednexus.duckdb` contains four clean tables: `patient(pid, age_at_first_metformin)`,
  `condition(pid, code, description, start_date, stop_date)`,
  `medication(pid, rxnorm_code, ingredient, description, start_date, stop_date)`,
  `observation(pid, loinc_code, value, unit, obs_date)`, plus an internal query-audit table
  `_query_counts(filters, count)` holding the filter set and exact count of each answered query
  for the differencing check (no identifiers).
- The DuckDB file is written to a temporary file first and renamed only on success.
- `ledger.csv` has columns `file, row, rule, reason`; a rule/count summary is also written
  (to `ledger_summary.csv` in the output folder).

## Queries and thresholds

- Constants: `MIN_COUNT = 10`, `HBA1C_THRESHOLD = 5.7`, `ADULT_AGE = 18`,
  `DIAGNOSIS_CODE = "44054006"`, `HBA1C_CODE = "4548-4"`, `METFORMIN = "metformin"`.
- Only fixed filters are exposed: `diagnosis` (code), `drug` (ingredient), `lab` (LOINC code plus `>` threshold),
  `age_min`, `age_max`, `after_first_drug`. No free-form SQL.
- Small-count rule: if the count is less than `MIN_COUNT`, return `"suppressed: fewer than 10"` and no number.
- Differencing rule (exact conditions): keep a record of every query that returned a count of 10 or
  more, with its filter set and exact count, in `_query_counts` inside `mednexus.duckdb`; never write
  exact counts to `query_log.csv`. Before answering a new query Q, look for a previously answered
  query P such that (a) Q has exactly the same filter keys as P plus exactly one additional key, or
  P has exactly one key that Q lacks (all shared keys have identical values), (b) both counts are
  10 or more, and (c) the absolute difference between the two counts is between 1 and 9 inclusive.
  If such P exists, refuse Q with `"refused: differencing risk"` and return no number; log the
  refusal. Apply the small-count rule first, and never use a refused query as a base for a later
  comparison. Never return the difference or either count.
- Rounding: exact counts by default; `--round-5` on `mednexus query` rounds a published count to the
  nearest 5 (halves up). Rounding affects only the printed count; differencing and its record use
  the exact count.
- Every query is logged to `query_log.csv` with timestamp, filter names/values, and decision only
  (`"answered"`, `"suppressed"`, or `"refused"`); no exact counts or identifiers.

## Research question (fixed)

1. Patients with diagnosis `44054006`, any date.
2. Earliest metformin start date per patient (earliest `START` of any metformin row, calendar date as written).
3. Keep patients whose `age_at_first_metformin` >= 18.
4. Keep patients with at least one HbA1c (`4548-4`) value > 5.7 dated strictly after the first metformin date.
5. Count distinct patients.
- Dates are compared as written; no time-zone conversion.
- Cross-check number: `mednexus research` (clean store) = **66**; `tests/crosscheck.py` (raw CSVs) = **66**. Both match.

## Bad-input test inventory

- Four bad-input tests: unit conversion (converted and unknown HbA1c units), impossible date
  (`DATE_IMPOSSIBLE`), stop before start (`DATE_ORDER`), and unknown patient (`ORPHAN_PATIENT`),
  plus the query refusal test (count below `MIN_COUNT` returns `"suppressed: fewer than 10"`).

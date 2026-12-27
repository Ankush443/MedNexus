# MedNexus: Build Manual for the opencode Agent

You are building **MedNexus**, a command-line clinical data pipeline for the Dumroo Hackathon 2026 (Problem 3, Mini Clinical Data Platform). The human developer is working solo and will build this in one session. Follow this manual in order. Do not skip stages, and do not add features that are not listed here.

---

## 0. Ground rules (read first, apply always)

1. **Never use or print real patient data.** The only data is the four synthetic CSV files in the folder the user gives you. Do not invent a data source.
2. **Never commit, copy, or upload the data folder.** Add `data/`, `*.csv`, `*.duckdb`, `.env` and `secret.key` to `.gitignore`.
3. **No secrets in code or in the repo.** The made-up ID key comes from an environment variable `MEDNEXUS_KEY`, or from a local `secret.key` file that is git-ignored. Never hard-code a key, password, or API key.
4. **No patient IDs, names, dates of birth, addresses, or any real identifier may be written into the code, tests, docs, or logs.** Tests must create their own small synthetic fixtures in code.
5. **The pipeline must accept the data folder as an argument.** Never hard-code a path.
6. **No free-form SQL in the query interface.** Users choose from fixed filters only.
7. **Every rejected or removed row must be logged** with file name, row number, rule name, and reason. Nothing is dropped silently.
8. **If you are unsure about a data rule, choose the safer option, write the choice into `docs/RULES.md`, and keep going.** Do not stop to ask.
9. **Write small files.** Create one module at a time, run its tests, then move on.
10. **Do not install anything not listed in Section 2** without writing the reason into `docs/RULES.md`.

---

## 1. Stages

Work through these stages in order. Each stage has an exit gate. Do not start the next stage until the gate passes.

| Stage | Goal | Exit gate |
|---|---|---|
| **0. Setup** | Project skeleton, environment, data profiling | Skeleton runs `--help`; data profile written to `docs/DATA_PROFILE.md` |
| **1a. Core build** | Ingest, clean, de-identify, store, query, CLI | `mednexus run <folder>` completes end to end on the four CSVs |
| **1b. Testing** | Bad-input tests, privacy scan, cross-check of the answer | `pytest` all green; privacy scan finds no identifiers; cross-check numbers match |
| **2. Code freeze** | Tag the core. Only bug fixes after this point. Optional features go on a separate branch and are added only if the core is stable | `git tag core-freeze` created; tests still green |
| **3. Submission docs** | README, design notes, limits, AI log, demo script | README setup works from a clean folder |

**Stop rule:** if Stage 1b tests fail and you cannot fix them after three attempts on the same failure, write the failure into `docs/OPEN_ISSUES.md`, move on to the next test, and continue. Report all open issues at the end.

---

## 2. Tech stack

- **Python 3.11 or newer**
- **DuckDB** (database, reads CSV)
- **pytest** (tests)
- **argparse** (command-line interface, standard library only)

No web framework, no ORM, no external services. The web interface is out of scope for this hackathon.

---

## 3. Project layout

Create exactly this structure:

```
mednexus/
  README.md
  pyproject.toml
  .gitignore
  src/mednexus/
    __init__.py
    __main__.py        # entry point: python -m mednexus
    cli.py             # argparse commands: run, query, research, badinput
    config.py          # reads env vars, paths, thresholds
    ingest.py          # loads the four CSVs as raw text with row numbers
    validate.py        # rule checks, each rule returns rejections
    normalize.py       # date, drug, unit, dedupe rules
    deidentify.py      # made-up IDs, identifier and birth-date removal
    store.py           # writes the clean DuckDB file
    ledger.py          # rejection ledger (CSV with no identifiers)
    query.py           # fixed-filter count queries, small-count refusal
    research.py        # the research question, fixed query
  tests/
    fixtures.py        # builds tiny synthetic CSVs inside tests
    test_ingest.py
    test_validate.py
    test_normalize.py
    test_deidentify.py
    test_query.py
    test_bad_inputs.py
    test_privacy_scan.py
  docs/
    DATA_PROFILE.md
    RULES.md
    OPEN_ISSUES.md
    AI_LOG.md
```

---

## 4. Stage 0: Setup and data profiling

### 4.1 Skeleton
1. Create the layout above. Empty modules may contain only a docstring at this point.
2. Create `pyproject.toml` with a console entry point `mednexus = mednexus.cli:main`.
3. Create `.gitignore` with the ignored paths from Ground Rule 2 and 3.
4. Run `pip install -e .` and `mednexus --help`. Confirm it runs.

### 4.2 Data profiling (no real identifiers in the output)
Write `docs/DATA_PROFILE.md` containing, for each of the four files:
- the column headers exactly as written
- the row count
- for each column: count of blank values, and the **format pattern** of dates (for example `YYYY-MM-DD` or `YYYY-MM-DDTHH:MM:SSZ`), with no actual values
- the number of distinct values in code and unit columns, and the list of distinct **codes and units** (these are not identifiers, so listing them is fine)
- count of fully duplicated rows per file
- count of patient IDs in each file that do not match `Id` in `patients.csv` (count only)

Use DuckDB to profile. Do not print sample rows.

### 4.2a Identifier decision (already made, from the profile)
The profile in `docs/ID_PROFILE.md` shows that every `Id` is a unique 36-character UUID, and every clinical `PATIENT` value matches an `Id` exactly. So the made-up ID method is **keyed HMAC-SHA256, 16 hex characters**. The profile's collision check used plain SHA-256 and found no collisions at 8, 12 or 16 characters. Your runtime check in Section 6.5 must still run on the HMAC output. Record this decision in `docs/RULES.md`.

### 4.3 Decisions
Write `docs/RULES.md` with one section per rule. Fill in the decisions from `docs/DATA_PROFILE.md` using the defaults in Section 5. If the profile shows something the defaults do not cover, add a rule and note it.

---

## 5. Rules (default decisions)

Use these unless the profile contradicts them. Record any change in `docs/RULES.md`.

### 5.1 Dates and timestamps
- Input may be a date (`YYYY-MM-DD`) or a timestamp (`YYYY-MM-DD` followed by a time).
- Keep **the calendar date as written**. Do not convert time zones. Drop the time part.
- Accept only these formats: `YYYY-MM-DD`, and `YYYY-MM-DD` followed by `T` or space and a time. Anything else is rejected with rule `DATE_FORMAT`.
- Reject impossible dates (for example 30 February) with rule `DATE_IMPOSSIBLE`.
- Reject a stop date earlier than the start date with rule `DATE_ORDER`.
- A blank stop date is valid and means the record is ongoing.
- A blank birth date keeps the patient but excludes them from age queries.

### 5.2 Duplicates
- Fully identical rows: keep one, log the others with rule `DUPLICATE_EXACT`.
- Same patient, same code, same start date and time, but different other values: keep both, flag with rule `DUPLICATE_CONFLICT`, and report the count.
- Repeat events on different dates are real events: keep them.

### 5.3 Blanks
- Blank patient ID, blank code, blank start date, or blank lab value: reject with rule `REQUIRED_BLANK`.
- Blank optional descriptive fields: keep.

### 5.4 Patients
- Every row in the three event files must match a patient `Id` in `patients.csv`. Otherwise reject with rule `ORPHAN_PATIENT`.
- A patient appearing twice in `patients.csv`: keep the first, reject the rest with rule `DUPLICATE_PATIENT`.

### 5.5 Drugs
- Store the RxNorm code and the drug description.
- Generic name: derive the ingredient. For this hackathon, use a small mapping table in `normalize.py` with `metformin` as the required entry. Any drug whose description contains `metformin` (case-insensitive) maps to ingredient `metformin`. Keep the original description in its own column.

### 5.6 Lab units
- HbA1c: LOINC `4548-4`, expected unit `%`.
- If the unit is `mmol/mol`, convert using `% = 0.09148 × value + 2.152`. Record the converted rows with rule `UNIT_CONVERTED`.
- Any other unit for HbA1c: reject with rule `UNIT_UNKNOWN`.
- Lab values must be numeric. Non-numeric values: reject with rule `VALUE_NOT_NUMERIC`.
- Negative lab values: reject with rule `VALUE_RANGE`.

### 5.7 Conditions
- Diabetes is SNOMED `44054006`. Use the code, not the name, to match.

---

## 6. Stage 1a: Core build

Build the modules in this order. After each one, write its tests in Stage 1b, or at least a quick smoke test, before moving to the next.

### 6.1 `config.py`
- `DATA_DIR` from command-line argument. No default path.
- `KEY` from env `MEDNEXUS_KEY`, else from `secret.key` file in the project root. If neither exists, generate a random 32-byte key, write it to `secret.key`, and print a notice that it was created. Never print the key.
- Thresholds as constants: `MIN_COUNT = 10`, `HBA1C_THRESHOLD = 5.7`, `ADULT_AGE = 18`, `DIAGNOSIS_CODE = "44054006"`, `HBA1C_CODE = "4548-4"`, `METFORMIN = "metformin"`.

### 6.2 `ingest.py`
- Read each of the four files with DuckDB as text (`all_varchar=true`), keeping a row number.
- Check that the four expected files exist. If one is missing, exit with a clear error.
- Check the headers against the expected headers in `docs/DATA_PROFILE.md`. Mismatch: exit with a clear error.

### 6.3 `validate.py`
- One function per rule from Section 5. Each returns a list of rejections, each with `file`, `row`, `rule`, `reason`.
- Never include patient IDs or names in the reason text. Use the row number to point to the record.

### 6.4 `normalize.py`
- Apply the rules in Section 5 in this order: blanks, dates, duplicates, orphans, drugs, units.
- Count rows affected by each rule. Return the counts.

### 6.5 `deidentify.py`
- Made-up patient ID: `"P_" + first 16 hex characters of HMAC-SHA256(KEY, real_id)`. Use HMAC, never plain SHA-256. Same key gives the same ID every run.
- At runtime, check that the number of distinct made-up IDs equals the number of distinct real IDs. If not, exit with an error. Never write a partial store.
- `SSN`, `DRIVERS` and `PASSPORT` are removed from the clean store, not replaced, because no query needs them. Record this in `docs/RULES.md` with the reason. The design write-up must say that these fields were removed rather than replaced, because the brief says "replace".
- Every other identifier column from `patients.csv` (names, address, coordinates, birthplace, birth and death dates): **drop**. Do not keep them in the clean store.
- Birth dates are **not stored** in the clean store. Compute the patient's age at their first metformin date during normalization, store that age, and discard the birth date.
- Dates are kept **as written** (no shifting in the core build). Date shifting is a bonus feature, see Section 11.
- Never store the real ID in the clean store.

### 6.6 `store.py`
- Write `mednexus.duckdb` (path from argument, default in the output folder, git-ignored) with tables:
  - `patient(pid, age_at_first_metformin)`  (age is NULL if the birth date is blank or there is no metformin row)
  - `condition(pid, code, description, start_date, stop_date)`
  - `medication(pid, rxnorm_code, ingredient, description, start_date, stop_date)`
  - `observation(pid, loinc_code, value, unit, obs_date)`
- Keep only columns needed for the research question and the queries. Do not copy free-text notes or addresses.
- Write the clean store to a **temporary file first**, then rename it. A failed run must never leave a half-written store.

### 6.7 `ledger.py`
- Write `ledger.csv` in the output folder with columns `file, row, rule, reason`. No identifiers in any column.
- Also write a summary table: rule name, count.

### 6.8 `query.py`
- Public functions only. Each takes fixed filter arguments and returns an integer count.
- Filters: `diagnosis` (code), `drug` (ingredient), `lab` (LOINC code plus threshold, comparison `>`), `age_min`, `age_max`, `after_first_drug` (boolean).
- **Small-count rule:** if the count is less than `MIN_COUNT` (10), return the message `"suppressed: fewer than 10"` and no number.
- **Rounding:** do not round in phase 1. Note this as a limit.
- Log every query (filter names and values, the count returned or "suppressed") to `query_log.csv` with a timestamp. No patient IDs.
- Refuse queries that include any filter value that would match a single patient. Implement this as: if the count is below `MIN_COUNT`, refuse. Nothing else in phase 1.

### 6.9 `research.py`
- Implement the research question as one fixed function. It must:
  1. Find patients with diagnosis `44054006`, any date.
  2. Find the earliest metformin start date per patient: the earliest START of any metformin row.
  3. Keep patients whose age at that first metformin date is 18 or over. Use the stored `age_at_first_metformin`.
  4. Keep patients with at least one HbA1c value **greater than 5.7** dated **strictly after** the first metformin date.
  5. Count distinct patients.
- Dates are compared as written, so no conversion is needed.
- Also write a **separate** checking script `tests/crosscheck.py` that runs the same question directly against the raw CSV files with DuckDB, without using the store. The two numbers must match.

### 6.10 `cli.py`
Commands:
- `mednexus run <data_folder> [--out <folder>]`: ingest, validate, normalize, de-identify, store, write ledger.
- `mednexus query --diagnosis CODE [--drug NAME] [--lab CODE --above VALUE] [--age-min N] [--age-max N]`: prints a count or the suppression message.
- `mednexus research`: runs `research.py` and prints the number with a one-line description of the rule.
- `mednexus badinput <folder>`: runs the bad-input tests on a copy of a small fixture (see Section 8).

Exit codes: `0` success, `1` input error, `2` privacy refusal.

### 6.11 Exit gate for Stage 1a
- `mednexus run <data_folder>` completes.
- `mednexus research` prints a number.
- `ledger.csv` and `mednexus.duckdb` exist.
- Stop here only if the run fails. Otherwise continue to Stage 1b.

---

## 7. Stage 1b: Testing

### 7.1 Unit tests
Each module has tests, using fixtures built in code (`tests/fixtures.py`). Fixtures must be tiny, fake, and must not resemble real identifiers.

### 7.2 Bad-input tests (`tests/test_bad_inputs.py`)
Write one test for each. Each test must show the pipeline's response: rejected rows in the ledger, or a refused query.

1. **HbA1c in the wrong unit:** an `mmol/mol` value is converted correctly; an unknown unit is rejected with `UNIT_UNKNOWN`.
2. **Impossible date:** `2026-02-30` is rejected with `DATE_IMPOSSIBLE`.
3. **Unknown patient:** a medication row with a patient ID not in `patients.csv` is rejected with `ORPHAN_PATIENT`.
4. **Query aimed at one person:** a query whose count is 1 returns the suppression message, not `1`.
5. **Custom bad input:** reserved for later discussion. Leave a placeholder test named `test_custom_badinput_placeholder` that is marked `skip`.

### 7.3 Privacy scan (`tests/test_privacy_scan.py`)
- After `mednexus run` on a fixture folder, scan every output file (`ledger.csv`, `query_log.csv`, the DuckDB tables, and console output captured in a test) for:
  - every real ID from the fixture `patients.csv`
  - every name and address in the fixture
  - every `SSN`, `DRIVERS` and `PASSPORT` value in the fixture
  - every birth date in the fixture
- The test fails if any such string appears.

### 7.4 Cross-check
- `tests/crosscheck.py` must produce the same research number as `mednexus research`. Record both numbers in `docs/RULES.md`.

### 7.5 Exit gate for Stage 1b
- `pytest` all green (except the skipped placeholder)
- privacy scan passes
- cross-check matches
- any failures that remain are in `docs/OPEN_ISSUES.md`

---

## 8. Stage 2: Code freeze

1. Run `pytest` and `mednexus run` once more.
2. Create git tag `core-freeze`.
3. From now on, only bug fixes go into the core. Write each fix into `docs/AI_LOG.md`.
4. Feature ideas (bonuses, custom bad input) go on a branch named `features/...`. Do not merge them unless all core tests still pass.

---

## 9. Stage 3: Submission documents

### 9.1 `README.md`
- What MedNexus does, in five lines
- Setup: `pip install -e .`, then `mednexus run <data_folder>`
- Example commands and sample output (use the fixture, not real data)
- Where the outputs go, and what each file contains

### 9.2 `docs/DESIGN.md` (one page)
- Pipeline diagram
- Design choices and why: DuckDB, fixed query interface, made-up IDs, birth dates dropped
- Limits: dates are kept as written (so a date plus a made-up ID could still be linked to outside data; date shifting is the bonus fix), no differential privacy, phase 1 query control only, synthetic data only, no web interface
- What was left out and why
- The multi-query risk and the defences planned, in brief

### 9.3 `docs/AI_LOG.md`
Record each time the agent or the developer used AI for something. For each entry, write:
- what it was used for
- what it got wrong, if anything
- what was changed or rejected, and why

### 9.4 Demo script
- Run `mednexus run` on the fixture folder
- Run `mednexus research`
- Run each bad-input test and show the output

---

## 10. Working rules for the agent during the build

- Work on one module at a time. Finish and test it before moving on.
- After each module, run `pytest -q` and fix failures before continuing.
- Keep functions short. Add a docstring that states the rule being applied.
- Do not change the research question or the thresholds without writing the reason in `docs/RULES.md`.
- If something in this manual conflicts with the data profile, follow the data and write the change down.
- When a test fails and the fix is not obvious after three tries, log it in `docs/OPEN_ISSUES.md` and move on.
- At the end, print a short summary: stages passed, open issues, and where the outputs are.

---

## 11. Deferred (not part of this build)

- **Bonus 1: Date shifting.** Shift all of a patient's dates across all four files by the same whole-day offset, derived from `HMAC(KEY, "shift:" + real_id)` in the range -365 to +365. Compute age before shifting. Confirm that the research number is unchanged. Build on a `features/date-shift` branch after the freeze, and add a test that the research number matches with and without shifting.
- **Bonus 2: One feature of the developer's own.** To be decided at Stage 2, with an explanation of where the idea came from.
- Custom bad input (fourth bad-input test; to be decided with the developer)
- Web interface and deployment (planned as a personal project after the hackathon)
- Multi-query defence beyond the phase 1 logging and small-count refusal (described in the design write-up, not coded)

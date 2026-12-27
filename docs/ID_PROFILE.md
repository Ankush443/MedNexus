# Identifier Column Profile

Generated with DuckDB `read_csv(..., all_varchar=true)`.
Only counts, lengths, character classes and yes/no answers are reported:
no IDs, names, addresses, birth dates, sample rows or hashes appear anywhere below.

## 1. Column headers

### patients.csv

- Column headers (exactly as written): `Id, BIRTHDATE, DEATHDATE, SSN, DRIVERS, PASSPORT, PREFIX, FIRST, LAST, SUFFIX, MAIDEN, MARITAL, RACE, ETHNICITY, GENDER, BIRTHPLACE, ADDRESS, CITY, STATE, COUNTY, ZIP, LAT, LON, HEALTHCARE_EXPENSES, HEALTHCARE_COVERAGE`
- Column count: 25

### conditions.csv

- Column headers (exactly as written): `START, STOP, PATIENT, ENCOUNTER, CODE, DESCRIPTION`
- Column count: 6

### medications.csv

- Column headers (exactly as written): `START, STOP, PATIENT, PAYER, ENCOUNTER, CODE, DESCRIPTION, BASE_COST, PAYER_COVERAGE, DISPENSES, TOTALCOST, REASONCODE, REASONDESCRIPTION`
- Column count: 13

### observations.csv

- Column headers (exactly as written): `DATE, PATIENT, ENCOUNTER, CODE, DESCRIPTION, VALUE, UNITS, TYPE`
- Column count: 8

Identifier-like columns of `patients.csv`:

| Category | Columns |
|---|---|
| IDs / person numbers | `Id`, `SSN`, `DRIVERS`, `PASSPORT` |
| Names | `PREFIX`, `FIRST`, `LAST`, `SUFFIX`, `MAIDEN` |
| Address parts | `BIRTHPLACE`, `ADDRESS`, `CITY`, `STATE`, `COUNTY`, `ZIP` |
| Coordinates | `LAT`, `LON` |
| Birth / death dates (quasi-identifier, outside the four categories above) | `BIRTHDATE`, `DEATHDATE` |

## 2. `patients.csv` column `Id`

- Row count: 3539
- Blank count: 0
- Distinct count (non-blank): 3539
- Duplicate count (non-blank rows beyond the first occurrence): 0
- Distinct values occurring more than once: 0
- Minimum length: 36
- Maximum length: 36
- Values with leading or trailing spaces: 0
- Matching UUID shape 8-4-4-4-12 hex: 3539
- Not matching UUID shape: 0

| Character class | Values containing it | Class used |
|---|---:|---|
| lowercase letters | 3539 | yes |
| uppercase letters | 0 | no |
| digits | 3539 | yes |
| hyphens | 3539 | yes |
| other | 0 | no |

## 3. `PATIENT` column in the three clinical files

### conditions.csv `PATIENT`

- Row count: 35874
- Blank count: 0
- Distinct count (non-blank): 3535
- Duplicate count (non-blank rows beyond the first occurrence): 32339
- Distinct values occurring more than once: 3517
- Minimum length: 36
- Maximum length: 36
- Values with leading or trailing spaces: 0
- Matching UUID shape 8-4-4-4-12 hex: 35874
- Not matching UUID shape: 0

| Character class | Values containing it | Class used |
|---|---:|---|
| lowercase letters | 35874 | yes |
| uppercase letters | 0 | no |
| digits | 35874 | yes |
| hyphens | 35874 | yes |
| other | 0 | no |

- Values not found in `patients.Id` (exact match, row count): 0
- Values not found in `patients.Id` (exact match, distinct count): 0
- Values not found after trimming and lowercasing (row count): 0
- Values not found after trimming and lowercasing (distinct count): 0
- Case or whitespace mismatches only (exact miss minus normalized miss): 0

### medications.csv `PATIENT`

- Row count: 371210
- Blank count: 0
- Distinct count (non-blank): 3447
- Duplicate count (non-blank rows beyond the first occurrence): 367763
- Distinct values occurring more than once: 3299
- Minimum length: 36
- Maximum length: 36
- Values with leading or trailing spaces: 0
- Matching UUID shape 8-4-4-4-12 hex: 371210
- Not matching UUID shape: 0

| Character class | Values containing it | Class used |
|---|---:|---|
| lowercase letters | 371210 | yes |
| uppercase letters | 0 | no |
| digits | 371210 | yes |
| hyphens | 371210 | yes |
| other | 0 | no |

- Values not found in `patients.Id` (exact match, row count): 0
- Values not found in `patients.Id` (exact match, distinct count): 0
- Values not found after trimming and lowercasing (row count): 0
- Values not found after trimming and lowercasing (distinct count): 0
- Case or whitespace mismatches only (exact miss minus normalized miss): 0

### observations.csv `PATIENT`

- Row count: 1480409
- Blank count: 0
- Distinct count (non-blank): 3539
- Duplicate count (non-blank rows beyond the first occurrence): 1476870
- Distinct values occurring more than once: 3533
- Minimum length: 36
- Maximum length: 36
- Values with leading or trailing spaces: 0
- Matching UUID shape 8-4-4-4-12 hex: 1480409
- Not matching UUID shape: 0

| Character class | Values containing it | Class used |
|---|---:|---|
| lowercase letters | 1480409 | yes |
| uppercase letters | 0 | no |
| digits | 1480409 | yes |
| hyphens | 1480409 | yes |
| other | 0 | no |

- Values not found in `patients.Id` (exact match, row count): 0
- Values not found in `patients.Id` (exact match, distinct count): 0
- Values not found after trimming and lowercasing (row count): 0
- Values not found after trimming and lowercasing (distinct count): 0
- Case or whitespace mismatches only (exact miss minus normalized miss): 0

## 4. Other identifier-like columns in `patients.csv`

### `SSN`

- Blank count: 0
- Non-blank count: 3539
- Distinct count (non-blank): 3532
- Duplicate count (non-blank rows beyond the first occurrence): 7
- Minimum length: 11
- Maximum length: 11
| Character class | Values containing it | Class used |
|---|---:|---|
| lowercase letters | 0 | no |
| uppercase letters | 0 | no |
| digits | 3539 | yes |
| hyphens | 3539 | yes |
| other | 0 | no |

### `DRIVERS`

- Blank count: 55
- Non-blank count: 3484
- Distinct count (non-blank): 3424
- Duplicate count (non-blank rows beyond the first occurrence): 60
- Minimum length: 9
- Maximum length: 9
| Character class | Values containing it | Class used |
|---|---:|---|
| lowercase letters | 0 | no |
| uppercase letters | 3484 | yes |
| digits | 3484 | yes |
| hyphens | 0 | no |
| other | 0 | no |

### `PASSPORT`

- Blank count: 104
- Non-blank count: 3435
- Distinct count (non-blank): 3435
- Duplicate count (non-blank rows beyond the first occurrence): 0
- Minimum length: 7
- Maximum length: 10
| Character class | Values containing it | Class used |
|---|---:|---|
| lowercase letters | 0 | no |
| uppercase letters | 3435 | yes |
| digits | 3435 | yes |
| hyphens | 0 | no |
| other | 0 | no |

## 5. Identifier values shared across columns of the same row

- Columns compared: `Id`, `SSN`, `DRIVERS`, `PASSPORT`
- Rows where at least one identifier value appears in more than one column: 0

| Column pair | Rows where both are non-blank and equal |
|---|---:|
| `Id` vs `SSN` | 0 |
| `Id` vs `DRIVERS` | 0 |
| `Id` vs `PASSPORT` | 0 |
| `SSN` vs `DRIVERS` | 0 |
| `SSN` vs `PASSPORT` | 0 |
| `DRIVERS` vs `PASSPORT` | 0 |

## 6. Rows sharing name and birth date with different `Id`

- Grouping key: `FIRST`, `LAST`, `BIRTHDATE` (names and dates are never printed).
- Groups with the same name and birth date but more than one distinct `Id`: 0
- Largest group size (rows): 0
- Total rows involved in those groups: 0

## 7. SHA-256 truncation collision check on `patients.Id`

Digest prefixes themselves are never printed.

| Truncated length | IDs hashed | Distinct prefixes | Colliding prefixes | IDs involved in collisions | Extra IDs beyond distinct |
|---:|---:|---:|---:|---:|---:|
| 8 hex chars | 3539 | 3539 | 0 | 0 | 0 |
| 12 hex chars | 3539 | 3539 | 0 | 0 | 0 |
| 16 hex chars | 3539 | 3539 | 0 | 0 | 0 |

## 8. Recommendation

The counts support **(a) keyed HMAC-SHA256 truncated to 16 hex characters**. `patients.Id` holds 3539 values that are all distinct, all exactly 36 characters with 0 leading/trailing spaces, and all matching the 8-4-4-4-12 hex UUID shape, while every `PATIENT` value in the three clinical files matches `patients.Id` exactly (0 orphans, and 0 additional misses after trimming and lowercasing) - so one deterministic function applied to the raw `Id` yields a consistent pseudonym across all four files with no join table and no repair pass. There are 0 groups sharing a name and birth date under different `Id` values, so the `Id` -> pseudonym relation is 1:1 and a deterministic mapping can neither merge nor split a person; 0 rows have one identifier value repeated across two columns, so no aliasing rule is needed either. The SHA-256 check found 0 collisions at 8, 12 and 16 hex characters for all 3539 IDs, so collisions are not a reason to keep a table: even the shortest truncation is safe today, and 16 hex (64 bits) leaves a birthday-bound collision probability of about 1e-13. Option (c), sequential numbers, is rejected because it is guessable, exposes record counts and row order, and would renumber every patient if the input is ever re-sorted or extended. Option (b), a random mapping table, is functionally correct but adds a second source of truth that must be backed up and protected - losing it breaks reproducibility and leaking it reveals the original IDs - whereas HMAC needs only the key (already git-ignored) and is stateless. Finally, `SSN` has 7 duplicate values among 3539 rows, a reminder that natural identifiers are not unique; the pseudonym is keyed off the guaranteed-unique `Id`, where the hash check is clean.

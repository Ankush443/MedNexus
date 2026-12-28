"""Apply Section 5 rules in order: blanks, dates, duplicates, orphans, drugs, units."""

from __future__ import annotations

from dataclasses import dataclass, field

import duckdb

from mednexus.config import HBA1C_CODE, METFORMIN
from mednexus.validate import (
    Rejection,
    check_date_format,
    check_date_impossible,
    check_date_order,
    check_duplicate_conflict,
    check_duplicate_exact,
    check_duplicate_patient,
    check_orphan_patient,
    check_required_blanks,
    check_units_and_values,
)

# Small ingredient mapping table; metformin is the required entry (manual §5.5).
INGREDIENT_MAP: dict[str, str] = {METFORMIN: METFORMIN}


@dataclass
class NormalizationResult:
    """Clean DuckDB table names, per-rule counts, and all ledger entries."""

    tables: dict[str, str]
    counts: dict[str, int] = field(default_factory=dict)
    ledger: list[Rejection] = field(default_factory=list)


def _drop_rows(
    con: duckdb.DuckDBPyConnection, filename: str, table: str, rows: list[Rejection]
) -> None:
    """Remove rows by original row number while preserving _row on remaining rows."""
    if not rows:
        return
    con.execute(
        "CREATE OR REPLACE TEMP TABLE _drop_ids AS "
        "SELECT CAST(unnest(?) AS BIGINT) AS _row",
        [[r.row for r in rows]],
    )
    con.execute(f'DELETE FROM "{table}" WHERE _row IN (SELECT _row FROM _drop_ids)')


def _step(
    con: duckdb.DuckDBPyConnection, result: NormalizationResult,
    tables: dict[str, str], rule: str, rejections: list[Rejection],
) -> None:
    """Record a rule's ledger entries and remove its rejected rows."""
    by_file: dict[str, list[Rejection]] = {}
    for rej in rejections:
        by_file.setdefault(rej.file, []).append(rej)
    for filename, items in by_file.items():
        _drop_rows(con, filename, tables[filename], items)
    result.ledger.extend(rejections)
    result.counts[rule] = result.counts.get(rule, 0) + len(rejections)


def _add_calendar_dates(con: duckdb.DuckDBPyConnection, tables: dict[str, str]) -> None:
    """Keep calendar date as written, dropping the time part (manual §5.1)."""
    specs = {
        "conditions.csv": ("START", "STOP", "_start_date", "_stop_date"),
        "medications.csv": ("START", "STOP", "_start_date", "_stop_date"),
        "observations.csv": ("DATE", None, "_obs_date", None),
    }
    for filename, (start, stop, start_alias, stop_alias) in specs.items():
        table = tables[filename]
        extra = f', substr("{stop}", 1, 10) AS "{stop_alias}"' if stop else ""
        con.execute(
            f'CREATE OR REPLACE TABLE "{table}" AS '
            f'SELECT *, substr("{start}", 1, 10) AS "{start_alias}"{extra} FROM "{table}"'
        )


def _apply_drugs(con: duckdb.DuckDBPyConnection, tables: dict[str, str]) -> int:
    """Derive ingredient from drug description using the small mapping table."""
    conditions = " OR ".join(
        f'lower("DESCRIPTION") LIKE \'%{token}%\'' for token in INGREDIENT_MAP
    )
    table = tables["medications.csv"]
    con.execute(
        f'CREATE OR REPLACE TABLE "{table}" AS '
        f'SELECT *, CASE WHEN {conditions} THEN \'{METFORMIN}\' ELSE NULL END AS "ingredient" '
        f'FROM "{table}"'
    )
    return con.execute(f'SELECT count(*) FROM "{table}" WHERE "ingredient" = \'{METFORMIN}\'').fetchone()[0]


def _apply_units(con: duckdb.DuckDBPyConnection, tables: dict[str, str]) -> int:
    """Convert mmol/mol HbA1c to % and store a numeric value column."""
    table = tables["observations.csv"]
    conversion = "0.09148 * try_cast(\"VALUE\" AS DOUBLE) + 2.152"
    con.execute(
        f'CREATE OR REPLACE TABLE "{table}" AS '
        f'SELECT *, '
        f'CASE WHEN "CODE" = \'{HBA1C_CODE}\' AND trim("UNITS") = \'mmol/mol\' '
        f'THEN printf(\'%.10g\', {conversion}) ELSE "VALUE" END AS "_converted_value", '
        f'CASE WHEN "CODE" = \'{HBA1C_CODE}\' AND trim("UNITS") = \'mmol/mol\' '
        f'THEN \'%\' ELSE "UNITS" END AS "_unit" '
        f'FROM "{table}"'
    )
    return con.execute(
        f'SELECT count(*) FROM "{table}" WHERE "CODE" = \'{HBA1C_CODE}\' AND trim("UNITS") = \'mmol/mol\''
    ).fetchone()[0]


def _compute_age(con: duckdb.DuckDBPyConnection, tables: dict[str, str]) -> None:
    """Compute completed years at first metformin date before discarding birth dates."""
    patients = tables["patients.csv"]
    meds = tables["medications.csv"]
    con.execute(f"""
        CREATE OR REPLACE TABLE "_ages" AS
        SELECT "Id",
               CASE WHEN p."BIRTHDATE" IS NULL OR trim(p."BIRTHDATE") = '' OR f."first_start" IS NULL
                    THEN NULL
                    ELSE date_diff('year', try_cast(p."BIRTHDATE" AS DATE), try_cast(f."first_start" AS DATE))
                         - CASE WHEN date_part('month', try_cast(f."first_start" AS DATE))
                                     < date_part('month', try_cast(p."BIRTHDATE" AS DATE))
                                   OR (date_part('month', try_cast(f."first_start" AS DATE))
                                       = date_part('month', try_cast(p."BIRTHDATE" AS DATE))
                                       AND date_part('day', try_cast(f."first_start" AS DATE))
                                           < date_part('day', try_cast(p."BIRTHDATE" AS DATE)))
                                THEN 1 ELSE 0 END
               END AS "_age_at_first_metformin"
        FROM "{patients}" p
        LEFT JOIN (
          SELECT "PATIENT", min("_start_date") AS "first_start"
          FROM "{meds}" WHERE "ingredient" = '{METFORMIN}'
          GROUP BY "PATIENT"
        ) f ON p."Id" = f."PATIENT"
    """)
    con.execute(
        f'CREATE OR REPLACE TABLE "{patients}" AS '
        f'SELECT p.*, a."_age_at_first_metformin" FROM "{patients}" p '
        f'LEFT JOIN "_ages" a ON p."Id" = a."Id"'
    )


def normalize(
    con: duckdb.DuckDBPyConnection, tables: dict[str, str]
) -> NormalizationResult:
    """Run all normalization rules in order and return counts plus ledger entries."""
    result = NormalizationResult(tables=dict(tables))

    # 1. Blanks
    _step(con, result, result.tables, "REQUIRED_BLANK", check_required_blanks(con, result.tables))
    # 2. Dates
    _step(con, result, result.tables, "DATE_FORMAT", check_date_format(con, result.tables))
    _step(con, result, result.tables, "DATE_IMPOSSIBLE", check_date_impossible(con, result.tables))
    _step(con, result, result.tables, "DATE_ORDER", check_date_order(con, result.tables))
    _add_calendar_dates(con, result.tables)
    # 3. Duplicates
    _step(con, result, result.tables, "DUPLICATE_PATIENT", check_duplicate_patient(con, result.tables))
    _step(con, result, result.tables, "DUPLICATE_EXACT", check_duplicate_exact(con, result.tables))
    conflicts = check_duplicate_conflict(con, result.tables)
    result.ledger.extend(conflicts)
    result.counts["DUPLICATE_CONFLICT"] = len(conflicts)
    # 4. Orphans
    _step(con, result, result.tables, "ORPHAN_PATIENT", check_orphan_patient(con, result.tables))
    # 5. Drugs
    result.counts["INGREDIENT_METFORMIN"] = _apply_drugs(con, result.tables)
    # 6. Units and values
    rejects, conversions = check_units_and_values(con, result.tables)
    _step(con, result, result.tables, "UNIT_UNKNOWN",
          [r for r in rejects if r.rule == "UNIT_UNKNOWN"])
    _step(con, result, result.tables, "VALUE_NOT_NUMERIC",
          [r for r in rejects if r.rule == "VALUE_NOT_NUMERIC"])
    _step(con, result, result.tables, "VALUE_RANGE",
          [r for r in rejects if r.rule == "VALUE_RANGE"])
    converted = _apply_units(con, result.tables)
    result.ledger.extend(conversions)
    result.counts["UNIT_CONVERTED"] = converted
    # Age at first metformin (computed before birth dates are discarded).
    _compute_age(con, result.tables)
    return result

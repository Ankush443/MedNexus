"""Rule checks; each rule returns rejections with file, row, rule, reason."""

from __future__ import annotations

from collections import namedtuple
from typing import Iterable

import duckdb

from mednexus.config import HBA1C_CODE

Rejection = namedtuple("Rejection", ["file", "row", "rule", "reason"])

# All original CSV columns (excluding _row), used for exact duplicate checks.
ALL_COLUMNS: dict[str, tuple[str, ...]] = {
    "patients.csv": (
        "Id", "BIRTHDATE", "DEATHDATE", "SSN", "DRIVERS", "PASSPORT", "PREFIX",
        "FIRST", "LAST", "SUFFIX", "MAIDEN", "MARITAL", "RACE", "ETHNICITY",
        "GENDER", "BIRTHPLACE", "ADDRESS", "CITY", "STATE", "COUNTY", "ZIP",
        "LAT", "LON", "HEALTHCARE_EXPENSES", "HEALTHCARE_COVERAGE",
    ),
    "conditions.csv": ("START", "STOP", "PATIENT", "ENCOUNTER", "CODE", "DESCRIPTION"),
    "medications.csv": (
        "START", "STOP", "PATIENT", "PAYER", "ENCOUNTER", "CODE", "DESCRIPTION",
        "BASE_COST", "PAYER_COVERAGE", "DISPENSES", "TOTALCOST", "REASONCODE",
        "REASONDESCRIPTION",
    ),
    "observations.csv": (
        "DATE", "PATIENT", "ENCOUNTER", "CODE", "DESCRIPTION", "VALUE", "UNITS", "TYPE",
    ),
}

DATE_COLUMNS: dict[str, tuple[str, ...]] = {
    "patients.csv": ("BIRTHDATE", "DEATHDATE"),
    "conditions.csv": ("START", "STOP"),
    "medications.csv": ("START", "STOP"),
    "observations.csv": ("DATE",),
}

REQUIRED_COLUMNS: dict[str, tuple[str, ...]] = {
    "patients.csv": ("Id",),
    "conditions.csv": ("PATIENT", "CODE", "START"),
    "medications.csv": ("PATIENT", "CODE", "START"),
    "observations.csv": ("PATIENT", "CODE", "DATE", "VALUE"),
}

START_COLUMN: dict[str, str] = {
    "conditions.csv": "START",
    "medications.csv": "START",
    "observations.csv": "DATE",
}

DATE_SHAPE = r"^[0-9]{4}-[0-9]{2}-[0-9]{2}([T ][0-9]{2}:[0-9]{2}(:[0-9]{2}(\.[0-9]+)?)?(Z|[+-][0-9]{2}:?[0-9]{2})?)?$"
TIME_SHAPE = r"^([01][0-9]|2[0-3]):[0-5][0-9](:[0-5][0-9](\.[0-9]+)?)?(Z|[+-][0-9]{2}:?[0-9]{2})?$"
NUMERIC_SHAPE = r"^[+-]?([0-9]+(\.[0-9]*)?|\.[0-9]+)([eE][+-]?[0-9]+)?$"

EVENT_FILES = ("conditions.csv", "medications.csv", "observations.csv")


def _collect(
    con: duckdb.DuckDBPyConnection, filename: str, table: str, rule: str,
    reason: str, where: str,
) -> list[Rejection]:
    """Collect rows matching a rule's SQL predicate into identifier-free rejections."""
    rows = con.execute(f'SELECT _row FROM "{table}" WHERE {where} ORDER BY _row').fetchall()
    return [Rejection(filename, int(row[0]), rule, reason) for row in rows]


def _column_list(columns: Iterable[str]) -> str:
    """Quote a list of column names for SQL."""
    return ", ".join(f'"{c}"' for c in columns)


def check_required_blanks(con: duckdb.DuckDBPyConnection, tables: dict[str, str]) -> list[Rejection]:
    """Rule REQUIRED_BLANK: reject rows with a blank required field."""
    out: list[Rejection] = []
    for filename, table in tables.items():
        cols = REQUIRED_COLUMNS[filename]
        empty = [f'("{c}" IS NULL OR trim("{c}") = \'\')' for c in cols]
        out += _collect(
            con, filename, table, "REQUIRED_BLANK",
            "blank value in required column(s): " + ", ".join(cols),
            "(" + " OR ".join(empty) + ")",
        )
    return out


def check_date_format(con: duckdb.DuckDBPyConnection, tables: dict[str, str]) -> list[Rejection]:
    """Rule DATE_FORMAT: accept YYYY-MM-DD or YYYY-MM-DD with a time part only."""
    out: list[Rejection] = []
    for filename, table in tables.items():
        for col in DATE_COLUMNS[filename]:
            out += _collect(
                con, filename, table, "DATE_FORMAT",
                f"unrecognized date format in column {col}",
                f'"{col}" IS NOT NULL AND trim("{col}") <> \'\' '
                f'AND NOT regexp_matches("{col}", \'{DATE_SHAPE}\')',
            )
    return out


def check_date_impossible(con: duckdb.DuckDBPyConnection, tables: dict[str, str]) -> list[Rejection]:
    """Rule DATE_IMPOSSIBLE: reject impossible calendar dates and times."""
    out: list[Rejection] = []
    for filename, table in tables.items():
        for col in DATE_COLUMNS[filename]:
            valid_date = f'try_cast(substr("{col}", 1, 10) AS DATE) IS NOT NULL'
            time_part = f'substr("{col}", 12)'
            valid_time = (
                f'(length("{col}") <= 10 OR regexp_matches({time_part}, \'{TIME_SHAPE}\'))'
            )
            out += _collect(
                con, filename, table, "DATE_IMPOSSIBLE",
                f"impossible calendar date or time in column {col}",
                f'"{col}" IS NOT NULL AND trim("{col}") <> \'\' '
                f'AND regexp_matches("{col}", \'{DATE_SHAPE}\') '
                f'AND NOT ({valid_date} AND {valid_time})',
            )
    return out


def check_date_order(con: duckdb.DuckDBPyConnection, tables: dict[str, str]) -> list[Rejection]:
    """Rule DATE_ORDER: reject a stop date earlier than the start date."""
    out: list[Rejection] = []
    for filename in ("conditions.csv", "medications.csv"):
        table = tables[filename]
        out += _collect(
            con, filename, table, "DATE_ORDER",
            "stop date earlier than start date",
            '"STOP" IS NOT NULL AND trim("STOP") <> \'\' '
            'AND substr("STOP", 1, 10) < substr("START", 1, 10)',
        )
    return out


def check_duplicate_patient(con: duckdb.DuckDBPyConnection, tables: dict[str, str]) -> list[Rejection]:
    """Rule DUPLICATE_PATIENT: keep the first patient row, reject the rest."""
    filename = "patients.csv"
    table = tables[filename]
    rows = con.execute(f"""
        SELECT _row FROM (
          SELECT _row, row_number() OVER (PARTITION BY "Id" ORDER BY _row) AS rn
          FROM "{table}"
        ) WHERE rn > 1 ORDER BY _row
    """).fetchall()
    return [Rejection(filename, int(r[0]), "DUPLICATE_PATIENT",
                      "duplicate patient record; earlier row retained") for r in rows]


def check_duplicate_exact(con: duckdb.DuckDBPyConnection, tables: dict[str, str]) -> list[Rejection]:
    """Rule DUPLICATE_EXACT: keep one fully identical row, log the others."""
    out: list[Rejection] = []
    for filename, table in tables.items():
        sig = _column_list(ALL_COLUMNS[filename])
        rows = con.execute(f"""
            WITH sig AS (
              SELECT _row, md5(to_json(list_value({sig}))) AS h FROM "{table}"
            )
            SELECT _row FROM (
              SELECT _row, row_number() OVER (PARTITION BY h ORDER BY _row) AS rn FROM sig
            ) WHERE rn > 1 ORDER BY _row
        """).fetchall()
        out += [Rejection(filename, int(r[0]), "DUPLICATE_EXACT",
                          "fully identical row; earlier row retained") for r in rows]
    return out


def check_duplicate_conflict(con: duckdb.DuckDBPyConnection, tables: dict[str, str]) -> list[Rejection]:
    """Rule DUPLICATE_CONFLICT: flag (but keep) rows sharing patient, code, start with different values."""
    out: list[Rejection] = []
    for filename in EVENT_FILES:
        table = tables[filename]
        start = START_COLUMN[filename]
        other = [c for c in ALL_COLUMNS[filename] if c not in ("PATIENT", "CODE", start)]
        other_expr = ", ".join(f'"{c}"' for c in other)
        rows = con.execute(f"""
            WITH conflict_keys AS (
              SELECT "PATIENT", "CODE", "{start}"
              FROM "{table}"
              GROUP BY 1, 2, 3
              HAVING count(DISTINCT list_value({other_expr})) > 1
            )
            SELECT t._row FROM "{table}" t
            JOIN conflict_keys k
              ON t."PATIENT" = k."PATIENT" AND t."CODE" = k."CODE" AND t."{start}" = k."{start}"
            ORDER BY t._row
        """).fetchall()
        out += [Rejection(filename, int(r[0]), "DUPLICATE_CONFLICT",
                          "conflicting duplicate retained; values differ") for r in rows]
    return out


def check_orphan_patient(con: duckdb.DuckDBPyConnection, tables: dict[str, str]) -> list[Rejection]:
    """Rule ORPHAN_PATIENT: reject event rows whose patient is absent from patients.csv."""
    out: list[Rejection] = []
    patients = tables["patients.csv"]
    for filename in EVENT_FILES:
        table = tables[filename]
        out += _collect(
            con, filename, table, "ORPHAN_PATIENT",
            "patient does not match any record in patients.csv",
            f'"PATIENT" NOT IN (SELECT "Id" FROM "{patients}" WHERE "Id" IS NOT NULL)',
        )
    return out


def check_units_and_values(
    con: duckdb.DuckDBPyConnection, tables: dict[str, str]
) -> tuple[list[Rejection], list[Rejection]]:
    """Rules UNIT_UNKNOWN, VALUE_NOT_NUMERIC, VALUE_RANGE; report UNIT_CONVERTED events."""
    table = tables["observations.csv"]
    filename = "observations.csv"
    rejections: list[Rejection] = []
    rejections += _collect(
        con, filename, table, "UNIT_UNKNOWN",
        "unrecognized unit for HbA1c",
        f'"CODE" = \'{HBA1C_CODE}\' AND ("UNITS" IS NULL OR trim("UNITS") NOT IN (\'%\', \'mmol/mol\'))',
    )
    rejections += _collect(
        con, filename, table, "VALUE_NOT_NUMERIC",
        "lab value is not numeric",
        f'"VALUE" IS NULL OR NOT regexp_matches("VALUE", \'{NUMERIC_SHAPE}\')',
    )
    rejections += _collect(
        con, filename, table, "VALUE_RANGE",
        "negative lab value",
        f'regexp_matches("VALUE", \'{NUMERIC_SHAPE}\') AND try_cast("VALUE" AS DOUBLE) < 0',
    )
    conversions = _collect(
        con, filename, table, "UNIT_CONVERTED",
        "converted HbA1c from mmol/mol to %",
        f'"CODE" = \'{HBA1C_CODE}\' AND trim("UNITS") = \'mmol/mol\'',
    )
    return rejections, conversions

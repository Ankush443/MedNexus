"""Independent raw-CSV check of the research question (no clean store used)."""

from __future__ import annotations

import argparse
from pathlib import Path

import duckdb

DIAGNOSIS_CODE = "44054006"
HBA1C_CODE = "4548-4"
HBA1C_THRESHOLD = 5.7
ADULT_AGE = 18

DATE_SHAPE = r"^[0-9]{4}-[0-9]{2}-[0-9]{2}([T ][0-9]{2}:[0-9]{2}(:[0-9]{2}(\.[0-9]+)?)?(Z|[+-][0-9]{2}:?[0-9]{2})?)?$"
TIME_SHAPE = r"^([01][0-9]|2[0-3]):[0-5][0-9](:[0-5][0-9](\.[0-9]+)?)?(Z|[+-][0-9]{2}:?[0-9]{2})?$"
NUMERIC_SHAPE = r"^[+-]?([0-9]+(\.[0-9]*)?|\.[0-9]+)([eE][+-]?[0-9]+)?$"


def _valid_date_expr(col: str) -> str:
    """Return SQL predicate requiring an accepted, possible calendar date."""
    return (
        f'regexp_matches("{col}", \'{DATE_SHAPE}\') '
        f'AND try_cast(substr("{col}", 1, 10) AS DATE) IS NOT NULL '
        f'AND (length("{col}") <= 10 OR regexp_matches(substr("{col}", 12), \'{TIME_SHAPE}\'))'
    )


def _dedupe(con: duckdb.DuckDBPyConnection, table: str, cols: list[str]) -> None:
    """Keep one fully identical row (equivalent to DUPLICATE_EXACT)."""
    sig = ", ".join(f'CAST("{c}" AS VARCHAR)' for c in cols)
    con.execute(f"""
        CREATE OR REPLACE TABLE "{table}" AS
        SELECT * FROM (
          SELECT *, row_number() OVER (PARTITION BY md5(to_json(list_value({sig}))) ORDER BY _row) AS _rn
          FROM "{table}"
        ) WHERE _rn = 1
    """)


def crosscheck(data_dir: Path | str) -> int:
    """Compute the research count directly from the four raw CSVs with DuckDB."""
    folder = Path(data_dir)
    con = duckdb.connect()
    cols = {}
    for name in ("patients", "conditions", "medications", "observations"):
        con.execute(
            f'CREATE OR REPLACE TABLE "{name}" AS '
            f'SELECT *, row_number() OVER () AS _row '
            f'FROM read_csv(\'{(folder / (name + ".csv")).as_posix()}\', all_varchar=true, header=true)'
        )
        cols[name] = [r[0] for r in con.execute(f'DESCRIBE "{name}"').fetchall() if r[0] != "_row"]

    # Patients: required Id, valid date, first occurrence per Id.
    con.execute(f"""
        CREATE OR REPLACE TABLE patients AS
        SELECT * FROM (
          SELECT *, row_number() OVER (PARTITION BY "Id" ORDER BY _row) AS _rn
          FROM patients
          WHERE "Id" IS NOT NULL AND trim("Id") <> ''
            AND ("BIRTHDATE" IS NULL OR trim("BIRTHDATE") = '' OR {_valid_date_expr("BIRTHDATE")})
        ) WHERE _rn = 1
    """)
    _dedupe(con, "patients", cols["patients"])

    # Conditions: required fields, valid dates, exact dedupe, orphan removal.
    con.execute(f"""
        CREATE OR REPLACE TABLE conditions AS
        SELECT * FROM conditions
        WHERE "PATIENT" IN (SELECT "Id" FROM patients)
          AND "PATIENT" IS NOT NULL AND trim("PATIENT") <> ''
          AND "CODE" IS NOT NULL AND trim("CODE") <> ''
          AND {_valid_date_expr("START")}
          AND ("STOP" IS NULL OR trim("STOP") = '' OR {_valid_date_expr("STOP")})
          AND ("STOP" IS NULL OR trim("STOP") = '' OR substr("STOP",1,10) >= substr("START",1,10))
    """)
    _dedupe(con, "conditions", cols["conditions"])

    # Medications: same cleaning, plus derived metformin ingredient.
    con.execute(f"""
        CREATE OR REPLACE TABLE medications AS
        SELECT *, CASE WHEN lower("DESCRIPTION") LIKE '%metformin%' THEN 'metformin' ELSE NULL END AS ingredient,
               substr("START", 1, 10) AS first_day
        FROM medications
        WHERE "PATIENT" IN (SELECT "Id" FROM patients)
          AND "PATIENT" IS NOT NULL AND trim("PATIENT") <> ''
          AND "CODE" IS NOT NULL AND trim("CODE") <> ''
          AND {_valid_date_expr("START")}
          AND ("STOP" IS NULL OR trim("STOP") = '' OR {_valid_date_expr("STOP")})
          AND ("STOP" IS NULL OR trim("STOP") = '' OR substr("STOP",1,10) >= substr("START",1,10))
    """)
    _dedupe(con, "medications", cols["medications"] + ["ingredient", "first_day"])

    # Observations: required fields, valid date, numeric non-negative value, valid/converted unit.
    converted = f'0.09148 * try_cast("VALUE" AS DOUBLE) + 2.152'
    con.execute(f"""
        CREATE OR REPLACE TABLE observations AS
        SELECT *,
               CASE WHEN "CODE" = '{HBA1C_CODE}' AND trim("UNITS") = 'mmol/mol'
                    THEN {converted} ELSE try_cast("VALUE" AS DOUBLE) END AS num_value,
               substr("DATE", 1, 10) AS obs_day
        FROM observations
        WHERE "PATIENT" IN (SELECT "Id" FROM patients)
          AND "PATIENT" IS NOT NULL AND trim("PATIENT") <> ''
          AND "CODE" IS NOT NULL AND trim("CODE") <> ''
          AND {_valid_date_expr("DATE")}
          AND "VALUE" IS NOT NULL AND regexp_matches("VALUE", '{NUMERIC_SHAPE}')
          AND try_cast("VALUE" AS DOUBLE) >= 0
          AND ("CODE" <> '{HBA1C_CODE}' OR trim("UNITS") IN ('%', 'mmol/mol'))
    """)
    _dedupe(con, "observations", cols["observations"] + ["num_value", "obs_day"])

    count = con.execute(
        f"""
        WITH diagnosed AS (SELECT DISTINCT "PATIENT" FROM conditions WHERE "CODE" = '{DIAGNOSIS_CODE}'),
        first_med AS (
          SELECT "PATIENT", min(first_day) AS first_start
          FROM medications WHERE ingredient = 'metformin' GROUP BY "PATIENT"
        ),
        eligible AS (
          SELECT f."PATIENT", f.first_start
          FROM first_med f
          JOIN diagnosed d ON f."PATIENT" = d."PATIENT"
          JOIN patients p ON p."Id" = f."PATIENT"
          WHERE p."BIRTHDATE" IS NOT NULL AND trim(p."BIRTHDATE") <> ''
            AND date_diff('year', try_cast(p."BIRTHDATE" AS DATE), try_cast(f.first_start AS DATE))
                - CASE WHEN date_part('month', try_cast(f.first_start AS DATE))
                            < date_part('month', try_cast(p."BIRTHDATE" AS DATE))
                          OR (date_part('month', try_cast(f.first_start AS DATE))
                              = date_part('month', try_cast(p."BIRTHDATE" AS DATE))
                              AND date_part('day', try_cast(f.first_start AS DATE))
                                  < date_part('day', try_cast(p."BIRTHDATE" AS DATE)))
                       THEN 1 ELSE 0 END >= {ADULT_AGE}
        )
        SELECT count(DISTINCT e."PATIENT")
        FROM eligible e WHERE EXISTS (
          SELECT 1 FROM observations o
          WHERE o."PATIENT" = e."PATIENT" AND o."CODE" = '{HBA1C_CODE}'
            AND o.num_value > {HBA1C_THRESHOLD} AND o.obs_day > e.first_start
        )
        """
    ).fetchone()[0]
    con.close()
    return int(count)


def main() -> None:
    """Print the raw-CSV research number."""
    parser = argparse.ArgumentParser(description="Independent raw-CSV research cross-check")
    parser.add_argument("data_folder", help="folder containing the four synthetic CSVs")
    print(crosscheck(parser.parse_args().data_folder))


if __name__ == "__main__":
    main()

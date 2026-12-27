"""Made-up IDs, identifier and birth-date removal (manual §6.5)."""

from __future__ import annotations

import hashlib
import hmac
from collections.abc import Iterable

import duckdb

from mednexus.config import PrivacyError

PID_LENGTH = 16  # 16 hex characters of HMAC-SHA256, per docs/ID_PROFILE.md


def make_pid(real_id: str, key: bytes) -> str:
    """Return a keyed pseudonym: keyed HMAC-SHA256, never plain SHA-256."""
    digest = hmac.new(key, real_id.encode("utf-8"), hashlib.sha256).hexdigest()
    return "P_" + digest[:PID_LENGTH]


def verify_no_collisions(real_ids: Iterable[str], pids: Iterable[str]) -> int:
    """Check that distinct made-up IDs equal distinct real IDs; return the count."""
    real_count = len(set(real_ids))
    pid_count = len(set(pids))
    if pid_count != real_count:
        raise PrivacyError("pseudonym collision: distinct made-up IDs do not match distinct real IDs")
    return real_count


def build_clean_tables(
    con: duckdb.DuckDBPyConnection, tables: dict[str, str], key: bytes
) -> dict[str, str]:
    """Create the four final identifier-free tables with only needed columns."""
    real_ids = [r[0] for r in con.execute(f'SELECT DISTINCT "Id" FROM "{tables["patients.csv"]}"').fetchall()]
    pairs = [(rid, make_pid(rid, key)) for rid in real_ids]
    verify_no_collisions([p[0] for p in pairs], [p[1] for p in pairs])
    con.execute("CREATE OR REPLACE TEMP TABLE _pid_map(real_id VARCHAR, pid VARCHAR)")
    con.executemany("INSERT INTO _pid_map VALUES (?, ?)", pairs)

    con.execute("""
        CREATE OR REPLACE TABLE patient AS
        SELECT m.pid, p."_age_at_first_metformin" AS age_at_first_metformin
        FROM (SELECT "Id" AS real_id, "_age_at_first_metformin" FROM patients) p
        JOIN _pid_map m ON p.real_id = m.real_id
    """)
    con.execute("""
        CREATE OR REPLACE TABLE condition AS
        SELECT m.pid, c."CODE" AS code, c."DESCRIPTION" AS description,
               c."_start_date" AS start_date, c."_stop_date" AS stop_date
        FROM conditions c JOIN _pid_map m ON c."PATIENT" = m.real_id
    """)
    con.execute("""
        CREATE OR REPLACE TABLE medication AS
        SELECT m.pid, d."CODE" AS rxnorm_code, d."ingredient" AS ingredient,
               d."DESCRIPTION" AS description,
               d."_start_date" AS start_date, d."_stop_date" AS stop_date
        FROM medications d JOIN _pid_map m ON d."PATIENT" = m.real_id
    """)
    con.execute("""
        CREATE OR REPLACE TABLE observation AS
        SELECT m.pid, o."CODE" AS loinc_code,
               try_cast(o."_converted_value" AS DOUBLE) AS value,
               o."_unit" AS unit, o."_obs_date" AS obs_date
        FROM observations o JOIN _pid_map m ON o."PATIENT" = m.real_id
    """)
    con.execute("DROP TABLE _pid_map")
    return {"patient": "patient", "condition": "condition",
            "medication": "medication", "observation": "observation"}

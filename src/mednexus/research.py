"""The fixed research question (manual §6.9)."""

from __future__ import annotations

from pathlib import Path

import duckdb

from mednexus.config import ADULT_AGE, DIAGNOSIS_CODE, HBA1C_CODE, HBA1C_THRESHOLD, METFORMIN

RESEARCH_DESCRIPTION = (
    "Adults (>=18 at first metformin) with diabetes 44054006 and HbA1c > 5.7 strictly after first metformin."
)


def research_count(db_path: Path | str) -> int:
    """Count distinct patients satisfying all five fixed research steps."""
    con = duckdb.connect(str(db_path), read_only=True)
    count = con.execute(
        """
        WITH diagnosed AS (
          SELECT DISTINCT pid FROM condition WHERE code = ?
        ),
        first_metformin AS (
          SELECT pid, min(start_date) AS first_start
          FROM medication WHERE ingredient = ?
          GROUP BY pid
        ),
        eligible AS (
          SELECT f.pid, f.first_start
          FROM first_metformin f
          JOIN diagnosed d ON f.pid = d.pid
          JOIN patient p ON p.pid = f.pid
          WHERE p.age_at_first_metformin >= ?
        )
        SELECT count(DISTINCT e.pid)
        FROM eligible e
        WHERE EXISTS (
          SELECT 1 FROM observation o
          WHERE o.pid = e.pid
            AND o.loinc_code = ?
            AND o.value > ?
            AND o.obs_date > e.first_start
        )
        """,
        [DIAGNOSIS_CODE, METFORMIN, ADULT_AGE, HBA1C_CODE, HBA1C_THRESHOLD],
    ).fetchone()[0]
    con.close()
    return int(count)

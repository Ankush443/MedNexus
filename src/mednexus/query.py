"""Fixed-filter count queries with small-count refusal and query logging."""

from __future__ import annotations

import csv
import json
from datetime import datetime, timezone
from pathlib import Path

import duckdb

from mednexus.config import METFORMIN, MIN_COUNT, SUPPRESSED_MESSAGE


def _log_query(out_dir: Path, filters: dict, result: str | int) -> None:
    """Append one identifier-free query record to query_log.csv."""
    out_dir.mkdir(parents=True, exist_ok=True)
    path = out_dir / "query_log.csv"
    new_file = not path.exists()
    with path.open("a", newline="", encoding="utf-8") as handle:
        writer = csv.writer(handle)
        if new_file:
            writer.writerow(("timestamp", "filters", "result"))
        writer.writerow((datetime.now(timezone.utc).isoformat(), json.dumps(filters, sort_keys=True), result))


def count_patients(
    db_path: Path | str,
    *,
    diagnosis: str | None = None,
    drug: str | None = None,
    lab: str | None = None,
    above: float | None = None,
    age_min: int | None = None,
    age_max: int | None = None,
    after_first_drug: bool = False,
    out_dir: Path | str | None = None,
    log: bool = True,
) -> int | str:
    """Count distinct patients matching fixed filters; refuse counts below MIN_COUNT."""
    if lab is not None and above is None:
        raise ValueError("lab filter requires --above VALUE")
    filters: dict = {}
    if diagnosis is not None:
        filters["diagnosis"] = diagnosis
    if drug is not None:
        filters["drug"] = drug
    if lab is not None:
        filters["lab"] = lab
        filters["above"] = above
    if age_min is not None:
        filters["age_min"] = age_min
    if age_max is not None:
        filters["age_max"] = age_max
    if after_first_drug:
        filters["after_first_drug"] = True

    clauses: list[str] = []
    params: list = []
    if diagnosis is not None:
        clauses.append("EXISTS (SELECT 1 FROM condition c WHERE c.pid = p.pid AND c.code = ?)")
        params.append(diagnosis)
    if drug is not None:
        clauses.append("EXISTS (SELECT 1 FROM medication m WHERE m.pid = p.pid AND m.ingredient = ?)")
        params.append(drug)
    if lab is not None:
        clauses.append(
            "EXISTS (SELECT 1 FROM observation o WHERE o.pid = p.pid AND o.loinc_code = ? AND o.value > ?)"
        )
        params.extend([lab, above])
    if age_min is not None:
        clauses.append("p.age_at_first_metformin >= ?")
        params.append(age_min)
    if age_max is not None:
        clauses.append("p.age_at_first_metformin <= ?")
        params.append(age_max)
    if after_first_drug:
        clauses.append(f"""
            EXISTS (
              SELECT 1 FROM observation o
              JOIN (SELECT pid, min(start_date) AS first_start FROM medication
                    WHERE ingredient = '{METFORMIN}' GROUP BY pid) f
                ON o.pid = f.pid
              WHERE o.pid = p.pid AND o.obs_date > f.first_start
            )
        """)
    where = (" WHERE " + " AND ".join(clauses)) if clauses else ""
    con = duckdb.connect(str(db_path), read_only=True)
    count = int(con.execute(f"SELECT count(DISTINCT p.pid) FROM patient p{where}", params).fetchone()[0])
    con.close()
    result: int | str = count if count >= MIN_COUNT else SUPPRESSED_MESSAGE
    if log:
        _log_query(Path(out_dir) if out_dir else Path(db_path).parent, filters,
                   "suppressed" if isinstance(result, str) else result)
    return result

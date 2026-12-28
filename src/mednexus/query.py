"""Fixed-filter count queries with small-count refusal, differencing check, and query logging."""

from __future__ import annotations

import csv
import json
from datetime import datetime, timezone
from pathlib import Path

import duckdb

from mednexus.config import METFORMIN, MIN_COUNT, SUPPRESSED_MESSAGE

DIFFERENCING_MESSAGE = "refused: differencing risk"
AUDIT_TABLE = "_query_counts"


def _log_query(out_dir: Path, filters: dict, decision: str) -> None:
    """Append one identifier-free query decision to query_log.csv."""
    out_dir.mkdir(parents=True, exist_ok=True)
    path = out_dir / "query_log.csv"
    new_file = not path.exists()
    with path.open("a", newline="", encoding="utf-8") as handle:
        writer = csv.writer(handle)
        if new_file:
            writer.writerow(("timestamp", "filters", "result"))
        writer.writerow((datetime.now(timezone.utc).isoformat(), json.dumps(filters, sort_keys=True), decision))


def _load_answered(con: duckdb.DuckDBPyConnection) -> list[tuple[dict, int]]:
    """Load exact counts of previously answered queries from the internal audit table."""
    exists = con.execute(
        "SELECT count(*) FROM information_schema.tables WHERE table_name = ?", [AUDIT_TABLE]
    ).fetchone()[0]
    if not exists:
        return []
    rows = con.execute(f'SELECT filters, count FROM "{AUDIT_TABLE}"').fetchall()
    return [(json.loads(filters), int(count)) for filters, count in rows]


def _has_differencing_risk(
    answered: list[tuple[dict, int]], filters: dict, count: int
) -> bool:
    """Return True if an answered query differs by one filter key and 1..9 patients."""
    q_keys = set(filters)
    for prev_filters, prev_count in answered:
        p_keys = set(prev_filters)
        if len(p_keys ^ q_keys) != 1:
            continue
        # One filter key added or removed; all shared keys must have identical values.
        if any(prev_filters[k] != filters[k] for k in p_keys & q_keys):
            continue
        diff = abs(prev_count - count)
        if 1 <= diff <= 9:
            return True
    return False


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
    round_5: bool = False,
) -> int | str:
    """Count distinct patients; refuse small counts and one-filter differencing risk."""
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
    con = duckdb.connect(str(db_path))
    try:
        answered = _load_answered(con)
        count = int(con.execute(f"SELECT count(DISTINCT p.pid) FROM patient p{where}", params).fetchone()[0])
        # Existing small-count rule is applied first.
        if count < MIN_COUNT:
            result: int | str = SUPPRESSED_MESSAGE
            decision = "suppressed"
        elif _has_differencing_risk(answered, filters, count):
            result = DIFFERENCING_MESSAGE
            decision = "refused"
        else:
            # Exact counts stay in the internal audit table for differencing only.
            result = ((count + 2) // 5) * 5 if round_5 else count
            decision = "answered"
            con.execute(f'CREATE TABLE IF NOT EXISTS "{AUDIT_TABLE}" (filters VARCHAR, count INTEGER)')
            con.execute(
                f'INSERT INTO "{AUDIT_TABLE}" VALUES (?, ?)',
                [json.dumps(filters, sort_keys=True), count],
            )
    finally:
        con.close()
    if log:
        _log_query(Path(out_dir) if out_dir else Path(db_path).parent, filters, decision)
    return result

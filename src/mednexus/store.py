"""Writes the clean DuckDB file atomically via a temporary file."""

from __future__ import annotations

import os
from pathlib import Path

import duckdb

FINAL_TABLES = ("patient", "condition", "medication", "observation")


def write_store(con: duckdb.DuckDBPyConnection, out_path: Path | str) -> Path:
    """Write clean tables to a temporary DuckDB file, then rename into place."""
    target = Path(out_path)
    target.parent.mkdir(parents=True, exist_ok=True)
    tmp = target.with_name("." + target.stem + ".tmp" + target.suffix)
    if tmp.exists():
        tmp.unlink()
    try:
        con.execute(f"ATTACH '{tmp.as_posix()}' AS _clean_out")
        for table in FINAL_TABLES:
            con.execute(f"CREATE TABLE _clean_out.{table} AS SELECT * FROM {table}")
        con.execute("DETACH _clean_out")
        os.replace(tmp, target)
    except Exception:
        if tmp.exists():
            tmp.unlink()
        raise
    return target

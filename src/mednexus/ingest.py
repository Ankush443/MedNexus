"""Loads the four CSVs as raw text with row numbers using DuckDB."""

from __future__ import annotations

from pathlib import Path

import duckdb

from mednexus.config import EXPECTED_FILES, EXPECTED_HEADERS, InputError


def check_files(data_dir: Path | str) -> Path:
    """Check that the four expected CSV files exist in the given folder."""
    folder = Path(data_dir)
    if not folder.is_dir():
        raise InputError(f"data folder not found: {folder}")
    missing = [name for name in EXPECTED_FILES if not (folder / name).is_file()]
    if missing:
        raise InputError(f"missing expected file(s): {', '.join(missing)}")
    return folder


def table_name(filename: str) -> str:
    """Return the DuckDB table name for a CSV file name."""
    return filename.removesuffix(".csv")


def load_table(con: duckdb.DuckDBPyConnection, data_dir: Path, filename: str) -> str:
    """Read one CSV as all_varchar with a 1-based data row number; verify its header."""
    path = data_dir / filename
    con.execute(
        f"CREATE OR REPLACE TABLE \"{table_name(filename)}\" AS "
        f"SELECT *, row_number() OVER () AS _row "
        f"FROM read_csv('{path.as_posix()}', all_varchar=true, header=true)"
    )
    actual = tuple(
        row[0] for row in con.execute(f'DESCRIBE "{table_name(filename)}"').fetchall()
        if row[0] != "_row"
    )
    expected = EXPECTED_HEADERS[filename]
    if actual != expected:
        raise InputError(f"header mismatch in {filename}: expected {expected}, got {actual}")
    return table_name(filename)


def load_all(con: duckdb.DuckDBPyConnection, data_dir: Path | str) -> dict[str, str]:
    """Load all four CSVs into DuckDB tables and return file name -> table name."""
    folder = check_files(data_dir)
    return {name: load_table(con, folder, name) for name in EXPECTED_FILES}

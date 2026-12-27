"""Tests for ingest."""

from __future__ import annotations

import duckdb
import pytest

from mednexus.config import InputError
from mednexus.ingest import load_all
from fixtures import write_fixture


def test_load_all_reads_headers_and_row_numbers(tmp_path):
    folder = write_fixture(tmp_path / "data")
    con = duckdb.connect()
    tables = load_all(con, folder)
    assert set(tables) == {"patients.csv", "conditions.csv", "medications.csv", "observations.csv"}
    assert con.execute("SELECT count(*), min(_row), max(_row) FROM patients").fetchone() == (12, 1, 12)
    assert con.execute("SELECT count(*) FROM observations").fetchone()[0] == 12
    assert con.execute("DESCRIBE patients").fetchall()[0][0] == "Id"


def test_missing_file_raises_input_error(tmp_path):
    folder = write_fixture(tmp_path / "data")
    (folder / "medications.csv").unlink()
    with pytest.raises(InputError, match="medications.csv"):
        load_all(duckdb.connect(), folder)


def test_header_mismatch_raises_input_error(tmp_path):
    folder = write_fixture(tmp_path / "data")
    path = folder / "conditions.csv"
    path.write_text(path.read_text(encoding="utf-8").replace("START,STOP", "START,END", 1), encoding="utf-8")
    with pytest.raises(InputError, match="header mismatch"):
        load_all(duckdb.connect(), folder)

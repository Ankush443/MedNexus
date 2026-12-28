"""Tests for fixed-filter query and small-count refusal."""

from __future__ import annotations

import csv
from pathlib import Path

import duckdb

from mednexus.cli import main as cli_main
from mednexus.config import DIAGNOSIS_CODE, HBA1C_CODE, SUPPRESSED_MESSAGE
from mednexus.deidentify import build_clean_tables
from mednexus.ingest import load_all
from mednexus.normalize import normalize
from mednexus.query import count_patients
from fixtures import observation_rows, write_fixture

FAKE_KEY = b"fixture-only-key-not-a-secret"


def _store(tmp_path: Path, observations=None) -> Path:
    folder = write_fixture(tmp_path / "data", observations=observations)
    con = duckdb.connect()
    tables = normalize(con, load_all(con, folder)).tables
    build_clean_tables(con, tables, FAKE_KEY)
    con.execute("ATTACH '" + (tmp_path / "mednexus.duckdb").as_posix() + "' AS out")
    for t in ("patient", "condition", "medication", "observation"):
        con.execute(f"CREATE TABLE out.{t} AS SELECT * FROM {t}")
    con.execute("DETACH out")
    con.close()
    return tmp_path / "mednexus.duckdb"


def test_fixed_filters_return_count(tmp_path):
    db = _store(tmp_path)
    assert count_patients(db, diagnosis=DIAGNOSIS_CODE, log=False) == 12
    assert count_patients(db, diagnosis=DIAGNOSIS_CODE, drug="metformin",
                          lab=HBA1C_CODE, above=5.7, age_min=18,
                          after_first_drug=True, log=False) == 12
    assert count_patients(db, diagnosis="0000000", log=False) == SUPPRESSED_MESSAGE


def test_small_count_is_suppressed_and_logged(tmp_path):
    obs = observation_rows(12)
    obs[0][5] = "9.9"
    db = _store(tmp_path, observations=obs)
    assert count_patients(db, diagnosis=DIAGNOSIS_CODE, lab=HBA1C_CODE, above=9.0) == SUPPRESSED_MESSAGE
    with (tmp_path / "query_log.csv").open(encoding="utf-8") as handle:
        rows = list(csv.DictReader(handle))
    assert len(rows) == 1
    assert rows[0]["result"] == "suppressed"
    assert "diagnosis" in rows[0]["filters"] and "above" in rows[0]["filters"]


def test_round_5_option_rounds_published_count_only(tmp_path, monkeypatch, capsys):
    db = _store(tmp_path)
    monkeypatch.chdir(tmp_path)
    assert cli_main(["query", "--diagnosis", DIAGNOSIS_CODE]) == 0
    assert capsys.readouterr().out.strip() == "12"
    assert cli_main(["query", "--diagnosis", DIAGNOSIS_CODE, "--round-5"]) == 0
    assert capsys.readouterr().out.strip() == "10"
    with (tmp_path / "query_log.csv").open(encoding="utf-8") as handle:
        assert [row["result"] for row in csv.DictReader(handle)] == ["answered", "answered"]

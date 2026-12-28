"""Bad-input tests: each shows the pipeline's response in the ledger or a refused query."""

from __future__ import annotations

import csv
from pathlib import Path

import duckdb
import pytest

from mednexus.cli import main as cli_main
from mednexus.config import DIAGNOSIS_CODE, HBA1C_CODE, SUPPRESSED_MESSAGE
from mednexus.deidentify import build_clean_tables
from mednexus.ingest import load_all
from mednexus.ledger import write_ledger
from mednexus.normalize import normalize
from mednexus.query import count_patients
from mednexus.store import write_store
from fixtures import condition_rows, medication_rows, observation_rows, write_fixture

FAKE_KEY = b"fixture-only-key-not-a-secret"


def _pipeline(data_dir: Path, out_dir: Path):
    """Run the full pipeline (except key generation) on a fixture folder."""
    con = duckdb.connect()
    try:
        result = normalize(con, load_all(con, data_dir))
        build_clean_tables(con, result.tables, FAKE_KEY)
        write_store(con, out_dir / "mednexus.duckdb")
        write_ledger(out_dir, result.ledger, result.counts)
        return result
    finally:
        con.close()


def _ledger_rules(out_dir: Path) -> list[str]:
    with (out_dir / "ledger.csv").open(encoding="utf-8") as handle:
        return [row["rule"] for row in csv.DictReader(handle)]


def test_hba1c_wrong_unit(tmp_path):
    obs = observation_rows(12)
    obs[0][5], obs[0][6] = "50", "mmol/mol"
    obs[1][6] = "mg/dL"
    data_dir = write_fixture(tmp_path / "data", observations=obs)
    out_dir = tmp_path / "out"
    result = _pipeline(data_dir, out_dir)
    assert result.counts["UNIT_CONVERTED"] == 1
    rules = _ledger_rules(out_dir)
    assert "UNIT_CONVERTED" in rules and "UNIT_UNKNOWN" in rules
    con = duckdb.connect(str(out_dir / "mednexus.duckdb"), read_only=True)
    value, unit = con.execute(
        "SELECT value, unit FROM observation WHERE obs_date = '2021-06-01' AND value > 6.7 AND value < 6.8"
    ).fetchone()
    con.close()
    assert unit == "%" and value == pytest.approx(0.09148 * 50 + 2.152, rel=1e-6)


def test_impossible_date(tmp_path):
    conds = condition_rows(12)
    conds[0][0] = "2026-02-30"
    data_dir = write_fixture(tmp_path / "data", conditions=conds)
    out_dir = tmp_path / "out"
    result = _pipeline(data_dir, out_dir)
    assert "DATE_IMPOSSIBLE" in _ledger_rules(out_dir)
    assert result.counts["DATE_IMPOSSIBLE"] == 1


def test_stop_before_start(tmp_path):
    conds = condition_rows(12)
    conds[0][1] = "2019-12-31"  # STOP earlier than START 2020-01-01
    data_dir = write_fixture(tmp_path / "data", conditions=conds)
    out_dir = tmp_path / "out"
    result = _pipeline(data_dir, out_dir)
    assert result.counts["DATE_ORDER"] == 1
    with (out_dir / "ledger.csv").open(encoding="utf-8") as handle:
        rows = list(csv.DictReader(handle))
    assert any(r["rule"] == "DATE_ORDER" and r["file"] == "conditions.csv" for r in rows)
    con = duckdb.connect(str(out_dir / "mednexus.duckdb"), read_only=True)
    bad_row_count = con.execute(
        "SELECT count(*) FROM condition WHERE start_date = '2020-01-01' "
        "AND stop_date = '2019-12-31'"
    ).fetchone()[0]
    kept_count = con.execute("SELECT count(*) FROM condition").fetchone()[0]
    con.close()
    assert bad_row_count == 0
    assert kept_count == 11


def test_unknown_patient(tmp_path):
    meds = medication_rows(12)
    meds[0][2] = "FID999"
    data_dir = write_fixture(tmp_path / "data", medications=meds)
    out_dir = tmp_path / "out"
    result = _pipeline(data_dir, out_dir)
    assert "ORPHAN_PATIENT" in _ledger_rules(out_dir)
    assert result.counts["ORPHAN_PATIENT"] == 1


def test_query_aimed_at_one_person(tmp_path, monkeypatch):
    obs = observation_rows(12)
    obs[0][5] = "9.9"
    data_dir = write_fixture(tmp_path / "data", observations=obs)
    out_dir = tmp_path / "out"
    _pipeline(data_dir, out_dir)
    result = count_patients(out_dir / "mednexus.duckdb", diagnosis=DIAGNOSIS_CODE,
                            lab=HBA1C_CODE, above=9.0)
    assert result == SUPPRESSED_MESSAGE
    monkeypatch.chdir(out_dir)
    assert cli_main(["query", "--diagnosis", DIAGNOSIS_CODE, "--lab", HBA1C_CODE,
                     "--above", "9.0"]) == 2

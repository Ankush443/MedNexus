"""Tests for normalize."""

from __future__ import annotations

import duckdb
import pytest

from mednexus.ingest import load_all
from mednexus.normalize import normalize
from fixtures import condition_rows, medication_rows, observation_rows, patient_rows, write_fixture


def _run(folder):
    con = duckdb.connect()
    tables = load_all(con, folder)
    return con, normalize(con, tables)


def test_order_and_counts_on_clean_fixture(tmp_path):
    folder = write_fixture(tmp_path / "d")
    con, result = _run(folder)
    ages = [r[0] for r in con.execute("SELECT _age_at_first_metformin FROM patients ORDER BY _row").fetchall()]
    assert len(ages) == 12 and all(a is not None and a >= 18 for a in ages)
    assert result.counts["INGREDIENT_METFORMIN"] == 12
    assert con.execute("SELECT count(*) FROM medications WHERE ingredient = 'metformin'").fetchone()[0] == 12
    assert con.execute("SELECT DISTINCT _start_date FROM medications").fetchall() == [("2021-01-01",)]
    assert con.execute("SELECT DISTINCT _obs_date FROM observations").fetchall() == [("2021-06-01",)]
    assert not any(r.rule in ("REQUIRED_BLANK", "ORPHAN_PATIENT", "UNIT_UNKNOWN") for r in result.ledger)


def test_converts_mmol_per_l_and_logs(tmp_path):
    obs = observation_rows(2)
    obs[0][5] = "50"
    obs[0][6] = "mmol/mol"
    folder = write_fixture(tmp_path / "d", observations=obs)
    con, result = _run(folder)
    assert result.counts["UNIT_CONVERTED"] == 1
    assert [r.rule for r in result.ledger] == ["UNIT_CONVERTED"]
    value, unit = con.execute(
        "SELECT try_cast(_converted_value AS DOUBLE), _unit FROM observations WHERE _row = 1"
    ).fetchone()
    assert value == pytest.approx(0.09148 * 50 + 2.152, rel=1e-6)
    assert unit == "%"


def test_rejects_bad_rows_in_order_and_keeps_row_numbers(tmp_path):
    patients = patient_rows(2) + [patient_rows(2)[0]]
    conds = condition_rows(2) + [condition_rows(2)[0]]
    meds = medication_rows(2)
    meds[0][2] = "FID999"  # orphan
    obs = observation_rows(2)
    obs[0][0] = "2026-02-30T00:00:00Z"  # impossible date
    folder = write_fixture(tmp_path / "d", patients=patients, conditions=conds,
                           medications=meds, observations=obs)
    con, result = _run(folder)
    assert result.counts["DUPLICATE_PATIENT"] == 1
    assert result.counts["DUPLICATE_EXACT"] == 1
    assert result.counts["ORPHAN_PATIENT"] == 1
    assert result.counts["DATE_IMPOSSIBLE"] == 1
    assert con.execute("SELECT count(*) FROM patients").fetchone()[0] == 2
    assert con.execute("SELECT count(*) FROM medications").fetchone()[0] == 1
    assert con.execute("SELECT _row FROM medications").fetchall() == [(2,)]
    assert con.execute("SELECT _row FROM observations").fetchall() == [(2,)]


def test_blank_birthdate_gives_null_age(tmp_path):
    patients = patient_rows(2)
    patients[0][1] = ""
    folder = write_fixture(tmp_path / "d", patients=patients)
    con, result = _run(folder)
    ages = dict(con.execute("SELECT _row, _age_at_first_metformin FROM patients").fetchall())
    assert ages[1] is None and ages[2] is not None

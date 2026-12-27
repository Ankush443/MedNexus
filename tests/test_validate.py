"""Tests for validate rules."""

from __future__ import annotations

import duckdb

from mednexus.ingest import load_all
from mednexus.validate import (
    check_date_format,
    check_date_impossible,
    check_date_order,
    check_duplicate_conflict,
    check_duplicate_exact,
    check_duplicate_patient,
    check_orphan_patient,
    check_required_blanks,
    check_units_and_values,
)
from fixtures import condition_rows, medication_rows, observation_rows, patient_rows, write_fixture


def _load(folder):
    con = duckdb.connect()
    tables = load_all(con, folder)
    return con, tables


def _rows(rejections, rule):
    return [(r.file, r.row) for r in rejections if r.rule == rule]


def test_required_blanks_reports_row_without_identifier(tmp_path):
    patients = patient_rows(2)
    patients[1][0] = ""
    obs = observation_rows(2)
    obs[1][5] = ""
    folder = write_fixture(tmp_path / "d", patients=patients, observations=obs)
    con, tables = _load(folder)
    found = check_required_blanks(con, tables)
    assert _rows(found, "REQUIRED_BLANK") == [("patients.csv", 2), ("observations.csv", 2)]
    assert all("FID" not in r.reason for r in found)


def test_date_format_and_impossible_dates(tmp_path):
    conds = condition_rows(2)
    conds[0][0] = "01/01/2020"
    conds[1][0] = "2026-02-30"
    folder = write_fixture(tmp_path / "d", conditions=conds)
    con, tables = _load(folder)
    assert _rows(check_date_format(con, tables), "DATE_FORMAT") == [("conditions.csv", 1)]
    assert _rows(check_date_impossible(con, tables), "DATE_IMPOSSIBLE") == [("conditions.csv", 2)]


def test_date_order(tmp_path):
    meds = medication_rows(2)
    meds[0][1] = "2020-12-31T00:00:00Z"
    folder = write_fixture(tmp_path / "d", medications=meds)
    con, tables = _load(folder)
    assert _rows(check_date_order(con, tables), "DATE_ORDER") == [("medications.csv", 1)]


def test_duplicate_exact_and_patient(tmp_path):
    patients = patient_rows(2) + [patient_rows(2)[0]]
    conds = condition_rows(2) + [condition_rows(2)[0]]
    folder = write_fixture(tmp_path / "d", patients=patients, conditions=conds)
    con, tables = _load(folder)
    assert _rows(check_duplicate_patient(con, tables), "DUPLICATE_PATIENT") == [("patients.csv", 3)]
    assert _rows(check_duplicate_exact(con, tables), "DUPLICATE_EXACT") == [
        ("patients.csv", 3), ("conditions.csv", 3)
    ]


def test_duplicate_conflict_retained_and_flagged(tmp_path):
    obs = observation_rows(2)
    conflict = list(obs[0])
    conflict[5] = "8.1"
    obs.append(conflict)
    folder = write_fixture(tmp_path / "d", observations=obs)
    con, tables = _load(folder)
    assert _rows(check_duplicate_conflict(con, tables), "DUPLICATE_CONFLICT") == [
        ("observations.csv", 1), ("observations.csv", 3)
    ]


def test_orphan_patient(tmp_path):
    meds = medication_rows(2)
    meds[1][2] = "FID999"
    folder = write_fixture(tmp_path / "d", medications=meds)
    con, tables = _load(folder)
    assert _rows(check_orphan_patient(con, tables), "ORPHAN_PATIENT") == [("medications.csv", 2)]


def test_units_values_and_conversion(tmp_path):
    obs = observation_rows(4)
    obs[0][6] = "mmol/mol"
    obs[0][5] = "50"
    obs[1][6] = "mg/dL"
    obs[2][5] = "not-a-number"
    obs[3][5] = "-1"
    folder = write_fixture(tmp_path / "d", observations=obs)
    con, tables = _load(folder)
    rejects, conversions = check_units_and_values(con, tables)
    assert _rows(rejects, "UNIT_UNKNOWN") == [("observations.csv", 2)]
    assert _rows(rejects, "VALUE_NOT_NUMERIC") == [("observations.csv", 3)]
    assert _rows(rejects, "VALUE_RANGE") == [("observations.csv", 4)]
    assert _rows(conversions, "UNIT_CONVERTED") == [("observations.csv", 1)]

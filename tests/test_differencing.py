"""Tests for the one-filter differencing check on answered queries."""

from __future__ import annotations

import csv
from pathlib import Path

import duckdb
import pytest

from mednexus.config import DIAGNOSIS_CODE, HBA1C_CODE, SUPPRESSED_MESSAGE
from mednexus.deidentify import build_clean_tables
from mednexus.ingest import load_all
from mednexus.normalize import normalize
from mednexus.query import DIFFERENCING_MESSAGE, count_patients
from fixtures import (
    FAKE_IDS, condition_rows, medication_rows, observation_rows,
    patient_rows, write_fixture,
)

FAKE_KEY = b"fixture-only-key-not-a-secret"


def _fake_id(i: int) -> str:
    return FAKE_IDS[i - 1] if i <= len(FAKE_IDS) else f"DFID{i:03d}"


def _expand(base_rows: list[list[str]], count: int, replace) -> list[list[str]]:
    """Expand fixture row templates to count invented fake rows."""
    return [replace(list(base_rows[(i - 1) % len(base_rows)]), i) for i in range(1, count + 1)]


def _store(
    tmp_path: Path,
    *,
    n_patients: int = 24,
    n_diagnosis: int = 20,
    n_meds: int = 20,
    n_obs: int = 20,
) -> Path:
    """Build a fixture store where each event file covers the first n rows of fake patients."""
    base_patient = patient_rows(12)[0]

    def patient(r: list[str], i: int) -> list[str]:
        r[0] = _fake_id(i)
        r[1] = f"19{50 + (i % 20):02d}-0{1 + (i % 9)}-1{i % 9}"
        r[3] = f"000-00-{i:04d}"
        r[4] = f"DFDRV{i:05d}"
        r[5] = f"DFPASS{i:04d}"
        r[7] = f"DiffFakeFirst{i}"
        r[8] = f"DiffFakeLast{i}"
        r[16] = f"{i} DiffFake Street"
        return r

    def event(col: int):
        def replace(r: list[str], i: int) -> list[str]:
            r[col] = _fake_id(i)
            return r
        return replace

    data_dir = write_fixture(
        tmp_path / "data",
        patients=_expand([base_patient], n_patients, patient),
        conditions=_expand(condition_rows(12), n_diagnosis, event(2)),
        medications=_expand(medication_rows(12), n_meds, event(2)),
        observations=_expand(observation_rows(12), n_obs, event(1)),
    )
    con = duckdb.connect()
    try:
        tables = normalize(con, load_all(con, data_dir)).tables
        build_clean_tables(con, tables, FAKE_KEY)
        con.execute("ATTACH '" + (tmp_path / "mednexus.duckdb").as_posix() + "' AS out")
        for t in ("patient", "condition", "medication", "observation"):
            con.execute(f"CREATE TABLE out.{t} AS SELECT * FROM {t}")
        con.execute("DETACH out")
    finally:
        con.close()
    return tmp_path / "mednexus.duckdb"


def _log_decisions(db: Path) -> list[str]:
    with (db.parent / "query_log.csv").open(encoding="utf-8") as handle:
        return [row["result"] for row in csv.DictReader(handle)]


@pytest.mark.parametrize("difference", [1, 5, 9])
def test_one_filter_difference_of_one_to_nine_is_refused(tmp_path, difference):
    db = _store(tmp_path, n_diagnosis=20, n_meds=20 - difference, n_obs=20)
    assert count_patients(db, diagnosis=DIAGNOSIS_CODE) == 20
    assert count_patients(db, diagnosis=DIAGNOSIS_CODE, drug="metformin") == DIFFERENCING_MESSAGE
    assert _log_decisions(db) == ["answered", "refused"]


def test_difference_of_zero_is_answered(tmp_path):
    db = _store(tmp_path, n_diagnosis=20, n_meds=20, n_obs=20)
    assert count_patients(db, diagnosis=DIAGNOSIS_CODE) == 20
    # A difference of 0 reveals 0 people: no individual can be isolated by subtraction,
    # so the 1..9 differencing condition does not apply.
    assert count_patients(db, diagnosis=DIAGNOSIS_CODE, drug="metformin") == 20
    assert _log_decisions(db) == ["answered", "answered"]


def test_difference_of_ten_or_more_is_answered(tmp_path):
    db = _store(tmp_path, n_diagnosis=24, n_meds=10, n_obs=24)
    assert count_patients(db, diagnosis=DIAGNOSIS_CODE) == 24
    assert count_patients(db, diagnosis=DIAGNOSIS_CODE, drug="metformin") == 10
    assert _log_decisions(db) == ["answered", "answered"]


def test_unrelated_filter_keys_are_answered(tmp_path):
    db = _store(tmp_path, n_diagnosis=20, n_meds=20, n_obs=20)
    assert count_patients(db, diagnosis=DIAGNOSIS_CODE) == 20
    assert count_patients(db, drug="metformin") == 20
    assert count_patients(db, lab=HBA1C_CODE, above=5.7) == 20
    assert _log_decisions(db) == ["answered", "answered", "answered"]


def test_refused_query_is_not_used_as_a_base(tmp_path):
    db = _store(tmp_path, n_diagnosis=20, n_meds=19, n_obs=18)
    assert count_patients(db, diagnosis=DIAGNOSIS_CODE) == 20
    # Q differs from P by one key and one person, so Q is refused.
    assert count_patients(db, diagnosis=DIAGNOSIS_CODE, drug="metformin") == DIFFERENCING_MESSAGE
    # R differs from P by two keys, and from Q by one key and one person; because Q was
    # refused (never added to the answered record), R must not be refused.
    result = count_patients(
        db, diagnosis=DIAGNOSIS_CODE, drug="metformin", lab=HBA1C_CODE, above=5.7
    )
    assert result == 18
    assert _log_decisions(db) == ["answered", "refused", "answered"]


def test_round_5_does_not_change_differencing_check(tmp_path):
    db = _store(tmp_path, n_diagnosis=20, n_meds=19, n_obs=20)
    assert count_patients(db, diagnosis=DIAGNOSIS_CODE) == 20
    # The second exact count is 19 (rounds to 20), but differencing still sees 19.
    assert count_patients(db, diagnosis=DIAGNOSIS_CODE, drug="metformin", round_5=True) == DIFFERENCING_MESSAGE
    assert _log_decisions(db) == ["answered", "refused"]


def test_small_count_rule_is_applied_before_differencing(tmp_path):
    db = _store(tmp_path, n_diagnosis=20, n_meds=9, n_obs=20)
    assert count_patients(db, diagnosis=DIAGNOSIS_CODE) == 20
    assert count_patients(db, diagnosis=DIAGNOSIS_CODE, drug="metformin") == SUPPRESSED_MESSAGE
    assert _log_decisions(db) == ["answered", "suppressed"]

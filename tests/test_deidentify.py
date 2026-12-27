"""Tests for deidentify."""

from __future__ import annotations

import duckdb
import pytest

from mednexus.config import PrivacyError
from mednexus.deidentify import build_clean_tables, make_pid, verify_no_collisions
from mednexus.ingest import load_all
from mednexus.normalize import normalize
from fixtures import FAKE_ADDRESSES, FAKE_BIRTHDATES, FAKE_DRIVERS, FAKE_IDS, FAKE_NAMES, FAKE_PASSPORTS, FAKE_SSNS, write_fixture

FAKE_KEY = b"fixture-only-key-not-a-secret"


def test_make_pid_is_deterministic_keyed_and_16_hex():
    pid = make_pid(FAKE_IDS[0], FAKE_KEY)
    assert pid.startswith("P_") and len(pid) == 2 + 16
    assert pid == make_pid(FAKE_IDS[0], FAKE_KEY)
    assert pid != make_pid(FAKE_IDS[0], b"different-key")
    assert pid != make_pid(FAKE_IDS[1], FAKE_KEY)


def test_collision_check_fails_on_duplicate_pids():
    assert verify_no_collisions(["a", "b"], ["x", "y"]) == 2
    with pytest.raises(PrivacyError):
        verify_no_collisions(["a", "b"], ["x", "x"])


def test_clean_tables_drop_all_identifiers(tmp_path):
    folder = write_fixture(tmp_path / "d")
    con = duckdb.connect()
    tables = normalize(con, load_all(con, folder)).tables
    final = build_clean_tables(con, tables, FAKE_KEY)
    assert set(final) == {"patient", "condition", "medication", "observation"}
    expected = {
        "patient": ["pid", "age_at_first_metformin"],
        "condition": ["pid", "code", "description", "start_date", "stop_date"],
        "medication": ["pid", "rxnorm_code", "ingredient", "description", "start_date", "stop_date"],
        "observation": ["pid", "loinc_code", "value", "unit", "obs_date"],
    }
    for table, cols in expected.items():
        assert [r[0] for r in con.execute(f"DESCRIBE {table}").fetchall()] == cols
        assert con.execute(f"SELECT count(*) FROM {table}").fetchone()[0] == 12
    blob = " ".join(
        str(row) for table in final for row in con.execute(f"SELECT * FROM {table}").fetchall()
    )
    identifiers = FAKE_IDS + FAKE_NAMES + FAKE_ADDRESSES + FAKE_SSNS + FAKE_DRIVERS + FAKE_PASSPORTS + FAKE_BIRTHDATES
    assert not any(value in blob for value in identifiers)

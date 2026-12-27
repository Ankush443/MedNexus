"""Privacy scan of every output after mednexus run on a fixture folder."""

from __future__ import annotations

import subprocess
import sys
from pathlib import Path

import duckdb

from mednexus.config import DIAGNOSIS_CODE, HBA1C_CODE
from mednexus.query import count_patients
from mednexus.research import research_count
from fixtures import (
    FAKE_ADDRESSES, FAKE_BIRTHDATES, FAKE_DRIVERS, FAKE_IDS, FAKE_LAST,
    FAKE_NAMES, FAKE_PASSPORTS, FAKE_SSNS, write_fixture,
)

ROOT = Path(__file__).resolve().parents[1]


def test_privacy_scan_finds_no_fixture_identifiers(tmp_path):
    data_dir = write_fixture(tmp_path / "data")
    out_dir = tmp_path / "out"
    out_dir.mkdir()
    env_key = "fixture-scan-key-not-a-secret"
    completed = subprocess.run(
        [sys.executable, "-m", "mednexus", "run", str(data_dir), "--out", str(out_dir)],
        cwd=ROOT, env={"MEDNEXUS_KEY": env_key, "PATH": ""},
        capture_output=True, text=True, check=False,
    )
    assert completed.returncode == 0, completed.stderr
    console_output = completed.stdout + completed.stderr

    # Generate query_log.csv too, and capture console output from a research query.
    assert count_patients(out_dir / "mednexus.duckdb", diagnosis=DIAGNOSIS_CODE,
                          lab=HBA1C_CODE, above=5.7) >= 10
    research = subprocess.run(
        [sys.executable, "-m", "mednexus", "research"],
        cwd=out_dir, env={"PATH": ""}, capture_output=True, text=True, check=False,
    )
    assert research.returncode == 0, research.stderr
    console_output += research.stdout + research.stderr

    identifiers = (
        FAKE_IDS + FAKE_NAMES + FAKE_LAST + FAKE_ADDRESSES
        + FAKE_SSNS + FAKE_DRIVERS + FAKE_PASSPORTS + FAKE_BIRTHDATES
    )
    assert len(identifiers) > 0

    con = duckdb.connect(str(out_dir / "mednexus.duckdb"), read_only=True)
    table_text = []
    for (table,) in con.execute("SHOW TABLES").fetchall():
        cols = [r[0] for r in con.execute(f'DESCRIBE "{table}"').fetchall()]
        rows = con.execute(f'SELECT * FROM "{table}"').fetchall()
        table_text.append(" ".join(str(v) for row in rows for v in row))
        assert not any(ident in " ".join(cols) for ident in identifiers)
    con.close()

    file_text = [console_output, *table_text]
    for path in sorted(out_dir.iterdir()):
        if path.is_file():
            file_text.append(path.read_text(encoding="utf-8", errors="ignore"))
    blob = "\n".join(file_text)
    for ident in identifiers:
        assert ident not in blob, f"identifier leaked into output: {ident[:2]}"

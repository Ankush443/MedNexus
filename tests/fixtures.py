"""Builds tiny, entirely fake synthetic CSVs inside tests."""

from __future__ import annotations

import csv
from pathlib import Path

from mednexus.config import EXPECTED_HEADERS

# All values below are invented for tests and do not resemble real identifiers.
FAKE_IDS = [f"FID{i:03d}" for i in range(1, 13)]
FAKE_NAMES = [f"FakeFirst{i}" for i in range(1, 13)]
FAKE_LAST = [f"FakeLast{i}" for i in range(1, 13)]
FAKE_ADDRESSES = [f"{i} Fake Street" for i in range(1, 13)]
FAKE_SSNS = [f"000-00-{i:04d}" for i in range(1, 13)]
FAKE_DRIVERS = [f"FDRV{i:05d}" for i in range(1, 13)]
FAKE_PASSPORTS = [f"FPASS{i:04d}" for i in range(1, 13)]
FAKE_BIRTHDATES = [f"19{50 + (i % 20):02d}-0{1 + (i % 9)}-1{i % 9}" for i in range(1, 13)]
FAKE_METFORMIN_DESC = "Metformin hydrochloride 500 MG Oral Tablet"


def patient_rows(count: int = 12) -> list[list[str]]:
    """Return fake patient rows for the given number of people."""
    rows = []
    for i in range(count):
        rows.append([
            FAKE_IDS[i], FAKE_BIRTHDATES[i], "", FAKE_SSNS[i], FAKE_DRIVERS[i],
            FAKE_PASSPORTS[i], "Mr.", FAKE_NAMES[i], FAKE_LAST[i], "", "", "M",
            "FakeRace", "FakeEthnicity", "M", "FakeBirthplace", FAKE_ADDRESSES[i],
            "Fakecity", "FS", "Fakecounty", "00001", "0.0", "0.0", "100", "100",
        ])
    return rows


def condition_rows(count: int = 12) -> list[list[str]]:
    """Return fake diabetes condition rows."""
    return [["2020-01-01", "", FAKE_IDS[i], "FENC001", "44054006", "Diabetes"] for i in range(count)]


def medication_rows(count: int = 12) -> list[list[str]]:
    """Return fake metformin medication rows with timestamp START."""
    return [
        ["2021-01-01T00:00:00Z", "", FAKE_IDS[i], "FPAYER", "FENC002", "860975",
         FAKE_METFORMIN_DESC, "10", "0", "1", "10", "", ""]
        for i in range(count)
    ]


def observation_rows(count: int = 12) -> list[list[str]]:
    """Return fake numeric HbA1c observation rows with timestamp DATE."""
    return [
        ["2021-06-01T00:00:00Z", FAKE_IDS[i], "FENC003", "4548-4", "HbA1c",
         "7.2", "%", "numeric"]
        for i in range(count)
    ]


def write_fixture(
    data_dir: Path | str,
    patients: list[list[str]] | None = None,
    conditions: list[list[str]] | None = None,
    medications: list[list[str]] | None = None,
    observations: list[list[str]] | None = None,
) -> Path:
    """Write the four CSVs to data_dir, using tiny fake rows by default."""
    folder = Path(data_dir)
    folder.mkdir(parents=True, exist_ok=True)
    datasets = {
        "patients.csv": patient_rows() if patients is None else patients,
        "conditions.csv": condition_rows() if conditions is None else conditions,
        "medications.csv": medication_rows() if medications is None else medications,
        "observations.csv": observation_rows() if observations is None else observations,
    }
    for filename, rows in datasets.items():
        with (folder / filename).open("w", newline="", encoding="utf-8") as handle:
            writer = csv.writer(handle)
            writer.writerow(EXPECTED_HEADERS[filename])
            writer.writerows(rows)
    return folder

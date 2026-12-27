"""Reads environment variables, paths, thresholds, and expected CSV headers."""

from __future__ import annotations

import os
import secrets
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[2]

# Set from the command-line argument; there is deliberately no default data path.
DATA_DIR: Path | None = None

MIN_COUNT = 10
HBA1C_THRESHOLD = 5.7
ADULT_AGE = 18
DIAGNOSIS_CODE = "44054006"
HBA1C_CODE = "4548-4"
METFORMIN = "metformin"

SUPPRESSED_MESSAGE = "suppressed: fewer than 10"

EXPECTED_FILES = ("patients.csv", "conditions.csv", "medications.csv", "observations.csv")

# Exactly as written in docs/DATA_PROFILE.md.
EXPECTED_HEADERS: dict[str, tuple[str, ...]] = {
    "patients.csv": (
        "Id", "BIRTHDATE", "DEATHDATE", "SSN", "DRIVERS", "PASSPORT", "PREFIX",
        "FIRST", "LAST", "SUFFIX", "MAIDEN", "MARITAL", "RACE", "ETHNICITY",
        "GENDER", "BIRTHPLACE", "ADDRESS", "CITY", "STATE", "COUNTY", "ZIP",
        "LAT", "LON", "HEALTHCARE_EXPENSES", "HEALTHCARE_COVERAGE",
    ),
    "conditions.csv": ("START", "STOP", "PATIENT", "ENCOUNTER", "CODE", "DESCRIPTION"),
    "medications.csv": (
        "START", "STOP", "PATIENT", "PAYER", "ENCOUNTER", "CODE", "DESCRIPTION",
        "BASE_COST", "PAYER_COVERAGE", "DISPENSES", "TOTALCOST", "REASONCODE",
        "REASONDESCRIPTION",
    ),
    "observations.csv": (
        "DATE", "PATIENT", "ENCOUNTER", "CODE", "DESCRIPTION", "VALUE", "UNITS", "TYPE",
    ),
}


class InputError(Exception):
    """Bad input data, missing file, or header mismatch (exit code 1)."""


class PrivacyError(Exception):
    """Privacy refusal, e.g. pseudonym collision (exit code 2)."""


def get_key(project_root: Path | str = PROJECT_ROOT) -> bytes:
    """Return the HMAC key from MEDNEXUS_KEY or secret.key, creating it if absent."""
    env_key = os.environ.get("MEDNEXUS_KEY")
    if env_key:
        return env_key.encode("utf-8")
    secret_path = Path(project_root) / "secret.key"
    if secret_path.exists():
        key = secret_path.read_bytes()
        if key:
            return key
    key = secrets.token_bytes(32)
    secret_path.write_bytes(key)
    secret_path.chmod(0o600)
    print("Notice: created secret.key with a new random key (the key is not printed).")
    return key

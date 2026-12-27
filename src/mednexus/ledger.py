"""Rejection ledger (CSV with no identifiers) and rule/count summary."""

from __future__ import annotations

import csv
from collections import Counter
from pathlib import Path

from mednexus.validate import Rejection

LEDGER_COLUMNS = ("file", "row", "rule", "reason")


def write_ledger(
    out_dir: Path | str, entries: list[Rejection], counts: dict[str, int]
) -> tuple[Path, Path]:
    """Write ledger.csv and ledger_summary.csv; no identifiers in any column."""
    folder = Path(out_dir)
    folder.mkdir(parents=True, exist_ok=True)
    ledger_path = folder / "ledger.csv"
    with ledger_path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.writer(handle)
        writer.writerow(LEDGER_COLUMNS)
        for entry in sorted(entries, key=lambda e: (e.file, e.row, e.rule)):
            writer.writerow((entry.file, entry.row, entry.rule, entry.reason))
    summary_path = folder / "ledger_summary.csv"
    tally = Counter({rule: count for rule, count in counts.items() if count})
    with summary_path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.writer(handle)
        writer.writerow(("rule", "count"))
        for rule, count in sorted(tally.items()):
            writer.writerow((rule, count))
    return ledger_path, summary_path

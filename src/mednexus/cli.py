"""Argparse command-line interface: run, query, research, badinput."""

from __future__ import annotations

import argparse
import subprocess
import sys
from pathlib import Path

import duckdb

from mednexus import config
from mednexus.deidentify import build_clean_tables
from mednexus.ingest import load_all
from mednexus.ledger import write_ledger
from mednexus.normalize import normalize
from mednexus.query import count_patients
from mednexus.research import RESEARCH_DESCRIPTION, research_count
from mednexus.store import write_store


def cmd_run(args: argparse.Namespace) -> int:
    """Ingest, validate, normalize, de-identify, store, and write the ledger."""
    config.DATA_DIR = Path(args.data_folder)
    out_dir = Path(args.out) if args.out else Path.cwd()
    key = config.get_key()
    con = duckdb.connect()
    try:
        tables = load_all(con, config.DATA_DIR)
        result = normalize(con, tables)
        build_clean_tables(con, result.tables, key)
        store_path = write_store(con, out_dir / "mednexus.duckdb")
        ledger_path, summary_path = write_ledger(out_dir, result.ledger, result.counts)
    finally:
        con.close()
    print(f"Store: {store_path}")
    print(f"Ledger: {ledger_path}")
    print(f"Summary: {summary_path}")
    for rule, count in sorted(result.counts.items()):
        print(f"  {rule}: {count}")
    return 0


def cmd_query(args: argparse.Namespace) -> int:
    """Run one fixed-filter count query and print the count or suppression message."""
    result = count_patients(
        Path.cwd() / "mednexus.duckdb",
        diagnosis=args.diagnosis,
        drug=args.drug,
        lab=args.lab,
        above=args.above,
        age_min=args.age_min,
        age_max=args.age_max,
        round_5=args.round_5,
    )
    print(result)
    return 2 if isinstance(result, str) else 0


def cmd_research(args: argparse.Namespace) -> int:
    """Run the fixed research question and print the count with a one-line rule."""
    count = research_count(Path.cwd() / "mednexus.duckdb")
    print(RESEARCH_DESCRIPTION)
    print(count)
    return 0


def cmd_badinput(args: argparse.Namespace) -> int:
    """Run the bad-input tests on copies of small synthetic fixtures."""
    folder = Path(args.folder) / "badinput_runs"
    folder.mkdir(parents=True, exist_ok=True)
    tests_file = config.PROJECT_ROOT / "tests" / "test_bad_inputs.py"
    if not tests_file.is_file():
        print(f"bad-input tests not found: {tests_file}", file=sys.stderr)
        return 1
    completed = subprocess.run(
        [sys.executable, "-m", "pytest", "-v", "-s", str(tests_file), "--basetemp", str(folder)],
        check=False,
    )
    return completed.returncode


def build_parser() -> argparse.ArgumentParser:
    """Define the four commands and their fixed arguments."""
    parser = argparse.ArgumentParser(prog="mednexus", description="MedNexus clinical data pipeline")
    sub = parser.add_subparsers(dest="command", required=True)

    run = sub.add_parser("run", help="ingest, clean, de-identify, store, and write ledger")
    run.add_argument("data_folder", help="folder containing the four synthetic CSVs")
    run.add_argument("--out", help="output folder (default: current folder)")
    run.set_defaults(func=cmd_run)

    query = sub.add_parser("query", help="fixed-filter count query")
    query.add_argument("--diagnosis", required=True, help="condition SNOMED code")
    query.add_argument("--drug", help="medication ingredient")
    query.add_argument("--lab", help="observation LOINC code")
    query.add_argument("--above", type=float, help="lab value threshold (comparison >)")
    query.add_argument("--age-min", type=int, help="minimum age at first metformin")
    query.add_argument("--age-max", type=int, help="maximum age at first metformin")
    query.add_argument("--round-5", action="store_true", help="round answered counts to nearest 5")
    query.set_defaults(func=cmd_query)

    research = sub.add_parser("research", help="run the fixed research question")
    research.set_defaults(func=cmd_research)

    badinput = sub.add_parser("badinput", help="run bad-input tests on fixture copies")
    badinput.add_argument("folder", help="folder where fixture copies are placed")
    badinput.set_defaults(func=cmd_badinput)
    return parser


def main(argv: list[str] | None = None) -> int:
    """Parse arguments and dispatch; exit codes 0 success, 1 input error, 2 privacy refusal."""
    args = build_parser().parse_args(argv)
    try:
        return args.func(args)
    except (config.InputError, FileNotFoundError, ValueError) as exc:
        print(f"input error: {exc}", file=sys.stderr)
        return 1
    except config.PrivacyError as exc:
        print(f"privacy refusal: {exc}", file=sys.stderr)
        return 2

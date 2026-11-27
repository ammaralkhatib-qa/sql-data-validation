"""Command line runner: ``python -m nova_dq --mode clean|defects``.

Builds the dataset, runs every check, prints a summary and sample rows for each
failing check. Exit code 1 if any check fails, so it can gate a pipeline.
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

from .checks import run_all
from .generate_data import build_database


def main() -> int:
    parser = argparse.ArgumentParser(prog="nova_dq", description=__doc__)
    parser.add_argument("--mode", choices=["clean", "defects"], default="clean")
    parser.add_argument("--db", default=None, help="database file (default: build/<mode>.db)")
    parser.add_argument("--seed", type=int, default=42)
    args = parser.parse_args()

    db = Path(args.db or Path("build") / f"{args.mode}.db")
    build_database(db, args.mode, seed=args.seed)
    results = run_all(db)

    for r in results:
        print(f"{r.check.id}  {'PASS' if r.passed else 'FAIL'}  {r.count:>4} rows  {r.check.name}")
    failed = [r for r in results if not r.passed]
    print(f"\n{len(results) - len(failed)}/{len(results)} checks passed on the '{args.mode}' dataset ({db}).")
    for r in failed:
        print("\n" + r.describe_failure())
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())

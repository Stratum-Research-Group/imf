#!/usr/bin/env python3
"""
scripts/neutralize_lake_status.py

Rewrite the status column of the MegaGym telemetry Parquet lake from the retired
"SEALED_LOGGED" claim to the neutral EXPECTED_STATUS from scripts/lake_schema.py.

Why the value is LOGGED_UNVERIFIED: every row records that a block was logged, and nothing in
the repository shows that any block was sealed or verified. The word "sealed" is the part that
made totals treat the lake as certified work, so it goes; "logged" and "unverified" are what
the rows actually support.

Modes
  --dry-run   report what would change per file, write nothing (default when neither
              --dry-run nor --apply is given)
  --check     exit 1 if any file still carries a status other than the target
  --apply     rewrite the files in place, preserving the five-column schema and zstd compression

Nothing else in the row changes: block_id, step_count, thematic_focus and sha256_digest are
copied through untouched, so a digest that was derived from the block id and label stays valid.
"""

import argparse
import os
import sys

import pyarrow as pa
import pyarrow.parquet as pq

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from lake_schema import EXPECTED_SCHEMA, EXPECTED_STATUS, LEGACY_STATUS  # noqa: E402


def main() -> int:
    ap = argparse.ArgumentParser(description="Neutralise the parquet lake status column.")
    ap.add_argument("--lake-dir", default="dist/parquet_lake")
    ap.add_argument("--status", default=EXPECTED_STATUS, help=f"target status (default {EXPECTED_STATUS})")
    ap.add_argument("--dry-run", action="store_true", help="report only, change nothing")
    ap.add_argument("--check", action="store_true", help="exit 1 if any file is not already neutralised")
    ap.add_argument("--apply", action="store_true", help="rewrite the files in place")
    args = ap.parse_args()

    if args.status == LEGACY_STATUS:
        print(f"[-] Refusing to write the retired status {LEGACY_STATUS!r}.")
        return 2
    if args.check and args.apply:
        print("[-] --check and --apply are mutually exclusive.")
        return 2

    files = sorted(
        os.path.join(args.lake_dir, f)
        for f in os.listdir(args.lake_dir)
        if f.endswith(".parquet")
    ) if os.path.isdir(args.lake_dir) else []
    if not files:
        print(f"[-] No parquet files found in {args.lake_dir}")
        return 1

    mode = "check" if args.check else ("apply" if args.apply else "dry-run")
    print(f"[*] {len(files)} file(s) in {args.lake_dir}; mode={mode}; target status={args.status!r}")

    changed = 0
    already = 0
    problems = []
    for path in files:
        name = os.path.basename(path)
        table = pq.read_table(path)
        if table.column_names != EXPECTED_SCHEMA:
            problems.append((name, f"schema mismatch: {table.column_names}"))
            continue
        statuses = sorted(set(table["status"].to_pylist()))
        if statuses == [args.status]:
            already += 1
            print(f"    {name}: {table.num_rows} rows, status {args.status!r}, no change")
            continue
        if statuses != [LEGACY_STATUS]:
            problems.append((name, f"unexpected status set {statuses}"))
            continue
        changed += 1
        print(f"    {name}: {table.num_rows} rows, {LEGACY_STATUS!r} -> {args.status!r}")
        if args.apply:
            new_table = table.set_column(
                table.column_names.index("status"),
                "status",
                pa.array([args.status] * table.num_rows, type=table.schema.field("status").type),
            )
            pq.write_table(new_table, path, compression="zstd")

    print(f"[*] {changed} file(s) to change, {already} already neutralised, {len(problems)} problem(s)")
    for name, err in problems:
        print(f"    {name}: {err}")

    if problems:
        return 1
    if args.check and changed:
        print(f"[-] {changed} file(s) still carry {LEGACY_STATUS!r}. Run with --apply.")
        return 1
    if mode == "dry-run" and changed:
        print("[*] Dry run: nothing written. Re-run with --apply to rewrite these files.")
    return 0


if __name__ == "__main__":
    sys.exit(main())

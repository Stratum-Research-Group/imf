#!/usr/bin/env python3
"""
scripts/verify_parquet_lake_ci.py

CI verification for the MegaGym telemetry Parquet lake in dist/parquet_lake/.

The lake's real schema is block_id, step_count, thematic_focus, status, sha256_digest. It has
never carried statement, stmt_hash, axioms_count or certified columns, so this script checks
what the data can actually support:

Structural checks (a failure means the lake is malformed):
  1. Every file matches the canonical five-column schema.
  2. Every file holds ROWS_PER_FILE rows.
  3. Each file's block_id values are contiguous and equal the range in its own filename.
  4. No block_id appears in two files.
  5. Every file carries exactly one status value, and it is the neutral EXPECTED_STATUS.
  6. Every sha256_digest is 64 hex characters and no digest repeats across the lake.
  7. Digest derivation: a file whose rows match an in-tree formula must match it for every
     row in that file. A file matching no formula is reported as underivable, not as verified.

What this script does not and cannot check: whether a block was ever logged. The rows record
a claim of logging, not evidence of it, and nothing in the tree can confirm the claim.
"""

import argparse
import os
import re
import sys

import pyarrow.parquet as pq

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from lake_schema import (  # noqa: E402
    EXPECTED_SCHEMA,
    EXPECTED_STATUS,
    LEGACY_STATUS,
    ROWS_PER_FILE,
    digest_forms,
)

HEX64_RE = re.compile(r"^[0-9a-fA-F]{64}$")
NAME_RE = re.compile(r"blocks_(\d+)_(\d+)\.parquet$")


def run_lake_audit(lake_dir: str = "dist/parquet_lake") -> bool:
    print("=" * 80)
    print("  IMF TELEMETRY PARQUET LAKE CI VERIFICATION")
    print(f"  Lake directory: {lake_dir}")
    print("=" * 80)

    failures = []
    files = sorted(
        os.path.join(lake_dir, f) for f in os.listdir(lake_dir) if f.endswith(".parquet")
    ) if os.path.isdir(lake_dir) else []
    if not files:
        print(f"[-] No parquet files found in {lake_dir}")
        return False

    seen_blocks = {}
    seen_digests = {}
    total_rows = 0
    formula_files = {"repair_parquet_lake": 0, "scale_megagym": 0, "underivable": 0}
    underivable_rows = 0

    for path in files:
        name = os.path.basename(path)
        m = NAME_RE.match(name)
        if not m:
            failures.append((name, "filename does not encode a block range blocks_<start>_<end>.parquet"))
            continue
        start_b, end_b = int(m.group(1)), int(m.group(2))

        try:
            table = pq.read_table(path)
        except Exception as exc:  # unreadable file
            failures.append((name, f"unreadable: {exc}"))
            continue

        if table.column_names != EXPECTED_SCHEMA:
            failures.append((name, f"schema mismatch: {table.column_names}"))
            continue

        if table.num_rows != ROWS_PER_FILE:
            failures.append((name, f"row count {table.num_rows}, expected {ROWS_PER_FILE}"))

        statuses = set(table["status"].to_pylist())
        if statuses == {LEGACY_STATUS}:
            failures.append((name, f"carries the retired status {LEGACY_STATUS!r}; run scripts/neutralize_lake_status.py"))
        elif statuses != {EXPECTED_STATUS}:
            failures.append((name, f"status values {sorted(statuses)}, expected exactly {EXPECTED_STATUS!r}"))

        block_ids = table["block_id"].to_pylist()
        expected_ids = list(range(start_b, end_b + 1))
        if block_ids != expected_ids:
            failures.append((name, f"block_id {block_ids[:1]}..{block_ids[-1:]}, expected {start_b}..{end_b}"))

        for b in block_ids:
            if b in seen_blocks:
                failures.append((name, f"block_id {b} already present in {seen_blocks[b]}"))
            seen_blocks[b] = name

        digests = table["sha256_digest"].to_pylist()
        if not all(isinstance(d, str) and HEX64_RE.match(d) for d in digests):
            failures.append((name, "sha256_digest is not 64 hex characters in every row"))
        for d in digests:
            if d in seen_digests:
                failures.append((name, f"duplicate digest also in {seen_digests[d]}"))
            seen_digests[d] = name

        labels = table["thematic_focus"].to_pylist()
        matched = {"repair_parquet_lake": 0, "scale_megagym": 0}
        for b, lab, dg in zip(block_ids, labels, digests):
            for key, value in digest_forms(b, lab).items():
                if value == dg:
                    matched[key] += 1
        if matched["repair_parquet_lake"] == len(block_ids):
            formula_files["repair_parquet_lake"] += 1
        elif matched["scale_megagym"] == len(block_ids):
            formula_files["scale_megagym"] += 1
        elif sum(matched.values()) > 0:
            failures.append((name, f"digest formula matches only part of the file: {matched}"))
        else:
            formula_files["underivable"] += 1
            underivable_rows += len(block_ids)

        total_rows += table.num_rows

    print(f"[*] Files: {len(files)}  Rows: {total_rows}  Distinct block ids: {len(seen_blocks)}")
    print(f"[*] Digest derivation: repair_parquet_lake formula in {formula_files['repair_parquet_lake']} files, "
          f"scale_megagym formula in {formula_files['scale_megagym']} files, "
          f"underivable in {formula_files['underivable']} files ({underivable_rows} rows)")
    print("[*] Shape checks: schema, row count, contiguous block_id, single status, distinct digests.")

    if failures:
        print(f"[-] {len(failures)} problem(s):")
        for name, err in failures[:40]:
            print(f"    {name}: {err}")
        if len(failures) > 40:
            print(f"    ... and {len(failures) - 40} more")
        return False

    print(f"[+] Lake verified structurally: {len(files)} files, {total_rows} rows, status {EXPECTED_STATUS!r}.")
    if underivable_rows:
        print(f"[!] {underivable_rows} rows in {formula_files['underivable']} files carry digests no in-tree "
              f"formula reproduces; they are logged, not verified.")
    return True


def main() -> int:
    ap = argparse.ArgumentParser(description="Verify the MegaGym telemetry Parquet lake.")
    ap.add_argument("--lake-dir", default="dist/parquet_lake")
    args = ap.parse_args()
    return 0 if run_lake_audit(args.lake_dir) else 1


if __name__ == "__main__":
    sys.exit(main())

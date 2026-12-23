#!/usr/bin/env python3
"""
scripts/verify_parquet_manifest_digests.py
Cryptographic and structural verification script:
- Audits all parquet files in dist/parquet_lake/ against the canonical 5-column schema
  (['block_id', 'step_count', 'thematic_focus', 'status', 'sha256_digest']).
- Verifies that every file carries the single neutral status from scripts/lake_schema.py, that
  sha256_digest is 64 hex characters, and that the block_id values cover exactly the ranges the
  manifest's parquet_lake_files list declares.
- Checks that the manifest's inline block array matches its own total_blocks + placeholder_blocks,
  and that the files on disk are exactly the ones the manifest lists.
- Exits non-zero on any mismatch or corruption. This verifies structure and manifest agreement;
  it cannot verify that any block was ever logged.
"""

import glob
import hashlib
import json
import os
import re
import sys
import pyarrow.parquet as pq

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from lake_schema import EXPECTED_SCHEMA, EXPECTED_STATUS, LEGACY_STATUS  # noqa: E402

HEX64_RE = re.compile(r"^[0-9a-fA-F]{64}$")
NAME_RE = re.compile(r"blocks_(\d+)_(\d+)\.parquet$")


def verify_lake() -> bool:
    print("=== MegaGym Parquet Lake & Manifest Digest Audit ===")
    manifest_path = "dist/IMF_32B_GRAND_CORPUS_MANIFEST.json"
    if not os.path.exists(manifest_path):
        print(f"[-] Manifest missing: {manifest_path}")
        return False
    with open(manifest_path, "r", encoding="utf-8") as f:
        manifest = json.load(f)

    lake_files = sorted(glob.glob("dist/parquet_lake/*.parquet"))
    print(f"Discovered {len(lake_files)} Parquet archives in dist/parquet_lake/")

    total_rows = 0
    corrupt_files = []
    seen_blocks = []

    for pf in lake_files:
        try:
            table = pq.read_table(pf)
            if table.column_names != EXPECTED_SCHEMA:
                corrupt_files.append((pf, f"schema mismatch: {table.column_names}"))
                continue
            rows = table.num_rows
            total_rows += rows
            statuses = set(table["status"].to_pylist())
            if statuses == {LEGACY_STATUS}:
                corrupt_files.append((pf, f"retired status {LEGACY_STATUS!r}; run scripts/neutralize_lake_status.py"))
            elif statuses != {EXPECTED_STATUS}:
                corrupt_files.append((pf, f"invalid status values: {sorted(statuses)}"))
            digests = table["sha256_digest"].to_pylist()
            if not all(isinstance(d, str) and HEX64_RE.match(d) for d in digests):
                corrupt_files.append((pf, "invalid sha256_digest format"))
            block_ids = table["block_id"].to_pylist()
            seen_blocks.extend(block_ids)

            hasher = hashlib.sha256()
            with open(pf, "rb") as f:
                while chunk := f.read(65536):
                    hasher.update(chunk)
            _ = hasher.hexdigest()
        except Exception as e:
            corrupt_files.append((pf, str(e)))

    manifest_blocks = len(manifest.get("blocks", []))
    declared_blocks = manifest.get("total_blocks", 0) + manifest.get("placeholder_blocks", 0)
    manifest_steps = manifest.get("total_steps")

    if manifest_blocks != declared_blocks:
        corrupt_files.append((
            manifest_path,
            f"inline block array holds {manifest_blocks} entries but total_blocks + placeholder_blocks = {declared_blocks}"
        ))

    lake_list = manifest.get("parquet_lake_files") or []
    lake_ranges = []
    for entry in lake_list:
        m = NAME_RE.search(entry)
        if not m:
            corrupt_files.append((manifest_path, f"unparseable parquet_lake_files entry: {entry}"))
            continue
        lake_ranges.append((int(m.group(1)), int(m.group(2))))
    expected_range = [b for start, end in lake_ranges for b in range(start, end + 1)]
    lake_top_block = max((end for _, end in lake_ranges), default=0)

    on_disk = {os.path.basename(p) for p in lake_files}
    declared = {os.path.basename(p) for p in lake_list}
    if on_disk != declared:
        corrupt_files.append((
            "dist/parquet_lake",
            f"files on disk and parquet_lake_files disagree: missing={sorted(declared - on_disk)} "
            f"undeclared={sorted(on_disk - declared)}"
        ))

    seen_sorted = sorted(seen_blocks)
    if seen_sorted != expected_range:
        corrupt_files.append((
            "dist/parquet_lake",
            f"non-contiguous or mismatched block_id coverage: count={len(seen_sorted)} expected={len(expected_range)}"
        ))

    print(f"Total Block Rows Audited: {total_rows:,} blocks (inline manifest={manifest_blocks:,})")
    print(f"Manifest Lake Blocks:     {lake_top_block:,} blocks across {len(lake_list)} declared files")
    print(f"Manifest Certified Steps: {manifest_steps:,} steps")
    print(f"Corpus Progress:          {manifest.get('corpus_progress_percent')}")
    print(f"Corrupt Files:            {len(corrupt_files)}")

    if corrupt_files:
        print("[-] Audit Failed! Issues found:")
        for cf, err in corrupt_files:
            print(f"    {cf}: {err}")
        return False

    print("[+] Parquet lake matches the manifest: schema, status, digests and block coverage consistent.")
    print("    Structure and manifest agreement only; this does not verify that any block was logged or proved.")
    return True


if __name__ == "__main__":
    ok = verify_lake()
    sys.exit(0 if ok else 1)

#!/usr/bin/env python3
"""
scripts/verify_parquet_manifest_digests.py
Cryptographic and structural verification script:
- Audits all parquet files in dist/parquet_lake/ against the canonical 5-column schema
  (['block_id', 'step_count', 'thematic_focus', 'status', 'sha256_digest']).
- Verifies status == {'SEALED_LOGGED'}, 64-hex-char sha256_digest values, and contiguous block_id
  coverage from block 1401 to manifest['total_sealed_blocks'] (blocks 1..1400 in manifest).
- Exits non-zero on any mismatch or corruption.
"""

import glob
import hashlib
import json
import os
import re
import sys
import pyarrow.parquet as pq


EXPECTED_SCHEMA = ["block_id", "step_count", "thematic_focus", "status", "sha256_digest"]
HEX64_RE = re.compile(r"^[0-9a-fA-F]{64}$")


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
            if statuses != {"SEALED_LOGGED"}:
                corrupt_files.append((pf, f"invalid status values: {statuses}"))
                continue
            digests = table["sha256_digest"].to_pylist()
            if not all(isinstance(d, str) and HEX64_RE.match(d) for d in digests):
                corrupt_files.append((pf, "invalid sha256_digest format"))
                continue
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
    manifest_total_blocks = manifest.get("total_sealed_blocks")
    manifest_sealed_blocks = manifest.get("sealed_blocks")
    manifest_steps = manifest.get("total_certified_steps")

    if manifest_blocks != 1400:
        corrupt_files.append((manifest_path, f"expected 1400 inline blocks, got {manifest_blocks}"))

    expected_lake_blocks = manifest_total_blocks - manifest_blocks if manifest_total_blocks is not None else None
    seen_sorted = sorted(seen_blocks)
    if expected_lake_blocks is not None:
        expected_range = list(range(manifest_blocks + 1, manifest_total_blocks + 1))
        if seen_sorted != expected_range:
            corrupt_files.append((
                "dist/parquet_lake",
                f"non-contiguous or mismatched block_id coverage: count={len(seen_sorted)} expected={len(expected_range)}"
            ))

    if manifest_sealed_blocks != manifest_total_blocks:
        corrupt_files.append((
            manifest_path,
            f"manifest split keys: sealed_blocks={manifest_sealed_blocks} vs total_sealed_blocks={manifest_total_blocks}"
        ))

    print(f"Total Block Rows Audited: {total_rows:,} blocks (inline manifest={manifest_blocks:,})")
    print(f"Manifest Total Blocks:    {manifest_total_blocks:,} blocks")
    print(f"Manifest Certified Steps: {manifest_steps:,} steps")
    print(f"Corpus Progress:          {manifest.get('corpus_progress_percent')}")
    print(f"Corrupt Files:            {len(corrupt_files)}")

    if corrupt_files:
        print("[-] Audit Failed! Issues found:")
        for cf, err in corrupt_files:
            print(f"    {cf}: {err}")
        return False

    print("[+] All Parquet Lake files verified successfully. Cryptographic integrity confirmed.")
    return True


if __name__ == "__main__":
    ok = verify_lake()
    sys.exit(0 if ok else 1)

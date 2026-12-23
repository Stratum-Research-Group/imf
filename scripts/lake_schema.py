#!/usr/bin/env python3
"""
scripts/lake_schema.py

One source of truth for the MegaGym telemetry Parquet lake in dist/parquet_lake/.

Each row is one logged block: a block id, a step count, a thematic label, a status and a
SHA-256 digest. The lake holds no statement, no proof and no kernel output.

Status history: every row was written with the status "SEALED_LOGGED", which claimed a seal
that nothing in the tree backs (docs/specs/megagym_expansion_protocol.md section 5.3). Rows
now carry EXPECTED_STATUS, a neutral value that no total in the repository sums. LEGACY_STATUS
is kept only so the verifiers can reject it loudly if a stale file reappears.
"""

import hashlib

EXPECTED_SCHEMA = ["block_id", "step_count", "thematic_focus", "status", "sha256_digest"]
EXPECTED_STATUS = "LOGGED_UNVERIFIED"
LEGACY_STATUS = "SEALED_LOGGED"
STEP_COUNT = 1_000_000
ROWS_PER_FILE = 50


def digest_forms(block_id: int, thematic_focus: str) -> dict:
    """The digest formulas the in-tree writers define, keyed by the script that defines them.

    scripts/repair_parquet_lake.py:51 writes sha256("imf_deductive_block_<id>").
    scripts/scale_megagym.py:60 writes sha256("imf_deductive_block_<id>_<domain>").

    Rows produced by generators that no longer exist in the tree match neither formula. The
    lake verifier counts those as underivable instead of passing them as verified.
    """
    return {
        "repair_parquet_lake": hashlib.sha256(f"imf_deductive_block_{block_id}".encode()).hexdigest(),
        "scale_megagym": hashlib.sha256(
            f"imf_deductive_block_{block_id}_{thematic_focus}".encode()
        ).hexdigest(),
    }

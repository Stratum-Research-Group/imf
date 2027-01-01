"""
imf/gym_schemas/s05_sum_odd.py
Schema S05: Sum of the first n odd numbers (`n <= 200`, `d in {0, 1, 2}`).

Calibration schema for Gate G3 (instance-space stress test: only 201 * 3 = 603
distinct `(n, d)` pairs).
"""

from __future__ import annotations

import hashlib
import json
from typing import Any, Dict, Tuple

SCHEMA_ID = "S05_SumFirstNOdds"
LEAN_IMPORTS: Tuple[str, ...] = ()


def _entropy_word(seed_bytes: bytes, word_idx: int) -> int:
    digest = hashlib.sha256(seed_bytes + word_idx.to_bytes(4, "big")).digest()
    return int.from_bytes(digest[:8], "big")


def canonical_key(schema_id: str, params: Dict[str, Any], polarity: str) -> str:
    payload = json.dumps([schema_id, sorted(params.items()), polarity], separators=(",", ":"))
    return hashlib.sha256(payload.encode("utf-8")).hexdigest()


def oracle(params: Dict[str, Any]) -> Dict[str, Any]:
    n, d = int(params["n"]), int(params["d"])
    lhs = sum(2 * k + 1 for k in range(n))
    rhs = n * n if d == 0 else (n * n + n if d == 1 else n * n - 1)
    return {"polarity": "true" if lhs == rhs else "false", "lhs": lhs, "rhs": rhs}


def instantiate(step_idx: int, block_idx: int, fam_idx: int = 0) -> Dict[str, Any]:
    seed = f"{block_idx}_{step_idx}_{fam_idx}".encode("utf-8")
    w_n = _entropy_word(seed, 0)
    w_d = _entropy_word(seed, 1)

    n = w_n % 201  # 0..200
    d = w_d % 3    # 0 -> n*n (true), 1 -> n*n + n (false for n>=1), 2 -> n*n - 1 (false)
    params = {"n": n, "d": d}
    verdict = oracle(params)
    polarity = verdict["polarity"]
    ckey = canonical_key(SCHEMA_ID, params, polarity)
    rhs_str = f"{n} * {n}" if d == 0 else (f"{n} * {n} + {n}" if d == 1 else f"{n} * {n} - 1")
    thm_name = f"s05_b{block_idx}_{step_idx}"

    return {
        "step_id": step_idx,
        "block_id": block_idx,
        "schema_id": SCHEMA_ID,
        "family": "Sum-First-N-Odds",
        "theorem": thm_name,
        "params": params,
        "polarity": polarity,
        "statement": f"(List.range {n}).foldl (fun acc k => acc + (2 * k + 1)) 0 = {rhs_str}",
        "stmt_hash": ckey[:16],
        "canonical_key": ckey,
        "axioms": None,
        "axioms_count": None,
        "certified": None,
        "verification": "not_run",
    }

"""
imf/gym_schemas/s05_sum_odd.py
Schema S05 (parameterized): Sum of a general arithmetic progression
`sum_{k=0}^{n-1} (a * k + b) = rhs`, with `rhs = n * (2*b + a*(n-1)) / 2 + delta`.

Replaces the 603-instance `(n, d)` branch with a structural parameterization
`(n, a, b, delta)` carrying ~2e8 true instances and ~2e10 total instances.
"""

from __future__ import annotations

import hashlib
import json
from typing import Any, Dict, Tuple

SCHEMA_ID = "S05_ArithmeticProgressionSum"
LEAN_IMPORTS: Tuple[str, ...] = ()


def _entropy_word(seed_bytes: bytes, word_idx: int) -> int:
    digest = hashlib.sha256(seed_bytes + word_idx.to_bytes(4, "big")).digest()
    return int.from_bytes(digest[:8], "big")


def canonical_key(schema_id: str, params: Dict[str, Any], polarity: str) -> str:
    payload = json.dumps([schema_id, sorted(params.items()), polarity], separators=(",", ":"))
    return hashlib.sha256(payload.encode("utf-8")).hexdigest()


def oracle(params: Dict[str, Any]) -> Dict[str, Any]:
    n = int(params["n"])
    a = int(params["a"])
    b = int(params["b"])
    delta = int(params["delta"])
    lhs = sum(a * k + b for k in range(n))
    exact = n * (2 * b + a * (n - 1)) // 2
    rhs = exact + delta
    return {"polarity": "true" if lhs == rhs else "false", "lhs": lhs, "rhs": rhs}


def instantiate(step_idx: int, block_idx: int, fam_idx: int = 0) -> Dict[str, Any]:
    seed = f"{block_idx}_{step_idx}_{fam_idx}".encode("utf-8")
    w_n = _entropy_word(seed, 0)
    w_a = _entropy_word(seed, 1)
    w_b = _entropy_word(seed, 2)
    w_pol = _entropy_word(seed, 3)
    w_del = _entropy_word(seed, 4)

    n = 1 + (w_n % 200)       # 1..200
    a = 1 + (w_a % 1000)      # 1..1000
    b = w_b % 1001            # 0..1000
    # ~28% false (within §4 25-30% band for arithmetic identities)
    if (w_pol % 100) < 28:
        mag = 1 + (w_del % 50)
        delta = mag if (w_del & 1) else -mag
    else:
        delta = 0

    params = {"n": n, "a": a, "b": b, "delta": delta}
    verdict = oracle(params)
    polarity = verdict["polarity"]
    ckey = canonical_key(SCHEMA_ID, params, polarity)
    thm_name = f"s05_b{block_idx}_{step_idx}"

    return {
        "step_id": step_idx,
        "block_id": block_idx,
        "schema_id": SCHEMA_ID,
        "family": "Arithmetic-Progression-Sum",
        "theorem": thm_name,
        "params": params,
        "polarity": polarity,
        "statement": f"(List.range {n}).foldl (fun acc k => acc + ({a} * k + {b})) 0 = {verdict['rhs']}",
        "stmt_hash": ckey[:16],
        "canonical_key": ckey,
        "axioms": None,
        "axioms_count": None,
        "certified": None,
        "verification": "not_run",
    }

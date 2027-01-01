"""
imf/gym_schemas/s20_compositions.py
Schema S20 (parameterized): Weighted compositions of `n` into parts `{p, q}`
(`1 <= p < q <= 25`, `n in [1, 200]`), satisfying `c(n) = c(n-p) + c(n-q)`.
Injective in `(n, p, q, delta)`.
Forced proof shape: recurrence decomposition.
"""
from __future__ import annotations
import hashlib, json
from typing import Any, Dict, Tuple

SCHEMA_ID = "S20_WeightedCompositions"
FORCED_SHAPE = "recurrence_decomposition"
LEAN_IMPORTS: Tuple[str, ...] = ()

def _entropy_word(seed_bytes: bytes, word_idx: int) -> int:
    return int.from_bytes(hashlib.sha256(seed_bytes + word_idx.to_bytes(4, "big")).digest()[:8], "big")

def _count_comp(n: int, p: int, q: int) -> int:
    dp = [0] * (n + 1)
    dp[0] = 1
    for i in range(1, n + 1):
        if i >= p:
            dp[i] += dp[i - p]
        if i >= q:
            dp[i] += dp[i - q]
    return dp[n]

def canonical_key(schema_id: str, params: Dict[str, Any], polarity: str) -> str:
    return hashlib.sha256(json.dumps([schema_id, sorted(params.items()), polarity], separators=(",", ":")).encode()).hexdigest()

def oracle(params: Dict[str, Any]) -> Dict[str, Any]:
    n, p, q, delta = int(params["n"]), int(params["p"]), int(params["q"]), int(params["delta"])
    exact = _count_comp(n, p, q)
    return {"polarity": "true" if delta == 0 else "false", "rhs": exact + delta}

def instantiate(step_idx: int, block_idx: int, fam_idx: int = 0) -> Dict[str, Any]:
    seed = f"{block_idx}_{step_idx}_{fam_idx}".encode()
    n = 1 + (_entropy_word(seed, 0) % 200)
    p = 1 + (_entropy_word(seed, 1) % 20)
    q = p + 1 + (_entropy_word(seed, 2) % 20)
    if (_entropy_word(seed, 3) % 100) < 30:
        mag = 1 + (_entropy_word(seed, 4) % 20)
        delta = mag if (_entropy_word(seed, 4) & 1) else -mag
    else:
        delta = 0
    params = {"n": n, "p": p, "q": q, "delta": delta}
    v = oracle(params)
    ckey = canonical_key(SCHEMA_ID, params, v["polarity"])
    return {
        "step_id": step_idx, "block_id": block_idx, "schema_id": SCHEMA_ID,
        "forced_shape": FORCED_SHAPE,
        "family": "Weighted-Compositions", "theorem": f"s20_b{block_idx}_{step_idx}",
        "params": params, "polarity": v["polarity"],
        "statement": f"compositions_pq {p} {q} {n} = {v['rhs']}",
        "stmt_hash": ckey[:16], "canonical_key": ckey,
        "axioms": None, "axioms_count": None, "certified": None, "verification": "not_run",
    }

"""
imf/gym_schemas/s19_least_element.py
Schema S19: Least element of a bounded subset of Nat for predicate `k*k >= t`.
Injective in `(t, N)`.
"""
from __future__ import annotations
import hashlib, json
from typing import Any, Dict, Tuple

SCHEMA_ID = "S19_LeastElementNat"
LEAN_IMPORTS: Tuple[str, ...] = ()

def _entropy_word(seed_bytes: bytes, word_idx: int) -> int:
    return int.from_bytes(hashlib.sha256(seed_bytes + word_idx.to_bytes(4, "big")).digest()[:8], "big")

def canonical_key(schema_id: str, params: Dict[str, Any], polarity: str) -> str:
    return hashlib.sha256(json.dumps([schema_id, sorted(params.items()), polarity], separators=(",", ":")).encode()).hexdigest()

def oracle(params: Dict[str, Any]) -> Dict[str, Any]:
    t, N = int(params["t"]), int(params["N"])
    ok = any(k * k >= t for k in range(N + 1))
    return {"polarity": "true" if ok else "false"}

def instantiate(step_idx: int, block_idx: int, fam_idx: int = 0) -> Dict[str, Any]:
    seed = f"{block_idx}_{step_idx}_{fam_idx}".encode()
    t = 1 + (_entropy_word(seed, 0) % 10000)
    root = int(t ** 0.5)
    if (_entropy_word(seed, 1) % 100) < 30:
        N = max(0, root - (1 + (_entropy_word(seed, 2) % max(1, root))))
    else:
        N = root + 1 + (_entropy_word(seed, 2) % 200)
    params = {"t": t, "N": N}
    pol = oracle(params)["polarity"]
    ckey = canonical_key(SCHEMA_ID, params, pol)
    return {
        "step_id": step_idx, "block_id": block_idx, "schema_id": SCHEMA_ID,
        "family": "Least-Element-Nat", "theorem": f"s19_b{block_idx}_{step_idx}",
        "params": params, "polarity": pol,
        "statement": f"∃ m ≤ {N}, m * m ≥ {t} ∧ ∀ k < m, k * k < {t}",
        "stmt_hash": ckey[:16], "canonical_key": ckey,
        "axioms": None, "axioms_count": None, "certified": None, "verification": "not_run",
    }

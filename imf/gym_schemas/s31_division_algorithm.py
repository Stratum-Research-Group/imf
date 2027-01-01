"""
imf/gym_schemas/s31_division_algorithm.py
Schema S31: Division algorithm `a = b * q + r` with `0 <= r < b`.
Injective in `(a, b, q, r)`.
"""
from __future__ import annotations
import hashlib, json
from typing import Any, Dict, Tuple

SCHEMA_ID = "S31_DivisionAlgorithm"
LEAN_IMPORTS: Tuple[str, ...] = ()

def _entropy_word(seed_bytes: bytes, word_idx: int) -> int:
    return int.from_bytes(hashlib.sha256(seed_bytes + word_idx.to_bytes(4, "big")).digest()[:8], "big")

def canonical_key(schema_id: str, params: Dict[str, Any], polarity: str) -> str:
    return hashlib.sha256(json.dumps([schema_id, sorted(params.items()), polarity], separators=(",", ":")).encode()).hexdigest()

def oracle(params: Dict[str, Any]) -> Dict[str, Any]:
    a, b, q, r = int(params["a"]), int(params["b"]), int(params["q"]), int(params["r"])
    ok = (b > 0) and (a == b * q + r) and (0 <= r < b)
    return {"polarity": "true" if ok else "false"}

def instantiate(step_idx: int, block_idx: int, fam_idx: int = 0) -> Dict[str, Any]:
    seed = f"{block_idx}_{step_idx}_{fam_idx}".encode()
    a = _entropy_word(seed, 0) % 1_000_000
    b = 1 + (_entropy_word(seed, 1) % 10_000)
    q, r = divmod(a, b)
    if (_entropy_word(seed, 2) % 100) < 28:
        if (_entropy_word(seed, 3) & 1) == 0:
            q += 1
        else:
            r += b
    params = {"a": a, "b": b, "q": q, "r": r}
    pol = oracle(params)["polarity"]
    ckey = canonical_key(SCHEMA_ID, params, pol)
    return {
        "step_id": step_idx, "block_id": block_idx, "schema_id": SCHEMA_ID,
        "family": "Division-Algorithm", "theorem": f"s31_b{block_idx}_{step_idx}",
        "params": params, "polarity": pol,
        "statement": f"∀ k : Nat, ({a} + k * {b}) = {b} * ({q} + k) + {r} ∧ 0 ≤ {r} ∧ {r} < {b}",
        "stmt_hash": ckey[:16], "canonical_key": ckey,
        "axioms": None, "axioms_count": None, "certified": None, "verification": "not_run",
    }

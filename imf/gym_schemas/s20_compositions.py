"""
imf/gym_schemas/s20_compositions.py
Schema S20: Compositions of `n` into parts from `{1, 2}` (Fibonacci `F_{n+1}`).
Injective in `(n, delta)`.
"""
from __future__ import annotations
import hashlib, json
from typing import Any, Dict, Tuple

SCHEMA_ID = "S20_CompositionsOneTwo"
LEAN_IMPORTS: Tuple[str, ...] = ()

def _entropy_word(seed_bytes: bytes, word_idx: int) -> int:
    return int.from_bytes(hashlib.sha256(seed_bytes + word_idx.to_bytes(4, "big")).digest()[:8], "big")

def _fib(k: int) -> int:
    a, b = 0, 1
    for _ in range(k):
        a, b = b, a + b
    return a

def canonical_key(schema_id: str, params: Dict[str, Any], polarity: str) -> str:
    return hashlib.sha256(json.dumps([schema_id, sorted(params.items()), polarity], separators=(",", ":")).encode()).hexdigest()

def oracle(params: Dict[str, Any]) -> Dict[str, Any]:
    n, delta = int(params["n"]), int(params["delta"])
    exact = _fib(n + 1)
    return {"polarity": "true" if delta == 0 else "false", "rhs": exact + delta}

def instantiate(step_idx: int, block_idx: int, fam_idx: int = 0) -> Dict[str, Any]:
    seed = f"{block_idx}_{step_idx}_{fam_idx}".encode()
    n = 1 + (_entropy_word(seed, 0) % 300)
    if (_entropy_word(seed, 1) % 100) < 35:
        mag = 1 + (_entropy_word(seed, 2) % 20)
        delta = mag if (_entropy_word(seed, 2) & 1) else -mag
    else:
        delta = 0
    params = {"n": n, "delta": delta}
    v = oracle(params)
    ckey = canonical_key(SCHEMA_ID, params, v["polarity"])
    return {
        "step_id": step_idx, "block_id": block_idx, "schema_id": SCHEMA_ID,
        "family": "Compositions-1-2", "theorem": f"s20_b{block_idx}_{step_idx}",
        "params": params, "polarity": v["polarity"],
        "statement": f"compositions_12 {n} = {v['rhs']}",
        "stmt_hash": ckey[:16], "canonical_key": ckey,
        "axioms": None, "axioms_count": None, "certified": None, "verification": "not_run",
    }

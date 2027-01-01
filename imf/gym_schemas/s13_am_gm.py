"""
imf/gym_schemas/s13_am_gm.py
Schema S13: Two-term AM-GM inequality (`c * a * b <= (a + b)^2`).
Injective mapping from `(a, b, c)` to statement text (`a in [1, 10000]`,
`b in [1, 10000]`, `c in {4, 5}`).
"""
from __future__ import annotations
import hashlib, json
from typing import Any, Dict, Tuple

SCHEMA_ID = "S13_AMGMTwoTerms"
LEAN_IMPORTS: Tuple[str, ...] = ()

def _entropy_word(seed_bytes: bytes, word_idx: int) -> int:
    return int.from_bytes(hashlib.sha256(seed_bytes + word_idx.to_bytes(4, "big")).digest()[:8], "big")

def canonical_key(schema_id: str, params: Dict[str, Any], polarity: str) -> str:
    return hashlib.sha256(json.dumps([schema_id, sorted(params.items()), polarity], separators=(",", ":")).encode()).hexdigest()

def oracle(params: Dict[str, Any]) -> Dict[str, Any]:
    a, b, c = int(params["a"]), int(params["b"]), int(params["c"])
    ok = (c * a * b) <= (a + b) * (a + b)
    return {"polarity": "true" if ok else "false"}

def instantiate(step_idx: int, block_idx: int, fam_idx: int = 0) -> Dict[str, Any]:
    seed = f"{block_idx}_{step_idx}_{fam_idx}".encode()
    a = 1 + (_entropy_word(seed, 0) % 10000)
    b = 1 + (_entropy_word(seed, 1) % 10000)
    c = 5 if (_entropy_word(seed, 2) % 100) < 28 else 4
    params = {"a": a, "b": b, "c": c}
    pol = oracle(params)["polarity"]
    ckey = canonical_key(SCHEMA_ID, params, pol)
    return {
        "step_id": step_idx, "block_id": block_idx, "schema_id": SCHEMA_ID,
        "family": "AM-GM-Two-Terms", "theorem": f"s13_b{block_idx}_{step_idx}",
        "params": params, "polarity": pol,
        "statement": f"∀ x y : Nat, {c} * ({a} * x) * ({b} * y) ≤ ({a} * x + {b} * y) * ({a} * x + {b} * y)",
        "stmt_hash": ckey[:16], "canonical_key": ckey,
        "axioms": None, "axioms_count": None, "certified": None, "verification": "not_run",
    }

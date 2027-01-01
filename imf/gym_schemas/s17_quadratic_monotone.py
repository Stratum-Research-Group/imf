"""
imf/gym_schemas/s17_quadratic_monotone.py
Schema S17: Parametric quadratic monotonicity over Nat/Int.
`a*n^2 + b*n + c <= a*(n+1)^2 + b*(n+1) + c` (injective in `(a, b, c, n)`).
"""
from __future__ import annotations
import hashlib, json
from typing import Any, Dict, Tuple

SCHEMA_ID = "S17_QuadraticMonotone"
LEAN_IMPORTS: Tuple[str, ...] = ()

def _entropy_word(seed_bytes: bytes, word_idx: int) -> int:
    return int.from_bytes(hashlib.sha256(seed_bytes + word_idx.to_bytes(4, "big")).digest()[:8], "big")

def canonical_key(schema_id: str, params: Dict[str, Any], polarity: str) -> str:
    return hashlib.sha256(json.dumps([schema_id, sorted(params.items()), polarity], separators=(",", ":")).encode()).hexdigest()

def oracle(params: Dict[str, Any]) -> Dict[str, Any]:
    a, b, c, n = int(params["a"]), int(params["b"]), int(params["c"]), int(params["n"])
    lhs = a * n * n + b * n + c
    rhs = a * (n + 1) * (n + 1) + b * (n + 1) + c
    return {"polarity": "true" if lhs <= rhs else "false"}

def instantiate(step_idx: int, block_idx: int, fam_idx: int = 0) -> Dict[str, Any]:
    seed = f"{block_idx}_{step_idx}_{fam_idx}".encode()
    w_pol = _entropy_word(seed, 0)
    a = -(1 + (_entropy_word(seed, 1) % 5)) if (w_pol % 100) < 28 else (1 + (_entropy_word(seed, 1) % 5))
    b = _entropy_word(seed, 2) % 51
    c = _entropy_word(seed, 3) % 501
    n = _entropy_word(seed, 4) % 500
    params = {"a": a, "b": b, "c": c, "n": n}
    pol = oracle(params)["polarity"]
    ckey = canonical_key(SCHEMA_ID, params, pol)
    return {
        "step_id": step_idx, "block_id": block_idx, "schema_id": SCHEMA_ID,
        "family": "Quadratic-Monotone", "theorem": f"s17_b{block_idx}_{step_idx}",
        "params": params, "polarity": pol,
        "statement": f"∀ n : Nat, {a} * n^2 + {b} * n + {c} ≤ {a} * (n + 1)^2 + {b} * (n + 1) + {c}",
        "stmt_hash": ckey[:16], "canonical_key": ckey,
        "axioms": None, "axioms_count": None, "certified": None, "verification": "not_run",
    }

"""
imf/gym_schemas/s01_linear_congruence.py
Schema S01: Linear congruence solvability over Int.

Implements the MegaGym 32-schema contract (§1):
- Independent 64-bit entropy words derived from sha256(f"{block_idx}_{step_idx}_{fam_idx}")
- Typed `params` dict + explicit `polarity` ("true" | "false")
- Full 256-bit canonical instance key: sha256(json([schema_id, sorted_params, polarity]))
- Constructive proof term for true instances (Bézout witness via extended Euclidean algorithm)
- Certified negation proof (`¬ ∃ x : Int, ...`) for false instances (divisibility refutation)
"""

from __future__ import annotations

import hashlib
import json
from typing import Any, Dict, Tuple

SCHEMA_ID = "S01_LinearCongruenceSolvability"
LEAN_IMPORTS: Tuple[str, ...] = ()  # Pure Lean 4 core ([core])


def _entropy_word(seed_bytes: bytes, word_idx: int) -> int:
    digest = hashlib.sha256(seed_bytes + word_idx.to_bytes(4, "big")).digest()
    return int.from_bytes(digest[:8], "big")


def _euclid_gcd(a: int, b: int) -> int:
    while b:
        a, b = b, a % b
    return abs(a)


def _xgcd(a: int, b: int) -> Tuple[int, int, int]:
    """Extended Euclidean algorithm returning (g, x, y) with a*x + b*y = g."""
    old_r, r = a, b
    old_s, s = 1, 0
    old_t, t = 0, 1
    while r != 0:
        q = old_r // r
        old_r, r = r, old_r - q * r
        old_s, s = s, old_s - q * s
        old_t, t = t, old_t - q * t
    return old_r, old_s, old_t


def canonical_key(schema_id: str, params: Dict[str, Any], polarity: str) -> str:
    payload = json.dumps([schema_id, sorted(params.items()), polarity], separators=(",", ":"))
    return hashlib.sha256(payload.encode("utf-8")).hexdigest()


def oracle(params: Dict[str, Any]) -> Dict[str, Any]:
    """Independent truth oracle for `∃ x : Int, (a * x) % m = b`."""
    a, m, b = int(params["a"]), int(params["m"]), int(params["b"])
    g = _euclid_gcd(a, m)
    solvable = (b % g == 0)
    if solvable:
        g2, u, _ = _xgcd(a, m)
        assert g2 == g
        x = ((b // g) * u) % (m // g)
        assert (a * x) % m == b
        return {"polarity": "true", "gcd": g, "witness_x": x}
    return {"polarity": "false", "gcd": g, "witness_x": None}


def instantiate(step_idx: int, block_idx: int, fam_idx: int = 0) -> Dict[str, Any]:
    seed = f"{block_idx}_{step_idx}_{fam_idx}".encode("utf-8")
    w_bucket = _entropy_word(seed, 0)
    w_m = _entropy_word(seed, 1)
    w_a = _entropy_word(seed, 2)
    w_b = _entropy_word(seed, 3)

    # One third of draws on small moduli m in [2, 12], two thirds in [13, 500]
    if w_bucket % 3 == 0:
        m = 2 + (w_m % 11)
    else:
        m = 13 + (w_m % 488)
    a = 1 + (w_a % (m - 1))
    b = w_b % m

    params = {"a": a, "m": m, "b": b}
    verdict = oracle(params)
    polarity = verdict["polarity"]
    ckey = canonical_key(SCHEMA_ID, params, polarity)
    thm_name = f"s01_b{block_idx}_{step_idx}"

    if polarity == "true":
        x = verdict["witness_x"]
        statement = f"∃ x : Int, ({a} * x) % {m} = {b}"
        proof_script = f"⟨{x}, by decide⟩"
        lean_code = f"theorem {thm_name} : {statement} := {proof_script}\n#print axioms {thm_name}"
    else:
        g = verdict["gcd"]
        statement = f"¬ ∃ x : Int, ({a} * x) % {m} = {b}"
        proof_script = (
            f"by\n"
            f"  rintro ⟨x, hx⟩\n"
            f"  have h1 : ({g} : Int) ∣ ({a} * x) % {m} := by\n"
            f"    rw [Int.emod_def]\n"
            f"    exact Int.dvd_sub (Int.dvd_mul_of_dvd_left (by decide)) (Int.dvd_mul_of_dvd_left (by decide))\n"
            f"  rw [hx] at h1\n"
            f"  omega"
        )
        lean_code = f"theorem {thm_name} : {statement} := {proof_script}\n#print axioms {thm_name}"

    return {
        "step_id": step_idx,
        "block_id": block_idx,
        "schema_id": SCHEMA_ID,
        "family": "Linear-Congruence-Solvability",
        "theorem": thm_name,
        "params": params,
        "polarity": polarity,
        "statement": statement,
        "stmt_hash": ckey[:16],
        "canonical_key": ckey,
        "proof_script": proof_script,
        "lean_code": lean_code,
        "axioms": None,
        "axioms_count": None,
        "certified": None,
        "verification": "not_run",
    }

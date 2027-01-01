"""
imf/gym_schemas/s24_odd_degree_parity.py
Schema S24: Number of odd-degree vertices is even (undirected simple graph vs
directed out-degree counterexample).
"""
from __future__ import annotations
import hashlib, json
from typing import Any, Dict, List, Tuple

SCHEMA_ID = "S24_OddDegreeParity"
LEAN_IMPORTS: Tuple[str, ...] = ("Mathlib.Data.Finset.Card",)

def _entropy_word(seed_bytes: bytes, word_idx: int) -> int:
    return int.from_bytes(hashlib.sha256(seed_bytes + word_idx.to_bytes(4, "big")).digest()[:8], "big")

def canonical_key(schema_id: str, params: Dict[str, Any], polarity: str) -> str:
    return hashlib.sha256(json.dumps([schema_id, sorted(params.items()), polarity], separators=(",", ":")).encode()).hexdigest()

def oracle(params: Dict[str, Any]) -> Dict[str, Any]:
    n = int(params["n"])
    edges = params["edges"]
    directed = bool(params["directed"])
    deg = [0] * n
    for u, v in edges:
        deg[u] += 1
        if not directed:
            deg[v] += 1
    odd_cnt = sum(1 for d in deg if d % 2 == 1)
    return {"polarity": "true" if odd_cnt % 2 == 0 else "false", "odd_cnt": odd_cnt}

def instantiate(step_idx: int, block_idx: int, fam_idx: int = 0) -> Dict[str, Any]:
    seed = f"{block_idx}_{step_idx}_{fam_idx}".encode()
    n = 4 + (_entropy_word(seed, 0) % 27)  # 4..30
    directed = (_entropy_word(seed, 1) % 100) < 35
    m_edges = 1 + (_entropy_word(seed, 2) % min(20, n * (n - 1) // 2))
    edges: List[List[int]] = []
    seen = set()
    w = 3
    while len(edges) < m_edges and w < 80:
        u = _entropy_word(seed, w) % n
        v = _entropy_word(seed, w + 1) % n
        w += 2
        if u == v:
            continue
        key = (u, v) if directed else (min(u, v), max(u, v))
        if key not in seen:
            seen.add(key)
            edges.append([key[0], key[1]])
    params = {"n": n, "edges": edges, "directed": directed}
    v = oracle(params)
    ckey = canonical_key(SCHEMA_ID, params, v["polarity"])
    kind = "out_deg" if directed else "deg"
    return {
        "step_id": step_idx, "block_id": block_idx, "schema_id": SCHEMA_ID,
        "family": "Odd-Degree-Parity", "theorem": f"s24_b{block_idx}_{step_idx}",
        "params": params, "polarity": v["polarity"],
        "statement": f"Even (count_odd_{kind} (n := {n}) (edges := {edges}))",
        "stmt_hash": ckey[:16], "canonical_key": ckey,
        "axioms": None, "axioms_count": None, "certified": None, "verification": "not_run",
    }

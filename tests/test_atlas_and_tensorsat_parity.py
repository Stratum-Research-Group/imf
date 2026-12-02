"""Regression tests for imf_memory_dimension_atlas_v14.py and TensorSAT singlet-swap parity."""

import itertools
import json
import subprocess
import sys
from pathlib import Path

import pytest


def test_atlas_v14_quick_smoke(tmp_path: Path):
    repo_root = Path(__file__).resolve().parent.parent
    out_json = tmp_path / "atlas.json"
    out_md = tmp_path / "atlas.md"
    out_csv = tmp_path / "atlas.csv"

    res = subprocess.run(
        [
            sys.executable,
            str(repo_root / "benchmarks" / "imf_memory_dimension_atlas_v14.py"),
            "--quick",
            "--dims",
            "4,8",
            "--seeds",
            "1",
            "--out-json",
            str(out_json),
            "--out-md",
            str(out_md),
            "--out-csv",
            str(out_csv),
        ],
        capture_output=True,
        text=True,
        cwd=str(repo_root),
        timeout=60,
    )
    assert res.returncode == 0, res.stdout + "\n" + res.stderr
    assert out_json.exists() and out_md.exists() and out_csv.exists()
    data = json.loads(out_json.read_text(encoding="utf-8"))
    assert data["dims"] == [4, 8]
    assert data["total_rows"] > 0
    assert len(data["boundaries_capacity"]) > 0


def test_tensorsat_singlet_swap_parity_with_lean_spec():
    tensorsat_root = Path(__file__).resolve().parent.parent.parent / "TensorSAT"
    if not tensorsat_root.exists():
        pytest.skip("../TensorSAT not present in parent workspace")

    sys.path.insert(0, str(tensorsat_root))
    try:
        from tensorsat.uncrossing import generate_uncrossing_tensor, s_factor
    finally:
        sys.path.pop(0)

    T = sum(generate_uncrossing_tensor(1))
    for x, y, u, v in itertools.product([0, 1], repeat=4):
        X1 = 1 if (x == v and y == u) else 0
        I1 = 1 if (x == u and y == v) else 0
        rhs = I1 - s_factor(x, y) * s_factor(u, v)
        assert X1 == rhs
        assert int(T[x, y, u, v].item()) == X1


def test_tensorsat_cnf_clique_partitioning_conservation():
    tensorsat_root = Path(__file__).resolve().parent.parent.parent / "TensorSAT"
    if not tensorsat_root.exists():
        pytest.skip("../TensorSAT not present in parent workspace")

    sys.path.insert(0, str(tensorsat_root))
    try:
        from tensorsat.cnf_preprocessor import CNFFormula
    finally:
        sys.path.pop(0)

    for n_vars in (12, 16, 20):
        clauses = [[i, i + 1, -(i + 2)] for i in range(1, n_vars - 1)]
        # Add a dense 4-clique on vars 1..4 to exercise dense + boundary + sparse
        clauses += [[1, 2, 3], [-1, 2, 4], [1, -3, 4], [2, 3, -4]]
        dimacs = f"p cnf {n_vars} {len(clauses)}\n" + "\n".join(
            " ".join(map(str, c)) + " 0" for c in clauses
        )
        cnf = CNFFormula.from_dimacs(dimacs)
        dense_clusters, sparse_clauses, dense_clauses, boundary_clauses = (
            cnf.partition_sparse_and_dense_cliques(density_threshold=0.5)
        )
        assert len(dense_clusters) >= 1
        assert (
            len(sparse_clauses) + len(dense_clauses) + len(boundary_clauses)
            == len(cnf.clauses)
        )


def test_tensorsat_stabilizer_and_adapter_parity():
    import math
    import torch
    import torch.nn.functional as F

    tensorsat_root = Path(__file__).resolve().parent.parent.parent / "TensorSAT"
    if not tensorsat_root.exists():
        pytest.skip("../TensorSAT not present in parent workspace")

    sys.path.insert(0, str(tensorsat_root))
    try:
        from tensorsat.stabilizer import StateRMSNorm, DecayStabilizer
        from tensorsat.adapter import SoftmaxToSingletAdapter
    finally:
        sys.path.pop(0)

    # 1. StateRMSNorm parity with overflow-safe max-amplitude pre-scaling (stabilizer.rs)
    norm = StateRMSNorm(rank=4, dim=8, eps=1e-6)
    x = torch.randn(2, 3, 4, 8, dtype=torch.float32) * 1e4
    y = norm(x)
    assert torch.isfinite(y).all()
    scale = torch.clamp(torch.amax(torch.abs(x), dim=(-2, -1), keepdim=True), min=1.0)
    x_s = x / scale
    rms_ref = torch.sqrt(torch.mean(x_s ** 2, dim=(-2, -1), keepdim=True) + 1e-6 / (scale ** 2)) * scale
    y_ref = x / rms_ref
    assert torch.allclose(y, y_ref, atol=1e-5, rtol=1e-5)

    # 2. DecayStabilizer recurrence parity: S_t = gamma^steps * S_{t-1} + new_kv
    stab = DecayStabilizer(num_heads=3, base_decay=0.9)
    s_prev = torch.randn(2, 3, 4, 8)
    s_new = torch.randn(2, 3, 4, 8)
    out = stab(s_prev, s_new, steps=3)
    gamma = stab.get_decay().unsqueeze(0)
    assert torch.allclose(out, (gamma ** 3) * s_prev + s_new, atol=1e-6)

    # 3. SoftmaxToSingletAdapter ELU+1 strict positivity parity (adapter.rs)
    adapter = SoftmaxToSingletAdapter(embed_dim=24, num_heads=3, num_singlets=4)
    q = torch.randn(2, 3, 5, 8)
    k = torch.randn(2, 3, 5, 8)
    q_s, k_s = adapter(q, k)
    assert q_s.shape == (2, 3, 5, 4) and k_s.shape == (2, 3, 5, 4)
    assert (q_s > 0).all() and (k_s > 0).all()
    q_ref = F.elu(torch.einsum("bhnd,hdr->bhnr", F.normalize(q, p=2, dim=-1), adapter.q_trans)) + 1.0
    assert torch.allclose(q_s, q_ref, atol=1e-6)

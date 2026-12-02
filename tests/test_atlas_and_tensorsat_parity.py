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
            str(repo_root / "imf_memory_dimension_atlas_v14.py"),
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

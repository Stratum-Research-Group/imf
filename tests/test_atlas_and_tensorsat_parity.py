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

"""
tests/test_clutch_inspector.py
==============================
Unit and mandatory control-gate tests for `imf/clutch_inspector.py` and `imf_clutch_inspector.py`.
"""

from __future__ import annotations

import json
import math
from pathlib import Path

import numpy as np
import pytest
import torch
from PIL import Image

from imf.clutch_inspector import (
    ClutchStageBundle,
    build_random_init_control_bundle,
    build_rank_deficient_control_bundle,
    compute_c3_e8_residual,
    compute_c3_sym2_wedge2_split,
    export_hyperspace_grid_and_viewer,
    make_c3_mope_routing_entropy,
    render_parametric_surface_png,
    select_2plane,
    sweep_plane_and_jacobian,
    verify_mandatory_gates,
)


def test_mandatory_gates_random_init_and_rank2_projection() -> None:
    report = verify_mandatory_gates(grid_size=32, device=torch.device("cpu"))
    g1 = report["gate1_random_init"]
    g2 = report["gate2_rank2_deficient"]

    assert g1["passed"] is True
    assert g1["cv_c1"] < 0.01
    assert abs(g1["median_cond_c2"] - 1.0) < 0.01
    assert g1["frac_c1_below_1e_2"] == 0.0

    assert g2["passed"] is True
    assert g2["min_c1"] == 0.0
    assert g2["exact_zero_measure_fraction"] == 1.0
    assert g2["frac_c1_below_1e_2"] == 1.0


def test_regional_half_plane_collapse_detected_with_exact_positive_measure() -> None:
    """
    Constructs a smooth-within-half-spaces map R^8 -> R^8 that is full-rank isometry for x_0 < 0
    and collapses output dimensions 2..7 to 0 for x_0 > 0 (rank 2 on positive half-plane).
    Sweeping the `xy` plane around zero-mean probes must measure ~50% collapse fraction.
    """
    rng = np.random.default_rng(101)
    probes = rng.normal(0.0, 1.0, size=(2048, 8)).astype(np.float64)
    probes -= probes.mean(axis=0, keepdims=True)  # exact zero mean

    def _half_collapsed(x: torch.Tensor) -> torch.Tensor:
        # Gate = 1 on x_0 < 0, 0 on x_0 > 0
        active = (x[:, 0:1] < 0.0).to(torch.float64)
        y_head = x[:, :2]
        y_tail = x[:, 2:] * active
        return torch.cat([y_head, y_tail], dim=-1)

    bundle = ClutchStageBundle(
        name="half_plane_rank2_collapse",
        stage_kind="8d_e8",
        d_in=8,
        d_out=8,
        forward_f64=_half_collapsed,
        probes=probes,
        c3_fn=compute_c3_e8_residual,
    )
    res = sweep_plane_and_jacobian(bundle, "xy", grid_size=32, device=torch.device("cpu"))
    frac = res["summary"]["frac_c1_below_1e_2"]
    assert 0.42 <= frac <= 0.58, f"Expected ~0.50 positive-measure collapse fraction, got {frac}"


def test_full_8d_jacobian_never_tricked_by_3d_display_projection() -> None:
    """
    Spec lines 48-52: A map R^8 -> R^8 that maps the swept (x_0, x_1) plane strictly into
    output coordinates (y_6, y_7) while keeping (y_0, y_1, y_2) constant on the plane
    projects to a SINGLE POINT in the 3D display `(y_0, y_1, y_2)`, yet is an exact orthogonal
    isometry in R^8 (`sigma_min == 1.0`, `cond == 1.0`, `frac_c1_below_1e_2 == 0.0`).
    """
    rng = np.random.default_rng(7)
    probes = rng.normal(0.0, 1.0, size=(512, 8)).astype(np.float64)
    # Orthogonal permutation swapping (0, 1) <-> (6, 7)
    perm = torch.tensor([6, 7, 2, 3, 4, 5, 0, 1], dtype=torch.long)

    def _perm_isometry(x: torch.Tensor) -> torch.Tensor:
        return x[:, perm]

    bundle = ClutchStageBundle(
        name="hidden_in_y6_y7_isometry",
        stage_kind="8d_e8",
        d_in=8,
        d_out=8,
        forward_f64=_perm_isometry,
        probes=probes,
        c3_fn=compute_c3_e8_residual,
    )
    res = sweep_plane_and_jacobian(bundle, "xy", grid_size=24, device=torch.device("cpu"))
    xyz = res["xyz"]
    # Display coordinates (y_0, y_1, y_2) are completely constant across the (u, v) xy sweep!
    assert float(np.max(np.std(xyz, axis=(0, 1)))) < 1e-12
    # Yet full 8x8 Jacobian accurately reports zero collapse and unit conditioning!
    assert abs(res["summary"]["median_c1"] - 1.0) < 1e-10
    assert abs(res["summary"]["median_cond_c2"] - 1.0) < 1e-10
    assert res["summary"]["frac_c1_below_1e_2"] == 0.0


def test_stage_c3_diagnostics_mope_e8_and_sym2_wedge2() -> None:
    # 1. 8D -> E8 stage: exact E8 points give 0 residual; deep hole (1,0,0,0,0,0,0,0) gives 1 / (sqrt(2)/2) = sqrt(2)
    pts_e8 = torch.tensor(
        [
            [1.0, 1.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0],  # D8 integer root
            [0.5, 0.5, 0.5, 0.5, 0.5, 0.5, 0.5, 0.5],  # D8 + 1/2 spinor root
            [1.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0],  # E8 deep hole (distance 1.0 to nearest even-sum point)
        ],
        dtype=torch.float64,
    )
    c3_e8, meta_e8 = compute_c3_e8_residual(pts_e8, pts_e8)
    assert meta_e8["e8_even_parity_verified"] is True
    assert float(c3_e8[0]) < 1e-12
    assert float(c3_e8[1]) < 1e-12
    assert abs(float(c3_e8[2]) - math.sqrt(2.0)) < 1e-12

    # 2. 4D Sym^2 / Lambda^2 stage
    pts_4d = torch.tensor(
        [
            [1.0, 2.0, 2.0, -1.0],  # pure symmetric 2x2
            [0.0, 3.0, -3.0, 0.0],  # pure skew-symmetric so(2)
        ],
        dtype=torch.float64,
    )
    c3_4d, meta_4d = compute_c3_sym2_wedge2_split(pts_4d, pts_4d)
    assert meta_4d["parseval_max_error"] < 1e-14
    assert abs(float(c3_4d[0]) - 1.0) < 1e-12
    assert abs(float(c3_4d[1]) - 0.0) < 1e-12

    # 3. 24D MoPE routing entropy & dead-expert detector
    centroids = torch.zeros((8, 24), dtype=torch.float64)
    centroids[0, 0] = 1.0
    centroids[1, 1] = 1.0
    for e in range(2, 8):
        centroids[e, e] = 1.0
    # Bias experts 2..7 strongly negative so only experts 0 and 1 ever win (6 dead experts!)
    bias = torch.tensor([0.0, 0.0, -50.0, -50.0, -50.0, -50.0, -50.0, -50.0], dtype=torch.float64)
    c3_mope_fn = make_c3_mope_routing_entropy(centroids, logit_scale=8.0, expert_bias=bias)

    y_probe = torch.zeros((2, 24), dtype=torch.float64)
    y_probe[0, 0] = 1.0
    y_probe[0, 1] = 1.0  # exact bisector -> w = [0.5, 0.5] -> H = 1.0 bit
    y_probe[1, 0] = 1.0  # strongly aligned with expert 0 -> H << 0.5
    ent, meta_mope = c3_mope_fn(y_probe, y_probe)
    assert abs(float(ent[0]) - 1.0) < 1e-12
    assert float(ent[1]) < 0.05
    assert meta_mope["dead_experts_on_plane"] == 6
    assert sum(meta_mope["routing_entropy_histogram"]["counts"]) == 2


def test_plane_modes_png_filename_and_hyperspace_artifacts(tmp_path: Path) -> None:
    bundle = build_random_init_control_bundle(probe_n=256)
    plane_results = {}
    for p_spec in ("pca", "xy", "rand99"):
        _, _, e1, e2, sd1, sd2 = select_2plane(bundle.probes, p_spec, seed=99)
        assert abs(float(np.linalg.norm(e1)) - 1.0) < 1e-12
        assert abs(float(np.linalg.norm(e2)) - 1.0) < 1e-12
        assert abs(float(np.dot(e1, e2))) < 1e-12
        assert sd1 > 0.0 and sd2 > 0.0

        res = sweep_plane_and_jacobian(bundle, p_spec, grid_size=24, seed=99, device=torch.device("cpu"))
        p_tag = res["summary"]["plane"]
        png_p = tmp_path / f"{bundle.name}_plane-{p_tag}.png"
        render_parametric_surface_png(res, png_p)
        assert png_p.exists()
        assert p_tag in png_p.name
        with Image.open(png_p) as im:
            assert im.size == (1240, 860)
            assert im.mode == "RGB"
        plane_results[p_tag] = res

    exported = export_hyperspace_grid_and_viewer(plane_results, bundle.name, tmp_path)
    assert Path(exported["sampler_js"]).exists()
    assert Path(exported["viewer_html"]).exists()
    grid_obj = json.loads(Path(exported["grid_jsons"]["pca"]).read_text(encoding="utf-8"))
    assert grid_obj["plane"] == "pca"
    assert len(grid_obj["xyz"]) == 24

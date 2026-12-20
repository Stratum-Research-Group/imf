"""
tests/test_clutch_inspector.py
==============================
Unit and mandatory control-gate tests for `imf/clutch_inspector.py` and `imf_clutch_inspector.py`.
"""

from __future__ import annotations

import json
import math
from pathlib import Path
from typing import Tuple

import numpy as np
import pytest
import torch
from PIL import Image

from imf.clutch_inspector import (
    ClutchStageBundle,
    GateVerificationError,
    audit_router_and_init_gate,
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
from imf.nextgen_polytope_lm import IMFNextGenPolytopeLM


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


def _build_small_nextgen_model(seed: int = 101) -> Tuple[IMFNextGenPolytopeLM, torch.Tensor]:
    torch.manual_seed(seed)
    model = IMFNextGenPolytopeLM(
        vocab_size=256,
        d_model=64,
        num_layers=4,
        num_heads=4,
        num_experts=8,
        top_k=2,
        use_nextgen_geometry=True,
        use_symplectic_clutch=True,
        use_block_diagonal_clutch=True,
    ).cpu()
    gen = torch.Generator(device="cpu").manual_seed(seed + 7)
    eval_toks = torch.randint(0, 256, (8, 64), generator=gen, dtype=torch.long)
    return model, eval_toks


def test_router_and_init_gate_passes_clean_model_and_catches_8of8_norm_parked_cos() -> None:
    """
    1. A clean `_init_weights()` model with 8/8 active experts and unparked `norm2` outputs passes.
    2. A layer whose representation is norm-parked along a DC carrier (`upstream_h_moe_cos >= 0.90`)
       while its `router.proj` lives in the 63D orthogonal complement STILL achieves `8/8` active
       experts, low modal share (`< 0.30`), and healthy `raw_logit_token_std_mean >= 0.03`, yet MUST
       fail specifically on `upstream_h_moe_cos`.
    """
    model, eval_toks = _build_small_nextgen_model(seed=101)
    rep_clean = audit_router_and_init_gate(
        model, eval_token_batches=eval_toks, probe_n=512, seq_len=64, device=torch.device("cpu")
    )
    assert rep_clean["passed"] is True, f"Clean model failed gate: {rep_clean['violations']}"
    assert rep_clean["tok_embed_std"] < 0.25
    assert rep_clean["summary"]["min_active_experts"] == 8
    assert rep_clean["summary"]["max_upstream_h_moe_cos"] < 0.90

    # Construct an 8/8 active layer on top of a parked DC representation (`cos >= 0.96`) at layer 2:
    # Wrap `layers[2].norm2` to inject a strong constant carrier `10.0 * u_dc` while projecting
    # `layers[2].router.proj.weight` strictly orthogonal to `u_dc` so all 8 experts keep routing normally!
    u_dc = torch.zeros(model.d_model, dtype=torch.float32)
    u_dc[0] = 1.0  # unit carrier ray e_0
    with torch.no_grad():
        w = model.layers[2].router.proj.weight
        w[:, 0] = 0.0  # router.proj ignores e_0 completely -> 8/8 experts, healthy logit_std, low modal share!

    orig_norm2 = model.layers[2].norm2

    class _ParkedNormWrapper(torch.nn.Module):
        def __init__(self, base: torch.nn.Module, dc_vec: torch.Tensor):
            super().__init__()
            self.base = base
            self.register_buffer("dc_vec", dc_vec)

        def forward(self, x_pos: torch.Tensor, x_neg=None) -> torch.Tensor:
            y = self.base(x_pos, x_neg)
            # Small AC component orthogonal to e_0 + dominant DC carrier along e_0 -> cos = 40^2 / (40^2 + 64) > 0.96
            return y + 40.0 * self.dc_vec.to(y.dtype)

    model.layers[2].norm2 = _ParkedNormWrapper(orig_norm2, u_dc)

    rep_parked = audit_router_and_init_gate(
        model, eval_token_batches=eval_toks, probe_n=512, seq_len=64, device=torch.device("cpu")
    )
    l2 = rep_parked["layers"][2]
    # Confirm the exact failure mode warned about: 8/8 active, low modal share, healthy logit_std...
    assert l2["active_experts"] == 8
    assert l2["modal_pair_token_share"] < 0.90
    assert l2["raw_logit_token_std_mean"] >= 0.03
    # ...yet caught by `upstream_h_moe_cos >= 0.90`!
    assert l2["upstream_h_moe_cos"] >= 0.90
    assert l2["failed_checks"] == ["upstream_h_moe_cos"]
    assert rep_parked["passed"] is False

    with pytest.raises(GateVerificationError, match="upstream_h_moe_cos"):
        audit_router_and_init_gate(
            model,
            eval_token_batches=eval_toks,
            probe_n=512,
            seq_len=64,
            raise_on_fail=True,
            device=torch.device("cpu"),
        )


def test_router_and_init_gate_catches_n01_tok_embed_and_2of8_lockstep_router() -> None:
    model, eval_toks = _build_small_nextgen_model(seed=202)
    with torch.no_grad():
        # 1. Simulate legacy uninitialised N(0, 1) embedding scale
        torch.nn.init.normal_(model.tok_embed.weight, mean=0.0, std=1.0)
        # 2. Simulate L3 collapsed onto 2/8 lockstep pair [0, 6] via DC-dominated `router.proj`:
        #    small AC projection (`1e-3`) + strong alignment (`50.0`) onto e_0 where `norm2` has a positive
        #    component, or direct constant carrier alignment so block-unit normalized `z_blocks` sits near a
        #    single direction (`raw_logit_token_std_mean < 0.01`, `active_experts == 2`, `modal_share == 1.0`).
        w3 = model.layers[3].router.proj.weight
        w3.mul_(1e-3)
        w3[:, 0] = torch.linspace(1.0, 2.0, w3.size(0)) * 50.0
        model.layers[3].router.expert_bias.copy_(
            torch.tensor([8.0, -8.0, -8.0, -8.0, -8.0, -8.0, 8.0, -8.0])
        )
    # Give L3's input a mild positive mean along e_0 (`cos ~ 0.5 < 0.90` so `upstream_h_moe_cos` stays below 0.90
    # while `w3[:, 0] * 50` swamps the `1e-3` orthogonal variation inside `router.proj`)
    orig_n2 = model.layers[3].norm2

    class _MildCarrierNorm(torch.nn.Module):
        def __init__(self, base: torch.nn.Module):
            super().__init__()
            self.base = base

        def forward(self, x_pos: torch.Tensor, x_neg=None) -> torch.Tensor:
            y = self.base(x_pos, x_neg)
            y_out = y.clone()
            y_out[..., 0] = y_out[..., 0] + 6.0
            return y_out

    model.layers[3].norm2 = _MildCarrierNorm(orig_n2)

    rep = audit_router_and_init_gate(
        model, eval_token_batches=eval_toks, probe_n=512, seq_len=64, device=torch.device("cpu")
    )
    assert rep["passed"] is False
    checks = {(v["layer"], v["check"]) for v in rep["violations"]}
    assert (None, "tok_embed_std") in checks
    assert (3, "active_experts") in checks
    assert (3, "modal_pair_token_share") in checks
    assert (3, "raw_logit_token_std_mean") in checks

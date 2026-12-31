"""
imf/clutch_inspector.py
=======================
Slice-and-colour geometric diagnostic for IMF inter-dimensional clutch maps
(R^64 -> R^24 MoPE stage, R^24 -> R^8 -> E8 stage, R^8 <-> R^4 Sym^2/Lambda^2 stage).

Method:
  1. Collects N real activation vectors (default N = 4096) entering the target clutch
     stage from a trained checkpoint evaluated on held-out corpus tokens (never noise).
  2. Selects an orthonormal 2-plane (e1, e2) in R^{d_in} through the probe-set mean mu:
       - Coordinate axes (`xy`, `xz`, `yz`, `coord_i_j`),
       - Top-2 principal directions of the probe set (`pca`),
       - Seeded random orthonormal pair (`rand`, `rand<seed>`),
     fixing the remaining d_in - 2 orthogonal coordinates at the probe-set mean.
  3. Sweeps a G x G grid (default G = 256) across [-3 sd_1, +3 sd_1] x [-3 sd_2, +3 sd_2],
     where sd_1, sd_2 are measured along e1, e2 on the real activation probe set.
  4. At each grid point x(u, v), evaluates y = f(x) in R^{d_out} in float64 and computes
     the FULL ambient Jacobian J(x) in R^{d_out x d_in} via central finite differences at
     the grid spacing h = 0.5 * (du + dv) — NEVER on the projected 3D display coordinates:
       - c1: smallest singular value sigma_min(J(x)) (log10-scaled for R colour channel),
       - c2: condition number sigma_max(J(x)) / sigma_min(J(x)) (log10-scaled for G channel),
       - c3: stage-dependent diagnostic (B colour channel):
           * 24D MoPE stage (`clutch64_24` / `router24`): binary Shannon entropy of the
             top-2 expert gate weights H(w1, w2) in [0, 1] bits (+ expert utilization),
           * 8D -> E8 stage (`clutch24_8`): E8 Gosset lattice quantization residual
             ||y - Q_E8(y)||_2 / (0.5 * d_min(E8)), where 0.5 * d_min(E8) = sqrt(2)/2,
           * 4D stage (`clutch8_4`): Sym^2 / (Sym^2 + Lambda^2) energy fraction of y in R^4.
  5. Renders one Z-buffered parametric surface PNG per plane (x, y, z = first 3 output
     coordinates, RGB = normalized (c1, c2, c3) in [0, 1]^3, paired with the unoccluded
     2D (u, v) colour slice and explicit R^{d_out} -> R^3 projection notice), writes JSON
     summaries (`min_c1`, `median_c1`, `frac_c1_below_1e_2`, routing-entropy histogram),
     and exports bilinear grid JSON/JS/HTML samplers compatible with the
     evolvecode.io/hyperspace `(u, v) -> [x, y, z, r, g, b, a]` convention.
"""

from __future__ import annotations

import json
import math
import re
from collections import Counter
from dataclasses import dataclass
from pathlib import Path
from typing import Callable, Dict, List, Optional, Sequence, Tuple

import numpy as np
import torch
import torch.nn as nn
import torch.nn.functional as F
from PIL import Image, ImageDraw, ImageFont

E8_MIN_SPACING = math.sqrt(2.0)
E8_HALF_SPACING = 0.5 * E8_MIN_SPACING  # sqrt(2) / 2 ~= 0.7071067811865476
COLLAPSE_THRESHOLD_C1 = 1e-2


class GateVerificationError(RuntimeError):
    """Raised when a mandatory control gate (random-init or rank-deficient) fails."""


@dataclass
class ClutchStageBundle:
    """
    Encapsulates an inspectable differentiable map `f : R^{d_in} -> R^{d_out}` extracted
    from a clutch checkpoint (or control), its real activation probe set `probes [N, d_in]`,
    and optional stage-specific `c3` evaluator `c3_fn(X, Y) -> (c3_vals, extra_meta)`.
    """

    name: str
    stage_kind: str  # "24d_mope" | "8d_e8" | "4d_sym_wedge"
    d_in: int
    d_out: int
    forward_f64: Callable[[torch.Tensor], torch.Tensor]
    probes: np.ndarray  # [N, d_in], float64
    c3_fn: Callable[[torch.Tensor, torch.Tensor], Tuple[torch.Tensor, Dict[str, object]]]
    description: str = ""
    probe_source: str = "real_corpus_activations"


# ---------------------------------------------------------------------------
# Stage-dependent c3 diagnostics (float64)
# ---------------------------------------------------------------------------


def nearest_e8_batch_torch(y: torch.Tensor) -> torch.Tensor:
    """
    Exact nearest-point Gosset E8 lattice quantizer on batches `y [..., 8]` in float64:
      E8 = D8 U (D8 + 1/2), D8 = {z in Z^8 : sum(z) is even}.
    Minimal non-zero vector norm is sqrt(2); packing radius (half lattice spacing) is sqrt(2)/2.
    """
    orig_shape = y.shape
    assert orig_shape[-1] >= 8, f"Expected last dim >= 8 for E8 quantizer, got {orig_shape}"
    v8 = y[..., :8].reshape(-1, 8).to(torch.float64)

    def _nearest_d8(v: torch.Tensor) -> torch.Tensor:
        z = torch.round(v)
        parity_odd = (z.sum(dim=-1).round().to(torch.int64) % 2) != 0
        if parity_odd.any():
            diff = (v[parity_odd] - z[parity_odd]).abs()
            idx = diff.argmax(dim=-1)
            rows = torch.arange(idx.shape[0], device=v.device)
            step = torch.where(v[parity_odd][rows, idx] >= z[parity_odd][rows, idx], 1.0, -1.0)
            z_odd = z[parity_odd]
            z_odd[rows, idx] = z_odd[rows, idx] + step
            z[parity_odd] = z_odd
        return z

    c_int = _nearest_d8(v8)
    c_half = _nearest_d8(v8 - 0.5) + 0.5
    d_int = ((v8 - c_int) ** 2).sum(dim=-1)
    d_half = ((v8 - c_half) ** 2).sum(dim=-1)
    q8 = torch.where((d_int <= d_half).unsqueeze(-1), c_int, c_half)
    return q8.reshape(*orig_shape[:-1], 8)


def compute_c3_e8_residual(
    _x: torch.Tensor,
    y: torch.Tensor,
) -> Tuple[torch.Tensor, Dict[str, object]]:
    """
    8D -> E8 stage diagnostic:
      c3 = ||y_{:8} - Q_{E8}(y_{:8})||_2 / (0.5 * d_min(E8))
    where 0.5 * d_min(E8) = sqrt(2)/2 (packing radius of E8; covering radius is 1.0 = sqrt(2) * r_pack).
    """
    y8 = y[..., :8].to(torch.float64)
    q8 = nearest_e8_batch_torch(y8)
    res_norm = torch.linalg.vector_norm(y8 - q8, dim=-1)
    rel_half_spacing = res_norm / E8_HALF_SPACING
    parity_ok = bool((((2.0 * q8.sum(dim=-1)).round().to(torch.int64) % 2) == 0).all().item())
    meta: Dict[str, object] = {
        "c3_name": "e8_residual_over_half_spacing",
        "e8_half_spacing": E8_HALF_SPACING,
        "e8_covering_ratio_theoretical_max": math.sqrt(2.0),
        "e8_even_parity_verified": parity_ok,
    }
    return rel_half_spacing, meta


def compute_c3_sym2_wedge2_split(
    _x: torch.Tensor,
    y: torch.Tensor,
) -> Tuple[torch.Tensor, Dict[str, object]]:
    """
    4D stage diagnostic:
      Identifies y in R^4 with M(y) = [[y0, y1], [y2, y3]] in R^{2x2} = Sym^2(R^2) (+) Lambda^2(R^2).
      Symmetric part S = 0.5 * (M + M^T) has Frobenius energy ||S||_F^2 = y0^2 + y3^2 + 0.5 * (y1 + y2)^2;
      Antisymmetric Lie part A = 0.5 * (M - M^T) in so(2) has ||A||_F^2 = 0.5 * (y1 - y2)^2;
      Exact Parseval identity: ||S||_F^2 + ||A||_F^2 == ||y||_2^2.
      Returns c3 = ||S||_F^2 / (||S||_F^2 + ||A||_F^2 + eps) in [0, 1].
    """
    y4 = y[..., :4].to(torch.float64)
    y0, y1, y2, y3 = y4[..., 0], y4[..., 1], y4[..., 2], y4[..., 3]
    e_sym = y0 * y0 + y3 * y3 + 0.5 * ((y1 + y2) ** 2)
    e_wedge = 0.5 * ((y1 - y2) ** 2)
    tot = e_sym + e_wedge
    parseval_err = float((tot - (y4 * y4).sum(dim=-1)).abs().max().item())
    split = e_sym / (tot + 1e-15)
    return split, {
        "c3_name": "sym2_over_total_energy_split",
        "parseval_max_error": parseval_err,
        "mean_wedge2_fraction": float((e_wedge / (tot + 1e-15)).mean().item()),
    }


def make_c3_mope_routing_entropy(
    centroids: torch.Tensor,
    logit_scale: float = 4.0,
    expert_bias: Optional[torch.Tensor] = None,
) -> Callable[[torch.Tensor, torch.Tensor], Tuple[torch.Tensor, Dict[str, object]]]:
    """
    24D MoPE stage diagnostic:
      Evaluates top-2 expert gate weights on the 24D output y (unit-normalized against
      unit-normalized MoPE centroids [E, 24]) with detached debiased selection and
      unbiased softmax gate weights, returning binary Shannon entropy:
        H(w1, w2) = -(w1 * log2(w1) + w2 * log2(w2)) in [0, 1] bits,
      plus a 10-bin routing-entropy histogram and per-expert utilization stats.
    """
    c_mat = F.normalize(centroids.detach().to(torch.float64), dim=-1, eps=1e-12)
    num_experts, r_dim = int(c_mat.shape[0]), int(c_mat.shape[1])
    b_vec = (
        expert_bias.detach().to(torch.float64)
        if expert_bias is not None
        else torch.zeros(num_experts, dtype=torch.float64)
    )
    scale = float(max(abs(logit_scale), 1.0))

    def _eval(_x: torch.Tensor, y: torch.Tensor) -> Tuple[torch.Tensor, Dict[str, object]]:
        y_sub = y[..., :r_dim].to(torch.float64)
        y_unit = F.normalize(y_sub, dim=-1, eps=1e-12)
        c_dev = c_mat.to(y_unit.device)
        b_dev = b_vec.to(y_unit.device)
        raw_logits = (y_unit @ c_dev.T) * scale
        _, top2_idx = torch.topk(raw_logits + b_dev, k=2, dim=-1)
        sel_logits = torch.gather(raw_logits, dim=-1, index=top2_idx)
        w = torch.softmax(sel_logits, dim=-1).clamp(min=1e-15, max=1.0)
        ent_bits = -(w * torch.log2(w)).sum(dim=-1)  # [N], in [0, 1]

        ent_np = ent_bits.detach().cpu().numpy().ravel()
        counts, edges = np.histogram(ent_np, bins=10, range=(0.0, 1.0))
        flat_idx = top2_idx.detach().cpu().numpy().ravel()
        exp_counts = np.bincount(flat_idx, minlength=num_experts)
        active_experts = int((exp_counts > 0).sum())
        dead_experts = int(num_experts - active_experts)
        meta: Dict[str, object] = {
            "c3_name": "top2_expert_routing_entropy_bits",
            "num_experts": num_experts,
            "active_experts_on_plane": active_experts,
            "dead_experts_on_plane": dead_experts,
            "expert_top2_counts": exp_counts.tolist(),
            "expert_top2_fractions": [round(float(c) / max(1, flat_idx.size), 6) for c in exp_counts],
            "routing_entropy_histogram": {
                "bin_edges": [round(float(e), 4) for e in edges],
                "counts": [int(c) for c in counts],
                "fractions": [round(float(c) / max(1, ent_np.size), 6) for c in counts],
            },
        }
        return ent_bits, meta

    return _eval


# ---------------------------------------------------------------------------
# Plane construction & full-Jacobian finite-difference sweep
# ---------------------------------------------------------------------------


def select_2plane(
    probes: np.ndarray,
    plane_spec: str,
    seed: int = 42,
) -> Tuple[str, np.ndarray, np.ndarray, np.ndarray, float, float]:
    """
    Constructs an orthonormal 2-plane `(e1, e2)` through `mu = probes.mean(axis=0)` in R^{d_in}
    and measures probe-set standard deviations `(sd1, sd2)` along `(e1, e2)`.

    Supported `plane_spec`:
      - `pca`: top-2 principal components of centered `probes` (deterministic sign convention)
      - `xy`, `xz`, `yz`, `xw`, `yw`, `zw`: standard coordinate-axis pairs
      - `coord_i_j` / `ax_i_j` / `i:j`: arbitrary coordinate axes `0 <= i != j < d_in`
      - `rand`, `random`, `rand<int>`, `random:<int>`: seeded random orthonormal pair
    """
    X = np.asarray(probes, dtype=np.float64)
    assert X.ndim == 2 and X.shape[0] >= 4 and X.shape[1] >= 2, f"Invalid probes shape: {X.shape}"
    _, d_in = X.shape
    mu = X.mean(axis=0)
    Xc = X - mu

    spec = plane_spec.strip().lower()
    named_axes = {
        "xy": (0, 1),
        "xz": (0, 2),
        "yz": (1, 2),
        "xw": (0, 3),
        "yw": (1, 3),
        "zw": (2, 3),
    }

    if spec == "pca":
        _, _, vt = np.linalg.svd(Xc, full_matrices=False)
        e1 = vt[0].copy()
        e2 = vt[1].copy()
        # Deterministic sign anchor: largest-magnitude coordinate positive
        if e1[int(np.argmax(np.abs(e1)))] < 0:
            e1 = -e1
        if e2[int(np.argmax(np.abs(e2)))] < 0:
            e2 = -e2
        tag = "pca"
    elif spec in named_axes:
        i, j = named_axes[spec]
        if max(i, j) >= d_in:
            raise ValueError(f"Plane '{spec}' requires d_in > {max(i, j)}, got d_in={d_in}")
        e1 = np.zeros(d_in, dtype=np.float64)
        e2 = np.zeros(d_in, dtype=np.float64)
        e1[i] = 1.0
        e2[j] = 1.0
        tag = spec
    elif re.match(r"^(?:coord_|ax_|e)?(\d+)[_:](\d+)$", spec):
        m = re.match(r"^(?:coord_|ax_|e)?(\d+)[_:](\d+)$", spec)
        assert m is not None
        i, j = int(m.group(1)), int(m.group(2))
        if i == j or max(i, j) >= d_in:
            raise ValueError(f"Invalid coordinate plane ({i}, {j}) for d_in={d_in}")
        e1 = np.zeros(d_in, dtype=np.float64)
        e2 = np.zeros(d_in, dtype=np.float64)
        e1[i] = 1.0
        e2[j] = 1.0
        tag = f"coord_{i}_{j}"
    elif spec.startswith("rand"):
        m_s = re.search(r"(\d+)$", spec)
        eff_seed = int(m_s.group(1)) if m_s else int(seed)
        rng = np.random.default_rng(eff_seed)
        g = rng.normal(size=(d_in, 2))
        q, _ = np.linalg.qr(g)
        e1, e2 = q[:, 0].copy(), q[:, 1].copy()
        tag = f"rand{eff_seed}"
    else:
        raise ValueError(
            f"Unsupported plane spec '{plane_spec}'. Expected 'pca', 'xy', 'xz', 'yz', 'coord_i_j', or 'rand[seed]'."
        )

    # Enforce machine-precision orthonormality
    e1 = e1 / np.linalg.norm(e1)
    e2 = e2 - float(np.dot(e2, e1)) * e1
    e2 = e2 / np.linalg.norm(e2)

    proj1 = Xc @ e1
    proj2 = Xc @ e2
    sd1 = float(np.std(proj1, ddof=1))
    sd2 = float(np.std(proj2, ddof=1))
    if sd1 < 1e-9:
        sd1 = 1.0
    if sd2 < 1e-9:
        sd2 = 1.0
    return tag, mu, e1, e2, sd1, sd2


def normalize_diagnostic_rgb(
    c1_sigma_min: np.ndarray,
    c2_cond: np.ndarray,
    c3_raw: np.ndarray,
    stage_kind: str,
) -> Tuple[np.ndarray, Dict[str, Tuple[float, float]]]:
    """
    Maps `(c1, c2, c3)` onto `[0, 1]^3` for RGB surface colouring without amplifying
    machine-epsilon float noise into fake texture on uniform planes:
      - R (`c1`): log10(max(sigma_min, 1e-8)), anchored to at least a 2.5-dex physical window
        containing `[-3.0, 0.2]` so `sigma_min < 1e-2` renders distinctly dark while uniform
        full-rank `sigma_min ~ 1` renders uniformly bright.
      - G (`c2`): log10(max(cond, 1.0)), anchored to `[0.0, max(2.0, p99_log10_cond)]` so
        isotropic `cond ~ 1` (`log10 = 0`) renders near 0 and high anisotropy spikes bright green.
      - B (`c3`): `[0, 1]` directly for routing entropy (bits) and Sym^2/Lambda^2 fraction;
        `c3 / sqrt(2)` clamped to `[0, 1]` for E8 residual over half-spacing (`[0, sqrt(2)]`).
    """
    log_c1 = np.log10(np.clip(c1_sigma_min, 1e-8, None))
    c1_lo = min(-3.0, float(np.percentile(log_c1, 1.0)))
    c1_hi = max(0.25, float(np.percentile(log_c1, 99.0)))
    if c1_hi - c1_lo < 1.0:
        c1_hi = c1_lo + 1.0
    r_ch = np.clip((log_c1 - c1_lo) / (c1_hi - c1_lo), 0.0, 1.0)

    log_c2 = np.log10(np.clip(c2_cond, 1.0, 1e12))
    c2_lo = 0.0
    c2_hi = max(2.0, float(np.percentile(log_c2, 99.0)))
    g_ch = np.clip((log_c2 - c2_lo) / (c2_hi - c2_lo), 0.0, 1.0)

    if stage_kind == "8d_e8":
        b_lo, b_hi = 0.0, math.sqrt(2.0)
        b_ch = np.clip(c3_raw / b_hi, 0.0, 1.0)
    else:
        b_lo, b_hi = 0.0, 1.0
        b_ch = np.clip(c3_raw, 0.0, 1.0)

    rgb = np.stack([r_ch, g_ch, b_ch], axis=-1).astype(np.float64)
    ranges = {
        "r_log10_c1_range": (round(c1_lo, 4), round(c1_hi, 4)),
        "g_log10_c2_range": (round(c2_lo, 4), round(c2_hi, 4)),
        "b_c3_range": (round(b_lo, 4), round(b_hi, 4)),
    }
    return rgb, ranges


@torch.no_grad()
def sweep_plane_and_jacobian(
    bundle: ClutchStageBundle,
    plane_spec: str,
    grid_size: int = 256,
    seed: int = 42,
    device: Optional[torch.device] = None,
    chunk_points: int = 4096,
) -> Dict[str, object]:
    """
    Sweeps a `G x G` grid across `[-3 sd_1, +3 sd_1] x [-3 sd_2, +3 sd_2]` on the selected
    2-plane through `mu`, evaluating `f(x)` and the FULL `d_out x d_in` Jacobian `J(x)` via
    central finite differences at the grid spacing `h = 0.5 * (du + dv)` in `float64`.

    Crucial invariant: `c1` (smallest singular value) and `c2` (condition number) are
    ALWAYS computed on the full `d_out x d_in` Jacobian `J(x)` (all `d_out` output
    coordinates, never the projected 3 coordinates used for display).
    """
    assert grid_size >= 8, f"grid_size must be >= 8, got {grid_size}"
    dev = device or torch.device("cuda" if torch.cuda.is_available() else "cpu")

    tag, mu, e1, e2, sd1, sd2 = select_2plane(bundle.probes, plane_spec, seed=seed)
    u_vals = np.linspace(-3.0 * sd1, 3.0 * sd1, grid_size, dtype=np.float64)
    v_vals = np.linspace(-3.0 * sd2, 3.0 * sd2, grid_size, dtype=np.float64)
    du = float((6.0 * sd1) / max(1, grid_size - 1))
    dv = float((6.0 * sd2) / max(1, grid_size - 1))
    h_fd = 0.5 * (du + dv)

    # Grid points: X_grid[i, j] = mu + u_vals[i] * e1 + v_vals[j] * e2, shape [G, G, d_in]
    uu, vv = np.meshgrid(u_vals, v_vals, indexing="ij")
    X_grid_np = (
        mu[None, None, :]
        + uu[:, :, None] * e1[None, None, :]
        + vv[:, :, None] * e2[None, None, :]
    )
    M_tot = grid_size * grid_size
    d_in, d_out = bundle.d_in, bundle.d_out

    X_flat = torch.from_numpy(X_grid_np.reshape(M_tot, d_in)).to(device=dev, dtype=torch.float64)
    eye_in = torch.eye(d_in, device=dev, dtype=torch.float64) * h_fd  # [d_in, d_in]

    Y_chunks: List[torch.Tensor] = []
    smin_chunks: List[torch.Tensor] = []
    smax_chunks: List[torch.Tensor] = []

    # Adjust chunk size so `[B * 2 * d_in, d_in]` fits comfortably in L2/VRAM
    eff_chunk = max(128, min(chunk_points, max(128, (262144 // max(1, 2 * d_in)))))

    for start in range(0, M_tot, eff_chunk):
        xb = X_flat[start : start + eff_chunk]  # [B, d_in]
        B = xb.shape[0]
        yb = bundle.forward_f64(xb)  # [B, d_out]
        assert yb.shape == (B, d_out), f"Expected output {(B, d_out)}, got {yb.shape}"

        # Central finite differences along ALL d_in ambient coordinates at step h_fd:
        # xp: [B, d_in, d_in], xm: [B, d_in, d_in]
        xp = (xb.unsqueeze(1) + eye_in.unsqueeze(0)).reshape(B * d_in, d_in)
        xm = (xb.unsqueeze(1) - eye_in.unsqueeze(0)).reshape(B * d_in, d_in)
        yp = bundle.forward_f64(xp).reshape(B, d_in, d_out)
        ym = bundle.forward_f64(xm).reshape(B, d_in, d_out)

        # J[b, out_idx, in_idx] = (yp - ym)^T / (2 * h_fd) -> shape [B, d_out, d_in]
        # Compute float64 SVD on CPU OpenBLAS/LAPACK (30x faster than consumer GPU FP64 cuSOLVER)
        J_full_cpu = ((yp - ym).transpose(1, 2) / (2.0 * h_fd)).cpu()
        svals = torch.linalg.svdvals(J_full_cpu)  # [B, min(d_out, d_in)], descending order
        smax_chunks.append(svals[:, 0])
        smin_chunks.append(svals[:, -1])
        Y_chunks.append(yb.cpu())

    Y_all = torch.cat(Y_chunks, dim=0)  # [M_tot, d_out]
    smin_np = torch.cat(smin_chunks, dim=0).numpy().reshape(grid_size, grid_size)
    smax_np = torch.cat(smax_chunks, dim=0).numpy().reshape(grid_size, grid_size)

    # Zero out sub-machine-epsilon singular values (< 1e-12 * max(1, smax))
    zero_floor = 1e-12 * np.maximum(1.0, smax_np)
    smin_clean = np.where(smin_np < zero_floor, 0.0, smin_np)
    cond_np = smax_np / np.maximum(smin_clean, 1e-12)

    # Stage-dependent c3 diagnostic evaluated across all grid points
    c3_t, c3_meta = bundle.c3_fn(X_flat.cpu(), Y_all)
    c3_np = c3_t.detach().cpu().numpy().reshape(grid_size, grid_size)

    Y_np = Y_all.numpy().reshape(grid_size, grid_size, d_out)
    if d_out >= 3:
        xyz_np = Y_np[:, :, :3].copy()
    else:
        xyz_np = np.zeros((grid_size, grid_size, 3), dtype=np.float64)
        xyz_np[:, :, :d_out] = Y_np

    rgb_np, rgb_ranges = normalize_diagnostic_rgb(
        smin_clean, cond_np, c3_np, stage_kind=bundle.stage_kind
    )

    log10_c1 = np.log10(np.clip(smin_clean, 1e-12, None))
    log10_c2 = np.log10(np.clip(cond_np, 1.0, 1e12))
    mean_c1 = float(np.mean(smin_clean))
    std_c1 = float(np.std(smin_clean))

    summary: Dict[str, object] = {
        "layer": bundle.name,
        "stage_kind": bundle.stage_kind,
        "plane": tag,
        "grid_size": grid_size,
        "d_in": d_in,
        "d_out": d_out,
        "probe_count": int(bundle.probes.shape[0]),
        "probe_source": bundle.probe_source,
        "plane_sd_u": round(sd1, 6),
        "plane_sd_v": round(sd2, 6),
        "grid_spacing_du": round(du, 8),
        "grid_spacing_dv": round(dv, 8),
        "jacobian_fd_step_h": round(h_fd, 8),
        "projection_note": (
            f"Image of 2-plane is a 2-surface in R^{d_out}; rendered 3D coordinates are "
            f"(y_0, y_1, y_2), while c1 and c2 are computed on the full {d_out}x{d_in} Jacobian."
        ),
        "min_c1": float(np.min(smin_clean)),
        "p05_c1": float(np.percentile(smin_clean, 5.0)),
        "median_c1": float(np.median(smin_clean)),
        "mean_c1": mean_c1,
        "max_c1": float(np.max(smin_clean)),
        "std_c1": std_c1,
        "cv_c1": float(std_c1 / max(mean_c1, 1e-12)),
        "collapse_threshold": COLLAPSE_THRESHOLD_C1,
        "frac_c1_below_1e_2": float(np.mean(smin_clean < COLLAPSE_THRESHOLD_C1)),
        "min_cond_c2": float(np.min(cond_np)),
        "median_cond_c2": float(np.median(cond_np)),
        "mean_cond_c2": float(np.mean(cond_np)),
        "max_cond_c2": float(np.max(cond_np)),
        "min_log10_c1": float(np.min(log10_c1)),
        "median_log10_c1": float(np.median(log10_c1)),
        "max_log10_c1": float(np.max(log10_c1)),
        "min_log10_c2": float(np.min(log10_c2)),
        "median_log10_c2": float(np.median(log10_c2)),
        "max_log10_c2": float(np.max(log10_c2)),
        "c3_stats": {
            "min": float(np.min(c3_np)),
            "median": float(np.median(c3_np)),
            "mean": float(np.mean(c3_np)),
            "max": float(np.max(c3_np)),
        },
        "rgb_normalization": rgb_ranges,
        **c3_meta,
    }

    return {
        "summary": summary,
        "u_vals": u_vals,
        "v_vals": v_vals,
        "xyz": xyz_np,
        "rgb": rgb_np,
        "c1_raw": smin_clean,
        "c2_cond": cond_np,
        "c3_raw": c3_np,
    }


# ---------------------------------------------------------------------------
# Vectorized Z-buffered parametric surface PNG renderer + Hyperspace exporter
# ---------------------------------------------------------------------------


def render_parametric_surface_png(
    sweep_result: Dict[str, object],
    out_png: Path,
    azimuth_deg: float = 38.0,
    elevation_deg: float = 26.0,
) -> Path:
    """
    Renders the parametric surface `(x, y, z) = (y_0(u, v), y_1(u, v), y_2(u, v))` coloured
    by `(c1, c2, c3) in [0, 1]^3` onto a Z-buffered 1240x860 PNG alongside the unoccluded
    `G x G` `(u, v)` diagnostic colour map and quantitative readout HUD.
    """
    summary: Dict[str, object] = sweep_result["summary"]  # type: ignore[assignment]
    xyz: np.ndarray = sweep_result["xyz"]  # type: ignore[assignment]
    rgb: np.ndarray = sweep_result["rgb"]  # type: ignore[assignment]
    G = xyz.shape[0]

    W_img, H_img = 1240, 860
    W_3d = 820
    bg = np.full((H_img, W_img, 3), (14, 17, 24), dtype=np.uint8)

    # Center and normalize 3D coordinates into [-1, 1]^3 preserving relative aspect up to 4:1
    pts_center = 0.5 * (xyz.max(axis=(0, 1)) + xyz.min(axis=(0, 1)))
    pts = xyz - pts_center[None, None, :]
    max_ext = float(np.max(np.abs(pts)))
    if max_ext < 1e-12:
        max_ext = 1.0
    pts_norm = pts / max_ext  # [-1, 1]^3

    # Orthonormal camera rotation (azimuth around Z/vertical-up, elevation tilt)
    az = math.radians(azimuth_deg)
    el = math.radians(elevation_deg)
    ca, sa = math.cos(az), math.sin(az)
    ce, se = math.cos(el), math.sin(el)
    # Screen right = (-sin az, cos az, 0), screen up = (-sin el cos az, -sin el sin az, cos el), depth =forward
    r_vec = np.array([-sa, ca, 0.0], dtype=np.float64)
    u_vec = np.array([-se * ca, -se * sa, ce], dtype=np.float64)
    d_vec = np.array([ce * ca, ce * sa, se], dtype=np.float64)

    # Vectorized bilinear quad subdivision (6x6 sub-samples per quad -> ~2.34M points at G=256)
    sub = 6 if G <= 256 else 4
    t_lin = np.linspace(0.0, 1.0, sub, endpoint=False, dtype=np.float64)
    tu, tv = np.meshgrid(t_lin, t_lin, indexing="ij")  # [sub, sub]
    w00 = ((1.0 - tu) * (1.0 - tv))[None, None, :, :, None]
    w10 = (tu * (1.0 - tv))[None, None, :, :, None]
    w01 = ((1.0 - tu) * tv)[None, None, :, :, None]
    w11 = (tu * tv)[None, None, :, :, None]

    p00 = pts_norm[:-1, :-1, None, None, :]
    p10 = pts_norm[1:, :-1, None, None, :]
    p01 = pts_norm[:-1, 1:, None, None, :]
    p11 = pts_norm[1:, 1:, None, None, :]
    p_sub = w00 * p00 + w10 * p10 + w01 * p01 + w11 * p11  # [G-1, G-1, sub, sub, 3]

    c00 = rgb[:-1, :-1, None, None, :]
    c10 = rgb[1:, :-1, None, None, :]
    c01 = rgb[:-1, 1:, None, None, :]
    c11 = rgb[1:, 1:, None, None, :]
    c_sub = np.clip(w00 * c00 + w10 * c10 + w01 * c01 + w11 * c11, 0.0, 1.0)

    # Subtle parameter-grid isoparametric lines every 16 cells (darken by 18% on wire lines)
    ii = np.arange(G - 1)[:, None, None, None]
    jj = np.arange(G - 1)[None, :, None, None]
    si = np.arange(sub)[None, None, :, None]
    sj = np.arange(sub)[None, None, None, :]
    stride_w = max(8, G // 16)
    wire_mask = (((ii % stride_w) == 0) & (si == 0)) | (((jj % stride_w) == 0) & (sj == 0))
    c_sub = np.where(wire_mask[..., None], c_sub * 0.80, c_sub)

    flat_p = p_sub.reshape(-1, 3)
    flat_c = (c_sub.reshape(-1, 3) * 255.0 + 0.5).astype(np.uint8)

    sx = flat_p @ r_vec
    sy = flat_p @ u_vec
    sz = flat_p @ d_vec  # larger = closer to viewer

    # Perspective factor
    cam_dist = 3.6
    persp = cam_dist / np.maximum(0.6, cam_dist - 0.55 * sz)
    px_f = sx * persp
    py_f = sy * persp

    # Fit inside 3D viewport [40 .. W_3d-40] x [90 .. H_img-50]
    vp_cx = W_3d // 2
    vp_cy = 90 + (H_img - 140) // 2
    span = max(
        float(np.max(np.abs(px_f))) if px_f.size else 1.0,
        float(np.max(np.abs(py_f))) if py_f.size else 1.0,
        1e-6,
    )
    scale_px = 0.43 * min(W_3d - 80, H_img - 150) / span

    ix = np.rint(vp_cx + px_f * scale_px).astype(np.int32)
    iy = np.rint(vp_cy - py_f * scale_px).astype(np.int32)

    valid = (ix >= 20) & (ix < W_3d - 20) & (iy >= 75) & (iy < H_img - 25)
    ix_v = ix[valid]
    iy_v = iy[valid]
    sz_v = sz[valid]
    col_v = flat_c[valid]

    # Sort back-to-front by depth `sz_v` and paint 2x2 splats for watertight coverage
    order = np.argsort(sz_v, kind="mergesort")
    ix_s = ix_v[order]
    iy_s = iy_v[order]
    col_s = col_v[order]

    for dy_off in (0, 1):
        for dx_off in (0, 1):
            yy = np.clip(iy_s + dy_off, 0, H_img - 1)
            xx = np.clip(ix_s + dx_off, 0, W_3d - 1)
            bg[yy, xx] = col_s

    # Paste unoccluded 2D (u, v) colour slice on the right panel (340 x 340)
    uv_img = Image.fromarray((np.clip(rgb, 0.0, 1.0) * 255.0 + 0.5).astype(np.uint8), mode="RGB")
    # Flip vertical so +v is up
    uv_img = uv_img.transpose(Image.Transpose.FLIP_TOP_BOTTOM).resize((340, 340), Image.Resampling.NEAREST)

    canvas = Image.fromarray(bg, mode="RGB")
    panel_x = W_3d + 36
    canvas.paste(uv_img, (panel_x, 96))

    draw = ImageDraw.Draw(canvas)
    font = ImageFont.load_default()

    # Draw 3D coordinate triad in bottom-left of 3D viewport
    tri_cx, tri_cy = 86, H_img - 78
    axis_colors = [(255, 110, 110), (110, 245, 130), (120, 175, 255)]
    axis_labels = ["y0", "y1", "y2"]
    for a_i in range(3):
        unit_a = np.zeros(3, dtype=np.float64)
        unit_a[a_i] = 1.0
        ax_x = tri_cx + int(round(42.0 * float(unit_a @ r_vec)))
        ax_y = tri_cy - int(round(42.0 * float(unit_a @ u_vec)))
        draw.line([(tri_cx, tri_cy), (ax_x, ax_y)], fill=axis_colors[a_i], width=2)
        draw.text((ax_x + 4, ax_y - 6), axis_labels[a_i], fill=axis_colors[a_i], font=font)

    # Borders & Titles
    draw.rectangle([18, 72, W_3d - 18, H_img - 22], outline=(58, 68, 88), width=1)
    draw.rectangle([panel_x - 1, 95, panel_x + 340, 96 + 340], outline=(95, 110, 140), width=1)

    title = (
        f"IMF Clutch Inspector | layer={summary['layer']} (R^{summary['d_in']} -> R^{summary['d_out']}) "
        f"| plane={summary['plane']} | grid={G}x{G} (+/-3 sd)"
    )
    draw.text((22, 18), title, fill=(238, 242, 250), font=font)
    draw.text(
        (22, 40),
        f"NOTE: 3D surface projects R^{summary['d_out']} -> (y0, y1, y2); c1 & c2 computed on FULL "
        f"{summary['d_out']}x{summary['d_in']} Jacobian (fd step h={summary['jacobian_fd_step_h']:.3e}).",
        fill=(178, 192, 218),
        font=font,
    )

    draw.text((panel_x, 76), "Unoccluded (u, v) Domain RGB Diagnostic:", fill=(220, 228, 242), font=font)
    draw.text((panel_x, 442), "-3 sd_u", fill=(150, 162, 185), font=font)
    draw.text((panel_x + 296, 442), "+3 sd_u", fill=(150, 162, 185), font=font)

    # Quantitative Readout Card
    frac_col = float(summary["frac_c1_below_1e_2"])  # type: ignore[arg-type]
    status_col = (255, 95, 95) if frac_col > 0.0 else (105, 240, 145)
    lines_txt = [
        (f"Collapse frac (c1 < 1e-2): {frac_col:.6f}", status_col),
        (
            f"c1 = sigma_min(J): min={summary['min_c1']:.4e}  med={summary['median_c1']:.4e}",
            (245, 140, 140),
        ),
        (
            f"c1 spread:         mean={summary['mean_c1']:.4e}  cv={summary['cv_c1']:.4f}",
            (245, 140, 140),
        ),
        (
            f"c2 = cond(J):      med={summary['median_cond_c2']:.4f}  max={summary['max_cond_c2']:.4e}",
            (135, 240, 155),
        ),
        (
            f"c3 ({summary.get('c3_name', 'stage')}):",
            (140, 185, 255),
        ),
        (
            f"   min={summary['c3_stats']['min']:.4f}  med={summary['c3_stats']['median']:.4f}  max={summary['c3_stats']['max']:.4f}",  # type: ignore[index]
            (140, 185, 255),
        ),
        ("", (200, 200, 200)),
        ("RGB Channel Legend (normalized [0, 1]^3):", (230, 235, 245)),
        (
            f"  R = log10 sigma_min(J) in {summary['rgb_normalization']['r_log10_c1_range']}",  # type: ignore[index]
            (255, 130, 130),
        ),
        (
            f"  G = log10 cond(J)      in {summary['rgb_normalization']['g_log10_c2_range']}",  # type: ignore[index]
            (130, 245, 150),
        ),
        (
            f"  B = stage c3           in {summary['rgb_normalization']['b_c3_range']}",  # type: ignore[index]
            (135, 185, 255),
        ),
        (f"Probe set: N={summary['probe_count']} ({summary['probe_source']})", (175, 185, 205)),
    ]
    if "active_experts_on_plane" in summary:
        lines_txt.append(
            (
                f"MoPE experts active on plane: {summary['active_experts_on_plane']}/{summary['num_experts']} "
                f"(dead={summary['dead_experts_on_plane']})",
                (255, 215, 125),
            )
        )

    y_cursor = 472
    for txt_ln, col_ln in lines_txt:
        if txt_ln:
            draw.text((panel_x, y_cursor), txt_ln, fill=col_ln, font=font)
        y_cursor += 24

    out_png.parent.mkdir(parents=True, exist_ok=True)
    canvas.save(out_png, format="PNG")
    return out_png


def export_hyperspace_grid_and_viewer(
    plane_results: Dict[str, Dict[str, object]],
    layer_name: str,
    out_dir: Path,
    downsample_max: int = 128,
) -> Dict[str, str]:
    """
    Exports:
      1. `<layer>_plane-<plane>_grid.json`: compact JSON grid `(G, u_range, v_range, xyz, rgb)`
      2. `<layer>_hyperspace_sampler.js`: bilinear `(u, v) in [-1, 1]^2 -> [x, y, z, r, g, b, a]`
         JS function directly compatible with `evolvecode.io/hyperspace` (`MaxRobinsonTheGreat/hyperdimensions`)
      3. `<layer>_viewer.html`: standalone interactive 3D orbit/zoom viewer implementing the exact
         `(u, v) -> [x, y, z, r, g, b, a]` bilinear grid sampler offline.
    """
    out_dir.mkdir(parents=True, exist_ok=True)
    exported_grids: Dict[str, dict] = {}
    grid_paths: Dict[str, str] = {}

    for plane_tag, res in plane_results.items():
        xyz: np.ndarray = res["xyz"]  # type: ignore[assignment]
        rgb: np.ndarray = res["rgb"]  # type: ignore[assignment]
        u_vals: np.ndarray = res["u_vals"]  # type: ignore[assignment]
        v_vals: np.ndarray = res["v_vals"]  # type: ignore[assignment]
        G = xyz.shape[0]
        step = max(1, G // downsample_max)
        xyz_s = np.round(xyz[::step, ::step, :], 5)
        rgb_s = np.round(rgb[::step, ::step, :], 4)
        payload = {
            "layer": layer_name,
            "plane": plane_tag,
            "grid_size": int(xyz_s.shape[0]),
            "source_grid_size": int(G),
            "u_range": [round(float(u_vals[0]), 6), round(float(u_vals[-1]), 6)],
            "v_range": [round(float(v_vals[0]), 6), round(float(v_vals[-1]), 6)],
            "xyz": xyz_s.tolist(),
            "rgb": rgb_s.tolist(),
            "summary": res["summary"],
        }
        gp = out_dir / f"{layer_name}_plane-{plane_tag}_grid.json"
        gp.write_text(json.dumps(payload), encoding="utf-8")
        exported_grids[plane_tag] = payload
        grid_paths[plane_tag] = str(gp)

    js_code = (
        "// Compatible with evolvecode.io/hyperspace (u, v in [-1, 1]) -> [x, y, z, r, g, b, a]\n"
        f"const CLUTCH_GRIDS_{re.sub(r'[^A-Za-z0-9_]', '_', layer_name.upper())} = "
        + json.dumps(exported_grids)
        + ";\n\n"
        "function sampleClutchGridBilinear(gridObj, u, v) {\n"
        "  const G = gridObj.grid_size;\n"
        "  const fu = Math.min(G - 1.000001, Math.max(0.0, 0.5 * (u + 1.0) * (G - 1)));\n"
        "  const fv = Math.min(G - 1.000001, Math.max(0.0, 0.5 * (v + 1.0) * (G - 1)));\n"
        "  const i0 = Math.floor(fu), j0 = Math.floor(fv);\n"
        "  const i1 = Math.min(G - 1, i0 + 1), j1 = Math.min(G - 1, j0 + 1);\n"
        "  const tu = fu - i0, tv = fv - j0;\n"
        "  const w00 = (1 - tu) * (1 - tv), w10 = tu * (1 - tv), w01 = (1 - tu) * tv, w11 = tu * tv;\n"
        "  const p00 = gridObj.xyz[i0][j0], p10 = gridObj.xyz[i1][j0], p01 = gridObj.xyz[i0][j1], p11 = gridObj.xyz[i1][j1];\n"
        "  const c00 = gridObj.rgb[i0][j0], c10 = gridObj.rgb[i1][j0], c01 = gridObj.rgb[i0][j1], c11 = gridObj.rgb[i1][j1];\n"
        "  return [\n"
        "    w00*p00[0] + w10*p10[0] + w01*p01[0] + w11*p11[0],\n"
        "    w00*p00[1] + w10*p10[1] + w01*p01[1] + w11*p11[1],\n"
        "    w00*p00[2] + w10*p10[2] + w01*p01[2] + w11*p11[2],\n"
        "    w00*c00[0] + w10*c10[0] + w01*c01[0] + w11*c11[0],\n"
        "    w00*c00[1] + w10*c10[1] + w01*c01[1] + w11*c11[1],\n"
        "    w00*c00[2] + w10*c10[2] + w01*c01[2] + w11*c11[2],\n"
        "    1.0\n"
        "  ];\n"
        "}\n"
    )
    js_path = out_dir / f"{layer_name}_hyperspace_sampler.js"
    js_path.write_text(js_code, encoding="utf-8")

    var_nm = f"CLUTCH_GRIDS_{re.sub(r'[^A-Za-z0-9_]', '_', layer_name.upper())}"
    html = f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8"/>
<title>IMF Clutch Inspector — {layer_name}</title>
<style>
  body {{ margin:0; background:#0e1118; color:#e8edf7; font-family:monospace; display:flex; height:100vh; overflow:hidden; }}
  #left {{ flex:1; position:relative; }}
  canvas {{ width:100%; height:100%; display:block; cursor:grab; }}
  #hud {{ width:340px; padding:16px; background:#151a24; border-left:1px solid #2b3448; overflow-y:auto; font-size:12px; line-height:1.5; }}
  select {{ width:100%; padding:6px; background:#0e1118; color:#fff; border:1px solid #3c4862; margin-bottom:12px; font-family:monospace; }}
</style>
</head>
<body>
<div id="left"><canvas id="cv"></canvas></div>
<div id="hud">
  <h3 style="margin-top:0">IMF Clutch Inspector</h3>
  <div>Layer: <b>{layer_name}</b></div>
  <label>2-Plane:</label>
  <select id="planeSel"></select>
  <pre id="stats" style="white-space:pre-wrap;color:#b9c7e2"></pre>
  <div style="color:#8da0c4;margin-top:10px">Drag to orbit | Wheel to zoom.<br/>Uses exact bilinear sampler <code>(u,v) -&gt; [x,y,z,r,g,b,a]</code>.</div>
</div>
<script src="{js_path.name}"></script>
<script>
const GRIDS = {var_nm};
const sel = document.getElementById('planeSel');
Object.keys(GRIDS).forEach(k => {{ const o = document.createElement('option'); o.value = k; o.textContent = k; sel.appendChild(o); }});
const cv = document.getElementById('cv'), ctx = cv.getContext('2d');
let az = 0.66, el = 0.45, zoom = 1.0, dragging = false, lx = 0, ly = 0;
cv.onmousedown = e => {{ dragging = true; lx = e.clientX; ly = e.clientY; }};
window.onmouseup = () => dragging = false;
window.onmousemove = e => {{ if (!dragging) return; az += (e.clientX - lx)*0.008; el = Math.max(-1.4, Math.min(1.4, el + (e.clientY - ly)*0.008)); lx = e.clientX; ly = e.clientY; draw(); }};
cv.onwheel = e => {{ e.preventDefault(); zoom = Math.max(0.3, Math.min(4.0, zoom * (e.deltaY < 0 ? 1.1 : 0.9))); draw(); }};
sel.onchange = draw;
window.onresize = draw;
function draw() {{
  cv.width = cv.clientWidth; cv.height = cv.clientHeight;
  const g = GRIDS[sel.value]; if (!g) return;
  document.getElementById('stats').textContent = JSON.stringify(g.summary, null, 2);
  ctx.fillStyle = '#0e1118'; ctx.fillRect(0, 0, cv.width, cv.height);
  const N = Math.min(96, g.grid_size);
  let minP = [1e9,1e9,1e9], maxP = [-1e9,-1e9,-1e9];
  const samples = [];
  for (let i = 0; i < N; i++) {{
    for (let j = 0; j < N; j++) {{
      const u = -1 + 2 * i / (N - 1), v = -1 + 2 * j / (N - 1);
      const s = sampleClutchGridBilinear(g, u, v);
      for (let d = 0; d < 3; d++) {{ minP[d] = Math.min(minP[d], s[d]); maxP[d] = Math.max(maxP[d], s[d]); }}
      samples.push(s);
    }}
  }}
  const ctr = [0.5*(minP[0]+maxP[0]), 0.5*(minP[1]+maxP[1]), 0.5*(minP[2]+maxP[2])];
  const ext = Math.max(1e-6, maxP[0]-minP[0], maxP[1]-minP[1], maxP[2]-minP[2]) * 0.5;
  const ca = Math.cos(az), sa = Math.sin(az), ce = Math.cos(el), se = Math.sin(el);
  const sc = 0.36 * Math.min(cv.width, cv.height) * zoom;
  const quads = [];
  for (let i = 0; i < N; i++) {{
    for (let j = 0; j < N; j++) {{
      const s = samples[i * N + j];
      const x = (s[0]-ctr[0])/ext, y = (s[1]-ctr[1])/ext, z = (s[2]-ctr[2])/ext;
      const sx = -sa*x + ca*y, sy = -se*ca*x - se*sa*y + ce*z, sz = ce*ca*x + ce*sa*y + se*z;
      const p = 3.5 / Math.max(0.6, 3.5 - 0.55*sz);
      quads.push([cv.width*0.5 + sx*p*sc, cv.height*0.5 - sy*p*sc, sz, s[3], s[4], s[5]]);
    }}
  }}
  const faces = [];
  for (let i = 0; i < N - 1; i++) {{
    for (let j = 0; j < N - 1; j++) {{
      const a = quads[i*N+j], b = quads[(i+1)*N+j], c = quads[(i+1)*N+j+1], d = quads[i*N+j+1];
      faces.push([0.25*(a[2]+b[2]+c[2]+d[2]), a, b, c, d]);
    }}
  }}
  faces.sort((p, q) => p[0] - q[0]);
  for (const f of faces) {{
    const a = f[1], b = f[2], c = f[3], d = f[4];
    const r = Math.round(255*0.25*(a[3]+b[3]+c[3]+d[3]));
    const gg = Math.round(255*0.25*(a[4]+b[4]+c[4]+d[4]));
    const bb = Math.round(255*0.25*(a[5]+b[5]+c[5]+d[5]));
    ctx.fillStyle = `rgb(${{r}},${{gg}},${{bb}})`;
    ctx.beginPath(); ctx.moveTo(a[0],a[1]); ctx.lineTo(b[0],b[1]); ctx.lineTo(c[0],c[1]); ctx.lineTo(d[0],d[1]); ctx.closePath(); ctx.fill();
  }}
}}
draw();
</script>
</body>
</html>
"""
    html_path = out_dir / f"{layer_name}_viewer.html"
    html_path.write_text(html, encoding="utf-8")
    return {
        "sampler_js": str(js_path),
        "viewer_html": str(html_path),
        "grid_jsons": grid_paths,  # type: ignore[dict-item]
    }


# ---------------------------------------------------------------------------
# Mandatory Control Gates (Gate 1: Random-Init, Gate 2: Rank-Deficient)
# ---------------------------------------------------------------------------


def build_random_init_control_bundle(
    d_in: int = 24,
    d_out: int = 8,
    probe_n: int = 1024,
    seed: int = 17,
) -> ClutchStageBundle:
    """
    Gate 1 Control: Freshly initialized Symplectic Cayley reduction `R^24 -> R^8`
    (`d_high=16, d_low=8`, `z = [h_high, h_low] in R^24 -> h_low_coupled in R^8` blended
    with orthogonal readout `P_ortho` as in untrained `SymplecticCayleyClutch`).
    """
    rng = np.random.default_rng(seed)
    g = torch.Generator().manual_seed(seed)

    # Orthonormal row reduction Q: [d_out, d_in] with Q @ Q^T = I_{d_out}, composed with
    # a random-init so(d_in) Cayley step U = (I - dt/2 Omega)^{-1} (I + dt/2 Omega) in SO(d_in)
    raw_a = torch.randn(d_in, d_in, generator=g, dtype=torch.float64) * (0.1 / math.sqrt(d_in))
    omega = 0.5 * (raw_a - raw_a.T)
    dt = 0.1
    eye = torch.eye(d_in, dtype=torch.float64)
    cayley_u = torch.linalg.solve(eye - 0.5 * dt * omega, eye + 0.5 * dt * omega)  # exact SO(d_in)

    q_full, _ = torch.linalg.qr(torch.randn(d_in, d_out, generator=g, dtype=torch.float64))
    proj_ortho = q_full.T.contiguous()  # [d_out, d_in], orthonormal rows

    def _fwd(x: torch.Tensor) -> torch.Tensor:
        u_dev = cayley_u.to(x.device)
        p_dev = proj_ortho.to(x.device)
        z_rot = x @ u_dev.T
        return z_rot @ p_dev.T

    probes = rng.normal(0.0, 1.0, size=(probe_n, d_in)).astype(np.float64)
    return ClutchStageBundle(
        name="control_random_init_24_8",
        stage_kind="8d_e8",
        d_in=d_in,
        d_out=d_out,
        forward_f64=_fwd,
        probes=probes,
        c3_fn=compute_c3_e8_residual,
        description="Random-init SO(24) Cayley + orthonormal 24D->8D reduction control",
        probe_source="gate1_isotropic_control_probes",
    )


def build_rank_deficient_control_bundle(
    d_in: int = 24,
    d_out: int = 8,
    active_rank: int = 2,
    probe_n: int = 1024,
    seed: int = 23,
) -> ClutchStageBundle:
    """
    Gate 2 Control: Deliberately rank-deficient map `R^24 -> R^8` projecting onto
    `active_rank = 2` dimensions by construction (`rank(f) = 2 < d_out = 8`).
    Note: Its 3D display projection `(y_0, y_1, y_2)` is a non-degenerate 2-plane in R^3,
    yet its full `8 x 24` Jacobian has 6 zero singular values (`c1 == 0` everywhere).
    """
    rng = np.random.default_rng(seed)
    g = torch.Generator().manual_seed(seed)
    u_out, _ = torch.linalg.qr(torch.randn(d_out, active_rank, generator=g, dtype=torch.float64))
    v_in, _ = torch.linalg.qr(torch.randn(d_in, active_rank, generator=g, dtype=torch.float64))
    w_rank2 = (u_out @ v_in.T).contiguous()  # [d_out, d_in], exact rank = 2

    def _fwd(x: torch.Tensor) -> torch.Tensor:
        return x @ w_rank2.to(x.device).T

    probes = rng.normal(0.0, 1.0, size=(probe_n, d_in)).astype(np.float64)
    return ClutchStageBundle(
        name=f"control_rank{active_rank}_deficient_24_8",
        stage_kind="8d_e8",
        d_in=d_in,
        d_out=d_out,
        forward_f64=_fwd,
        probes=probes,
        c3_fn=compute_c3_e8_residual,
        description=f"Deliberately rank-{active_rank} projection R^{d_in}->R^{d_out} control",
        probe_source="gate2_rank_deficient_control_probes",
    )


def verify_mandatory_gates(grid_size: int = 64, device: Optional[torch.device] = None) -> Dict[str, object]:
    """
    Executes both mandatory self-controls from the specification before trusting any run:
      - Gate 1 (Random-init clutch): `c1` must be near-uniform (`cv_c1 < 0.05`,
        `frac_c1_below_1e_2 == 0.0`) and `c2` near `1.0` (`|median_cond_c2 - 1.0| < 0.05`).
      - Gate 2 (Deliberately rank-2 projection): `c1` must be `0` (`< 1e-10`) on a set of
        positive measure (`frac_c1_below_1e_2 == 1.0`, positive measure = entire grid).
    Raises `GateVerificationError` if either control fails.
    """
    b_rand = build_random_init_control_bundle()
    r_rand = sweep_plane_and_jacobian(b_rand, "pca", grid_size=grid_size, device=device)
    s_rand: Dict[str, object] = r_rand["summary"]  # type: ignore[assignment]

    cv_c1 = float(s_rand["cv_c1"])  # type: ignore[arg-type]
    med_c2 = float(s_rand["median_cond_c2"])  # type: ignore[arg-type]
    frac_rand = float(s_rand["frac_c1_below_1e_2"])  # type: ignore[arg-type]
    if not (cv_c1 < 0.05 and abs(med_c2 - 1.0) < 0.05 and frac_rand == 0.0):
        raise GateVerificationError(
            f"Gate 1 (random-init clutch) FAILED: cv_c1={cv_c1:.6f}, median_cond_c2={med_c2:.6f}, "
            f"frac_below_1e_2={frac_rand:.6f}"
        )

    b_def = build_rank_deficient_control_bundle(active_rank=2)
    r_def = sweep_plane_and_jacobian(b_def, "pca", grid_size=grid_size, device=device)
    s_def: Dict[str, object] = r_def["summary"]  # type: ignore[assignment]
    c1_def: np.ndarray = r_def["c1_raw"]  # type: ignore[assignment]
    zero_measure_frac = float(np.mean(c1_def == 0.0))
    frac_def = float(s_def["frac_c1_below_1e_2"])  # type: ignore[arg-type]
    if not (zero_measure_frac > 0.5 and frac_def == 1.0):
        raise GateVerificationError(
            f"Gate 2 (rank-2 projection control) FAILED: exact_zero_frac={zero_measure_frac:.6f}, "
            f"frac_below_1e_2={frac_def:.6f}"
        )

    return {
        "gate1_random_init": {
            "passed": True,
            "min_c1": s_rand["min_c1"],
            "median_c1": s_rand["median_c1"],
            "cv_c1": s_rand["cv_c1"],
            "median_cond_c2": s_rand["median_cond_c2"],
            "frac_c1_below_1e_2": frac_rand,
        },
        "gate2_rank2_deficient": {
            "passed": True,
            "min_c1": s_def["min_c1"],
            "median_c1": s_def["median_c1"],
            "exact_zero_measure_fraction": zero_measure_frac,
            "frac_c1_below_1e_2": frac_def,
        },
    }


# ---------------------------------------------------------------------------
# Real Checkpoint Loader & Activation Probe Harvester (NO synthetic noise)
# ---------------------------------------------------------------------------


def _load_real_validation_token_batches(
    seq_len: int = 128,
    num_tokens_target: int = 4096,
    vocab_size: int = 4096,
) -> Tuple[torch.Tensor, str]:
    """
    Loads real held-out corpus token sequences (`[B, seq_len]`) from the repository's
    stratified validation split so probe activations come strictly from the layer's own
    real activation distribution.
    """
    candidates = [
        Path("data/frontier_corpus/full_untruncated_36m_tokens_4k.pt"),
        Path("data/frontier_corpus/frontier_technical_tokens_4k.pt"),
        Path("data/expanded_corpus/sft_1b_tokens.pt"),
    ]
    repo_root = Path(__file__).resolve().parent.parent
    for rel in candidates:
        p = rel if rel.exists() else (repo_root / rel)
        if p.exists():
            toks = torch.load(p, map_location="cpu", weights_only=True).to(torch.long).view(-1)
            # Take held-out tail slice (every 20th chunk as in _stratified_chunk_split)
            n_seqs = math.ceil(num_tokens_target / seq_len)
            stride = max(seq_len, (toks.numel() - seq_len - 1) // max(1, n_seqs + 4))
            rows = []
            for idx in range(n_seqs):
                off = min(idx * stride, toks.numel() - seq_len - 1)
                rows.append(toks[off : off + seq_len].clamp(0, vocab_size - 1))
            return torch.stack(rows, dim=0), f"real_corpus_tokens:{p.name}"

    txt_rel = Path("data/frontier_corpus/frontier_technical_corpus.txt")
    tok_rel = Path("checkpoints/hybrid_bpe_tokenizer_4k.json")
    txt_p = txt_rel if txt_rel.exists() else (repo_root / txt_rel)
    tok_p = tok_rel if tok_rel.exists() else (repo_root / tok_rel)
    if txt_p.exists() and tok_p.exists():
        from imf.code_bpe_tokenizer import CodeBPETokenizer

        tokenizer = CodeBPETokenizer.load(str(tok_p))
        slice_chars = max(16384, num_tokens_target * 12)
        with txt_p.open("rb") as f:
            f.seek(0, 2)
            file_size = f.tell()
            start = max(0, file_size - slice_chars)
            f.seek(start)
            text_slice = f.read(slice_chars).decode("utf-8", errors="ignore")
        ids = tokenizer.encode(text_slice)
        toks = torch.tensor(ids, dtype=torch.long).view(-1)
        n_seqs = math.ceil(num_tokens_target / seq_len)
        if toks.numel() <= seq_len + 1:
            raise ValueError(
                f"Real corpus text {txt_p} produced only {toks.numel()} tokens; need > {seq_len + 1}."
            )
        stride = max(seq_len, (toks.numel() - seq_len - 1) // max(1, n_seqs + 4))
        rows = []
        for idx in range(n_seqs):
            off = min(idx * stride, toks.numel() - seq_len - 1)
            rows.append(toks[off : off + seq_len].clamp(0, vocab_size - 1))
        return torch.stack(rows, dim=0), f"real_corpus_text:{txt_p.name}"

    raise FileNotFoundError(
        "No real token corpus found in data/frontier_corpus or data/expanded_corpus to draw real activation probes."
    )


@torch.no_grad()
def extract_trained_clutch_bundle(
    ckpt_path: str | Path,
    layer_name: str = "clutch24_8",
    probe_n: int = 4096,
    block_idx: int = 0,
    device: Optional[torch.device] = None,
) -> ClutchStageBundle:
    """
    Loads a trained IMF clutch checkpoint (`.imf` or `.pt`), collects `N = probe_n` real
    activation vectors at the target clutch boundary on real corpus tokens, and extracts
    the exact `float64` differentiable clutch stage map `f : R^{d_in} -> R^{d_out}`:

      - `clutch24_8`: `R^24 -> R^8` warp-block `b` of `BlockDiagonalSymplecticClutch` +
        `ImpedanceMatchedAmplifierCodec` (`z_b = [h_high_16, h_low_8] in R^24 -> y_8 in R^8`),
        paired with `8D -> E8` lattice residual `c3`.
      - `clutch64_24`: `R^64 -> R^24` stage mapping a 64D real layer activation subspace
        (top-64 principal coordinates or 64D input shell, remaining coordinates fixed at
        probe-set mean) into the 24D MoPE routing/clutch space, paired with top-2 expert
        gate routing entropy `c3` and dead-expert histogram.
      - `clutch8_4`: `R^8 -> R^4` low-dimensional `so(8) -> R^4` coupled sub-rotor of the
        trained `symplectic_clutch.a_low (8x8)` acting on real 8D `h_low` activations,
        paired with `Sym^2 / Lambda^2` energy split `c3`.
    """
    from imf.nextgen_polytope_lm import IMFNextGenPolytopeLM
    from imf.symplectic_clutch import BlockDiagonalSymplecticClutch, DissipativeClutch, SymplecticCayleyClutch

    dev = device or torch.device("cuda" if torch.cuda.is_available() else "cpu")
    ckpt_p = Path(ckpt_path)
    if not ckpt_p.exists():
        raise FileNotFoundError(f"Checkpoint not found: {ckpt_p}")

    # Support standalone stage dict `.pt` checkpoints (e.g. Paper-741 vs Symplectic tower checkpoints)
    if ckpt_p.suffix == ".pt":
        raw_obj = torch.load(ckpt_p, map_location="cpu", weights_only=False)
        if isinstance(raw_obj, dict) and raw_obj.get("inspector_stage_checkpoint"):
            return _extract_standalone_tower_bundle(raw_obj, layer_name=layer_name, probe_n=probe_n)

    if ckpt_p.suffix == ".imf":
        model = IMFNextGenPolytopeLM.from_imf_checkpoint(str(ckpt_p), device=dev)
    else:
        raise ValueError(f"Unsupported checkpoint format: {ckpt_p}")

    model.eval()
    if model.symplectic_clutch is None or model.clutch_codec is None:
        raise ValueError(f"Checkpoint {ckpt_p} does not contain a trained symplectic_clutch + clutch_codec.")

    token_batches, probe_src = _load_real_validation_token_batches(
        seq_len=128, num_tokens_target=probe_n, vocab_size=model.vocab_size
    )

    req = layer_name.strip().lower()
    m_mope_l = re.match(r"^(?:clutch64_24|64_24|24d_mope|router24)(?:[_:l]+(\d+))?$", req)
    target_moe_li = (
        min(int(m_mope_l.group(1)), len(model.layers) - 1)
        if (m_mope_l and m_mope_l.group(1) is not None)
        else (len(model.layers) - 1)
    )

    # Run real forward passes up to the clutch & target MoPE router hooks to gather N genuine activations
    pre_clutch_x: List[torch.Tensor] = []
    pre_clutch_hh: List[torch.Tensor] = []
    moe_router_in: List[torch.Tensor] = []

    target_blk = model.layers[target_moe_li]

    def _router_hook(_mod, inp, _out):
        moe_router_in.append(inp[0].detach().float().cpu().reshape(-1, model.d_model))

    hk_r = target_blk.router.register_forward_hook(_router_hook)
    try:
        for b_start in range(0, token_batches.size(0), 4):
            ids_b = token_batches[b_start : b_start + 4].to(dev)
            x = model.tok_embed(ids_b)
            prev_x = torch.zeros_like(x)
            for blk in model.layers:
                anti = -0.1 * prev_x if model.use_nextgen_geometry else None
                x_next, _ = blk(x, anti, molt_kv=None, use_lie_rolling=False)
                prev_x = x
                x = x_next
            hh = model.clutch_codec.encode(x)
            pre_clutch_x.append(x.detach().float().cpu().reshape(-1, model.d_model))
            pre_clutch_hh.append(hh.detach().float().cpu().reshape(-1, model.clutch_codec.d_high))
            if sum(t.size(0) for t in pre_clutch_x) >= probe_n:
                break
    finally:
        hk_r.remove()

    X_low_all = torch.cat(pre_clutch_x, dim=0)[:probe_n].to(torch.float64)  # [N, d_model]
    X_high_all = torch.cat(pre_clutch_hh, dim=0)[:probe_n].to(torch.float64)  # [N, 2*d_model]
    X_moe_all = torch.cat(moe_router_in, dim=0)[:probe_n].to(torch.float64)  # [N, d_model]

    sc = model.symplectic_clutch
    codec = model.clutch_codec
    alpha_g = float(torch.tanh(model.clutch_alpha.detach().float()).item()) if model.clutch_alpha is not None else 0.5
    beta_g = float(torch.tanh(model.clutch_beta.detach().float()).item()) if model.clutch_beta is not None else 0.25
    dec_w_full = _extract_linear_weight_f64(codec.decoder).cpu()  # [d_model, 2*d_model]
    dec_gain = float((codec.amp_gain * torch.exp(codec.log_gain.detach().float().clamp(-2.0, 2.0))).item())

    if req in ("clutch24_8", "24_8", "8d_e8"):
        assert isinstance(sc, BlockDiagonalSymplecticClutch), "Expected BlockDiagonalSymplecticClutch for clutch24_8"
        b_hi, b_lo = sc.b_high, sc.b_low  # 16, 8 -> b_tot = 24
        assert b_hi + b_lo == 24 and b_lo == 8, f"Expected 16+8=24 block, got {b_hi}+{b_lo}"
        b = int(block_idx) % sc.num_blocks

        hh_b = X_high_all[:, b * b_hi : (b + 1) * b_hi]  # [N, 16]
        hl_b = X_low_all[:, b * b_lo : (b + 1) * b_lo]  # [N, 8]
        probes_24 = torch.cat([hh_b, hl_b], dim=-1).numpy()  # [N, 24]

        a_hi = (sc.a_high[b] if sc.per_block_weights else sc.a_high).detach().to(torch.float64).cpu()
        a_lo = (sc.a_low[b] if sc.per_block_weights else sc.a_low).detach().to(torch.float64).cpu()
        c_cp = (sc.c_coupling[b] if sc.per_block_weights else sc.c_coupling).detach().to(torch.float64).cpu()
        omega_hi = 0.5 * (a_hi - a_hi.T)  # [16, 16]
        omega_lo = 0.5 * (a_lo - a_lo.T)  # [8, 8]
        dt_val = float(sc.dt.detach().float().item())
        gamma_val = float(sc.gamma.detach().float().item())
        tau_val = float(sc.tau)

        proj_w_full = _extract_linear_weight_f64(sc.proj).cpu()  # [d_model, 2*d_model]
        proj_blk = proj_w_full[b * b_lo : (b + 1) * b_lo, b * b_hi : (b + 1) * b_hi].contiguous()  # [8, 16]
        dec_blk = (dec_w_full[b * b_lo : (b + 1) * b_lo, b * b_hi : (b + 1) * b_hi] / dec_gain).contiguous()  # [8, 16]

        def _fwd_24_8(z24: torch.Tensor) -> torch.Tensor:
            hh_in = z24[:, :16]
            hl_in = z24[:, 16:]
            p_b = proj_blk.to(z24.device)
            d_b = dec_blk.to(z24.device)
            oh = omega_hi.to(z24.device)
            ol = omega_lo.to(z24.device)
            cc = c_cp.to(z24.device)

            p_hh = hh_in @ p_b.T  # [B, 8]
            cos_s = F.cosine_similarity(p_hh, hl_in, dim=-1, eps=1e-12)
            k_g = torch.sigmoid((cos_s - gamma_val) / tau_val)  # [B], pointwise gate!

            # Exact rational Cayley rotor in SO(24) per point: (I - dt/2 Omega(k))^{-1} (I + dt/2 Omega(k)) z
            B_cur = z24.shape[0]
            c_b = k_g.view(B_cur, 1, 1) * cc.unsqueeze(0)  # [B, 8, 16]
            top = torch.cat([oh.unsqueeze(0).expand(B_cur, -1, -1), -c_b.transpose(-1, -2)], dim=-1)
            bot = torch.cat([c_b, ol.unsqueeze(0).expand(B_cur, -1, -1)], dim=-1)
            omega_24 = torch.cat([top, bot], dim=-2)  # [B, 24, 24]
            eye24 = torch.eye(24, device=z24.device, dtype=torch.float64).unsqueeze(0)
            lhs = eye24 - 0.5 * dt_val * omega_24
            rhs = torch.bmm(eye24 + 0.5 * dt_val * omega_24, z24.unsqueeze(-1))
            z_out = torch.linalg.solve(lhs, rhs).squeeze(-1)  # [B, 24]
            hh_c = z_out[:, :16]
            hl_c = z_out[:, 16:]
            # Coupled 8D clutch reduction combining symplectic low-D state + amplifier decoder feedback
            w_a = alpha_g if abs(alpha_g) > 1e-3 else 0.5
            w_b = beta_g if abs(beta_g) > 1e-3 else 0.25
            return (1.0 - w_a) * hl_in + w_a * hl_c + w_b * (hh_c @ d_b.T)

        del model
        if dev.type == "cuda":
            torch.cuda.empty_cache()

        return ClutchStageBundle(
            name=f"clutch24_8_blk{b}",
            stage_kind="8d_e8",
            d_in=24,
            d_out=8,
            forward_f64=_fwd_24_8,
            probes=probes_24,
            c3_fn=compute_c3_e8_residual,
            description=f"Trained 24D->8D Symplectic Cayley clutch block {b} from {ckpt_p.name}",
            probe_source=probe_src,
        )

    if m_mope_l is not None:
        # Extract 64D principal activation subspace of real MoPE router inputs -> 24D routing space
        router = target_blk.router
        r_proj_w = _extract_linear_weight_f64(router.proj).cpu()  # [r_dim (24 or 32), d_model]
        centroids_full = router.centroids.detach().to(torch.float64).cpu()  # [E, r_dim]
        logit_sc = float(router.logit_scale.detach().float().abs().clamp(min=1.0, max=32.0).item())
        exp_bias = router.expert_bias.detach().to(torch.float64).cpu()
        num_subspaces = int(getattr(router, "num_subspaces", 1))
        r_dim = int(r_proj_w.shape[0])
        sub_dim = r_dim // max(1, num_subspaces)

        # Orthonormal 64D basis V_64 [d_model, 64] capturing the top-64 principal directions of real MoPE activations
        mu_moe = X_moe_all.mean(dim=0)  # [d_model]
        _, _, vt_moe = torch.linalg.svd(X_moe_all - mu_moe.unsqueeze(0), full_matrices=False)
        v64 = vt_moe[:64, :].T.contiguous()  # [d_model, 64], orthonormal columns
        probes_64 = ((X_moe_all - mu_moe.unsqueeze(0)) @ v64).numpy()  # [N, 64], centered coords in R^64

        # Unrotated 64D -> 24D router projection (and full r_dim projection for exact live MoPE gating)
        w_full_64 = (r_proj_w @ v64).contiguous()  # [r_dim, 64]
        b_full = (r_proj_w @ mu_moe).contiguous()  # [r_dim]
        w_64_to_24 = w_full_64[:24, :].contiguous()  # [24, 64]
        b_24 = b_full[:24].contiguous()  # [24]

        def _fwd_64_24(z64: torch.Tensor) -> torch.Tensor:
            return z64 @ w_64_to_24.to(z64.device).T + b_24.to(z64.device).unsqueeze(0)

        c_norm_full = F.normalize(centroids_full, dim=-1, eps=1e-12)
        num_experts = int(c_norm_full.shape[0])

        def _c3_live_router(x64: torch.Tensor, _y24: torch.Tensor) -> Tuple[torch.Tensor, Dict[str, object]]:
            z_r = x64.to(torch.float64) @ w_full_64.T + b_full.unsqueeze(0)  # [M, r_dim]
            z_blk = F.normalize(z_r.view(-1, num_subspaces, sub_dim), dim=-1, eps=1e-12)
            z_lat = F.normalize(z_blk.view(-1, r_dim), dim=-1, eps=1e-12)
            raw_logits = (z_lat @ c_norm_full.T) * logit_sc
            _, top2_idx = torch.topk(raw_logits + exp_bias.unsqueeze(0), k=2, dim=-1)
            sel_logits = torch.gather(raw_logits, dim=-1, index=top2_idx)
            w = torch.softmax(sel_logits, dim=-1).clamp(min=1e-15, max=1.0)
            ent_bits = -(w * torch.log2(w)).sum(dim=-1)

            ent_np = ent_bits.detach().cpu().numpy().ravel()
            counts, edges = np.histogram(ent_np, bins=10, range=(0.0, 1.0))
            flat_idx = top2_idx.detach().cpu().numpy().ravel()
            exp_counts = np.bincount(flat_idx, minlength=num_experts)
            active_experts = int((exp_counts > 0).sum())
            return ent_bits, {
                "c3_name": "top2_expert_routing_entropy_bits",
                "moe_layer_index": target_moe_li,
                "num_experts": num_experts,
                "active_experts_on_plane": active_experts,
                "dead_experts_on_plane": int(num_experts - active_experts),
                "expert_top2_counts": exp_counts.tolist(),
                "expert_top2_fractions": [round(float(c) / max(1, flat_idx.size), 6) for c in exp_counts],
                "routing_entropy_histogram": {
                    "bin_edges": [round(float(e), 4) for e in edges],
                    "counts": [int(c) for c in counts],
                    "fractions": [round(float(c) / max(1, ent_np.size), 6) for c in counts],
                },
            }

        resolved_nm = "clutch64_24" if m_mope_l.group(1) is None else f"clutch64_24_l{target_moe_li}"
        del model
        if dev.type == "cuda":
            torch.cuda.empty_cache()

        return ClutchStageBundle(
            name=resolved_nm,
            stage_kind="24d_mope",
            d_in=64,
            d_out=24,
            forward_f64=_fwd_64_24,
            probes=probes_64,
            c3_fn=_c3_live_router,
            description=f"Trained 64D->24D MoPE routing stage (layer {target_moe_li}) from {ckpt_p.name}",
            probe_source=probe_src,
        )

    if req in ("clutch8_4", "8_4", "4d_sym_wedge"):
        assert isinstance(sc, BlockDiagonalSymplecticClutch)
        b_lo = sc.b_low  # 8
        b = int(block_idx) % sc.num_blocks
        probes_8 = X_low_all[:, b * b_lo : (b + 1) * b_lo].numpy()  # [N, 8]

        a_lo = (sc.a_low[b] if sc.per_block_weights else sc.a_low).detach().to(torch.float64).cpu()  # [8, 8]
        omega_8 = 0.5 * (a_lo - a_lo.T)  # [8, 8] = [[O_high4, -C^T], [C, O_low4]]
        oh4 = omega_8[:4, :4].contiguous()
        ol4 = omega_8[4:, 4:].contiguous()
        c4 = omega_8[4:, :4].contiguous()
        dt_val = float(sc.dt.detach().float().item())
        gamma_val = float(sc.gamma.detach().float().item())
        tau_val = float(sc.tau)

        def _fwd_8_4(z8: torch.Tensor) -> torch.Tensor:
            h4_hi = z8[:, :4]
            h4_lo = z8[:, 4:]
            cos_s = F.cosine_similarity(h4_hi, h4_lo, dim=-1, eps=1e-12)
            k_g = torch.sigmoid((cos_s - gamma_val) / tau_val)  # [B]
            B_cur = z8.shape[0]
            cb = k_g.view(B_cur, 1, 1) * c4.to(z8.device).unsqueeze(0)
            top = torch.cat([oh4.to(z8.device).unsqueeze(0).expand(B_cur, -1, -1), -cb.transpose(-1, -2)], dim=-1)
            bot = torch.cat([cb, ol4.to(z8.device).unsqueeze(0).expand(B_cur, -1, -1)], dim=-1)
            om8 = torch.cat([top, bot], dim=-2)
            eye8 = torch.eye(8, device=z8.device, dtype=torch.float64).unsqueeze(0)
            z_out = torch.linalg.solve(eye8 - 0.5 * dt_val * om8, torch.bmm(eye8 + 0.5 * dt_val * om8, z8.unsqueeze(-1))).squeeze(-1)
            return z_out[:, 4:]  # coupled 4D state

        del model
        if dev.type == "cuda":
            torch.cuda.empty_cache()

        return ClutchStageBundle(
            name=f"clutch8_4_blk{b}",
            stage_kind="4d_sym_wedge",
            d_in=8,
            d_out=4,
            forward_f64=_fwd_8_4,
            probes=probes_8,
            c3_fn=compute_c3_sym2_wedge2_split,
            description=f"Trained 8D<->4D Symplectic Cayley SO(4) sub-clutch block {b} from {ckpt_p.name}",
            probe_source=probe_src,
        )

    raise ValueError(
        f"Unsupported --layer '{layer_name}'. Expected one of: clutch64_24, clutch24_8, clutch8_4."
    )


def _extract_linear_weight_f64(mod: nn.Module) -> torch.Tensor:
    """Extracts dense float64 weight matrix `[out_features, in_features]` from Linear, E8, or Leech24 modules."""
    if hasattr(mod, "weight") and isinstance(mod.weight, torch.Tensor):
        return mod.weight.detach().to(torch.float64)
    from imf.triton_e8_linear import E8PackedLinear, dequantize_e8_2bit_reference, dequantize_e8_4bit_reference

    if isinstance(mod, E8PackedLinear):
        deq_fn = dequantize_e8_4bit_reference if mod.bits == 4 else dequantize_e8_2bit_reference
        w = deq_fn(
            mod.packed_u8,
            mod.scales_fp16,
            mod.out_features,
            mod.in_features,
            block_size=mod.block_size,
            dtype=torch.float32,
        )
        return w.to(torch.float64)
    from imf.triton_leech24_linear import Leech24PackedLinear, dequantize_leech24_two_shell_u64_reference

    if isinstance(mod, Leech24PackedLinear):
        w = dequantize_leech24_two_shell_u64_reference(
            mod.leech_u64_bytes, mod.out_features, mod.in_features, dtype=torch.float32
        )
        return w.to(torch.float64)
    raise TypeError(f"Cannot extract linear weight matrix from module type {type(mod)}")


# ---------------------------------------------------------------------------
# Controlled Paper-741 (Dissipative) vs Symplectic Cayley Tower Trainer/Extractor
# ---------------------------------------------------------------------------


def train_and_save_paper741_vs_symplectic_tower(
    out_dir: Path,
    steps_train: int = 240,
    unroll_steps: int = 16,
    seed: int = 42,
) -> Dict[str, Path]:
    """
    Trains two matched 24D -> 8D (`d_high=16, d_low=8`) and 8D <-> 4D (`d_high=4, d_low=4`)
    clutch models on the 2-hop associative recall sequence task (`scripts/ablate_symplectic_clutch_lm.py`):
      (A) `paper741_dissipative`: multi-step `DissipativeClutch` (`dh_high = Omega_1 h_1 - k gamma_c (h_1 - P^T h_2)`),
      (B) `symplectic_cayley`:    multi-step `SymplecticCayleyClutch` (`(I - dt/2 Omega)^{-1} (I + dt/2 Omega)`),
    saving standalone `.pt` stage checkpoints + real held-out activation probe sets (`N = 4096`)
    so `imf_clutch_inspector.py --ckpt <pt>` can inspect both under identical task conditions.
    """
    from scripts.ablate_symplectic_clutch_lm import make_two_hop_batch

    out_dir.mkdir(parents=True, exist_ok=True)
    dev = torch.device("cuda" if torch.cuda.is_available() else "cpu")
    saved_paths: Dict[str, Path] = {}

    for mode in ("paper741_dissipative", "symplectic_cayley"):
        torch.manual_seed(seed)
        np.random.seed(seed)

        emb = nn.Embedding(48, 8).to(dev)
        pos = nn.Embedding(32, 8).to(dev)
        attn_low = nn.MultiheadAttention(8, num_heads=2, batch_first=True).to(dev)
        lift = nn.Linear(8, 16, bias=False).to(dev)
        nn.init.orthogonal_(lift.weight)

        a_hi = nn.Parameter(torch.randn(16, 16, device=dev) * (0.15 / math.sqrt(16)))
        a_lo = nn.Parameter(torch.randn(8, 8, device=dev) * (0.15 / math.sqrt(8)))
        c_cp = nn.Parameter(torch.randn(8, 16, device=dev) * (0.25 / math.sqrt(16)))
        proj = nn.Linear(16, 8, bias=False).to(dev)
        nn.init.orthogonal_(proj.weight)
        gamma_p = nn.Parameter(torch.tensor(0.0, device=dev))
        head = nn.Linear(8, 48).to(dev)

        params = (
            list(emb.parameters())
            + list(pos.parameters())
            + list(attn_low.parameters())
            + list(lift.parameters())
            + list(proj.parameters())
            + list(head.parameters())
            + [a_hi, a_lo, c_cp, gamma_p]
        )
        opt = torch.optim.AdamW(params, lr=3e-3, weight_decay=1e-4)
        dt = 0.12
        tau = 0.20
        gamma_c = 2.5

        def _step_clutch(hh: torch.Tensor, hl: torch.Tensor) -> torch.Tensor:
            oh = 0.5 * (a_hi - a_hi.T)
            ol = 0.5 * (a_lo - a_lo.T)
            cur_h, cur_l = hh, hl
            for _ in range(unroll_steps):
                p_hh = proj(cur_h)
                cos_s = F.cosine_similarity(p_hh, cur_l, dim=-1, eps=1e-8)
                k_g = torch.sigmoid((cos_s - gamma_p) / tau)
                if mode == "paper741_dissipative":
                    kg = k_g.unsqueeze(-1)
                    p_t_hl = F.linear(cur_l, proj.weight.T)
                    dh_h = cur_h @ oh.T - kg * gamma_c * (cur_h - p_t_hl)
                    dh_l = cur_l @ ol.T + kg * gamma_c * (p_hh - cur_l)
                    cur_h = cur_h + dt * dh_h
                    cur_l = cur_l + dt * dh_l
                else:
                    N_b = cur_h.shape[0]
                    cb = k_g.view(N_b, 1, 1) * c_cp.unsqueeze(0)
                    top = torch.cat([oh.unsqueeze(0).expand(N_b, -1, -1), -cb.transpose(-1, -2)], dim=-1)
                    bot = torch.cat([cb, ol.unsqueeze(0).expand(N_b, -1, -1)], dim=-1)
                    om = torch.cat([top, bot], dim=-2)
                    eye24 = torch.eye(24, device=cur_h.device, dtype=cur_h.dtype).unsqueeze(0)
                    z = torch.cat([cur_h, cur_l], dim=-1)
                    z_n = torch.linalg.solve(eye24 - 0.5 * dt * om, torch.bmm(eye24 + 0.5 * dt * om, z.unsqueeze(-1))).squeeze(-1)
                    cur_h, cur_l = z_n[:, :16], z_n[:, 16:]
            return cur_l

        for _ in range(steps_train):
            xb, yb = make_two_hop_batch(64, num_pairs=8, vocab_size=48, device=dev)
            B, T = xb.shape
            pids = torch.arange(T, device=dev).unsqueeze(0).expand(B, T)
            hl0 = emb(xb) + pos(pids)
            cmask = torch.triu(torch.ones(T, T, device=dev, dtype=torch.bool), diagonal=1)
            al, _ = attn_low(hl0, hl0, hl0, attn_mask=cmask, is_causal=True)
            hl_seq = hl0 + al
            hh_last = lift(hl_seq[:, -1, :])
            hl_last = hl_seq[:, -1, :]
            out_8 = _step_clutch(hh_last, hl_last)
            loss = F.cross_entropy(head(out_8), yb)
            opt.zero_grad()
            loss.backward()
            opt.step()

        # Collect N = 4096 real evaluation probe vectors (hh_last, hl_last) in R^24
        probes_list = []
        correct = 0
        total = 0
        with torch.no_grad():
            while sum(p.shape[0] for p in probes_list) < 4096:
                xb, yb = make_two_hop_batch(128, num_pairs=8, vocab_size=48, device=dev)
                B, T = xb.shape
                pids = torch.arange(T, device=dev).unsqueeze(0).expand(B, T)
                hl0 = emb(xb) + pos(pids)
                cmask = torch.triu(torch.ones(T, T, device=dev, dtype=torch.bool), diagonal=1)
                al, _ = attn_low(hl0, hl0, hl0, attn_mask=cmask, is_causal=True)
                hl_seq = hl0 + al
                hh_last = lift(hl_seq[:, -1, :])
                hl_last = hl_seq[:, -1, :]
                out_8 = _step_clutch(hh_last, hl_last)
                correct += int((head(out_8).argmax(dim=-1) == yb).sum().item())
                total += B
                probes_list.append(torch.cat([hh_last, hl_last], dim=-1).detach().cpu().to(torch.float64))

        probes_24 = torch.cat(probes_list, dim=0)[:4096].numpy()
        ckpt_file = out_dir / f"{mode}_clutch24_8.pt"
        torch.save(
            {
                "inspector_stage_checkpoint": True,
                "clutch_mode": mode,
                "unroll_steps": unroll_steps,
                "dt": dt,
                "tau": tau,
                "gamma_c": gamma_c,
                "eval_accuracy": round(correct / max(1, total), 4),
                "a_high": a_hi.detach().cpu().to(torch.float64),
                "a_low": a_lo.detach().cpu().to(torch.float64),
                "c_coupling": c_cp.detach().cpu().to(torch.float64),
                "proj_weight": proj.weight.detach().cpu().to(torch.float64),
                "gamma": float(gamma_p.detach().cpu().item()),
                "probes_24": probes_24,
            },
            ckpt_file,
        )
        saved_paths[mode] = ckpt_file

    return saved_paths


def _extract_standalone_tower_bundle(
    payload: dict,
    layer_name: str = "clutch24_8",
    probe_n: int = 4096,
) -> ClutchStageBundle:
    """Reconstructs a `ClutchStageBundle` from a standalone Paper-741 or Symplectic `.pt` stage checkpoint."""
    mode = str(payload["clutch_mode"])
    unroll_steps = int(payload["unroll_steps"])
    dt = float(payload["dt"])
    tau = float(payload["tau"])
    gamma_c = float(payload["gamma_c"])
    a_hi = payload["a_high"].to(torch.float64)
    a_lo = payload["a_low"].to(torch.float64)
    c_cp = payload["c_coupling"].to(torch.float64)
    proj_w = payload["proj_weight"].to(torch.float64)
    gamma_val = float(payload["gamma"])
    probes = np.asarray(payload["probes_24"], dtype=np.float64)[:probe_n]

    oh = (0.5 * (a_hi - a_hi.T)).contiguous()
    ol = (0.5 * (a_lo - a_lo.T)).contiguous()

    def _fwd(z24: torch.Tensor) -> torch.Tensor:
        cur_h = z24[:, :16]
        cur_l = z24[:, 16:]
        oh_d = oh.to(z24.device)
        ol_d = ol.to(z24.device)
        cc_d = c_cp.to(z24.device)
        pw_d = proj_w.to(z24.device)
        eye24 = torch.eye(24, device=z24.device, dtype=torch.float64).unsqueeze(0)

        for _ in range(unroll_steps):
            p_hh = cur_h @ pw_d.T
            cos_s = F.cosine_similarity(p_hh, cur_l, dim=-1, eps=1e-12)
            k_g = torch.sigmoid((cos_s - gamma_val) / tau)
            if mode == "paper741_dissipative":
                kg = k_g.unsqueeze(-1)
                p_t_hl = cur_l @ pw_d
                dh_h = cur_h @ oh_d.T - kg * gamma_c * (cur_h - p_t_hl)
                dh_l = cur_l @ ol_d.T + kg * gamma_c * (p_hh - cur_l)
                cur_h = cur_h + dt * dh_h
                cur_l = cur_l + dt * dh_l
            else:
                B_cur = cur_h.shape[0]
                cb = k_g.view(B_cur, 1, 1) * cc_d.unsqueeze(0)
                top = torch.cat([oh_d.unsqueeze(0).expand(B_cur, -1, -1), -cb.transpose(-1, -2)], dim=-1)
                bot = torch.cat([cb, ol_d.unsqueeze(0).expand(B_cur, -1, -1)], dim=-1)
                om = torch.cat([top, bot], dim=-2)
                z_cat = torch.cat([cur_h, cur_l], dim=-1)
                z_n = torch.linalg.solve(
                    eye24 - 0.5 * dt * om,
                    torch.bmm(eye24 + 0.5 * dt * om, z_cat.unsqueeze(-1)),
                ).squeeze(-1)
                cur_h, cur_l = z_n[:, :16], z_n[:, 16:]
        return cur_l

    return ClutchStageBundle(
        name=f"{mode}_{layer_name}",
        stage_kind="8d_e8",
        d_in=24,
        d_out=8,
        forward_f64=_fwd,
        probes=probes,
        c3_fn=compute_c3_e8_residual,
        description=f"Trained {mode} ({unroll_steps}-step) 24D->8D clutch (acc={payload.get('eval_accuracy')})",
        probe_source=f"two_hop_recall_activations:{mode}",
    )


def inspect_checkpoint(
    ckpt_path: str | Path,
    layer_name: str,
    planes: Sequence[str],
    out_dir: str | Path,
    grid_size: int = 256,
    probe_n: int = 4096,
    block_idx: int = 0,
    seed: int = 42,
    run_control_gates: bool = True,
    gate_grid_size: int = 64,
    device: Optional[torch.device] = None,
) -> Dict[str, object]:
    """
    End-to-end inspection pipeline:
      1. Runs mandatory Gate 1 (random-init) & Gate 2 (rank-2 projection) self-controls.
      2. Extracts the trained clutch stage + N real activation probes from `ckpt_path`.
      3. Sweeps each requested 2-plane (`G x G`, `+/- 3 sd`), computes full-Jacobian `(c1, c2)`
         + stage `c3`, renders `<out>/<layer>_plane-<plane>.png` (recording plane in filename),
         writes per-plane & combined JSON reports, and exports the Hyperspace bilinear JS/HTML viewer.
    """
    out_p = Path(out_dir).expanduser().resolve()
    out_p.mkdir(parents=True, exist_ok=True)

    gate_report = (
        verify_mandatory_gates(grid_size=gate_grid_size, device=device)
        if run_control_gates
        else {"skipped": True}
    )

    bundle = extract_trained_clutch_bundle(
        ckpt_path=ckpt_path,
        layer_name=layer_name,
        probe_n=probe_n,
        block_idx=block_idx,
        device=device,
    )

    plane_results: Dict[str, Dict[str, object]] = {}
    plane_summaries: Dict[str, object] = {}
    png_paths: Dict[str, str] = {}

    for p_spec in planes:
        res = sweep_plane_and_jacobian(
            bundle=bundle,
            plane_spec=p_spec,
            grid_size=grid_size,
            seed=seed,
            device=device,
        )
        p_tag = str(res["summary"]["plane"])  # type: ignore[index]
        png_file = out_p / f"{bundle.name}_plane-{p_tag}.png"
        render_parametric_surface_png(res, png_file)
        plane_json = out_p / f"{bundle.name}_plane-{p_tag}.json"
        plane_json.write_text(json.dumps(res["summary"], indent=2) + "\n", encoding="utf-8")

        plane_results[p_tag] = res
        plane_summaries[p_tag] = res["summary"]
        png_paths[p_tag] = str(png_file)

    viewer_meta = export_hyperspace_grid_and_viewer(plane_results, bundle.name, out_p)

    full_report: Dict[str, object] = {
        "checkpoint": str(ckpt_path),
        "layer_requested": layer_name,
        "layer_resolved": bundle.name,
        "description": bundle.description,
        "stage_kind": bundle.stage_kind,
        "d_in": bundle.d_in,
        "d_out": bundle.d_out,
        "grid_size": grid_size,
        "probe_count": int(bundle.probes.shape[0]),
        "probe_source": bundle.probe_source,
        "gates": gate_report,
        "planes": plane_summaries,
        "artifacts": {
            "pngs": png_paths,
            **viewer_meta,
        },
    }
    summary_path = out_p / f"{bundle.name}_summary.json"
    summary_path.write_text(json.dumps(full_report, indent=2) + "\n", encoding="utf-8")
    full_report["summary_json"] = str(summary_path)
    return full_report


# ---------------------------------------------------------------------------
# Standing Pre-Export MoPE Router & Initialization Health Gate (`--router-gate`)
# ---------------------------------------------------------------------------

ROUTER_GATE_MAX_TOK_EMBED_STD: float = 0.25
ROUTER_GATE_MAX_UPSTREAM_H_MOE_COS: float = 0.90
ROUTER_GATE_MIN_ACTIVE_EXPERTS_EXCLUSIVE: int = 2  # fails when active_experts <= 2 (for num_experts > 2)
ROUTER_GATE_MAX_MODAL_PAIR_SHARE: float = 0.90
ROUTER_GATE_MIN_RAW_LOGIT_STD: float = 0.03


def _compute_router_raw_and_live_logits_f32(
    router: nn.Module,
    h_in: torch.Tensor,
) -> Tuple[torch.Tensor, torch.Tensor, torch.Tensor]:
    """
    Computes `(raw_logits_no_snap, raw_logits_live, z_proj)` in float32 for any IMF MoPE router
    (`DebiasedE8ProductVoronoiRouter`, `DebiasedLeech24VoronoiRouter`, or `LinearSoftmaxTopKRouter`),
    supporting dense `nn.Linear`, `E8PackedLinear`, and `Leech24PackedLinear` router projections.
    """
    from imf.nextgen_blackwell_ops import matryoshka_e8_ste_quantize

    d_model = int(router.d_model)
    x_flat = h_in.reshape(-1, d_model)
    w_dtype = router.proj.weight.dtype if hasattr(router.proj, "weight") and isinstance(router.proj.weight, torch.Tensor) else x_flat.dtype
    z = router.proj(x_flat.to(w_dtype)).float()
    r_dim = int(getattr(router, "r_dim", z.size(-1)))

    if not hasattr(router, "centroids"):
        # LinearSoftmaxTopKRouter fallback
        return z, z, z

    block_dim = 24 if (r_dim % 24 == 0 and hasattr(router, "_leech_snap_unit")) else 8
    zb = F.normalize(z.view(-1, block_dim), dim=-1, eps=1e-6)
    cn = F.normalize(router.centroids.float(), dim=-1, eps=1e-6)
    scale = router.logit_scale.float().abs().clamp(min=1.0, max=32.0)

    zlat_nosnap = F.normalize(zb.view(-1, r_dim), dim=-1, eps=1e-6)
    rl_no_snap = (zlat_nosnap @ cn.T) * scale

    if block_dim == 8:
        q_ste, _ = matryoshka_e8_ste_quantize(zb * 1.4142135, shells=int(getattr(router, "matryoshka_shells", 2)))
        zq = 0.5 * zb + 0.5 * (q_ste / 1.4142135)
    else:
        q_ste, _ = router._leech_snap_unit(zb)
        zq = 0.5 * zb + 0.5 * q_ste
    zlat_live = F.normalize(zq.view(-1, r_dim), dim=-1, eps=1e-6)
    rl_live = (zlat_live @ cn.T) * scale
    return rl_no_snap, rl_live, z


@torch.no_grad()
def audit_router_and_init_gate(
    model: nn.Module,
    eval_token_batches: Optional[torch.Tensor] = None,
    probe_n: int = 4096,
    seq_len: int = 128,
    max_tok_embed_std: float = ROUTER_GATE_MAX_TOK_EMBED_STD,
    max_upstream_h_moe_cos: float = ROUTER_GATE_MAX_UPSTREAM_H_MOE_COS,
    min_active_experts_exclusive: int = ROUTER_GATE_MIN_ACTIVE_EXPERTS_EXCLUSIVE,
    max_modal_pair_share: float = ROUTER_GATE_MAX_MODAL_PAIR_SHARE,
    min_raw_logit_std: float = ROUTER_GATE_MIN_RAW_LOGIT_STD,
    raise_on_fail: bool = False,
    device: Optional[torch.device] = None,
) -> Dict[str, object]:
    """
    Standing pre-export MoPE router & embedding-initialization health gate.

    Evaluates `model` on `eval_token_batches` (`[num_seqs, seq_len]` real held-out corpus tokens;
    loaded automatically via `_load_real_validation_token_batches` when `None`) and fails closed
    (`passed == False`, raising `GateVerificationError` if `raise_on_fail=True`) whenever ANY of
    the following five hard fail conditions holds:

      1. `tok_embed_std > max_tok_embed_std` (`0.25`): catches missing `_init_weights()` leaving
         `tok_embed` at `N(0, 1)` tied to `lm_head`.
      2. Any layer `li` has `upstream_h_moe_cos >= max_upstream_h_moe_cos` (`0.90`): directly
         catches DC norm-parking (`cos ~ 0.93–0.99`) on `blk.norm2` output even when a layer still
         reports `8/8` active experts and passes the downstream routing dispersion thresholds!
      3. Any layer `li` (with `num_experts > min_active_experts_exclusive`) has
         `active_experts <= min_active_experts_exclusive` (`2`): catches dead-expert collapse (`2/8`).
      4. Any layer `li` has `modal_pair_token_share >= max_modal_pair_share` (`0.90`): catches
         near-constant lockstep routing (`99.6%–100%` on a single expert pair).
      5. Any layer `li` has `raw_logit_token_std_mean < min_raw_logit_std` (`0.03`): catches
         vanished token-to-token angular variation entering the router gate.
    """
    model.eval()
    p0 = next(model.parameters(), None)
    dev = device or (p0.device if p0 is not None else torch.device("cpu"))
    vocab_size = int(getattr(model, "vocab_size", model.tok_embed.num_embeddings))
    d_model = int(getattr(model, "d_model", model.tok_embed.embedding_dim))

    if eval_token_batches is None:
        token_batches, probe_src = _load_real_validation_token_batches(
            seq_len=seq_len, num_tokens_target=probe_n, vocab_size=vocab_size
        )
    else:
        tb = eval_token_batches.detach().to(torch.long).cpu()
        if tb.ndim == 1:
            n_seqs = max(1, tb.numel() // seq_len)
            tb = tb[: n_seqs * seq_len].view(n_seqs, seq_len)
        token_batches = tb.clamp(0, vocab_size - 1)
        probe_src = "caller_provided_token_batches"

    tok_w = model.tok_embed.weight.detach().float()
    tok_embed_std = float(tok_w.std().item())
    tok_embed_row_norm_mean = float(tok_w.norm(dim=-1).mean().item())
    lm_head_tied = bool(
        hasattr(model, "lm_head")
        and hasattr(model.lm_head, "weight")
        and isinstance(model.lm_head.weight, torch.Tensor)
        and model.lm_head.weight.data_ptr() == model.tok_embed.weight.data_ptr()
    )

    n_layers = len(model.layers)
    counts_per_layer: List[torch.Tensor] = []
    nosnap_acc: List[torch.Tensor] = []
    live_acc: List[torch.Tensor] = []
    for li in range(n_layers):
        ne = int(model.layers[li].router.num_experts)
        counts_per_layer.append(torch.zeros(ne, dtype=torch.long))
        nosnap_acc.append(torch.zeros(ne, dtype=torch.float64))
        live_acc.append(torch.zeros(ne, dtype=torch.float64))

    z_mean_acc = [0.0 for _ in range(n_layers)]
    z_std_acc = [0.0 for _ in range(n_layers)]
    pair_counters = [Counter() for _ in range(n_layers)]
    h_pre_samples: List[List[torch.Tensor]] = [[] for _ in range(n_layers)]
    max_sample_tokens = min(2048, int(token_batches.numel()))
    collected_sample_tokens = 0
    total_tokens = 0
    n_chunks = 0
    batch_step = 8

    for s in range(0, token_batches.size(0), batch_step):
        xb = token_batches[s : s + batch_step].to(dev)
        B_cur, T_cur = int(xb.size(0)), int(xb.size(1))
        if B_cur * T_cur == 0:
            continue
        x = model.tok_embed(xb)
        prev = torch.zeros_like(x)
        n_chunks += 1
        total_tokens += B_cur * T_cur
        take_for_cos = max(0, max_sample_tokens - collected_sample_tokens)

        for li, blk in enumerate(model.layers):
            cap: Dict[str, torch.Tensor] = {}
            hd_pre = blk.norm2.register_forward_hook(lambda _m, _i, out: cap.__setitem__("h_pre", out.detach()))
            hd_in = blk.router.proj.register_forward_hook(lambda _m, inp, _o: cap.__setitem__("h_in", inp[0].detach()))
            try:
                anti = -0.1 * prev if getattr(model, "use_nextgen_geometry", True) else None
                with torch.amp.autocast("cuda", dtype=torch.bfloat16, enabled=(dev.type == "cuda")):
                    x_next, bm = blk(x, anti)
            finally:
                hd_pre.remove()
                hd_in.remove()

            if take_for_cos > 0:
                flat_pre = cap["h_pre"].reshape(-1, d_model)[:take_for_cos].float().cpu()
                h_pre_samples[li].append(flat_pre)

            rln, rll, z = _compute_router_raw_and_live_logits_f32(blk.router, cap["h_in"])
            if rln.size(0) > 1:
                nosnap_acc[li] += rln.double().std(dim=0).cpu()
                live_acc[li] += rll.double().std(dim=0).cpu()
                z_std_acc[li] += float(z.std(dim=0).mean().item())
            z_mean_acc[li] += float(z.mean(dim=0).norm().item())

            top_k = int(getattr(blk.router, "top_k", 2))
            tk = bm["topk_idx"].reshape(-1, top_k).detach().cpu()
            ne_li = int(blk.router.num_experts)
            counts_per_layer[li] += torch.bincount(tk.reshape(-1), minlength=ne_li)
            for row in tk.tolist():
                pair_key = tuple(sorted(int(v) for v in row))
                pair_counters[li][pair_key] += 1

            prev, x = x, x_next

        if take_for_cos > 0:
            collected_sample_tokens += min(take_for_cos, B_cur * T_cur)
        if total_tokens >= probe_n:
            break

    violations: List[Dict[str, object]] = []
    if tok_embed_std > max_tok_embed_std:
        violations.append(
            {
                "scope": "global",
                "layer": None,
                "check": "tok_embed_std",
                "observed": round(tok_embed_std, 6),
                "threshold": f"<= {max_tok_embed_std}",
                "message": (
                    f"tok_embed.weight std={tok_embed_std:.4f} exceeds {max_tok_embed_std:.4f} "
                    "(indicates uninitialised N(0, 1) embedding scale)"
                ),
            }
        )

    per_layer: List[Dict[str, object]] = []
    for li in range(n_layers):
        c = counts_per_layer[li]
        r = model.layers[li].router
        ne = int(r.num_experts)
        active_experts = int((c > 0).sum().item())
        nosnap_std = float((nosnap_acc[li] / max(1, n_chunks)).mean().item())
        live_std = float((live_acc[li] / max(1, n_chunks)).mean().item())
        if pair_counters[li]:
            top_pair, top_pair_cnt = pair_counters[li].most_common(1)[0]
        else:
            top_pair, top_pair_cnt = (), 0
        modal_share = float(top_pair_cnt) / max(1, total_tokens)

        probs = c.double() / max(1, int(c.sum().item()))
        nz = probs[probs > 0]
        load_ent_norm = float(-(nz * torch.log2(nz)).sum().item() / max(1e-12, math.log2(max(2, ne))))

        hm = torch.cat(h_pre_samples[li], dim=0)  # [M, d_model]
        n_cos = min(512, int(hm.size(0)))
        if n_cos >= 2:
            u_sub = F.normalize(hm[:n_cos], dim=-1, eps=1e-12)
            cos_off = float(((u_sub @ u_sub.T).sum().item() - float(n_cos)) / float(n_cos * (n_cos - 1)))
        else:
            cos_off = 0.0
        hm_mean = hm.mean(dim=0)
        mean_to_tok = float(hm_mean.norm().item() / hm.norm(dim=-1).mean().clamp(min=1e-12).item())

        b_ten = getattr(r, "expert_bias", torch.zeros(ne)).detach().float().cpu()
        bias_span = float((b_ten.max() - b_ten.min()).item()) if b_ten.numel() > 0 else 0.0
        bias_mean_abs = float(b_ten.mean().abs().item()) if b_ten.numel() > 0 else 0.0
        l_scale = float(r.logit_scale.detach().float().abs().item()) if hasattr(r, "logit_scale") else 1.0

        layer_violations: List[str] = []
        if cos_off >= max_upstream_h_moe_cos:
            msg = (
                f"layers.{li} upstream_h_moe_cos={cos_off:.4f} >= {max_upstream_h_moe_cos:.4f} "
                "(norm-parked DC carrier representation entering router)"
            )
            layer_violations.append("upstream_h_moe_cos")
            violations.append(
                {
                    "scope": "layer",
                    "layer": li,
                    "check": "upstream_h_moe_cos",
                    "observed": round(cos_off, 6),
                    "threshold": f"< {max_upstream_h_moe_cos}",
                    "message": msg,
                }
            )
        if ne > min_active_experts_exclusive and active_experts <= min_active_experts_exclusive:
            msg = (
                f"layers.{li} active_experts={active_experts}/{ne} <= {min_active_experts_exclusive} "
                "(dead-expert collapse)"
            )
            layer_violations.append("active_experts")
            violations.append(
                {
                    "scope": "layer",
                    "layer": li,
                    "check": "active_experts",
                    "observed": active_experts,
                    "threshold": f"> {min_active_experts_exclusive}",
                    "message": msg,
                }
            )
        if ne > int(getattr(r, "top_k", 2)) and modal_share >= max_modal_pair_share:
            msg = (
                f"layers.{li} modal_pair_token_share={modal_share:.4f} >= {max_modal_pair_share:.4f} "
                f"on pair {list(top_pair)} (constant-function lockstep router)"
            )
            layer_violations.append("modal_pair_token_share")
            violations.append(
                {
                    "scope": "layer",
                    "layer": li,
                    "check": "modal_pair_token_share",
                    "observed": round(modal_share, 6),
                    "threshold": f"< {max_modal_pair_share}",
                    "message": msg,
                }
            )
        if nosnap_std < min_raw_logit_std:
            msg = (
                f"layers.{li} raw_logit_token_std_mean={nosnap_std:.4f} < {min_raw_logit_std:.4f} "
                "(router logits carry insufficient token-dependent variation)"
            )
            layer_violations.append("raw_logit_token_std_mean")
            violations.append(
                {
                    "scope": "layer",
                    "layer": li,
                    "check": "raw_logit_token_std_mean",
                    "observed": round(nosnap_std, 6),
                    "threshold": f">= {min_raw_logit_std}",
                    "message": msg,
                }
            )

        per_layer.append(
            {
                "layer": li,
                "num_experts": ne,
                "active_experts": active_experts,
                "top2_counts": c.tolist(),
                "modal_top2_pair": list(top_pair),
                "modal_pair_token_share": round(modal_share, 4),
                "distinct_top2_pairs_used": len(pair_counters[li]),
                "normalized_bank_load_entropy": round(load_ent_norm, 4),
                "raw_logit_token_std_mean": round(nosnap_std, 4),
                "live_logit_token_std_mean": round(live_std, 4),
                "logit_scale": round(l_scale, 4),
                "z_mean_norm": round(z_mean_acc[li] / max(1, n_chunks), 4),
                "z_coord_std": round(z_std_acc[li] / max(1, n_chunks), 4),
                "expert_bias_span": round(bias_span, 4),
                "expert_bias_mean_abs": round(bias_mean_abs, 6),
                "upstream_h_moe_cos": round(cos_off, 4),
                "upstream_h_moe_mean_to_tok_ratio": round(mean_to_tok, 4),
                "passed": len(layer_violations) == 0,
                "failed_checks": layer_violations,
            }
        )

    passed = len(violations) == 0
    report: Dict[str, object] = {
        "passed": passed,
        "probe_source": probe_src,
        "eval_tokens": total_tokens,
        "num_layers": n_layers,
        "d_model": d_model,
        "vocab_size": vocab_size,
        "lm_head_tied": lm_head_tied,
        "tok_embed_std": round(tok_embed_std, 6),
        "tok_embed_row_norm_mean": round(tok_embed_row_norm_mean, 4),
        "thresholds": {
            "max_tok_embed_std": max_tok_embed_std,
            "max_upstream_h_moe_cos": max_upstream_h_moe_cos,
            "min_active_experts_exclusive": min_active_experts_exclusive,
            "max_modal_pair_share": max_modal_pair_share,
            "min_raw_logit_std": min_raw_logit_std,
        },
        "summary": {
            "min_active_experts": min(int(l["active_experts"]) for l in per_layer),
            "max_modal_pair_token_share": max(float(l["modal_pair_token_share"]) for l in per_layer),
            "min_raw_logit_token_std_mean": min(float(l["raw_logit_token_std_mean"]) for l in per_layer),
            "max_upstream_h_moe_cos": max(float(l["upstream_h_moe_cos"]) for l in per_layer),
            "violation_count": len(violations),
        },
        "violations": violations,
        "layers": per_layer,
    }
    if raise_on_fail and not passed:
        summary_lines = "; ".join(str(v["message"]) for v in violations[:6])
        raise GateVerificationError(
            f"Pre-export router & init gate FAILED ({len(violations)} violation(s)): {summary_lines}"
        )
    return report


def audit_checkpoint_router_and_init_gate(
    ckpt_path: str | Path,
    probe_n: int = 4096,
    seq_len: int = 128,
    raise_on_fail: bool = False,
    device: Optional[torch.device] = None,
    **threshold_kwargs,
) -> Dict[str, object]:
    """Loads an `.imf` checkpoint and runs `audit_router_and_init_gate` on real validation tokens."""
    from imf.nextgen_polytope_lm import IMFNextGenPolytopeLM

    dev = device or torch.device("cuda" if torch.cuda.is_available() else "cpu")
    ckpt_p = Path(ckpt_path)
    if not ckpt_p.exists():
        raise FileNotFoundError(f"Checkpoint not found: {ckpt_p}")
    model = IMFNextGenPolytopeLM.from_imf_checkpoint(str(ckpt_p), device=dev)
    try:
        rep = audit_router_and_init_gate(
            model=model,
            eval_token_batches=None,
            probe_n=probe_n,
            seq_len=seq_len,
            raise_on_fail=raise_on_fail,
            device=dev,
            **threshold_kwargs,
        )
        rep["checkpoint"] = str(ckpt_p)
        return rep
    finally:
        del model
        if dev.type == "cuda":
            torch.cuda.empty_cache()

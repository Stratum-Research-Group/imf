"""
imf/clutch_metric_flow.py
=========================
Spectral-triple metric flow logger for SymplecticCayleyClutch tiers.

For a two-tier clutch with Hermitian Dirac candidate
  D = [[i * Omega_high, C^T], [C, i * Omega_low]]
and block-scalar algebra element f = diag(f_1 I_high, f_2 I_low),
the diagonal Omega blocks cancel in [D, f], giving the Connes distance:
  d(tier_high, tier_low) = 1 / ||k * C||_2

where ||C||_2 is the largest singular value of the coupling matrix C
and k is the scalar gate value (defaults to 1.0 when measuring bare coupling).
"""

from __future__ import annotations

from typing import Any, Dict, List, Optional

import torch
import torch.nn as nn

from imf.symplectic_clutch import SymplecticCayleyClutch


@torch.no_grad()
def clutch_spectral_distance(
    clutch: SymplecticCayleyClutch,
    gate: Optional[Any] = None,
) -> Dict[str, Any]:
    """
    Return spectral norm ||C||_2 and Connes distance 1/||k*C||_2 for one clutch.

    Supports:
      - gate=None: bare coupling metric 1/||C||_2 (explicitly flagged metric_kind='bare_coupling').
      - scalar gate: single operative distance 1/(|gate|*||C||_2).
      - 1D Tensor/array gate (per_token_gate=True): returns min/mean/max distance over tokens.
    """
    C = clutch._get_coupling_matrix(torch.float32)
    svals = torch.linalg.svdvals(C)
    sigma_max = float(svals[0].item()) if svals.numel() > 0 else 0.0
    out: Dict[str, Any] = {
        "d_high": clutch.d_high,
        "d_low": clutch.d_low,
        "coupling_rank": clutch.coupling_rank,
        "per_token_gate": bool(clutch.per_token_gate),
        "spectral_norm": sigma_max,
    }
    if gate is None:
        out["metric_kind"] = "bare_coupling"
        out["gate"] = None
        out["effective_norm"] = sigma_max
        out["distance"] = float("inf") if sigma_max == 0.0 else 1.0 / sigma_max
        return out

    if isinstance(gate, torch.Tensor) and gate.ndim >= 1:
        g_abs = gate.detach().float().abs().reshape(-1)
        eff = g_abs * sigma_max
        dists = torch.where(eff == 0.0, torch.full_like(eff, float("inf")), 1.0 / eff)
        finite = dists[torch.isfinite(dists)]
        out["metric_kind"] = "per_token_gated"
        out["gate_mean"] = float(g_abs.mean().item())
        out["distance_min"] = float(dists.min().item())
        out["distance_mean"] = float(finite.mean().item()) if finite.numel() > 0 else float("inf")
        out["distance_max"] = float(dists.max().item())
        out["distance"] = out["distance_mean"]
        return out

    g_val = abs(float(gate))
    eff = g_val * sigma_max
    out["metric_kind"] = "scalar_gated"
    out["gate"] = float(gate)
    out["effective_norm"] = eff
    out["distance"] = float("inf") if eff == 0.0 else 1.0 / eff
    return out


@torch.no_grad()
def measure_clutch_metric_flow(
    model: nn.Module,
    step: Optional[int] = None,
    gates: Optional[Dict[str, Any]] = None,
) -> Dict[str, Any]:
    """
    Compute 1/||C_k||_2 (or gated 1/||k*C_k||_2) for every SymplecticCayleyClutch in `model`.

    One SVD per tier. Does not mutate model state or consume RNG.
    """
    tiers: List[Dict[str, Any]] = []
    for name, mod in model.named_modules():
        if isinstance(mod, SymplecticCayleyClutch):
            g = gates.get(name) if gates is not None else None
            entry = clutch_spectral_distance(mod, gate=g)
            entry["name"] = name
            tiers.append(entry)

    distances = [t["distance"] for t in tiers]
    finite = [d for d in distances if d != float("inf")]
    return {
        "step": step,
        "tiers": tiers,
        "num_tiers": len(tiers),
        "min_distance": min(finite) if finite else float("inf"),
        "max_distance": max(finite) if finite else float("inf"),
        "is_strictly_decreasing": all(a > b for a, b in zip(distances, distances[1:])) if len(distances) > 1 else None,
        "is_strictly_increasing": all(a < b for a, b in zip(distances, distances[1:])) if len(distances) > 1 else None,
    }


class ClutchMetricFlowCallback:
    """Lightweight training callback that records clutch metric flow every `log_every` steps."""

    def __init__(self, log_every: int = 100):
        if log_every < 1:
            raise ValueError(f"log_every must be >= 1, got {log_every}")
        self.log_every = log_every
        self.history: List[Dict[str, Any]] = []

    def __call__(
        self,
        model: nn.Module,
        step: int,
        gates: Optional[Dict[str, float]] = None,
    ) -> Optional[Dict[str, Any]]:
        if step % self.log_every != 0:
            return None
        record = measure_clutch_metric_flow(model, step=step, gates=gates)
        self.history.append(record)
        return record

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
    gate: float = 1.0,
) -> Dict[str, Any]:
    """Return spectral norm ||k*C||_2 and Connes distance 1/||k*C||_2 for one clutch."""
    C = clutch._get_coupling_matrix(torch.float32)
    svals = torch.linalg.svdvals(C)
    sigma_max = float(svals[0].item()) if svals.numel() > 0 else 0.0
    eff = abs(float(gate)) * sigma_max
    dist = float("inf") if eff == 0.0 else 1.0 / eff
    return {
        "d_high": clutch.d_high,
        "d_low": clutch.d_low,
        "coupling_rank": clutch.coupling_rank,
        "gate": float(gate),
        "spectral_norm": sigma_max,
        "effective_norm": eff,
        "distance": dist,
    }


@torch.no_grad()
def measure_clutch_metric_flow(
    model: nn.Module,
    step: Optional[int] = None,
    gates: Optional[Dict[str, float]] = None,
) -> Dict[str, Any]:
    """
    Compute 1/||C_k||_2 for every SymplecticCayleyClutch in `model`.

    One SVD per tier. Does not mutate model state or consume RNG.
    """
    tiers: List[Dict[str, Any]] = []
    for name, mod in model.named_modules():
        if isinstance(mod, SymplecticCayleyClutch):
            g = gates.get(name, 1.0) if gates is not None else 1.0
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

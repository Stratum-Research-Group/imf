"""
imf/virtualized_leech_cell.py
Hierarchical 24-Dimensional Leech Lattice (\u039b_24) Virtualized Cell Layer.

Greedy residual quantization over genuine Leech minimal vectors (the repo's canonical
imf/leech_lattice.generate_leech24_minimal_roots(): 196,560 vectors of norm^2 8):
- Physical storage: one slice of `slice_size` minimal vectors (evenly spaced over the full
  list so all three vector shapes are represented); `slice_size=None` uses all 196,560.
- Nested addressing: D sequential levels, each an argmax over the slice
  (O(D * slice_size * 24) work per vector; not logarithmic bisection).
- Address PATHS: slice_size^D (upper bound). Distinct reachable points can be fewer; see
  distinct_virtual_cells() for the exact count where enumerable.
- Autograd: straight-through estimator for x; level_biases enter the output and train.
- Evaluates quantization distortion, memory, and throughput.
"""

import math
import time
import torch
import torch.nn as nn
import torch.nn.functional as F
from typing import Tuple, List, Dict, Any, Optional
from imf.leech_lattice import generate_leech24_minimal_roots


class VirtualizedLeechCell(nn.Module):
    """
    24-Dimensional Leech Lattice (\u039b_24) Hierarchical Virtual Cell.
    Recursively nests D levels of Leech root contractions:
        x_D = \u2211_{d=0}^{D-1} \u03b3^d \u00b7 c_d,  c_d \u2208 minimal vectors of \u039b_24
    """

    def __init__(self, depth: int = 3, scale_factor: float = 0.5,
                 slice_size: Optional[int] = 1024, device: str = "cpu"):
        super().__init__()
        self.depth = depth
        self.scale_factor = scale_factor
        full = generate_leech24_minimal_roots()                  # [196560, 24] float32, norm^2 = 8
        if slice_size is None or slice_size >= full.shape[0]:
            sel = full
        else:
            idx = torch.linspace(0, full.shape[0] - 1, slice_size).round().long()
            sel = full[idx]
        # Exact integer form (2x the coordinates; entries of the roots are multiples of 1/2)
        self._roots_int = (sel * 2).round().long()               # not a buffer
        self.slice_size = int(sel.shape[0])

        # Physical storage: one slice of genuine Leech minimal vectors
        self.register_buffer("base_roots", sel.clone().to(device))

        # Learnable continuous transition bias per depth level (enters the output; trainable)
        self.level_biases = nn.Parameter(torch.zeros(depth, 24, device=device))

    @property
    def total_addressable_virtual_cells(self) -> float:
        """Number of address PATHS (slice_size^D). Upper bound on distinct points."""
        return float(self.slice_size ** self.depth)

    def distinct_virtual_cells(self, max_points: int = 5_000_000) -> Optional[int]:
        """Exact count of distinct reachable points sum_d 0.5^d * root_d (biases shift all
        points equally). None if scale_factor != 0.5 (no exact integer grid) or if
        slice_size^D exceeds `max_points` (too large to enumerate)."""
        if self.scale_factor != 0.5 or self.slice_size ** self.depth > max_points:
            return None
        pts = self._roots_int.clone()                              # level 0, integer coords
        for d in range(1, self.depth):
            # scale everything by 2 per level to stay on the integer grid: 2*prev + root
            pts = (2 * pts[:, None, :] + self._roots_int[None, :, :]).reshape(-1, 24)
        return int(torch.unique(pts, dim=0).shape[0])

    @property
    def physical_memory_bytes(self) -> int:
        return self.base_roots.numel() * self.base_roots.element_size()

    def forward(self, x: torch.Tensor) -> Tuple[torch.Tensor, List[torch.Tensor]]:
        """
        Greedy residual quantization in 24 dimensions:
        Input:  [Batch, 24] continuous embedding vector
        Output:
            reconstructed: [Batch, 24] quantized point (STE gradient to x; level_biases trainable)
            virtual_addresses: list of `depth` tensors [Batch] of selected root indices
        """
        device = x.device
        base = self.base_roots.to(device)
        curr_vec = x.detach().clone()
        virtual_addresses = []
        reconstructed = torch.zeros_like(x)
        accum_bias = torch.zeros_like(x)

        for d in range(self.depth):
            radius = self.scale_factor ** d
            level_roots = base * radius

            # All roots have equal norm, so max dot product == nearest root.
            scores = torch.matmul(curr_vec, level_roots.T)           # [Batch, slice_size]
            best_idx = torch.argmax(scores, dim=-1)
            virtual_addresses.append(best_idx)

            selected_root = level_roots[best_idx]
            reconstructed = reconstructed + selected_root
            accum_bias = accum_bias + self.level_biases[d] * radius

            # Residual for the next nesting level (bias shifts the next search target)
            curr_vec = curr_vec - selected_root + (self.level_biases[d] * radius).detach()

        # STE: forward = quantized point (+ bias); backward = identity to x, real grad to biases
        out = x + (reconstructed - x).detach() + accum_bias
        return out, virtual_addresses


def benchmark_leech_coset_expansion():
    device = "cuda" if torch.cuda.is_available() else "cpu"
    print("=" * 80)
    print("  IMF 24D Leech Lattice (\u039b_24) Coset Expansion Benchmark (D > 2)")
    print(f"  Target Device: {device} ({torch.cuda.get_device_name(0) if device=='cuda' else 'CPU'})")
    print("=" * 80)

    depths = [1, 2, 3, 4]
    results = []
    batch_size = 128

    for d in depths:
        cell = VirtualizedLeechCell(depth=d, scale_factor=0.5, slice_size=1024, device=device)
        path_cells = cell.total_addressable_virtual_cells          # slice_size^D address paths
        distinct = cell.distinct_virtual_cells()                    # exact when enumerable
        total_cells = float(distinct) if distinct is not None else path_cells
        base_bytes = cell.physical_memory_bytes
        # Equivalent FP16 memory: total_cells * 24 dims * 2 bytes
        equiv_fp16_bytes = total_cells * 24 * 2
        comp_ratio = equiv_fp16_bytes / base_bytes if base_bytes > 0 else 1.0

        # Run forward projection and compute reconstruction error
        x = torch.randn(batch_size, 24, device=device, requires_grad=True)
        
        # Warmup
        for _ in range(3):
            _ = cell(x)
        if device == "cuda":
            torch.cuda.synchronize()

        iters = 50
        t0 = time.perf_counter()
        for _ in range(iters):
            reconstructed, addrs = cell(x)
        if device == "cuda":
            torch.cuda.synchronize()
        latency_ms = ((time.perf_counter() - t0) / iters) * 1000.0

        loss = F.mse_loss(reconstructed, x)
        loss.backward()

        print(f"Depth D={d:1d} | Virtual Cells: {total_cells:12.2e} ({'distinct' if distinct is not None else 'paths, upper bound'}) | Physical RAM: {base_bytes/1024:6.1f} KB | Equivalent FP16: {equiv_fp16_bytes/(1024*1024):10.2f} MB | Comp: {comp_ratio:12.2e}x | Latency: {latency_ms:.3f} ms | MSE: {loss.item():.5f}")

        results.append({
            "depth": d,
            "total_cells": total_cells,
            "address_paths": path_cells,
            "distinct_cells": distinct,
            "physical_bytes": base_bytes,
            "equiv_fp16_bytes": equiv_fp16_bytes,
            "compression_ratio": comp_ratio,
            "latency_ms": latency_ms,
            "reconstruction_mse": float(loss.item())
        })

    import json
    from pathlib import Path
    out_file = Path("docs/benchmarks/leech_coset_expansion_benchmark.json")
    out_file.parent.mkdir(parents=True, exist_ok=True)
    with open(out_file, "w") as f:
        json.dump(results, f, indent=2)
    print(f"\n[✓] Leech coset expansion results saved to {out_file}")
    return results


if __name__ == "__main__":
    benchmark_leech_coset_expansion()

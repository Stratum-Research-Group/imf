#!/usr/bin/env python3
"""
Isolated Clutch Microbenchmark (CUDA Event Timing)
===================================================
Measures exact microsecond/millisecond latency of:
  1. Full-width SymplecticCayleyClutch (linalg.solve, exact)
  2. Full-width SymplecticCayleyClutch (pade2, rank=8)
  3. BlockDiagonalSymplecticClutch (so(24)^k + fused transpose SM 12.0 .so)
at B=8, T=128, d_low=512, d_high=1024 in bfloat16 on CUDA.
"""

import torch
from imf.symplectic_clutch import BlockDiagonalSymplecticClutch, SymplecticCayleyClutch


def bench(fn, hh, hl, iters: int = 100) -> float:
    for _ in range(15):
        _ = fn(hh, hl)
    torch.cuda.synchronize()
    ev0, ev1 = torch.cuda.Event(enable_timing=True), torch.cuda.Event(enable_timing=True)
    ev0.record()
    for _ in range(iters):
        _ = fn(hh, hl)
    ev1.record()
    torch.cuda.synchronize()
    return ev0.elapsed_time(ev1) / iters  # ms


def main() -> None:
    device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
    if device.type != "cuda":
        print("CUDA not available; skipping microbenchmark.")
        return
    B, T, d_low, d_high = 8, 128, 512, 1024
    hh = torch.randn(B, T, d_high, device=device, dtype=torch.bfloat16)
    hl = torch.randn(B, T, d_low, device=device, dtype=torch.bfloat16)

    c_exact = SymplecticCayleyClutch(d_high=d_high, d_low=d_low, solver_mode="exact").to(device)
    c_pade = SymplecticCayleyClutch(d_high=d_high, d_low=d_low, coupling_rank=8, solver_mode="pade2").to(device).bfloat16()
    c_blk = BlockDiagonalSymplecticClutch(d_high=d_high, d_low=d_low, b_high=16, b_low=8, single_step=True).to(device).bfloat16()

    with torch.no_grad():
        t_exact = bench(c_exact, hh, hl, iters=30)
        t_pade = bench(c_pade, hh, hl, iters=100)
        t_blk = bench(c_blk, hh, hl, iters=100)

    print(
        f"[MICROBENCH B=8,T=128,D=512/1024 bf16] "
        f"exact(linalg.solve)={t_exact:.3f} ms | "
        f"pade2(rank=8)={t_pade:.3f} ms | "
        f"block_diag_so24_sm120={t_blk:.3f} ms ({t_exact / t_blk:.1f}x vs exact)"
    )


if __name__ == "__main__":
    main()

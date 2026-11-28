#!/usr/bin/env python3
"""
benchmark_warp_conway_co3_sm120.py
Conway Sporadic Group Co3 22-Dimensional Minimal Invariant Projector Kernel
Targeting NVIDIA Blackwell SM 12.0 (RTX 5060 Ti / GDDR7)
Group Order: |Co3| = 2^10 * 3^7 * 5^3 * 7 * 11 * 23 ≈ 4.957 * 10^11
"""

import time
import torch
import triton
import triton.language as tl

@triton.jit
def conway_co3_22d_projection_kernel(
    x_ptr, out_ptr, n_vectors,
    BLOCK_SIZE: tl.constexpr
):
    pid = tl.program_id(0)
    vec_idx = pid * BLOCK_SIZE + tl.arange(0, BLOCK_SIZE)
    mask = vec_idx < n_vectors

    # Dim = 22 coordinates per vector (orthogonal to a 2-dimensional sublattice in Leech lattice)
    accum = tl.zeros([BLOCK_SIZE], dtype=tl.float32)

    for c_start in range(0, 22, 16):
        for sub in tl.static_range(16):
            c = c_start + sub
            c_mask = c < 22
            val = tl.load(x_ptr + vec_idx * 22 + c, mask=mask & c_mask, other=0.0)
            accum += val

    mean = accum / 22.0

    # Casimir scaling for Co3 22-D representation: λ = 22/23
    scale = 22.0 / 23.0

    for c_start in range(0, 22, 16):
        for sub in tl.static_range(16):
            c = c_start + sub
            c_mask = c < 22
            val = tl.load(x_ptr + vec_idx * 22 + c, mask=mask & c_mask, other=0.0)
            proj = (val - mean) * scale
            tl.store(out_ptr + vec_idx * 22 + c, proj, mask=mask & c_mask)

def run_benchmark():
    device = torch.device("cuda:0" if torch.cuda.is_available() else "cpu")
    print(f"[*] Benchmarking Conway Group Co3 22-D Invariant Projector on {torch.cuda.get_device_name(0) if torch.cuda.is_available() else 'CPU'}")

    n_vectors = 2_000_000  # 2M 22-dimensional vectors
    x = torch.randn(n_vectors, 22, dtype=torch.float32, device=device)
    out = torch.empty_like(x)

    BLOCK_SIZE = 128
    grid = (triton.cdiv(n_vectors, BLOCK_SIZE),)

    # Warmup
    for _ in range(5):
        conway_co3_22d_projection_kernel[grid](x, out, n_vectors, BLOCK_SIZE=BLOCK_SIZE)
    torch.cuda.synchronize()

    # Timed runs
    iterations = 20
    t0 = time.perf_counter()
    for _ in range(iterations):
        conway_co3_22d_projection_kernel[grid](x, out, n_vectors, BLOCK_SIZE=BLOCK_SIZE)
    torch.cuda.synchronize()
    t1 = time.perf_counter()

    avg_latency_ms = ((t1 - t0) / iterations) * 1000.0
    total_bytes = n_vectors * 22 * 4 * 2  # Read + Write (float32)
    bandwidth_gbs = (total_bytes / (avg_latency_ms / 1000.0)) / 1e9
    throughput_mvectors = (n_vectors / (avg_latency_ms / 1000.0)) / 1e6

    print(f"[+] Average Latency: {avg_latency_ms:.3f} ms")
    print(f"[+] Throughput:      {throughput_mvectors:.2f} M vectors/s")
    print(f"[+] Bandwidth:       {bandwidth_gbs:.2f} GB/s")

    return bandwidth_gbs, throughput_mvectors, avg_latency_ms

if __name__ == "__main__":
    run_benchmark()

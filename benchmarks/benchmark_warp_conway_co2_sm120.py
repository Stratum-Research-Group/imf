#!/usr/bin/env python3
"""
benchmark_warp_conway_co2_sm120.py
Conway Sporadic Group Co2 23-Dimensional Minimal Invariant Projector Kernel
Targeting NVIDIA Blackwell SM 12.0 (RTX 5060 Ti / GDDR7)
Group Order: |Co2| = 2^18 * 3^6 * 5^3 * 7 * 11 * 23 ≈ 4.23 * 10^13
"""

import time
import torch
import triton
import triton.language as tl

@triton.jit
def conway_co2_23d_projection_kernel(
    x_ptr, out_ptr, n_vectors,
    BLOCK_SIZE: tl.constexpr
):
    pid = tl.program_id(0)
    vec_idx = pid * BLOCK_SIZE + tl.arange(0, BLOCK_SIZE)
    mask = vec_idx < n_vectors

    # Dim = 23 coordinates per vector (orthogonal complement to a norm-4 Leech vector)
    accum = tl.zeros([BLOCK_SIZE], dtype=tl.float32)

    # Co2 projection: subtract zero-sum component and apply 23-D Casimir contraction
    for c_start in range(0, 23, 16):
        for sub in tl.static_range(16):
            c = c_start + sub
            c_mask = c < 23
            val = tl.load(x_ptr + vec_idx * 23 + c, mask=mask & c_mask, other=0.0)
            accum += val

    mean = accum / 23.0

    # Casimir scaling: λ = 23/24 for minimal Leech orthogonal slice
    scale = 23.0 / 24.0

    for c_start in range(0, 23, 16):
        for sub in tl.static_range(16):
            c = c_start + sub
            c_mask = c < 23
            val = tl.load(x_ptr + vec_idx * 23 + c, mask=mask & c_mask, other=0.0)
            proj = (val - mean) * scale
            tl.store(out_ptr + vec_idx * 23 + c, proj, mask=mask & c_mask)

def run_benchmark():
    device = torch.device("cuda:0" if torch.cuda.is_available() else "cpu")
    print(f"[*] Benchmarking Conway Group Co2 23-D Invariant Projector on {torch.cuda.get_device_name(0) if torch.cuda.is_available() else 'CPU'}")

    n_vectors = 2_000_000  # 2M 23-dimensional vectors
    x = torch.randn(n_vectors, 23, dtype=torch.float32, device=device)
    out = torch.empty_like(x)

    BLOCK_SIZE = 128
    grid = (triton.cdiv(n_vectors, BLOCK_SIZE),)

    # Warmup
    for _ in range(5):
        conway_co2_23d_projection_kernel[grid](x, out, n_vectors, BLOCK_SIZE=BLOCK_SIZE)
    torch.cuda.synchronize()

    # Timed runs
    iterations = 20
    t0 = time.perf_counter()
    for _ in range(iterations):
        conway_co2_23d_projection_kernel[grid](x, out, n_vectors, BLOCK_SIZE=BLOCK_SIZE)
    torch.cuda.synchronize()
    t1 = time.perf_counter()

    avg_latency_ms = ((t1 - t0) / iterations) * 1000.0
    total_bytes = n_vectors * 23 * 4 * 2  # Read + Write (float32)
    bandwidth_gbs = (total_bytes / (avg_latency_ms / 1000.0)) / 1e9
    throughput_mvectors = (n_vectors / (avg_latency_ms / 1000.0)) / 1e6

    print(f"[+] Average Latency: {avg_latency_ms:.3f} ms")
    print(f"[+] Throughput:      {throughput_mvectors:.2f} M vectors/s")
    print(f"[+] Bandwidth:       {bandwidth_gbs:.2f} GB/s")

    return bandwidth_gbs, throughput_mvectors, avg_latency_ms

if __name__ == "__main__":
    run_benchmark()

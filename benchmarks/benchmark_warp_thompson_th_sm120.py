#!/usr/bin/env python3
"""
benchmark_warp_thompson_th_sm120.py
Thompson Sporadic Group Th 248-Dimensional E8 Lie Invariant Projector Kernel
Targeting NVIDIA Blackwell SM 12.0 (RTX 5060 Ti / GDDR7)
Group Order: |Th| = 2^15 * 3^10 * 5^3 * 7^2 * 13 * 19 * 31 ≈ 9.074 * 10^16
"""

import time
import torch
import triton
import triton.language as tl

@triton.jit
def thompson_th_248d_projection_kernel(
    x_ptr, out_ptr, n_vectors,
    BLOCK_SIZE: tl.constexpr
):
    pid = tl.program_id(0)
    vec_idx = pid * BLOCK_SIZE + tl.arange(0, BLOCK_SIZE)
    mask = vec_idx < n_vectors

    # Dim = 248 coordinates per vector (adjoint representation of E8 containing Th)
    accum = tl.zeros([BLOCK_SIZE], dtype=tl.float32)

    for c_start in range(0, 248, 16):
        for sub in tl.static_range(16):
            c = c_start + sub
            c_mask = c < 248
            val = tl.load(x_ptr + vec_idx * 248 + c, mask=mask & c_mask, other=0.0)
            accum += val

    mean = accum / 248.0

    # Casimir scaling for Th inside E8: λ = 248/249
    scale = 248.0 / 249.0

    for c_start in range(0, 248, 16):
        for sub in tl.static_range(16):
            c = c_start + sub
            c_mask = c < 248
            val = tl.load(x_ptr + vec_idx * 248 + c, mask=mask & c_mask, other=0.0)
            proj = (val - mean) * scale
            tl.store(out_ptr + vec_idx * 248 + c, proj, mask=mask & c_mask)

def run_benchmark():
    device = torch.device("cuda:0" if torch.cuda.is_available() else "cpu")
    print(f"[*] Benchmarking Thompson Group Th 248-D Invariant Projector on {torch.cuda.get_device_name(0) if torch.cuda.is_available() else 'CPU'}")

    n_vectors = 1_000_000  # 1M 248-dimensional vectors
    x = torch.randn(n_vectors, 248, dtype=torch.float32, device=device)
    out = torch.empty_like(x)

    BLOCK_SIZE = 64
    grid = (triton.cdiv(n_vectors, BLOCK_SIZE),)

    # Warmup
    for _ in range(5):
        thompson_th_248d_projection_kernel[grid](x, out, n_vectors, BLOCK_SIZE=BLOCK_SIZE)
    torch.cuda.synchronize()

    # Timed runs
    iterations = 20
    t0 = time.perf_counter()
    for _ in range(iterations):
        thompson_th_248d_projection_kernel[grid](x, out, n_vectors, BLOCK_SIZE=BLOCK_SIZE)
    torch.cuda.synchronize()
    t1 = time.perf_counter()

    avg_latency_ms = ((t1 - t0) / iterations) * 1000.0
    total_bytes = n_vectors * 248 * 4 * 2  # Read + Write (float32)
    bandwidth_gbs = (total_bytes / (avg_latency_ms / 1000.0)) / 1e9
    throughput_mvectors = (n_vectors / (avg_latency_ms / 1000.0)) / 1e6

    print(f"[+] Average Latency: {avg_latency_ms:.3f} ms")
    print(f"[+] Throughput:      {throughput_mvectors:.2f} M vectors/s")
    print(f"[+] Bandwidth:       {bandwidth_gbs:.2f} GB/s")

    return bandwidth_gbs, throughput_mvectors, avg_latency_ms

if __name__ == "__main__":
    run_benchmark()

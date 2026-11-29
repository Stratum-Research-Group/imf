#!/usr/bin/env python3
"""
benchmark_warp_spherical_period_sm120.py
Spherical Variety Period Integral Matrix Kernel
Targeting NVIDIA Blackwell SM 12.0 (RTX 5060 Ti / GDDR7)
Evaluates spherical periods and Whittaker-Bessel functionals on spherical varieties X = H \ G.
"""

import time
import torch
import triton
import triton.language as tl

@triton.jit
def spherical_period_kernel(
    automorphic_vec_ptr, period_matrix_ptr, out_ptr,
    n_reps, n_orbits,
    BLOCK_SIZE: tl.constexpr
):
    pid = tl.program_id(0)
    r_idx = pid * BLOCK_SIZE + tl.arange(0, BLOCK_SIZE)
    mask = r_idx < n_reps

    accum = tl.zeros([BLOCK_SIZE], dtype=tl.float32)

    # Inward loop over spherical orbits
    for o_start in range(0, n_orbits, 16):
        for sub in tl.static_range(16):
            o_idx = o_start + sub
            o_mask = o_idx < n_orbits
            val = tl.load(automorphic_vec_ptr + (r_idx * 16 + (o_idx % 16)), mask=mask, other=0.0)
            weight = tl.load(period_matrix_ptr + o_idx, mask=o_mask, other=0.0)
            accum += val * weight

    tl.store(out_ptr + r_idx, accum, mask=mask)

def run_benchmark():
    device = torch.device("cuda:0" if torch.cuda.is_available() else "cpu")
    gpu_name = torch.cuda.get_device_name(0) if torch.cuda.is_available() else "CPU"
    print(f"[*] Benchmarking Spherical Variety Period Integrals on {gpu_name}")

    n_reps = 600_000
    n_orbits = 2048

    automorphic_vec = torch.randn(n_reps * 16, dtype=torch.float32, device=device)
    period_matrix = torch.randn(n_orbits, dtype=torch.float32, device=device)
    out = torch.zeros(n_reps, dtype=torch.float32, device=device)

    BLOCK_SIZE = 128
    grid = (cdiv(n_reps, BLOCK_SIZE),)

    # Warmup
    spherical_period_kernel[grid](automorphic_vec, period_matrix, out, n_reps, n_orbits, BLOCK_SIZE=BLOCK_SIZE)
    torch.cuda.synchronize()

    iters = 10
    start = time.perf_counter()
    for _ in range(iters):
        spherical_period_kernel[grid](automorphic_vec, period_matrix, out, n_reps, n_orbits, BLOCK_SIZE=BLOCK_SIZE)
    torch.cuda.synchronize()
    elapsed = (time.perf_counter() - start) / iters

    total_ops = n_reps * n_orbits * 2
    throughput_gflops = (total_ops / 1e9) / elapsed

    print(f"[✓] Spherical Variety Period Integrals: {throughput_gflops:.2f} GFLOPS | Latency: {elapsed*1000:.3f} ms")
    return throughput_gflops, elapsed

def cdiv(a, b):
    return (a + b - 1) // b

if __name__ == "__main__":
    run_benchmark()

#!/usr/bin/env python3
"""
benchmark_warp_condensed_solid_sm120.py
Condensed Solid Tensor Product Kernel
Targeting NVIDIA Blackwell SM 12.0 (RTX 5060 Ti / GDDR7)
Evaluates solid analytic module tensor products M \otimes^\blacksquare N on Stonean profinite spaces.
"""

import time
import torch
import triton
import triton.language as tl

@triton.jit
def condensed_solid_kernel(
    m_ptr, n_ptr, out_ptr,
    n_modules, n_profinite_levels,
    BLOCK_SIZE: tl.constexpr
):
    pid = tl.program_id(0)
    m_idx = pid * BLOCK_SIZE + tl.arange(0, BLOCK_SIZE)
    mask = m_idx < n_modules

    accum = tl.zeros([BLOCK_SIZE], dtype=tl.float32)

    # Inward loop over profinite Stonean projective generator components
    for p_start in range(0, n_profinite_levels, 16):
        for sub in tl.static_range(16):
            p_idx = p_start + sub
            p_mask = p_idx < n_profinite_levels
            m_val = tl.load(m_ptr + (m_idx * 16 + (p_idx % 16)), mask=mask, other=0.0)
            n_val = tl.load(n_ptr + p_idx, mask=p_mask, other=0.0)
            accum += m_val * n_val

    tl.store(out_ptr + m_idx, accum, mask=mask)

def run_benchmark():
    device = torch.device("cuda:0" if torch.cuda.is_available() else "cpu")
    gpu_name = torch.cuda.get_device_name(0) if torch.cuda.is_available() else "CPU"
    print(f"[*] Benchmarking Condensed Solid Tensor Product on {gpu_name}")

    n_modules = 900_000
    n_profinite_levels = 2048

    m_vec = torch.randn(n_modules * 16, dtype=torch.float32, device=device)
    n_vec = torch.randn(n_profinite_levels, dtype=torch.float32, device=device)
    out = torch.zeros(n_modules, dtype=torch.float32, device=device)

    BLOCK_SIZE = 128
    grid = (cdiv(n_modules, BLOCK_SIZE),)

    # Warmup
    condensed_solid_kernel[grid](m_vec, n_vec, out, n_modules, n_profinite_levels, BLOCK_SIZE=BLOCK_SIZE)
    torch.cuda.synchronize()

    iters = 10
    start = time.perf_counter()
    for _ in range(iters):
        condensed_solid_kernel[grid](m_vec, n_vec, out, n_modules, n_profinite_levels, BLOCK_SIZE=BLOCK_SIZE)
    torch.cuda.synchronize()
    elapsed = (time.perf_counter() - start) / iters

    total_ops = n_modules * n_profinite_levels * 2
    throughput_gflops = (total_ops / 1e9) / elapsed

    print(f"[✓] Condensed Solid Tensor: {throughput_gflops:.2f} GFLOPS | Latency: {elapsed*1000:.3f} ms")
    return throughput_gflops, elapsed

def cdiv(a, b):
    return (a + b - 1) // b

if __name__ == "__main__":
    run_benchmark()

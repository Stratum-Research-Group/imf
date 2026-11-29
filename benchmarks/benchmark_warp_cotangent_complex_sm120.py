#!/usr/bin/env python3
"""
benchmark_warp_cotangent_complex_sm120.py
Cotangent Complex Differential Ext-Group Kernel
Targeting NVIDIA Blackwell SM 12.0 (RTX 5060 Ti / GDDR7)
Evaluates obstruction spaces Ext^1(L_{X/S}, O_X) and virtual intersection contractions on derived stacks.
"""

import time
import torch
import triton
import triton.language as tl

@triton.jit
def cotangent_complex_kernel(
    tangent_ptr, obstruction_ptr, out_ptr,
    n_stacks, n_differentials,
    BLOCK_SIZE: tl.constexpr
):
    pid = tl.program_id(0)
    s_idx = pid * BLOCK_SIZE + tl.arange(0, BLOCK_SIZE)
    mask = s_idx < n_stacks

    accum = tl.zeros([BLOCK_SIZE], dtype=tl.float32)

    # Inward loop over differential forms in the cotangent complex
    for d_start in range(0, n_differentials, 16):
        for sub in tl.static_range(16):
            d_idx = d_start + sub
            d_mask = d_idx < n_differentials
            t_val = tl.load(tangent_ptr + (s_idx * 16 + (d_idx % 16)), mask=mask, other=0.0)
            ob_val = tl.load(obstruction_ptr + d_idx, mask=d_mask, other=0.0)
            accum += t_val * ob_val

    tl.store(out_ptr + s_idx, accum, mask=mask)

def run_benchmark():
    device = torch.device("cuda:0" if torch.cuda.is_available() else "cpu")
    gpu_name = torch.cuda.get_device_name(0) if torch.cuda.is_available() else "CPU"
    print(f"[*] Benchmarking Cotangent Complex Ext-Group Contractions on {gpu_name}")

    n_stacks = 800_000
    n_differentials = 2048

    tangent = torch.randn(n_stacks * 16, dtype=torch.float32, device=device)
    obstruction = torch.randn(n_differentials, dtype=torch.float32, device=device)
    out = torch.zeros(n_stacks, dtype=torch.float32, device=device)

    BLOCK_SIZE = 128
    grid = (cdiv(n_stacks, BLOCK_SIZE),)

    # Warmup
    cotangent_complex_kernel[grid](tangent, obstruction, out, n_stacks, n_differentials, BLOCK_SIZE=BLOCK_SIZE)
    torch.cuda.synchronize()

    iters = 10
    start = time.perf_counter()
    for _ in range(iters):
        cotangent_complex_kernel[grid](tangent, obstruction, out, n_stacks, n_differentials, BLOCK_SIZE=BLOCK_SIZE)
    torch.cuda.synchronize()
    elapsed = (time.perf_counter() - start) / iters

    total_ops = n_stacks * n_differentials * 2
    throughput_gflops = (total_ops / 1e9) / elapsed

    print(f"[✓] Cotangent Complex Contractions: {throughput_gflops:.2f} GFLOPS | Latency: {elapsed*1000:.3f} ms")
    return throughput_gflops, elapsed

def cdiv(a, b):
    return (a + b - 1) // b

if __name__ == "__main__":
    run_benchmark()

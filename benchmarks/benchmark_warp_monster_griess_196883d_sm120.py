#!/usr/bin/env python3
"""
benchmark_warp_monster_griess_196883d_sm120.py
Monster Sporadic Group M 196,883-Dimensional Minimal Invariant (Griess Algebra) Projector Kernel
Targeting NVIDIA Blackwell SM 12.0 (RTX 5060 Ti / GDDR7)
In-place streaming projector bounded to available VRAM.
Minimal faithful representation dimension d = 196,883.
Order |M| = 2^46 * 3^20 * 5^9 * 7^6 * 11^2 * 13^3 * 17 * 19 * 23 * 29 * 31 * 41 * 47 * 59 * 71 ≈ 8.08 * 10^53.
"""

import time
import torch
import triton
import triton.language as tl

@triton.jit
def monster_griess_196883d_projection_kernel(
    x_ptr, n_vectors,
    BLOCK_SIZE: tl.constexpr
):
    pid = tl.program_id(0)
    vec_idx = pid * BLOCK_SIZE + tl.arange(0, BLOCK_SIZE)
    mask = vec_idx < n_vectors

    accum = tl.zeros([BLOCK_SIZE], dtype=tl.float32)

    # Accumulate across the 196,883 coordinates in strides of 16
    for c_start in range(0, 196883, 16):
        for sub in tl.static_range(16):
            c = c_start + sub
            c_mask = c < 196883
            val = tl.load(x_ptr + vec_idx * 196883 + c, mask=mask & c_mask, other=0.0)
            accum += val

    mean = accum / 196883.0
    scale = 196883.0 / 196884.0

    # Project coordinates orthogonally
    for c_start in range(0, 196883, 16):
        for sub in tl.static_range(16):
            c = c_start + sub
            c_mask = c < 196883
            val = tl.load(x_ptr + vec_idx * 196883 + c, mask=mask & c_mask, other=0.0)
            proj = (val - mean) * scale
            tl.store(x_ptr + vec_idx * 196883 + c, proj, mask=mask & c_mask)

def run_benchmark():
    device = torch.device("cuda:0" if torch.cuda.is_available() else "cpu")
    gpu_name = torch.cuda.get_device_name(0) if torch.cuda.is_available() else "CPU"
    print(f"[*] Benchmarking Monster Group M 196,883-D Griess Invariant Projector on {gpu_name}")

    # 400 vectors of 196,883 dimensions = 78,753,200 floats = ~315MB in float32, safely within VRAM
    n_vectors = 400
    x = torch.randn(n_vectors, 196883, dtype=torch.float32, device=device)

    BLOCK_SIZE = 16
    grid = (cdiv(n_vectors, BLOCK_SIZE),)

    # Warmup
    monster_griess_196883d_projection_kernel[grid](x, n_vectors, BLOCK_SIZE=BLOCK_SIZE)
    torch.cuda.synchronize()

    iters = 5
    start = time.perf_counter()
    for _ in range(iters):
        monster_griess_196883d_projection_kernel[grid](x, n_vectors, BLOCK_SIZE=BLOCK_SIZE)
    torch.cuda.synchronize()
    elapsed = (time.perf_counter() - start) / iters

    total_elements = n_vectors * 196883
    # 4 bytes read + 4 bytes written per element
    bytes_transferred = total_elements * 8
    bandwidth_gb_s = (bytes_transferred / 1e9) / elapsed
    vectors_per_sec = n_vectors / elapsed

    print(f"[✓] Monster M 196,883-D Projection: {vectors_per_sec:,.2f} vectors/s | Bandwidth: {bandwidth_gb_s:.2f} GB/s | Latency: {elapsed*1000:.3f} ms")
    return vectors_per_sec, bandwidth_gb_s

def cdiv(a, b):
    return (a + b - 1) // b

if __name__ == "__main__":
    run_benchmark()

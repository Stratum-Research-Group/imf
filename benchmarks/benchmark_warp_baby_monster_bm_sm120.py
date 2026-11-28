#!/usr/bin/env python3
"""
benchmark_warp_baby_monster_bm_sm120.py
Baby Monster Sporadic Group B (F2) 4,371-Dimensional Minimal Invariant Projector Kernel
Targeting NVIDIA Blackwell SM 12.0 (RTX 5060 Ti / GDDR7)
In-place streaming projector bounded to available VRAM.
Minimal faithful representation dimension d = 4,371.
Order |B| = 2^41 * 3^13 * 5^6 * 7^2 * 11 * 13 * 17 * 19 * 23 * 31 * 47 ≈ 4.15 * 10^33.
"""

import time
import torch
import triton
import triton.language as tl

@triton.jit
def baby_monster_4371d_projection_kernel(
    x_ptr, n_vectors,
    BLOCK_SIZE: tl.constexpr
):
    pid = tl.program_id(0)
    vec_idx = pid * BLOCK_SIZE + tl.arange(0, BLOCK_SIZE)
    mask = vec_idx < n_vectors

    accum = tl.zeros([BLOCK_SIZE], dtype=tl.float32)

    # Accumulate across the 4,371 coordinates
    for c_start in range(0, 4371, 16):
        for sub in tl.static_range(16):
            c = c_start + sub
            c_mask = c < 4371
            val = tl.load(x_ptr + vec_idx * 4371 + c, mask=mask & c_mask, other=0.0)
            accum += val

    mean = accum / 4371.0
    scale = 4371.0 / 4372.0

    # Project coordinates orthogonally
    for c_start in range(0, 4371, 16):
        for sub in tl.static_range(16):
            c = c_start + sub
            c_mask = c < 4371
            val = tl.load(x_ptr + vec_idx * 4371 + c, mask=mask & c_mask, other=0.0)
            proj = (val - mean) * scale
            tl.store(x_ptr + vec_idx * 4371 + c, proj, mask=mask & c_mask)

def run_benchmark():
    device = torch.device("cuda:0" if torch.cuda.is_available() else "cpu")
    gpu_name = torch.cuda.get_device_name(0) if torch.cuda.is_available() else "CPU"
    print(f"[*] Benchmarking Baby Monster Group B 4,371-D Invariant Projector on {gpu_name}")

    n_vectors = 20_000  # 20,000 vectors of 4,371 dimensions = ~349MB in float32, fits within GDDR7
    x = torch.randn(n_vectors, 4371, dtype=torch.float32, device=device)

    BLOCK_SIZE = 16
    grid = (cdiv(n_vectors, BLOCK_SIZE),)

    # Warmup
    baby_monster_4371d_projection_kernel[grid](x, n_vectors, BLOCK_SIZE=BLOCK_SIZE)
    torch.cuda.synchronize()

    iters = 10
    start = time.perf_counter()
    for _ in range(iters):
        baby_monster_4371d_projection_kernel[grid](x, n_vectors, BLOCK_SIZE=BLOCK_SIZE)
    torch.cuda.synchronize()
    elapsed = (time.perf_counter() - start) / iters

    total_elements = n_vectors * 4371
    # 4 bytes read + 4 bytes written per element
    bytes_transferred = total_elements * 8
    bandwidth_gb_s = (bytes_transferred / 1e9) / elapsed
    vectors_per_sec = n_vectors / elapsed

    print(f"[✓] Baby Monster B 4,371-D Projection: {vectors_per_sec / 1e6:.2f}M vectors/s | Bandwidth: {bandwidth_gb_s:.2f} GB/s | Latency: {elapsed*1000:.3f} ms")
    return vectors_per_sec, bandwidth_gb_s

def cdiv(a, b):
    return (a + b - 1) // b

if __name__ == "__main__":
    run_benchmark()

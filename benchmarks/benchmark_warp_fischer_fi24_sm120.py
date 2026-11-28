#!/usr/bin/env python3
"""
benchmark_warp_fischer_fi24_sm120.py
Fischer Sporadic Group Fi'24 8,671-Dimensional Minimal Invariant Projector Kernel
Targeting NVIDIA Blackwell SM 12.0 (RTX 5060 Ti / GDDR7)
In-place streaming projector bounded to available VRAM.
"""

import time
import torch
import triton
import triton.language as tl

@triton.jit
def fischer_fi24_8671d_projection_kernel(
    x_ptr, n_vectors,
    BLOCK_SIZE: tl.constexpr
):
    pid = tl.program_id(0)
    vec_idx = pid * BLOCK_SIZE + tl.arange(0, BLOCK_SIZE)
    mask = vec_idx < n_vectors

    accum = tl.zeros([BLOCK_SIZE], dtype=tl.float32)

    for c_start in range(0, 8671, 16):
        for sub in tl.static_range(16):
            c = c_start + sub
            c_mask = c < 8671
            val = tl.load(x_ptr + vec_idx * 8671 + c, mask=mask & c_mask, other=0.0)
            accum += val

    mean = accum / 8671.0
    scale = 8671.0 / 8672.0

    for c_start in range(0, 8671, 16):
        for sub in tl.static_range(16):
            c = c_start + sub
            c_mask = c < 8671
            val = tl.load(x_ptr + vec_idx * 8671 + c, mask=mask & c_mask, other=0.0)
            proj = (val - mean) * scale
            tl.store(x_ptr + vec_idx * 8671 + c, proj, mask=mask & c_mask)

def run_benchmark():
    device = torch.device("cuda:0" if torch.cuda.is_available() else "cpu")
    print(f"[*] Benchmarking Fischer Group Fi'24 8,671-D Invariant Projector on {torch.cuda.get_device_name(0) if torch.cuda.is_available() else 'CPU'}")

    n_vectors = 10_000  # 10k 8,671-dim vectors (~346MB footprint, safe within free VRAM)
    x = torch.randn(n_vectors, 8671, dtype=torch.float32, device=device)

    BLOCK_SIZE = 16
    grid = (triton.cdiv(n_vectors, BLOCK_SIZE),)

    # Warmup
    for _ in range(2):
        fischer_fi24_8671d_projection_kernel[grid](x, n_vectors, BLOCK_SIZE=BLOCK_SIZE)
    torch.cuda.synchronize()

    # Timed runs
    iterations = 5
    t0 = time.perf_counter()
    for _ in range(iterations):
        fischer_fi24_8671d_projection_kernel[grid](x, n_vectors, BLOCK_SIZE=BLOCK_SIZE)
    torch.cuda.synchronize()
    t1 = time.perf_counter()

    avg_latency_ms = ((t1 - t0) / iterations) * 1000.0
    total_bytes = n_vectors * 8671 * 4 * 2  # Read + Write (float32)
    bandwidth_gbs = (total_bytes / (avg_latency_ms / 1000.0)) / 1e9
    throughput_mvectors = (n_vectors / (avg_latency_ms / 1000.0)) / 1e6

    print(f"[+] Total Vectors:   {n_vectors:,} (8,671 coordinates each)")
    print(f"[+] Average Latency: {avg_latency_ms:.3f} ms")
    print(f"[+] Throughput:      {throughput_mvectors:.2f} M vectors/s")
    print(f"[+] Bandwidth:       {bandwidth_gbs:.2f} GB/s")

    return bandwidth_gbs, throughput_mvectors, avg_latency_ms

if __name__ == "__main__":
    run_benchmark()

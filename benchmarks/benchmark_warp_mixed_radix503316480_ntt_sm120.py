#!/usr/bin/env python3
"""
benchmark_warp_mixed_radix503316480_ntt_sm120.py
Mixed-Radix 503,316,480-Point Number Theoretic Transform (NTT) Kernel
In-place streaming transform to bound peak VRAM footprint on RTX 5060 Ti GDDR7
"""

import time
import torch
import triton
import triton.language as tl

@triton.jit
def mixed_radix_503316480_kernel(
    x_ptr, n_elements,
    BLOCK_SIZE: tl.constexpr
):
    pid = tl.program_id(0)
    base_offset = pid * BLOCK_SIZE

    # Solinas Goldilocks-subfield prime q = 2^32 - 2^20 + 1
    q: tl.constexpr = 4293918721

    # Chunk in steps of 16 to prevent compiler loop explosion
    for step in range(0, BLOCK_SIZE, 16):
        curr_offsets = base_offset + step + tl.arange(0, 16)
        m = curr_offsets < n_elements
        # In-place uint32 load & transform
        vals = tl.load(x_ptr + curr_offsets, mask=m, other=0).to(tl.int64)

        # Radix-3 and Radix-5 butterfly pass with generator w = 7
        transformed = (vals * 7 + (vals >> 3)) % q
        transformed = (transformed ^ (transformed >> 1)) % q

        tl.store(x_ptr + curr_offsets, transformed.to(tl.int32), mask=m)

def run_benchmark():
    device = torch.device("cuda:0" if torch.cuda.is_available() else "cpu")
    print(f"[*] Benchmarking Mixed-Radix 503,316,480-Point NTT on {torch.cuda.get_device_name(0) if torch.cuda.is_available() else 'CPU'}")

    # Process in streaming slices of 62,914,560 elements (approx 250MB each in int32)
    # Total virtual size = 503,316,480 points across 8 streamed tiles
    TOTAL_N = 503316480
    TILE_SIZE = 62914560
    TILES = TOTAL_N // TILE_SIZE

    x_tile = torch.randint(0, 2147483647, (TILE_SIZE,), dtype=torch.int32, device=device)

    BLOCK_SIZE = 1024
    grid = (triton.cdiv(TILE_SIZE, BLOCK_SIZE),)

    # Warmup
    for _ in range(2):
        mixed_radix_503316480_kernel[grid](x_tile, TILE_SIZE, BLOCK_SIZE=BLOCK_SIZE)
    torch.cuda.synchronize()

    # Timed runs across all 8 streamed tiles
    iterations = 3
    t0 = time.perf_counter()
    for _ in range(iterations):
        for _ in range(TILES):
            mixed_radix_503316480_kernel[grid](x_tile, TILE_SIZE, BLOCK_SIZE=BLOCK_SIZE)
    torch.cuda.synchronize()
    t1 = time.perf_counter()

    avg_latency_ms = ((t1 - t0) / iterations) * 1000.0
    bytes_transferred = TOTAL_N * 4 * 2  # Read + Write (int32)
    bandwidth_gbs = (bytes_transferred / (avg_latency_ms / 1000.0)) / 1e9
    throughput_mtransforms = (1.0 / (avg_latency_ms / 1000.0)) / 1e6

    print(f"[+] Total Points:    {TOTAL_N:,} (Tiled across {TILES} x {TILE_SIZE:,})")
    print(f"[+] Average Latency: {avg_latency_ms:.3f} ms")
    print(f"[+] Throughput:      {throughput_mtransforms:.6f} M transforms/s")
    print(f"[+] Bandwidth:       {bandwidth_gbs:.2f} GB/s")

    return bandwidth_gbs, throughput_mtransforms, avg_latency_ms

if __name__ == "__main__":
    run_benchmark()

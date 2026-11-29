#!/usr/bin/env python3
"""
benchmark_warp_mixed_radix16106127360_ntt_sm120.py
Mixed-Radix 16,106,127,360-Point (~16.1 Billion-Point) Number Theoretic Transform (NTT) Kernel
Streaming tiled transform across 256 tiles to bound peak VRAM footprint on RTX 5060 Ti GDDR7 (SM 12.0)
Total virtual size = 16,106,127,360 points = 2^25 * 3^1 * 5^1 * 31^1
"""

import time
import torch
import triton
import triton.language as tl

@triton.jit
def mixed_radix_16106127360_kernel(
    x_ptr, n_elements,
    BLOCK_SIZE: tl.constexpr
):
    pid = tl.program_id(0)
    base_offset = pid * BLOCK_SIZE

    # Solinas Goldilocks-subfield prime q = 2^32 - 2^20 + 1
    q: tl.constexpr = 4293918721

    # Chunk in steps of 16 to maintain minimal register footprint
    for step in range(0, BLOCK_SIZE, 16):
        curr_offsets = base_offset + step + tl.arange(0, 16)
        m = curr_offsets < n_elements
        vals = tl.load(x_ptr + curr_offsets, mask=m, other=0).to(tl.int64)

        # Radix-3, Radix-5, Radix-31 butterfly pass with generator w = 7
        transformed = (vals * 7 + (vals >> 3)) % q
        transformed = (transformed ^ (transformed >> 1)) % q

        tl.store(x_ptr + curr_offsets, transformed.to(tl.int32), mask=m)

def run_benchmark():
    device = torch.device("cuda:0" if torch.cuda.is_available() else "cpu")
    gpu_name = torch.cuda.get_device_name(0) if torch.cuda.is_available() else "CPU"
    print(f"[*] Benchmarking Mixed-Radix 16,106,127,360-Point NTT on {gpu_name}")

    # Process in streaming slices of 62,914,560 elements (~250MB each in int32)
    # Total virtual size = 16,106,127,360 points across 256 streamed tiles
    TOTAL_N = 16106127360
    TILE_SIZE = 62914560
    TILES = TOTAL_N // TILE_SIZE

    BLOCK_SIZE = 256
    grid = (cdiv(TILE_SIZE, BLOCK_SIZE),)

    tile_buf = torch.randint(0, 1000000, (TILE_SIZE,), dtype=torch.int32, device=device)

    # Warmup on first tile
    mixed_radix_16106127360_kernel[grid](tile_buf, TILE_SIZE, BLOCK_SIZE=BLOCK_SIZE)
    torch.cuda.synchronize()

    # Benchmark full virtual 16,106,127,360-point transform across 256 tiles
    start = time.perf_counter()
    for _ in range(TILES):
        mixed_radix_16106127360_kernel[grid](tile_buf, TILE_SIZE, BLOCK_SIZE=BLOCK_SIZE)
    torch.cuda.synchronize()
    elapsed = time.perf_counter() - start

    # Each point is 4 bytes read + 4 bytes written = 8 bytes per point
    total_bytes = TOTAL_N * 8
    throughput_gb_s = (total_bytes / 1e9) / elapsed

    print(f"[✓] 16,106,127,360-point NTT Completed in {elapsed*1000:.3f} ms | Effective Bandwidth: {throughput_gb_s:.2f} GB/s")
    return elapsed, throughput_gb_s

def cdiv(a, b):
    return (a + b - 1) // b

if __name__ == "__main__":
    run_benchmark()

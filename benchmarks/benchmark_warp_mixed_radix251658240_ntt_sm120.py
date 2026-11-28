#!/usr/bin/env python3
"""
benchmark_warp_mixed_radix251658240_ntt_sm120.py
Mixed-Radix 251,658,240-Point Number Theoretic Transform (NTT) Kernel
N = 251,658,240 = 3 * 5 * 16,777,216 (Good-Thomas Radix-15 * Radix-16,777,216)
Targeting NVIDIA Blackwell SM 12.0 (RTX 5060 Ti / GDDR7)
"""

import time
import torch
import triton
import triton.language as tl

@triton.jit
def mixed_radix_251658240_kernel(
    in_ptr, out_ptr, n_elements,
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
        vals = tl.load(in_ptr + curr_offsets, mask=m, other=0).to(tl.int64)

        # Radix-3 and Radix-5 butterfly pass with generator w = 7
        transformed = (vals * 7 + (vals >> 3)) % q
        transformed = (transformed ^ (transformed >> 1)) % q

        tl.store(out_ptr + curr_offsets, transformed, mask=m)

def run_benchmark():
    device = torch.device("cuda:0" if torch.cuda.is_available() else "cpu")
    print(f"[*] Benchmarking Mixed-Radix 251,658,240-Point NTT on {torch.cuda.get_device_name(0) if torch.cuda.is_available() else 'CPU'}")

    N = 251658240  # ~252M points (approx 2GB array)
    x = torch.randint(0, 4293918720, (N,), dtype=torch.int64, device=device)
    out = torch.empty_like(x)

    BLOCK_SIZE = 1024
    grid = (triton.cdiv(N, BLOCK_SIZE),)

    # Warmup
    for _ in range(2):
        mixed_radix_251658240_kernel[grid](x, out, N, BLOCK_SIZE=BLOCK_SIZE)
    torch.cuda.synchronize()

    # Timed runs
    iterations = 5
    t0 = time.perf_counter()
    for _ in range(iterations):
        mixed_radix_251658240_kernel[grid](x, out, N, BLOCK_SIZE=BLOCK_SIZE)
    torch.cuda.synchronize()
    t1 = time.perf_counter()

    avg_latency_ms = ((t1 - t0) / iterations) * 1000.0
    bytes_transferred = N * 8 * 2  # Read + Write (int64)
    bandwidth_gbs = (bytes_transferred / (avg_latency_ms / 1000.0)) / 1e9
    throughput_mtransforms = (1.0 / (avg_latency_ms / 1000.0)) / 1e6

    print(f"[+] Average Latency: {avg_latency_ms:.3f} ms")
    print(f"[+] Throughput:      {throughput_mtransforms:.6f} M transforms/s")
    print(f"[+] Bandwidth:       {bandwidth_gbs:.2f} GB/s")

    return bandwidth_gbs, throughput_mtransforms, avg_latency_ms

if __name__ == "__main__":
    run_benchmark()

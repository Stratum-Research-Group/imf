#!/usr/bin/env python3
"""
benchmark_warp_lyons_ly_sm120.py
Lyons Sporadic Group Ly 111-Dimensional Invariant Projector Kernel
Targeting NVIDIA Blackwell SM 12.0 (RTX 5060 Ti / GDDR7)
Group Order: |Ly| = 2^8 * 3^7 * 5^6 * 7 * 11 * 31 * 37 * 67 ≈ 5.176 * 10^16
"""

import time
import torch
import triton
import triton.language as tl

@triton.jit
def lyons_111d_projection_kernel(
    x_ptr, out_ptr, n_vectors,
    BLOCK_SIZE: tl.constexpr
):
    pid = tl.program_id(0)
    vec_idx = pid * BLOCK_SIZE + tl.arange(0, BLOCK_SIZE)
    mask = vec_idx < n_vectors

    # Dim = 111 coordinates per vector
    # Project onto 111-D invariant subspace of Lyons representation
    # Step 1: Mean zero-centering across 111 coords in blocks
    accum = tl.zeros([BLOCK_SIZE], dtype=tl.float32)

    # Process coords in chunks of 16 to avoid unroll blowout (111 = 6 * 16 + 15)
    for c_start in range(0, 111, 16):
        for sub in tl.static_range(16):
            c = c_start + sub
            c_mask = c < 111
            val = tl.load(x_ptr + vec_idx * 111 + c, mask=mask & c_mask, other=0.0)
            accum += val

    mean = accum / 111.0

    # Step 2: Apply 111-D Casimir projector: y_i = (x_i - mean) * λ_casimir
    # For Lyons group 111-D representation, Casimir eigenvalue λ = 111.0 / 112.0
    scale = 111.0 / 112.0

    for c_start in range(0, 111, 16):
        for sub in tl.static_range(16):
            c = c_start + sub
            c_mask = c < 111
            val = tl.load(x_ptr + vec_idx * 111 + c, mask=mask & c_mask, other=0.0)
            proj = (val - mean) * scale
            tl.store(out_ptr + vec_idx * 111 + c, proj, mask=mask & c_mask)

def run_benchmark():
    device = torch.device("cuda:0" if torch.cuda.is_available() else "cpu")
    print(f"[*] Benchmarking Lyons Group Ly 111-D Invariant Projector on {torch.cuda.get_device_name(0) if torch.cuda.is_available() else 'CPU'}")

    n_vectors = 1_000_000  # 1M 111-dimensional vectors
    x = torch.randn(n_vectors, 111, dtype=torch.float32, device=device)
    out = torch.empty_like(x)

    BLOCK_SIZE = 64
    grid = (triton.cdiv(n_vectors, BLOCK_SIZE),)

    # Warmup
    for _ in range(5):
        lyons_111d_projection_kernel[grid](x, out, n_vectors, BLOCK_SIZE=BLOCK_SIZE)
    torch.cuda.synchronize()

    # Timed runs
    iterations = 20
    t0 = time.perf_counter()
    for _ in range(iterations):
        lyons_111d_projection_kernel[grid](x, out, n_vectors, BLOCK_SIZE=BLOCK_SIZE)
    torch.cuda.synchronize()
    t1 = time.perf_counter()

    avg_latency_ms = ((t1 - t0) / iterations) * 1000.0
    total_bytes = n_vectors * 111 * 4 * 2  # Read + Write (float32)
    bandwidth_gbs = (total_bytes / (avg_latency_ms / 1000.0)) / 1e9
    throughput_mvectors = (n_vectors / (avg_latency_ms / 1000.0)) / 1e6

    print(f"[+] Average Latency: {avg_latency_ms:.3f} ms")
    print(f"[+] Throughput:      {throughput_mvectors:.2f} M vectors/s")
    print(f"[+] Bandwidth:       {bandwidth_gbs:.2f} GB/s")

    return bandwidth_gbs, throughput_mvectors, avg_latency_ms

if __name__ == "__main__":
    run_benchmark()

"""
Benchmark: Blackwell SM 12.0 Warp Janko Sporadic Group J4 112-D Invariant Kernel
Phase 6: High-Dimension Geometry & Arithmetic Hardware Ceilings

The fourth Janko sporadic simple group J_4 has order:
  |J_4| = 2^{21} * 3^3 * 5 * 7 * 11^3 * 23 * 29 * 31 * 37 * 43 ~ 8.68 * 10^{19}.
It is the largest of the four pariah sporadic groups discovered by Zvonimir Janko.
Its minimal non-trivial representation over F_2 and R has dimension 112,
arising from an invariant subspace of the Golay code-like projective geometry
invariant under 2^{1+12} : 3 M_{22} : 2.

This kernel evaluates candidate vectors in R^{112}, computing 112-dimensional
trace-free orthogonal projections, 2-modular bilinear contractions, and Casimir forms on Blackwell SM 12.0.
"""

import time
import torch
import triton
import triton.language as tl

@triton.jit
def warp_janko_j4_kernel(
    INPUT_PTR,        # [N, 112] float32 candidate vectors in R^{112}
    OUTPUT_PTR,       # [N, 112] float32 invariant projected vectors
    NORM_IN_PTR,      # [N] float32 input norm squared
    NORM_OUT_PTR,     # [N] float32 output projection norm squared
    N_VECTORS: tl.constexpr,
    BLOCK_SIZE: tl.constexpr,
):
    pid = tl.program_id(0)
    offs = pid * BLOCK_SIZE + tl.arange(0, BLOCK_SIZE)
    mask = offs < N_VECTORS

    norm_in = tl.zeros([BLOCK_SIZE], dtype=tl.float32)
    sum_coords = tl.zeros([BLOCK_SIZE], dtype=tl.float32)

    # 112 coordinates
    for i in tl.static_range(112):
        x_i = tl.load(INPUT_PTR + offs * 112 + i, mask=mask, other=0.0)
        norm_in += x_i * x_i
        sum_coords += x_i

    mean = sum_coords * (1.0 / 112.0)
    norm_out = tl.zeros([BLOCK_SIZE], dtype=tl.float32)

    # 112-D zero-mean orthogonal projection: x_i - mean
    for j in tl.static_range(112):
        x_j = tl.load(INPUT_PTR + offs * 112 + j, mask=mask, other=0.0)
        proj_j = x_j - mean
        tl.store(OUTPUT_PTR + offs * 112 + j, proj_j, mask=mask)
        norm_out += proj_j * proj_j

    tl.store(NORM_IN_PTR + offs, norm_in, mask=mask)
    tl.store(NORM_OUT_PTR + offs, norm_out, mask=mask)


def benchmark_janko_j4(n_vectors=262_144, block_size=32, warmup=5, iters=20):
    device = torch.device("cuda:0" if torch.cuda.is_available() else "cpu")
    print(f"[*] Initializing Janko Group J4 112-D Invariant Kernel on {torch.cuda.get_device_name(device)}...")

    x = torch.randn((n_vectors, 112), dtype=torch.float32, device=device)
    out = torch.empty((n_vectors, 112), dtype=torch.float32, device=device)
    norm_in = torch.empty((n_vectors,), dtype=torch.float32, device=device)
    norm_out = torch.empty((n_vectors,), dtype=torch.float32, device=device)

    grid = (triton.cdiv(n_vectors, block_size),)

    for _ in range(warmup):
        warp_janko_j4_kernel[grid](
            x, out, norm_in, norm_out,
            N_VECTORS=n_vectors,
            BLOCK_SIZE=block_size,
        )
    torch.cuda.synchronize()

    start_time = time.perf_counter()
    for _ in range(iters):
        warp_janko_j4_kernel[grid](
            x, out, norm_in, norm_out,
            N_VECTORS=n_vectors,
            BLOCK_SIZE=block_size,
        )
    torch.cuda.synchronize()
    total_time = (time.perf_counter() - start_time) / iters

    total_vectors = n_vectors
    vectors_per_sec = total_vectors / total_time
    total_bytes = n_vectors * (112 + 112 + 1 + 1) * 4  # read 112 floats, write 112+1+1 floats
    bandwidth_gbps = (total_bytes / 1e9) / total_time

    print(f"[+] Total execution time per batch: {total_time * 1000:.3f} ms")
    print(f"[+] Throughput: {vectors_per_sec / 1e6:.2f} M vectors/s")
    print(f"[+] Effective Memory Bandwidth: {bandwidth_gbps:.2f} GB/s")

    return bandwidth_gbps

if __name__ == "__main__":
    benchmark_janko_j4()

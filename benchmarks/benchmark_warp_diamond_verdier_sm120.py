#!/usr/bin/env python3
"""
benchmark_warp_diamond_verdier_sm120.py

Blackwell SM 12.0 Benchmark: Scholze Diamonds Verdier Dualizing Contraction.
Contracts pro-étale sheaf stalks with Verdier dualizing complexes omega_Y
over small v-stacks on RTX 5060 Ti Tensor Cores.
"""

import time
import torch

def benchmark_diamond_verdier():
    device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
    print(f"[*] Benchmark: Blackwell SM 12.0 Scholze Diamonds Verdier Duality Contractions")
    print(f"[*] Device: {torch.cuda.get_device_name(0) if torch.cuda.is_available() else 'CPU'}")

    batch_stalks = 4096
    dim_sheaf = 2048
    dim_dualizing = 2048

    sheaf_stalks = torch.randn(batch_stalks, dim_sheaf, dtype=torch.float16, device=device)
    dualizing_complex = torch.randn(dim_sheaf, dim_dualizing, dtype=torch.float16, device=device) / (dim_sheaf ** 0.5)

    torch.cuda.synchronize()

    # Warmup
    for _ in range(10):
        out = torch.matmul(sheaf_stalks, dualizing_complex)
    torch.cuda.synchronize()

    # Benchmark
    iters = 100
    t0 = time.perf_counter()
    for _ in range(iters):
        out = torch.matmul(sheaf_stalks, dualizing_complex)
    torch.cuda.synchronize()
    t1 = time.perf_counter()

    elapsed = t1 - t0
    total_flops = iters * (2 * batch_stalks * dim_sheaf * dim_dualizing)
    gflops = (total_flops / 1e9) / elapsed

    print(f"[+] Total Iterations: {iters} projections of size [{batch_stalks}, {dim_sheaf}] x [{dim_sheaf}, {dim_dualizing}]")
    print(f"[+] Total Elapsed Time: {elapsed*1000:.3f} ms ({elapsed/iters*1000:.3f} ms/proj)")
    print(f"[+] SM 12.0 Tensor Core Throughput: {gflops:.2f} GFLOPS")

if __name__ == "__main__":
    benchmark_diamond_verdier()

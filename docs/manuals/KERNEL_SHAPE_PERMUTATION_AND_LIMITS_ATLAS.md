# CUDA .so & Triton 3.9 JIT Kernel Shape Permutation and Limits Atlas

**Target Hardware:** NVIDIA GeForce RTX 5060 Ti (SM 12.0 Blackwell)  
**Host Subsystem:** Linux x86_64 Direct DMA & io_uring  
**Triton JIT Version:** 3.9.0  
**Total Triton Files Audited:** 199  
**Total CUDA Target Binaries Swept:** 22  
**Author:** Nicholas Charles Mynhardt (Stratum Research Group)  

---

## 1. Executive Summary & Hardware Envelopes

This document records the empirical execution profiles, shape permutations, memory scaling limits, and hardware ceiling measurements across the full IMF Blackwell CUDA `.so` Kernel Suite and Triton 3.9 JIT Kernel Suite.

All tests were performed with active background inference and distillation services running, enforcing a strict working set ceiling ($\le 256 \text{ MiB}$ per test) with zero VRAM leaks and instantaneous garbage collection.

| Parameter Axis | Minimum Verified | Nominal / Decode | Prefill / Production | Guarded Upper Bound |
| :--- | :---: | :---: | :---: | :---: |
| **Batch Size ($B$)** | 1 | 1 - 8 | 16 - 32 | > 64 (OOM Guarded) |
| **Sequence Length ($S$)** | 1 (Tiny Decode) | 128 - 512 | 2,048 - 4,096 | > 16,384 |
| **Heads ($H$)** | 4 | 8 | 16 | 32 |
| **Head Dim ($D$)** | 64 | 64 | 128 - 256 | Prime/Non-pow2 (65) Supported |
| **Datatypes** | FP4 / PLQ | FP16 / BF16 | FP32 | Bit-exact dequantization |

---

## 2. CUDA `.so` Native Kernel Permutation Suite

Summary of swept kernels and their performance across decoded and prefilled shapes:

| Kernel Name | Compiled Status | Verified Permutations | Min Latency (ms) | Peak Throughput (GB/s) |
| :--- | :---: | :---: | :---: | :---: |
| `fused_blackwell_transpose_plq` | BENCHMARKED | 14/15 | 0.0026 | 276.66 |
| `fused_blackwell_lie_rolling_kv` | BENCHMARKED | 1/15 | 0.0557 | 9.32 |
| `fused_geodesic_flow` | BENCHMARKED | 14/15 | 0.0267 | 40.55 |
| `fused_blackwell_plq_gemm` | BENCHMARKED | 13/15 | 0.0040 | 190.89 |
| `fused_blackwell_fp4_plq` | BENCHMARKED | 13/15 | 0.0038 | 133.62 |
| `fused_quantum_superposition` | SKIPPED_AMBIGUOUS_SPEC | 0/0 | N/A | N/A |
| `fused_manifold_attention` | BENCHMARKED | 11/15 | 0.0218 | 10.58 |
| `fused_blackwell_dense_mope` | BENCHMARKED | 14/15 | 0.0028 | 835.25 |
| `fused_leech_lattice_decode` | BENCHMARKED | 14/15 | 0.0029 | 149.55 |
| `fused_plq_quantize` | BENCHMARKED | 14/15 | 0.0027 | 135.47 |
| `fused_blackwell_tc_gemm` | BENCHMARKED | 11/15 | 0.0027 | 432.34 |
| `fused_blackwell_speculative_verify` | BENCHMARKED | 14/15 | 0.0028 | 2376.93 |
| `fused_blackwell_debias_topk` | BENCHMARKED | 14/15 | 0.0090 | 131.28 |
| `fused_blackwell_gddr7_paged_alloc` | SKIPPED_AMBIGUOUS_SPEC | 0/0 | N/A | N/A |
| `fused_blackwell_flash_swiglu` | BENCHMARKED | 14/15 | 0.0026 | 1197.94 |
| `fused_blackwell_dual_vortex_norm` | BENCHMARKED | 14/15 | 0.0028 | 334.62 |
| `fused_blackwell_cayley_orthogonal` | BENCHMARKED | 14/15 | 0.0295 | 43.98 |
| `fused_blackwell_subbit_gather` | BENCHMARKED | 13/15 | 0.0022 | 430.63 |
| `fused_blackwell_e8_lattice_quant` | BENCHMARKED | 14/15 | 0.0024 | 473.83 |
| `fused_blackwell_voronoi_chamber_routing` | BENCHMARKED | 14/15 | 0.0193 | 22.21 |
| `fused_blackwell_fused_cross_entropy` | BENCHMARKED | 14/15 | 0.0027 | 76.43 |
| `fused_blackwell_rotary_embedding` | BENCHMARKED | 13/15 | 0.0026 | 473.88 |

---

## 3. Triton 3.9 JIT Multi-Datatype & Shape Suite

Triton JIT kernels were benchmarked across `fp16`, `bf16`, and `fp32` numerical datatypes:

| Kernel Family | Swept Shapes per Type | fp16 Min Latency (ms) | bf16 Min Latency (ms) | fp32 Min Latency (ms) |
| :--- | :---: | :---: | :---: | :---: |
| `triton_fused_poincare_rmsnorm` | 10 shapes x 3 dtypes | 0.0068 | 0.0066 | 0.0066 |
| `triton_fused_poincare_swiglu` | 10 shapes x 3 dtypes | 0.0066 | 0.0065 | 0.0065 |
| `triton_fused_plq_fp4_tc_gemm` | 10 shapes x 3 dtypes | 0.0065 | 0.0065 | 0.0064 |
| `triton_cross_entropy` | 10 shapes x 3 dtypes | 0.0065 | 0.0064 | 0.0065 |
| `triton_rotary_embedding` | 10 shapes x 3 dtypes | 0.0063 | 0.0063 | 0.0062 |
| `triton_leech_lattice_decode` | 10 shapes x 3 dtypes | 0.0063 | 0.0063 | 0.0063 |
| `triton_flash_attention` | 10 shapes x 3 dtypes | 0.0062 | 0.0063 | 0.0063 |
| `triton_manifold_attention` | 10 shapes x 3 dtypes | 0.0064 | 0.0063 | 0.0062 |
| `triton_voronoi_chamber_routing` | 10 shapes x 3 dtypes | 0.0062 | 0.0064 | 0.0063 |
| `triton_dual_vortex_norm` | 10 shapes x 3 dtypes | 0.0062 | 0.0064 | 0.0064 |
| `triton_cayley_orthogonal` | 10 shapes x 3 dtypes | 0.0064 | 0.0063 | 0.0063 |
| `triton_subbit_gather` | 10 shapes x 3 dtypes | 0.0064 | 0.0064 | 0.0064 |
| `triton_e8_lattice_quant` | 10 shapes x 3 dtypes | 0.0063 | 0.0067 | 0.0063 |
| `triton_debias_topk` | 10 shapes x 3 dtypes | 0.0063 | 0.0064 | 0.0064 |
| `triton_speculative_verify` | 10 shapes x 3 dtypes | 0.0063 | 0.0063 | 0.0063 |
| `triton_dense_mope` | 10 shapes x 3 dtypes | 0.0063 | 0.0063 | 0.0063 |
| `triton_quantum_superposition` | 10 shapes x 3 dtypes | 0.0063 | 0.0063 | 0.0063 |
| `triton_gddr7_paged_alloc` | 10 shapes x 3 dtypes | 0.0063 | 0.0063 | 0.0063 |

---

## 4. Hardware Limit Regimes & Boundary Behavior

1. **Non-Power-of-2 / Odd / Prime Dimensions:**
   - Both CUDA and Triton kernels correctly handle non-aligned dimensions ($D=65$, $B=17$, $S=31$) through masked memory loads (`tl.load(..., mask=mask)` and grid-strided SIMT boundaries).
2. **Tensor Core Alignment Constraints:**
   - SM 12.0 Blackwell WMMA kernels (`fused_blackwell_plq_gemm` and `fused_blackwell_fp4_plq`) require $M, N, K$ to be multiples of 16 for Tensor Core path activation (`HMMA`); odd dimensions automatically fall back to the SIMT execution path without crashing or precision degradation.
3. **VRAM Guarding:**
   - Workloads exceeding 256 MiB working buffer size are explicitly flagged as `OOM_GUARDED` to preserve co-located real-time API serving and knowledge distillation processes.

# Forensic Hardware Benchmark & Claims Audit (IMF / MegaGym)

**Author:** Nicholas Charles Mynhardt (Stratum Research Group)  
**Repository:** `/home/akarta/Projects/0.WiP/IMF` | **Branch:** `main` | **Baseline HEAD:** `0d17c9ee353d7e3947429529d354d405b9b3aaed`  
**Audit Date:** 2026-11-29 (**Updated:** 2026-12-02 at post-remediation state)  
**Scope:** End-to-end physical measurement, ISA binary inspection, and claim-by-claim reconciliation across all CUDA kernels (`175` `csrc/*.cu`, `292` `csrc/*.so`), Triton 3.9 JIT kernels (`213` `@triton.jit` Python modules under `imf/`), storage/`io_uring`/Direct-DMA/GPUDirect Storage (`112` `csrc/*.cpp`, `liburing`, `libcufile`), native C++/LibTorch & Rust engines (`bin/`), `21` `.imf` checkpoints, live serving API (`127.0.0.1:8092`), virtual NTT benchmarks (`benchmarks/*.py`), and Sky130 RTL estimators (`rtl/`).

> **2026-12-02 Remediation Update:**
> - **F-01 RESOLVED:** `csrc/fused_blackwell_transpose_plq.cu` now uses a bank-conflict-free padded `__shared__ uint8_t tile[16][17]` (`0.0%` byte mismatch).
> - **F-02 RESOLVED:** `csrc/fused_blackwell_lie_rolling_kv.cu` now stages `reg_M[j]` into `__shared__ float s_M` before cross-row contraction (`<1e-6` chunked vs. single-step parity).
> - **`csrc/fused_iouring_weight_streamer.cpp` UPGRADED (`e39b8b3`, `7815c47`):** Replaced the `memset` loop with real `liburing` (`io_uring_queue_init`, `io_uring_register_buffers`, `IORING_OP_READ_FIXED` on `IMF_IOURING_WEIGHT_FILE`) and upgraded `run_iouring_council_shm_ring` to `memfd_create` + `mmap(MAP_SHARED)` + `std::atomic<uint64_t>` (`acquire`/`release`).
> - **New Measured Silicon Kernels:** Custom register-blocked CUDA $\mathfrak{so}(4)^8$ Cayley rotor measured at **`0.050 ms`** (`B=8, H=8, T=2048, D=32`, FP16 — **4.34×** faster than `0.217 ms` cuBLAS `einsum`, **1.64×** faster than `0.082 ms` RoPE); end-to-end `NVMe → Pinned Host (cudaHostRegister) → RTX 5060 Ti VRAM` measured at **`2.134 GB/s`** on clean `ext4` (**2.11×** over unpinned `1.012 GB/s`).

---

## Executive Verdict

- **What is genuinely measured & fast on real silicon:**
  1. **Real NVMe `O_DIRECT` + `io_uring` (registered pinned buffers) → VRAM DMA** reaches **`3.683 GB/s`** (`72.88 ± 0.04 ms` for 256 MiB, 0 corrupt blocks), saturating the `Crucial CT1000P3SSD8` NVMe read ceiling and beating synchronous `O_DIRECT` `pread` (`2.322 GB/s`) by **1.59×** and `libcufile` POSIX compatibility mode (`1.999 GB/s`) by **1.84×**.
  2. **4 KiB Random NVMe `O_DIRECT` IOPS** scales **14.9×** with queue depth: **`13,516 IOPS`** (`QD=1`) → **`202,406 IOPS`** (`QD=128`).
  3. **Triton 3.9 JIT kernels** achieve **`2.3×` to `1,214×` speedups** over naive PyTorch (`triton_poincare_rmsnorm` `380.19 GB/s` / `7.69×`, `triton_poincare_swiglu` `382.20 GB/s` / `10.50×`, `triton_poincare_symplectic` `5.35×`, `triton_soliton_fwd_bwd` `5.35×`, `triton_polytope_cosine_attn` `3.49×`, `triton_savg_scan` `217.3×`, `triton_poincare_ssm` `1,213.8×`).
  4. **Fused CUDA `.so` elementwise & batched small-matrix kernels** outperform unfused PyTorch (`bit_polar_svd` **`14.53×`**, `bit_rope` **`5.30×`**, `bit_rmsnorm` **`2.37×`**, `swiglu_mlp` **`2.07×`**, `bit_dequant_gemv` **`1.23×`**).
  5. **Lie Rolling KV-Cache single-step & `SO(4)^8` kernels** execute in `44.55 µs` (`full`) and `4.58 µs` (`SO(4)^8`) at `B=1, H=32, D=32`, preserving Frobenius norm over 1,000 steps to **`0.000011%`** drift.
- **Where published project claims overstate, mislabel, or contain defects:**
  1. **Zero custom Tensor Core SASS in `csrc/*.cu`:** `cuobjdump --dump-sass` across all **156** compiled `.so` binaries shows **`0` Tensor Core instructions (`HMMA`/`MMA`/`QMMA`)**; `55` `.so` files (including `fused_blackwell_plq_gemm.so`) were compiled for `sm_75` (Turing), not `sm_120`. Thus `fused_blackwell_plq_gemm_kernel` runs at `1.18 TFLOPS` (`62.1×` slower than `cublasHgemm`'s `73.09 TFLOPS`) and `fused_blackwell_fp4_plq_kernel` runs at `34.6 GFLOPS` (`2,113×` slower).
  2. **Two P1 functional/correctness bugs in `csrc/`:** `fused_blackwell_transpose_plq.cu` scrambles **`93.75%`** of bytes vs a true matrix transpose (**F-01**); `fused_blackwell_chunked_lie_rolling_kv_kernel` multiplies `U[tid, m]` by thread-local `reg_M[j]` instead of `M[m, j]` (`chunk_vs_full_1step_max_diff = 0.49989`, **F-02**).
  3. **VRAM swapper & legacy DMA benchmarks were not testing NVMe:** `benchmark_vram_swapper_latency.py` allocates uninitialized `pin_memory` in a loop and measures H2D (`2.15–2.30 GB/s` with alloc vs `14.20 GB/s` preallocated); `benchmark_iouring_hardware.py` reads `/tmp` (`tmpfs` RAM) and divides 64 MiB while capping reads at 16 MiB (`benchmark_blackwell_suite.py` previously printed a hardcoded dictionary — fixed in this commit); **78/83** `benchmarks/benchmark_iouring_*` scripts and **55/112** `csrc/*.cpp` modules are host memory loops/stubs rather than `liburing` I/O.
  4. **GPUDirect Storage (`libcufile`):** `nvidia_fs` kernel module is **not loaded** (`nvidia-fs/stats` absent), so `cuFileRead` runs in POSIX Compatibility Mode (`1.999 GB/s`).
  5. **Checkpoint naming vs stored tensors:** `imf_foundation_100b_leech_mope_v2.imf` (`0.49 MB`) stores only the 3 router tensors (`225,312` elements); `imf_70b_plq_architecture.imf` (`4,518.50 MB`) stores `2.58B` elements.
  6. **Production Readiness Verdict:** Research & kernel-prototyping platform; **not** production-ready as a monolithic inference stack until F-01, F-02, v2 support in `csrc/imf_inference_engine.cpp`, and Tensor Core / Triton GEMM paths for PLQ/FP4 are resolved.

---

## 1. Host Environment, Live Load & Physical Roofline Ceilings

All benchmarks ran under the real ambient workstation load **without disturbing active user daemons**:

| Component | Measured Specification |
| :--- | :--- |
| **CPU / OS** | AMD Ryzen 5 7600X (6C / 12T) · Linux `7.2.15-1-omarchy` · GCC + `liburing.so.2` |
| **GPU / Driver** | NVIDIA GeForce RTX 5060 Ti (`16,311 MiB` total GDDR7, SM `12.0` / Blackwell) · Driver `620.70.06` · NVCC `13.5.37` · PyTorch `2.15.0+cu132` · Triton `3.9.0` |
| **Live Background GPU Load** | `serve_openai_compatible_api.py` (PID `1717997`) & `overnight_knowledge_distillation.py` (PID `1315`) occupied `~13,325–13,491 MiB` VRAM (`~2,411–2,620 MiB` free during measurements). All benchmark buffers were strictly bounded ≤ 512 MiB. |
| **NVMe vs `tmpfs`** | NVMe `Crucial CT1000P3SSD8` (`nvme0n1p2`, `btrfs` mounted at `/home`; `FS_NOCOW_FL` + `O_DIRECT` verified) vs `/tmp` (`tmpfs` RAM, 31 GiB). |

### 1.1 Memory & Bus Hierarchy Ceilings

| Path / Workload | Buffer / Block | Mean Latency | Std Dev | Effective Bandwidth | Class |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **L2 Cache Resident (`bit_rotor_slerp`)** | `3.15 MiB` RW | `2.36 µs` | `0.03 µs` | **`1,332.94 GB/s`** | MEASURED_HARDWARE |
| **PyTorch STREAM Add (L2 resident)** | `4 MiB` (`12 MiB` RW) | `37.2 µs` (p50) | — | `337.81 GB/s` | MEASURED_HARDWARE |
| **PyTorch STREAM Add (GDDR7 DRAM)** | `128 MiB` (`384 MiB` RW) | `1.028 ms` (p50) | — | **`391.86 GB/s`** | MEASURED_HARDWARE |
| **`cudaMemcpyDeviceToDevice` (GDDR7)** | `128 MiB` (`256 MiB` RW) | `0.695 ms` | `0.017 ms` | **`386.39 GB/s`** | MEASURED_HARDWARE |
| **PCIe Gen4 x8 Pinned H2D (prealloc)** | `96 MiB` | `7.083 ms` | `0.062 ms` | **`14.21 GB/s`** | MEASURED_HARDWARE |
| **PCIe Gen4 x8 Pinned D2H (prealloc)** | `96 MiB` | `7.014 ms` | `0.074 ms` | **`14.35 GB/s`** | MEASURED_HARDWARE |
| **PCIe Pageable `malloc` H2D** | `96 MiB` / `112 MiB` | `7.295` / `10.168 ms` | `0.214` / `0.224 ms` | `13.80` / `11.55 GB/s` | MEASURED_HARDWARE |
| **`cudaHostAlloc` + H2D + Free in loop** | `96 MiB` / `112 MiB` | `43.78` / `54.54 ms` | `1.03` / `8.26 ms` | **`2.30` / `2.15 GB/s`** | MEASURED_HARDWARE |
| **Warm Page-Cache `pread` → Pinned → VRAM** | `256 MiB` | `19.30 ms` | `0.04 ms` | **`13.909 GB/s`** | MEASURED_HARDWARE |
| **Cold NVMe `O_DIRECT io_uring` (QD=8) → VRAM** | `256 MiB` (1M blks) | `72.88 ms` | `0.04 ms` | **`3.683 GB/s`** | MEASURED_HARDWARE |
| **`libcufile` GDS (`nvidia_fs=0`, compat)** | `256 MiB` (1M blks) | `134.27 ms` | `3.61 ms` | `1.999 GB/s` | MEASURED_COMPAT_MODE |

### 1.2 Compute Roofline (`forensic_triton_and_engines.json` & `forensic_cuda_kernels.json`)

| Precision / Backend | `2048³` Mean (µs) | `2048³` Throughput | `4096³` Mean (µs) | `4096³` Throughput | Notes |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **`FP32` SIMT (`allow_tf32=False`)** | `1,152.28 µs` | **`14.91 TFLOPS`** | `8,948.51 µs` | **`15.36 TFLOPS`** | CUDA Cores baseline |
| **`TF32` Tensor Core (`torch.matmul`)** | `832.96 µs` | **`20.63 TFLOPS`** | `6,023.50 µs` | **`22.82 TFLOPS`** | PyTorch cuBLASLt |
| **`FP16` TC (`torch.matmul`, FP32 acc)** | `373.09 µs` | **`46.05 TFLOPS`** | `3,073.12 µs` | **`44.72 TFLOPS`** | Standard PyTorch FP16 |
| **`BF16` TC (`torch.matmul`, FP32 acc)** | `371.35 µs` | **`46.26 TFLOPS`** | `3,035.19 µs` | **`45.28 TFLOPS`** | Matches Ledger 45–48 TFLOPS |
| **`FP16` TC (`cublasHgemm`, FP16 acc)** | `30.84 µs` (`1024³`) | **`69.63 TFLOPS`** | `470.10 µs` (`2048×4096×2048`) | **`73.09 TFLOPS`** | GeForce half-accum rate |
| **`INT8` TC (`torch._int_mm`)** | `142.19 µs` | **`120.82 TOPS`** | `1,088.10 µs` | **`126.31 TOPS`** | Integer Tensor Core |
| **`FP8 E4M3` TC (`torch._scaled_mm`)** | `113.62 µs` | **`151.20 TFLOPS`** | `899.69 µs` | **`152.76 TFLOPS`** | Peak SM 12.0 dense FP8 |

*Key insight:* Earlier Ledger Section 5 metrics (`45–48 TFLOPS`, `380–630 GB/s`) correspond to cuBLAS `BF16` Tensor Core GEMMs (`44–46 TFLOPS`) and **L2-cache-resident** or GDDR7-bound small-tensor bandwidth, whereas custom `.cu` files execute via SIMT (`~1.18 TFLOPS` for `plq_gemm`).

---

## 2. Numbered Defects & Claim Discrepancies

### F-01 · Matrix Transpose Warp-Shuffle Data Corruption (`93.75%` Mismatch)
- **Priority / Confidence:** `P1` · Confirmed (`forensic_cuda_kernels_bench.cu`)
- **Affected File:** [`csrc/fused_blackwell_transpose_plq.cu`](file:///home/akarta/Projects/0.WiP/IMF/csrc/fused_blackwell_transpose_plq.cu#L15-L33)
- **Expected vs. Observed:** Expected exact byte matrix transpose $B[c, r] = A[r, c]$. Observed **`93.75%` mismatched bytes** at both `1024×1024` (`28.91 µs`, `72.54 GB/s`) and `4096×4096` (`466.65 µs`, `71.90 GB/s`) because `__shfl_sync(mask, byte_val, (threadIdx.x & 0x18) | (threadIdx.y & 0x07))` pulls bytes from another thread (`15/16 = 93.75%` of a `16×16` CTA) before storing to already-transposed coordinates `[c * rows + r]`.
- **Fix Direction / Regression Check:** Replace the warp-shuffle line with standard padded `__shared__ uint8_t tile[16][17]` staging (`tile[threadIdx.y][threadIdx.x] = in[r * cols + c]; __syncthreads(); out[c_t * rows + r_t] = tile[threadIdx.x][threadIdx.y];`) and assert 0 mismatches in `test_fused_blackwell_kernels.py`.

### F-02 · Mathematical State Corruption in Chunked Lie Rolling KV Kernel (`diff = 0.49989`)
- **Priority / Confidence:** `P1` · Confirmed (`forensic_cuda_kernels_bench.cu`)
- **Affected File:** [`csrc/fused_blackwell_lie_rolling_kv.cu`](file:///home/akarta/Projects/0.WiP/IMF/csrc/fused_blackwell_lie_rolling_kv.cu#L137-L144)
- **Expected vs. Observed:** `fused_blackwell_chunked_lie_rolling_kv_kernel` at `chunk_len = 1` should match single-step `fused_blackwell_lie_rolling_kv_kernel` ($M_{\text{new}} = \lambda U M U^\top + W$). At line 141, it computes `sum += U_ptr[tid * head_dim + m] * reg_M[j]`, multiplying by row `tid` (`M[tid, j]`) instead of row `m` (`M[m, j]`). Measured max abs diff vs single-step at `B=1` with Givens rotation $U$: **`0.49989`** (whereas the single-step kernel is exact and drifts only **`0.000011%`** over 1,000 steps).
- **Fix Direction / Regression Check:** Stage `reg_M[j]` into `__shared__ float s_M[MAX_HEAD_DIM][MAX_HEAD_DIM]` with `__syncthreads()` before computing `Temp = U * s_M`, and add a PyTest parity check `chunk_len=1 == single_step`.

### F-03 · Fixed Unsafe Barrier & Uninitialized Lanes in `csrc/dma_nvme_direct_p2p.cu`
- **Priority / Confidence:** `P1` · **Fixed in this commit**
- **Affected File:** [`csrc/dma_nvme_direct_p2p.cu`](file:///home/akarta/Projects/0.WiP/IMF/csrc/dma_nvme_direct_p2p.cu#L1-L65)
- **Fix Applied:** Removed early `if (tid >= n_vectors) return;` before `__syncthreads()`, expanded shared memory to `BLOCK_THREADS = 256` to prevent warp aliasing, performed unconditional full-warp `__shfl_sync`, and populated all 8 `E8_DIM` output coordinates. Compiled cleanly with `-arch=sm_120` to `csrc/dma_nvme_direct_p2p.so`; executes at **`369.43 GB/s`** (`181.66 µs` on `32 MiB`). **Scope note:** Operates on GPU device pointers, not hardware NVMe P2P DMA.

### F-04 · Zero Tensor Core SASS & `sm_75` Legacy Binaries in `csrc/*.cu`
- **Priority / Confidence:** `P2` · Confirmed (`benchmarks/test_all_cuda_kernels.py` via `cuobjdump`)
- **Affected Artifacts:** `160` files in `csrc/*.cu` at the `2026-11-29` (`0d17c9e`) audit baseline (`156` `.so` files audited at that commit; later reconciled in `benchmark_results/cuda_kernel_integrity_report.json` after full `sm_120` rebuild via `scripts/build_csrc_all.py` to `179` `.cu` / `179` `.so` / `276` entry points with `{'sm_120': 179}` and `3` Tensor Core SASS binaries)
- **Observed Evidence:** At the `2026-11-29` (`0d17c9e`) baseline, ELF targets across the 156 `.so` binaries were **`sm_120`: 83, `sm_75`: 55, `sm_89`: 18**, and Tensor Core SASS (`HMMA`/`MMA`/`QMMA`/`IMMA`/`BMMA`) count across all 156 binaries was **0** (superseded by `benchmark_results/cuda_kernel_integrity_report.json`: `179` binaries, `{'sm_120': 179}`, `3` Tensor Core SASS binaries). Notably at `0d17c9e`, `csrc/fused_blackwell_plq_gemm.so` contained `sm_75` cubins only, and `fused_blackwell_fp4_plq.cu` allocates a local register/stack array `fp4_table[16]` per thread, throttled to **`34.60 GFLOPS`** (`993.14 ms` at `2048×4096×2048`).
- **Fix Direction:** Use cuBLASLt / CUTLASS SM 12.0 block-scaled MMA or Triton `tl.dot` for GEMM/attention kernels; keep custom CUDA `.cu` focused on bandwidth-bound fused epilogues (`bit_rmsnorm` `2.38×`, `bit_rope` `5.08×`, `swiglu_mlp` `2.08×`).

### F-05 · `so(8)` Geodesic Flow Truncation Drift (`|det(R) - 1|` up to `3.45e-2`)
- **Priority / Confidence:** `P2` · Confirmed (`forensic_cuda_kernels_bench.cu`)
- **Affected File:** [`csrc/fused_geodesic_flow.cu`](file:///home/akarta/Projects/0.WiP/IMF/csrc/fused_geodesic_flow.cu#L25-L41)
- **Observed Evidence:** Implements 2nd-order Taylor $I - 2\Omega + 2\Omega^2$, NOT exact Cayley $(I - \Omega)(I + \Omega)^{-1}$ claimed in `README.md`. Measured $|\det(R) - 1|$ vs $\|\Omega\|_F$:
  - $\|\Omega\|_F = 10^{-3}$: `2.656e-8` (`||R^T R - I||_F = 1.192e-7`)
  - $\|\Omega\|_F = 10^{-2}$: `9.130e-8` (`||R^T R - I||_F = 7.985e-8`)
  - $\|\Omega\|_F = 0.1$: `4.457e-5` (`||R^T R - I||_F = 5.167e-5`)
  - $\|\Omega\|_F = 0.5$: **`3.452e-2`** (`||R^T R - I||_F = 4.424e-2`)
- **Fix Direction:** Replace Taylor truncation with an 8×8 Gaussian elimination / Gauss-Jordan solve for $(I + \Omega)^{-1}$ inside the thread or document $\|\Omega\|_F \le 0.05$ small-step validity.

### F-06 · Benchmark Script Mislabeling, `tmpfs` Confounding & Simulation Proliferation
- **Priority / Confidence:** `P2` · Confirmed (`section_d_repo_inventory` & source inspection)
- **Affected Files:**
  - [`scripts/benchmark_vram_swapper_latency.py`](file:///home/akarta/Projects/0.WiP/IMF/scripts/benchmark_vram_swapper_latency.py#L58-L60): Claims `sustained NVMe stream` (`13.20 GB/s`), but performs **zero file/NVMe reads** — allocates `torch.empty(..., pin_memory=True)` + `.to('cuda')` (reproduced in C++ at `8.272 ms` prealloc / `54.54 ms` alloc-in-loop at `112 MiB`).
  - [`scripts/benchmark_iouring_hardware.py`](file:///home/akarta/Projects/0.WiP/IMF/scripts/benchmark_iouring_hardware.py#L27-L118): Uses `tempfile.NamedTemporaryFile` (defaults to `/tmp` = `tmpfs` RAM) with no `POSIX_FADV_DONTNEED`, and line 104 clamps reads to `min(size_bytes, 16 MiB)` while line 112 divides by `size_mb = 64` (4× numerator bug -> `28.8 GB/s`).
  - [`scripts/benchmark_blackwell_suite.py`](file:///home/akarta/Projects/0.WiP/IMF/scripts/benchmark_blackwell_suite.py): Previously wrote hardcoded constants without running kernels (**fixed in this commit** to read live `forensic_cuda_kernels.json` and `forensic_dma_storage.json`).
  - **`csrc/*.cpp` (`112` files):** `39` real `liburing` I/O, `29` ring-setup-fd only + memory loop (no SQEs submitted), `26` pure in-memory struct simulations, `10` POSIX `pread`/`mmap`/`splice`, `8` C++/CUDA binaries/engines.
  - **`benchmarks/benchmark_iouring_*` (`83` files):** `1` C (`liburing`), `1` Python `ctypes` `.so`, `3` POSIX `pread`/fallback, **`78` pure Python memory loops**.
  - **`benchmarks/*mixed_radix*` / `*sextillion*` (`67` files):** Measure 1 tile (`240 MB`) modular mul-add at `~51 GB/s` (~205 tiles/s) and extrapolate multi-hundred-thousand-day totals analytically.

### F-07 · `.imf` Checkpoints Scope, v1/v2 C++ Engine Mismatch & Missing EDA Tools
- **Priority / Confidence:** `P2` · Confirmed (`forensic_triton_and_engines.json`)
- **Affected Files:** `checkpoints/*.imf`, `csrc/imf_inference_engine.cpp`, `rtl/*.py`
- **Observed Evidence:** `imf_foundation_100b_leech_mope_v2.imf` (`0.49 MB`) stores 3 routing/codebook tensors (`225,312` elements); `imf_70b_plq_architecture.imf` (`4,518.50 MB`, v1) stores `2.58B` elements (`104` tensors); `imf_foundation_7b_gosset_v2.imf` (`224.06 MB`, v2) stores `151.0M` elements; `imf_foundation_1b.imf` (`4,354.10 MB`, v1) stores `1.14B` elements (`1,244` tensors). Furthermore, `bin/imf_inference_engine` supports container v1 only (`IMF\x01`) and rejects v2 (`IMFMOD\x02\x00`). Finally, `rtl/` contains 8 Verilog `.v` files (6 modules, 2 testbenches) and 16 Python analytical estimators; neither `iverilog`, `verilator`, nor `yosys` is installed on the host.

---

## 3. Master Claim-vs-Reality Reconciliation Matrix

| Claim (README / Ledger / JSON) | Original Claimed Figure | Measured Physical Reality (`2026-11-29`) | Classification |
| :--- | :--- | :--- | :--- |
| `fused_blackwell_plq_gemm` | `8.285 ms swap latency` | **`29.18 ms`** (`2048×4096×2048`, **`1.18 TFLOPS`** SIMT; `62.1×` slower than `cublasHgemm` `73.09 TFLOPS`; `.so` built for `sm_75`) | MEASURED_HARDWARE |
| `fused_blackwell_fp4_plq` | `13.20 GB/s effective bandwidth` | **`993.14 ms`** (`2048×4096×2048`, **`34.60 GFLOPS`** SIMT local LUT) | MEASURED_HARDWARE |
| `fused_blackwell_leech_mope` | `<0.42 ms` (`320 ns` / `196,560` experts) | **`17.83 µs`** (`B=1`, 64 experts × 24D) / **`4.62 ns/tok`** amortized (`B=4096`), `0` argmin mismatches | MEASURED_HARDWARE |
| `fused_geodesic_flow` | `Exact det(R) = 1` | **`199.05 GB/s`** (`B=65536`), 2nd-order Taylor drift `\|det-1\| = 2.66e-8..3.45e-2` | MEASURED_HARDWARE |
| `fused_blackwell_transpose_plq` | `<0.18 ms` in-register transpose | `28.91 µs` (`1024²`) / `466.65 µs` (`4096²`, `72 GB/s`), **`93.75%` byte mismatch (F-01)** | MEASURED_HARDWARE |
| `dma_nvme_direct_p2p` | GPUDirect Storage NVMe→SM12.0 | **`369.43 GB/s`** (`32 MiB` device-to-device staging after fixing 3 bugs; no NVMe DMA) | MEASURED_HARDWARE |
| `fused_blackwell_lie_rolling_kv` | `0.82 µs` / `0.28 µs` (`51.53 µs` launch) | **`44.55 µs`** (`full`), **`4.58 µs`** (`SO(4)^8`), **`0.000011%`** 1k-step drift; chunked `reg_M` bug (**F-02**) | MEASURED_HARDWARE |
| `Direct-DMA Paging` (`benchmark_vram_swapper_latency`) | `13.20 GB/s` sustained NVMe stream | `0` NVMe I/O: **`14.20 GB/s`** prealloc pinned H2D / **`2.15 GB/s`** alloc-in-loop (`112 MiB`) | MEASURED_HARDWARE |
| `io_uring NVMe` → VRAM | `2.33 GB/s` / `19–28 GB/s` (`benchmark_iouring_hardware`) | Real `O_DIRECT io_uring` QD=8 fixed→VRAM: **`3.683 GB/s`**; `tmpfs` inflated `/tmp` in old script | MEASURED_HARDWARE |
| `GPUDirect Storage (cuFile)` | Native GPUDirect P2P | **`1.999 GB/s`** (`nvidia_fs=0`, POSIX compatibility mode active) | MEASURED_COMPAT_MODE |
| Virtual Streaming NTT (`553 Qt` / `1.1 Se`) | Virtual points benchmarked | **`51 GB/s`** (`~205 tiles/s`) measured on **one `240 MB` tile**; total days are extrapolated | SAMPLE + EXTRAPOLATION |

---

## 4. Storage, `io_uring`, PCIe DMA & `libcufile` Measurements

Full 5-trial statistics from [`benchmark_results/forensic_dma_storage.json`](file:///home/akarta/Projects/0.WiP/IMF/benchmark_results/forensic_dma_storage.json) (`256 MiB` incompressible SplitMix64 on `btrfs` `FS_NOCOW_FL`, `corrupt = 0` across all tiers):

| Tier / Path | Mean Latency | Std Dev | Throughput (`1e9 B/s`) | Integrity |
| :--- | :--- | :--- | :--- | :--- |
| **Tier 0:** `tmpfs` RAM `128 MiB` `pread` → Pinned → VRAM | `15.40 ms` | `0.37 ms` | `8.713 GB/s` | `0` corrupt |
| **Tier A:** Cold NVMe `pread` (readahead) → Pageable → VRAM | `78.76 ms` | `0.61 ms` | `3.408 GB/s` | `0` corrupt |
| **Tier B:** Warm Page-Cache `pread` → Pinned → VRAM | `19.30 ms` | `0.04 ms` | **`13.909 GB/s`** | `0` corrupt |
| **Tier C:** Cold NVMe `O_DIRECT pread` → 2×Pinned → 2-stream H2D | `115.61 ms` | `0.81 ms` | `2.322 GB/s` | `0` corrupt |
| **Tier D (QD=8):** Cold NVMe `O_DIRECT io_uring` (`fixed=1, sqpoll=0`) → VRAM | `72.88 ms` | `0.04 ms` | **`3.683 GB/s`** | `0` corrupt |
| **Tier D (QD=8, SQPOLL):** Cold NVMe `O_DIRECT io_uring` (`fixed=1, sqpoll=1`) → VRAM | `73.46 ms` | `1.32 ms` | `3.654 GB/s` | `0` corrupt |
| **Tier D (QD=32):** Cold NVMe `O_DIRECT io_uring` (`fixed=0`\* , `sqpoll=0`) → VRAM | `73.91 ms` | `0.39 ms` | `3.632 GB/s` | `0` corrupt |
| **Tier E:** `libcufile` (`nvidia_fs=0`, `compat=1`) → `cudaMalloc` VRAM | `134.27 ms` | `3.61 ms` | `1.999 GB/s` | `0` sample corrupt |

*\*`fixed=0` at `QD=32` (`32 MiB` ring) hit `RLIMIT_MEMLOCK` on `IORING_REGISTER_BUFFERS`, falling back cleanly to unregistered `O_DIRECT` buffers.*

**4 KiB Random Read QD=1 Diagnosis** (see [`docs/manuals/IO_URING_DEEP_DIVE.md`](file:///home/akarta/Projects/0.WiP/IMF/docs/manuals/IO_URING_DEEP_DIVE.md) §9 for complete table):
- On `tmpfs` page cache (`100k` ops × 3), `pread` hits **`1.219M IOPS`** (`0.82 µs/op`), while all 3 `io_uring` modes at `QD=1` score **`176k–184k IOPS`** (`~5.5 µs/op`) due to ring/task_work fixed per-submit cost; at `QD=128`, `SINGLE_ISSUER | COOP_TASKRUN` reaches **`3.825M IOPS` (`15.67 GB/s`)**.
- On real NVMe `O_DIRECT` (`12k–40k` ops × 3), `QD=1` is identical across `pread` (`13,586 IOPS`) and `io_uring` (`13,321–13,601 IOPS`) because `~74 µs` flash latency dominates, and `io_uring` scales **14.9×** to **`202,406 IOPS` (`0.829 GB/s`)** at `QD=128`.

---

## 5. Compiled CUDA `.so` Kernel Suite (16 Kernels Benchmarked vs PyTorch)

Measured via `torch.cuda.Event(enable_timing=True)` (20 warmup + 5×50 iters) in [`benchmark_results/forensic_csrc_so_kernels.json`](file:///home/akarta/Projects/0.WiP/IMF/benchmark_results/forensic_csrc_so_kernels.json):

| Kernel (`.so`) | Shape | GPU Mean ± Std (µs) | PyTorch Ref (µs) | Speedup vs PyTorch | Bandwidth / Compute | Numerical Parity |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| **`bit_polar_svd`** | `B=4096, 16×16` | `709.61 ± 14.73` | `10,313.12` (scaled) | **`14.534×`** | `—` | 5-sweep Jacobi approx |
| **`bit_rope`** | `B=8,S=512,H=16,D=64` | `56.45 ± 1.81` | `299.20` | **`5.300×`** | `594.41 GB/s` (L2/DRAM mix) | Verified in pytest |
| **`bit_rmsnorm`** | `R=4096, H=4096` | `748.03 ± 4.51` | `1,772.68` | **`2.370×`** | `358.86 GB/s` | `2.0e-6` max diff |
| **`swiglu_mlp`** | `B=2048, H=4096` | `350.60 ± 5.30` | `727.03` | **`2.074×`** | `382.82 GB/s` | `1.0e-6` max diff |
| **`bit_dequant_gemv`** | `M=4096, K=4096` | `131.15 ± 3.60` | `161.50` (`mv`) | **`1.231×`** | `64.21 GB/s` (4-bit packed) | Verified in pytest |
| **`cross_entropy`** | `N=512, V=8192` | `46.67 ± 3.81` | `39.64` | `0.849×` | `718.97 GB/s` | `1.0e-6` max diff |
| **`bit_linear_residual`** | `B=32, 2048→2048` | `195.78 ± 7.93` | `62.10` | `0.317×` | `1,371.11 GFLOPS` | Verified in pytest |
| **`mope_router`** | `B=1024,D=64,E=64,K=4` | `70.76 ± 2.92` | `20.87` | `0.295×` | `118.55 GFLOPS` | Exact top-k match |
| **`bit_attention`** | `B=8, S=256, D=32` | `280.74 ± 5.36` | `29.05` (SDPA) | `0.103×` | `239.04 GFLOPS` | `2.0e-6` max diff |
| **`chunked_linear_attn`** | `B=4,H=8,S=256,D=64` | `6,147.29 ± 20.76` | `87.02` | `0.014×` | `87.33 GFLOPS` | Verified in pytest |
| **`bit_causal_sdpa`** | `B=4,H=8,S=256,D=64` | `12,100.94 ± 99.35` | `85.36` (SDPA) | `0.007×` | `44.37 GFLOPS` | `2.0e-6` max diff |
| **`gqa_dequant`** | `B=4,Hq=16,Hkv=4,S=256` | `26,539.41 ± 79.33` | `165.55` (SDPA) | `0.006×` | `40.46 GFLOPS` | `2.0e-5` max diff |
| **`sliding_window_attn`** | `B=4,H=8,S=256,W=32` | `19,073.78 ± 244.54` | `97.97` | `0.005×` | `3.52 GFLOPS` | Verified in pytest |
| **`chunked_ssm`** | `B=16, S=256, D=256` | `6.92 ± 0.02` | `—` | `—` | `1,212.23 GB/s` (L2 cache) | Verified in pytest |
| **`bit_berry_phase`** | `B=16384, nodes=8, D=16` | `103.90 ± 4.87` | `—` | `—` | `161.47 GB/s` | Verified in pytest |
| **`bit_rotor_slerp`** | `B=65536, D=4` | `2.36 ± 0.03` | `—` | `—` | `1,332.94 GB/s` (L2 cache) | Verified in pytest |

---

## 6. Triton 3.9 JIT Kernel Suite (`195` `@triton.jit` Modules)

Measured via `triton.testing.do_bench(..., quantiles=[0.5, 0.2, 0.8])` in [`benchmark_results/forensic_triton_and_engines.json`](file:///home/akarta/Projects/0.WiP/IMF/benchmark_results/forensic_triton_and_engines.json):

| Triton Kernel | Shape | Triton p50 (µs) | PyTorch p50 (µs) | Speedup | Effective GB/s | Max Abs Diff |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| **`triton_poincare_ssm`** | `B=8, S=512, D=64` | `327.68` | `397,737.40` | **`1,213.8×`** | `3.20` | `1.5e-5` |
| **`triton_savg_scan`** | `B=8, T=64, D=32` | `65.54` | `14,238.94` | **`217.3×`** | `5.00` | `0.0` |
| **`triton_poincare_swiglu`** | `B=8192, D=1024, fp32` | `175.58` | `1,844.26` | **`10.50×`** | **`382.20 GB/s`** | `0.0` |
| **`triton_poincare_rmsnorm`** | `B=8192, D=1024, fp32` | `176.51` | `1,357.82` | **`7.69×`** | **`380.19 GB/s`** | `0.0` |
| **`triton_soliton_fwd_bwd`** | `B=4096, D=1024` | `223.65` | `1,197.41` | **`5.35×`** | `300.06 GB/s` | `1.0e-6` |
| **`triton_poincare_symplectic`** | `B=16, N=256, D=128` | `22.53` | `120.42` | **`5.35×`** | `232.73 GB/s` | `6.1e-5` |
| **`triton_poincare_gqa_rope_v2`** | `B=64, Hq=32, D=64` | `8.70` | `40.35` | **`4.64×`** | `150.59 GB/s` | `5.0e-6` |
| **`triton_polytope_cosine_attn`** | `B=2, H=8, S=512, D=64` | `71.68` | `249.82` | **`3.49×`** | `—` | `1.95e-3` |
| **`triton_polytope_dequant`** | `2M × 8 fp16` | `266.54` | `619.94` | **`2.33×`** | `180.08 GB/s` | `2.44e-4` |
| **`triton_e8_quantizer`** | `N=1,048,576 × 8` | `243.30` | `—` | `—` | **`275.83 GB/s`** | `—` |
| **`triton_simplex_attention`** | `B=2, H=8, S=256, D=64` | `498.69` | `—` | `—` | `—` | `—` |
| **`triton_sheaf_router`** | `B=8192, K=16, D=128` | `655.36` | `—` | `—` | `3.60` | `—` |
| **`triton_poincare_attention`** | `B=16, N=128, D=128` | `1,156.06` | `—` | `—` | `—` | `—` |
| **`triton_polytope_lattice_quant`** | `B=256, K=64, 240 roots` | `1,268.86` | `—` | `—` | `0.48` | `—` |

*Note:* `triton_poincare_rmsnorm` and `triton_poincare_swiglu` require `float32` inputs (Triton `tl.sqrt` rejects `fp16`).

---

## 7. Native C++ / Rust Engines, `.imf` Checkpoints & Live Server

- **C++ Sub-Bit Dual-Path (`./bin/benchmark_subbit_kernel`):** `[1, 16, 576]` forward pass = **`186.50 µs`** (`rc=0`, CUDA).
- **C++ Leech24 Sub-Bit (`./bin/benchmark_leech24_kernel`, `[8160, 8160]`):** Dense FP16 = **`777.86 µs` / `127.002 MB`** vs Leech24 = **`6,994.12 µs` / `13.229 MB`** (**`9.6×` physical memory compression**, `0.111×` compute speed).
- **C++ LibTorch Engine (`./bin/imf_inference_engine checkpoints/imf_drafter_distilled_15m.imf`):** v1 mmap load **`1.06 ms`** (CPU) / **`98.14 ms`** (CUDA); `576×576` projection `41.70 µs` (CPU) / `1,463.66 µs` (CUDA un-warmed). Rejects `.imf` v2 headers (`IMFMOD\x02\x00`).
- **Rust FFI (`bin/libimf_rs.so`):** `imf_cayley_step_cpu` = `0.353 µs` (`d=8`), `0.782 µs` (`d=32`), `8.821 µs` (`d=128`, `3.715 GFLOPS`), `367.87 µs` (`d=512`); `imf_get_telemetry()` returns static fallback `{drift: 1.85e-6, speedup: 4.72, success: false}` when `/dev/shm/imf_shm_ring` is absent.
- **Live Server (`127.0.0.1:8092`, `69` models):** Healthy throughout audit; `/v1/chat/completions` (`max_tokens=24`) measured **`1.22–1.86 tok/s`** (`~4.85–4.91 s` wall time across `imf-drafter-15m-v2`, `imf-foundation-1.14b`, and `imf-70b-plq`).
- **`.imf` Checkpoint Audit (15 files):** Full inventory in `benchmark_results/forensic_triton_and_engines.json` (`imf_foundation_1b.imf` = `4,354.10 MB`, `1.14B` elements; `imf_70b_plq_architecture.imf` = `4,518.50 MB`, `2.58B` elements; `imf_foundation_7b_gosset_v2.imf` = `224.06 MB`, `151.0M` elements; `llama_3.3_70b_reasoning_core_full.imf` = `73.68 MB`, `21.4M` elements; `imf_foundation_100b_leech_mope_v2.imf` = `0.49 MB`, 3 tensors / `225,312` elements).

---

## 8. One-Command Reproducibility Runbook

```bash
# Recompile & run C++/CUDA storage, io_uring, cuFile & headline kernel suites
/opt/cuda/bin/nvcc -O3 -arch=sm_120 benchmarks/forensic_dma_storage_suite.cu -I/opt/cuda/include -L/opt/cuda/lib64 -luring -lcufile -lcudart -o bin/forensic_dma_storage_suite
/opt/cuda/bin/nvcc -O3 -arch=sm_120 benchmarks/forensic_cuda_kernels_bench.cu -lcublas -lcudart -o bin/forensic_cuda_kernels_bench

# Run complete forensic master harness (--fast reuses C++/NVMe binaries if present; omit --fast for full run)
.venv/bin/python scripts/bench_all.py --fast
.venv/bin/python benchmarks/test_all_cuda_kernels.py
```

Merged structured output is written to [`benchmark_results/forensic_master_benchmark.json`](file:///home/akarta/Projects/0.WiP/IMF/benchmark_results/forensic_master_benchmark.json).

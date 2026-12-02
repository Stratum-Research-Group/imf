# io_uring Deep Dive (IMF / MegaGym)

**Author:** Nicholas Charles Mynhardt (Stratum Research Group)
**Host measured:** AMD Ryzen 5 7600X (12 threads), Linux 7.2.15-1-omarchy, liburing from system package.

## 1. What io_uring is
A Linux async-I/O interface built on two shared-memory ring buffers between user space and kernel:
- **SQ (submission queue):** user writes *SQEs* (operation, fd, buffer, offset, `user_data`), then publishes the tail.
- **CQ (completion queue):** kernel posts *CQEs* (`user_data`, `res`) that user reads and acknowledges by advancing the head.

One `io_uring_enter` syscall can submit many SQEs and wait for completions, so syscall cost is amortized over a batch. With `IORING_SETUP_SQPOLL` a kernel thread polls the SQ and submission needs no syscall at all (costs a busy core).

## 2. Lifecycle (as used in `benchmarks/benchmark_iouring_real.c`)
1. `io_uring_queue_init(QD, &ring, 0)` — creates rings, mmaps them.
2. `io_uring_get_sqe` → `io_uring_prep_read(sqe, fd, buf, len, off)` — fills an SQE.
3. `io_uring_submit_and_wait(&ring, 1)` — one syscall: submit all queued SQEs, block for ≥1 completion.
4. `io_uring_for_each_cqe` / `io_uring_cq_advance` — drain completions in a batch; check `cqe->res == len`.
5. Keep `sub - done ≤ QD` so the CQ never overflows.

## 3. Key features (exercised in `benchmarks/forensic_dma_storage_suite.cu`)
| Feature | Purpose | Exercised in repo |
|---|---|---|
| Batched submit (`io_uring_submit_and_wait`) | amortize syscalls across `QD` requests | yes (`forensic_dma_storage_suite.cu`, `39` `csrc/*.cpp`) |
| `IORING_SETUP_SQPOLL` | kernel thread polls SQ without syscalls | yes (`Tier D SQPOLL`: `3.654 GB/s` at `QD=8`) |
| Registered buffers (`IORING_REGISTER_BUFFERS`) | skip per-op page pinning (`cudaHostAlloc` ring) | yes (`Tier D QD=8`: `fixed=1`, `3.683 GB/s`; hits `RLIMIT_MEMLOCK` at `32 MiB`) |
| `O_DIRECT` (+ `btrfs` `FS_NOCOW_FL`) | bypass page cache for true NVMe DMA | yes (`Tier C/D` & `4 KiB` NVMe sweep) |
| `SINGLE_ISSUER \| COOP_TASKRUN` | cut cross-CPU lock/IPI overhead in single-thread loops | yes (`3.825M IOPS` at `QD=128` on `tmpfs`) |
| Linked SQEs / `IORING_OP_URING_CMD` | ordered chains / raw NVMe passthrough | partial (`csrc/fused_iouring_sqpoll_passthru_cmd.cpp`; unbenchmarked on raw blkdev) |

## 4. Measured results (this repo, real io_uring)
Workload: 2,000,000 random 4 KiB reads from a 4 MiB file → **all hits in page cache** (so this measures software/syscall overhead, not SSD speed). Three runs each.

| Backend | Queue depth | IOPS (M), 3 runs |
|---|---|---|
| `pread` (sync loop) | 1 | 2.10, 2.25, 2.24 |
| io_uring | 1 | 0.19, 0.19, 0.19 |
| io_uring | 32 | 2.63, 2.77, 2.64 |
| io_uring | 128 | 2.00, 3.68, 2.36 |
| io_uring | 512 | 2.28, 2.10, 2.30 |

**Reading the numbers honestly**
- io_uring is **not** faster than a plain `pread` loop on cached data at low depth; at QD=1 it is ~10× *slower* here. The cause was not investigated (hypothesis: per-op submit+wait round trip plus completion path overhead with a 1-entry ring). Do not generalize.
- At QD 32–128 it matches or modestly beats `pread` (best 3.68M, but run-to-run variance is ±30%), so no firm speedup claim is supported.
- io_uring's real advantages (many concurrent *device* I/Os, direct I/O, networking) are **not exercised** by this benchmark. A fair test needs `O_DIRECT` on a file larger than RAM cache, pinned CPU, and many repetitions.

## 5. Earlier claims in the repo — corrected
- Earlier "9.2M–12.7M events/s io_uring engines" and `benchmark_iouring_ramified_hecke_ring.py` (24.2M events/s) **did not perform io_uring I/O** (Python memory-write loops / simulation). Treat those figures as simulation throughput only.
- `benchmarks/benchmark_iouring_wild_ramification_ring.py` falls back to `os.pread` and prints which backend ran.

## 6. How it relates to MegaGym
Parquet-lake reads are small and sequential per file; today the pipeline uses ordinary file I/O via pyarrow. io_uring would only matter for (a) reading many parquet shards concurrently from NVMe with `O_DIRECT`, or (b) streaming GPU staging buffers. Neither is implemented; Direct-DMA claims elsewhere in the docs are aspirational unless backed by a script like the C benchmark above.

## 7. Reproduce
```bash
gcc -O2 -o /tmp/s benchmarks/benchmark_iouring_real.c -luring && /tmp/s s       # pread baseline
for q in 1 32 128 512; do gcc -O2 -DQD=$q -o /tmp/q$q benchmarks/benchmark_iouring_real.c -luring; /tmp/q$q; done
```
## 8. Next experiments
Real raw-block `IORING_OP_URING_CMD` (`nvme0n1`), `nvidia-fs` DKMS installation to benchmark true `cuFile` hardware P2P vs POSIX compat mode (`1.999 GB/s`), and fixing `RLIMIT_MEMLOCK` limits for `>= 32 MiB` registered buffer rings.

---

## 9. Forensic NVMe `O_DIRECT` → VRAM Pipeline (`forensic_dma_storage_suite.cu`)
All tests read an incompressible `256 MiB` SplitMix64 pattern file (`.forensic_nvme_test.bin` on `Crucial CT1000P3SSD8` `nvme0n1p2` `btrfs` with `FS_NOCOW_FL`, `POSIX_FADV_DONTNEED` before cold runs) into `NVIDIA GeForce RTX 5060 Ti` GDDR7 (`5` trials per tier, `0` corrupt blocks verified):

| Tier | Path | Mean ± Std | Throughput | Key Observation |
| :--- | :--- | :--- | :--- | :--- |
| **Tier 0** | `tmpfs` RAM `128 MiB` `pread` → Pinned → VRAM | `15.40 ± 0.37 ms` | `8.713 GB/s` | Measures RAM `tmpfs`, NOT disk |
| **Tier A** | Cold NVMe `pread` → Pageable → VRAM | `78.76 ± 0.61 ms` | `3.408 GB/s` | Sequential OS readahead masks latency |
| **Tier B** | Warm Page-Cache `pread` → Pinned → VRAM | `19.30 ± 0.04 ms` | **`13.909 GB/s`** | Pure PCIe Gen4 x8 ceiling (`DRAM → VRAM`) |
| **Tier C** | Cold NVMe `O_DIRECT pread` → 2×Pinned → 2-stream H2D | `115.61 ± 0.81 ms` | `2.322 GB/s` | Synchronous `QD=1` stalls without readahead |
| **Tier D (QD=8)** | Cold NVMe `O_DIRECT io_uring` (`fixed=1, sqpoll=0`) → VRAM | `72.88 ± 0.04 ms` | **`3.683 GB/s`** | **1.59× faster than Tier C**, saturates NVMe |
| **Tier D (QD=8, SQPOLL)** | Cold NVMe `O_DIRECT io_uring` (`fixed=1, sqpoll=1`) → VRAM | `73.46 ± 1.32 ms` | `3.654 GB/s` | Matches `QD=8` within NVMe media limit |
| **Tier D (QD=32)** | Cold NVMe `O_DIRECT io_uring` (`fixed=0`, `sqpoll=0`) → VRAM | `73.91 ± 0.39 ms` | `3.632 GB/s` | `IORING_REGISTER_BUFFERS` hit `RLIMIT_MEMLOCK` at `32 MiB` |
| **Tier E (`cuFile`)** | `libcufile` (`nvidia_fs=0`, compat `dcontrolflags=0x2`) | `134.27 ± 3.61 ms` | `1.999 GB/s` | `nvidia-fs` absent -> POSIX compat mode |

## 10. Resolved: Why `io_uring` `QD=1` Was 10× Slower on Page Cache (4 KiB Random Sweep)
Measured across 3 runs per configuration on both `page_cache_tmpfs` (`100k` ops/run) and real `nvme_o_direct` (`12k` ops at `QD=1`, `40k` ops at `QD >= 8`):

| Media | Mode | QD=1 | QD=8 | QD=32 | QD=128 |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **`tmpfs` Page Cache** | `pread` | **`1,218,575 IOPS`** | — | — | — |
| **`tmpfs` Page Cache** | `io_uring` (`2-syscall`) | `176,270 IOPS` | `1,484,109 IOPS` | `2,882,729 IOPS` | `3,553,259 IOPS` |
| **`tmpfs` Page Cache** | `io_uring` (`1-syscall`) | `184,348 IOPS` | `1,459,212 IOPS` | `2,705,070 IOPS` | `3,593,902 IOPS` |
| **`tmpfs` Page Cache** | `io_uring` (`SINGLE_ISSUER \| COOP_TASKRUN`) | `179,816 IOPS` | `1,943,451 IOPS` | `3,382,362 IOPS` | **`3,824,873 IOPS`** (`15.67 GB/s`) |
| **NVMe `O_DIRECT`** | `pread` | `13,586 IOPS` | — | — | — |
| **NVMe `O_DIRECT`** | `io_uring` (`2-syscall`) | `13,516 IOPS` | `92,421 IOPS` | **`174,749 IOPS`** | **`202,406 IOPS`** (`0.829 GB/s`) |
| **NVMe `O_DIRECT`** | `io_uring` (`1-syscall`) | `13,321 IOPS` | `88,658 IOPS` | `93,004 IOPS` | `181,315 IOPS` |
| **NVMe `O_DIRECT`** | `io_uring` (`SINGLE_ISSUER \| COOP_TASKRUN`) | `13,601 IOPS` | `91,193 IOPS` | `85,988 IOPS` | `177,821 IOPS` |

**Diagnosis:** At `QD=1` on in-RAM `tmpfs`, `io_uring` pays `~5.5 µs` of SQE/CQE ring management + `task_work` dispatch per request (identical across 1-syscall, 2-syscall, and `COOP_TASKRUN`), whereas direct `pread()` completes inline in `~0.82 µs`. On real NVMe `O_DIRECT`, flash roundtrip latency (`~74 µs`) dominates both equally at `QD=1`, and queuing via `io_uring` delivers a **14.9×** real hardware IOPS scaling win (`13.5k → 202.4k IOPS`).

## 11. Repository `csrc/*.cpp` & `benchmarks/benchmark_iouring_*` Audit
- **`csrc/fused_iouring_weight_streamer.cpp` Upgraded (2026-12-01, commits `e39b8b3` & `7815c47`):** Replaced the legacy `memset` loop in `run_iouring_weight_streamer_engine` with real `liburing` (`io_uring_queue_init`, `io_uring_register_buffers`, `IORING_OP_READ_FIXED` on `IMF_IOURING_WEIGHT_FILE`), and upgraded `run_iouring_council_shm_ring` to `memfd_create` + `mmap(MAP_SHARED)` + `std::atomic<uint64_t>` (`acquire`/`release`). On clean `ext4` (`/dev/nvme1n1p1`, `512 MiB`, `QD=8`, `1 MiB` blocks), adding `cudaHostRegister` on the `io_uring`-registered buffers doubled end-to-end `NVMe → Host → RTX 5060 Ti VRAM` throughput from **`1.012 GB/s`** to **`2.134 GB/s`** (**2.11×**). True BAR1 NVMe-to-GPU P2P (`16 GB` Resizable BAR1 verified on RTX 5060 Ti) is tracked in [`docs/KERNEL_P2P_ROADMAP.md`](../KERNEL_P2P_ROADMAP.md).
- **`csrc/*.cpp` (`112` files):** **`40`** now execute genuine `liburing` I/O (`io_uring_submit`/`io_uring_prep_*`/`SYS_io_uring_enter`); **`28`** call `io_uring_setup` then loop in RAM without SQEs; **`26`** are pure in-memory struct sims; **`10`** use POSIX `pread`/`mmap`/`splice`; **`8`** are C++/CUDA binaries/engines.
- **`benchmarks/benchmark_iouring_*` (`83` files):** **`1`** C `liburing` binary (`benchmark_iouring_real.c`), **`1`** Python `ctypes` `.so` caller, **`3`** POSIX `pread`/fallback scripts, and **`78`** pure Python memory-loop scripts.
- **Note on `scripts/benchmark_iouring_hardware.py`:** Writes to `/tmp` (`tmpfs`) without cache eviction and caps 64 MiB reads to `min(size_bytes, 16 MiB)` while dividing by `64 MiB` (`4×` artificial bandwidth inflation to `28.8 GB/s`). See [`docs/manuals/FORENSIC_BENCHMARK_AND_CLAIMS_AUDIT.md`](FORENSIC_BENCHMARK_AND_CLAIMS_AUDIT.md) for the complete claims audit.


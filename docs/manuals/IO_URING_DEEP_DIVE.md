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

## 3. Key features (not all used by IMF yet)
| Feature | Purpose | Used in repo |
|---|---|---|
| Batched submit | amortize syscalls | yes |
| `SQPOLL` | zero-syscall submit | no |
| Registered buffers/files (`IORING_REGISTER_*`) | skip per-op pinning / fd lookup | no |
| `O_DIRECT` | bypass page cache for true device throughput | no |
| Linked SQEs / `IOSQE_IO_LINK` | ordered chains | no |
| Multishot ops, `IORING_OP_URING_CMD` (NVMe passthrough) | lower overhead / raw device cmds | no |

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
`O_DIRECT` + large file; registered buffers; SQPOLL; QD=1 anomaly (perf/strace); compare against `preadv2` and `libaio`.

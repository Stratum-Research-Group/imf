# IMF-STREAM: Linux Kernel & True NVMe-to-GPU P2P DMA Roadmap

This document tracks the engineering roadmap for moving Chapter 6 of Volume I from **NVMe → pinned host RAM (`io_uring` `O_DIRECT`) → GPU (`cudaMemcpyAsync`)** to **true NVMe-to-GPU peer-to-peer (P2P) DMA** directly into BAR-mapped VRAM.

## 1. Current Baseline vs. Target Architecture
- **Current Userspace/Host-Buffered Path:** `io_uring` (`O_DIRECT`, fixed buffers) → 4096-aligned pinned host buffer → `cudaMemcpyAsync` → VRAM. Measured baseline on Btrfs over LUKS: `2.33 GB/s` (`scripts/bench_iouring_direct.py`).
- **Target P2P Path:** NVMe controller DMAs file data directly into GPU BAR1-mapped VRAM across PCIe without landing in host RAM.

## 2. Implementation Phases (`P0`–`P4`)
- **`P0` — Topology & Raw Baseline Audit:**
  - Verify `lspci -tv` / `lspci -vvv` (NVMe and GPU under a common PCIe switch/root port, Resizable BAR / BAR1 size, ACS/IOMMU `iommu=pt`).
  - Benchmark raw `fio` (`ioengine=io_uring`, `O_DIRECT`) on plain `ext4` or `XFS` (no LUKS/dm-crypt, no Btrfs COW) as the true hardware ceiling.
- **`P1` — Real `io_uring` Engine & `dma-buf` / P2PDMA Target:**
  - Replace the `memset` stub in `csrc/fused_iouring_weight_streamer.cpp` with real `liburing` `IORING_OP_READ_FIXED` + CQE reaping + checksum verification.
  - Evaluate **Path A** (NVIDIA GPUDirect Storage / `nvidia-fs`, subject to consumer GPU support) and **Path C** (`dma-buf` export from GPU driver + `CONFIG_PCI_P2PDMA` / `CONFIG_DMABUF_MOVE_NOTIFY` on the block/NVMe side).
- **`P2` — `io_uring` Registered GPU Buffers:**
  - Register `dma-buf`-backed VRAM regions once for `IORING_OP_READ_FIXED` with explicit teardown/GPU-reset lifetime handling.
- **`P3` — Extent-Mapped `O_DIRECT`:**
  - Pre-resolved `FIEMAP` extents on `ext4`/`XFS` (no page cache, no `dm-crypt`).
- **`P4` — NVMe Polled Queues:**
  - `nvme.poll_queues=` with `IORING_SETUP_IOPOLL` and isolated `SQPOLL` cores (`isolcpus`, `nohz_full`, `pcie_aspm=off`).

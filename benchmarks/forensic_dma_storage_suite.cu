// benchmarks/forensic_dma_storage_suite.cu
// Forensic Hardware Benchmark Suite:
// 1. GDDR7 D2D, PCIe H2D/D2H (pinned vs pageable, preallocated vs alloc-in-loop at 96/112 MB)
// 2. End-to-End 256 MiB NVMe (btrfs NOCOW O_DIRECT + DONTNEED) & tmpfs -> VRAM across 5 DMA Tiers:
//    Tier A: Cold NVMe pread -> pageable -> cudaMemcpy
//    Tier B: Warm page-cache pread -> pinned -> cudaMemcpyAsync
//    Tier C: Cold NVMe O_DIRECT pread -> double-buffered pinned -> 2-stream cudaMemcpyAsync
//    Tier D: Cold NVMe O_DIRECT io_uring (registered pinned buffers, QD=8/32, optional SQPOLL) -> overlapped cudaMemcpyAsync
//    Tier E: NVIDIA GPUDirect Storage libcufile (documents nvidia-fs / compat mode status)
// 3. 4 KiB Random Read IOPS & QD=1 Anomaly Diagnosis (Page Cache vs NVMe O_DIRECT):
//    pread vs io_uring_submit+wait_cqe vs io_uring_submit_and_wait vs SINGLE_ISSUER|COOP_TASKRUN

#ifndef _GNU_SOURCE
#define _GNU_SOURCE
#endif

#include <cuda_runtime.h>
#include <cufile.h>
#include <liburing.h>
#include <fcntl.h>
#include <unistd.h>
#include <stdlib.h>
#include <stdio.h>
#include <stdint.h>
#include <string.h>
#include <errno.h>
#include <time.h>
#include <math.h>
#include <sys/ioctl.h>
#include <sys/stat.h>
#include <linux/fs.h>

#include <algorithm>
#include <vector>
#include <string>

#define CUDA_CHK(call) do { \
    cudaError_t _e = (call); \
    if (_e != cudaSuccess) { \
        fprintf(stderr, "CUDA error %s:%d: %s\n", __FILE__, __LINE__, cudaGetErrorString(_e)); \
        exit(2); \
    } \
} while (0)

static inline double now_sec() {
    struct timespec ts;
    clock_gettime(CLOCK_MONOTONIC, &ts);
    return (double)ts.tv_sec + (double)ts.tv_nsec * 1e-9;
}

static inline uint8_t splitmix_byte(uint64_t blk, uint64_t off) {
    uint64_t x = (blk << 32) ^ off;
    x += 0x9E3779B97F4A7C15ULL;
    x = (x ^ (x >> 30)) * 0xBF58476D1CE4E5B9ULL;
    x = (x ^ (x >> 27)) * 0x94D049BB133111EBULL;
    return (uint8_t)((x ^ (x >> 31)) & 0xFF);
}

struct Stats {
    double mean_ms, median_ms, std_ms, min_ms, max_ms;
    double mean_gbps; // 1e9 B/s
    double mean_iops;
};

static Stats compute_stats(const std::vector<double>& secs, double bytes, double ops) {
    std::vector<double> ms;
    for (double s : secs) ms.push_back(s * 1000.0);
    std::sort(ms.begin(), ms.end());
    double sum = 0.0;
    for (double v : ms) sum += v;
    double mean = sum / ms.size();
    double sq = 0.0;
    for (double v : ms) sq += (v - mean) * (v - mean);
    double sd = (ms.size() > 1) ? sqrt(sq / (ms.size() - 1)) : 0.0;
    double med = (ms.size() % 2 == 1)
        ? ms[ms.size() / 2]
        : 0.5 * (ms[ms.size() / 2 - 1] + ms[ms.size() / 2]);
    double mean_s = mean / 1000.0;
    Stats st;
    st.mean_ms = mean;
    st.median_ms = med;
    st.std_ms = sd;
    st.min_ms = ms.front();
    st.max_ms = ms.back();
    st.mean_gbps = (mean_s > 0.0 && bytes > 0.0) ? (bytes / mean_s) / 1e9 : 0.0;
    st.mean_iops = (mean_s > 0.0 && ops > 0.0) ? (ops / mean_s) : 0.0;
    return st;
}

static int create_pattern_file(const char* path, size_t block_size, size_t num_blocks, int try_nocow) {
    int fd = open(path, O_CREAT | O_TRUNC | O_RDWR, 0600);
    if (fd < 0) return -errno;
    if (try_nocow) {
        int fl = 0;
        if (ioctl(fd, FS_IOC_GETFLAGS, &fl) == 0) {
            fl |= FS_NOCOW_FL;
            (void)ioctl(fd, FS_IOC_SETFLAGS, &fl);
        }
    }
    std::vector<uint8_t> buf(block_size);
    for (size_t b = 0; b < num_blocks; ++b) {
        // Fill 64-bit chunks rapidly using splitmix
        uint64_t* p64 = reinterpret_cast<uint64_t*>(buf.data());
        for (size_t i = 0; i < block_size; i += 8) {
            uint64_t v = 0;
            for (int k = 0; k < 8; ++k) {
                v |= ((uint64_t)splitmix_byte(b, i + k)) << (k * 8);
            }
            p64[i / 8] = v;
        }
        size_t off = 0;
        while (off < block_size) {
            ssize_t w = pwrite(fd, buf.data() + off, block_size - off, (off_t)(b * block_size + off));
            if (w <= 0) { close(fd); return -errno; }
            off += (size_t)w;
        }
    }
    fsync(fd);
    posix_fadvise(fd, 0, 0, POSIX_FADV_DONTNEED);
    close(fd);
    return 0;
}

static void drop_cache_fd(const char* path) {
    int fd = open(path, O_RDONLY);
    if (fd >= 0) {
        posix_fadvise(fd, 0, 0, POSIX_FADV_DONTNEED);
        close(fd);
    }
}

static bool spot_verify_block(const uint8_t* buf, size_t block_idx, size_t block_size) {
    size_t step = (block_size >= 4096) ? 65521 : 509;
    for (size_t i = 0; i < block_size; i += step) {
        if (buf[i] != splitmix_byte(block_idx, i)) return false;
    }
    return buf[block_size - 1] == splitmix_byte(block_idx, block_size - 1);
}

int main() {
    const char* nvme_path = "./.forensic_nvme_test.bin";
    const char* tmpfs_path = "/tmp/.forensic_tmpfs_test.bin";
    const char* out_json = "benchmark_results/forensic_dma_storage.json";

    cudaDeviceProp prop{};
    CUDA_CHK(cudaGetDeviceProperties(&prop, 0));
    size_t free_b = 0, total_b = 0;
    CUDA_CHK(cudaMemGetInfo(&free_b, &total_b));

    FILE* jf = fopen(out_json, "w");
    if (!jf) { perror("fopen json"); return 1; }

    fprintf(jf, "{\n");
    fprintf(jf, "  \"device\": \"%s\",\n", prop.name);
    fprintf(jf, "  \"compute_capability\": \"%d.%d\",\n", prop.major, prop.minor);
    fprintf(jf, "  \"vram_total_mib\": %.2f,\n", total_b / (1024.0 * 1024.0));
    fprintf(jf, "  \"vram_free_at_start_mib\": %.2f,\n", free_b / (1024.0 * 1024.0));

    // =========================================================================
    // PART 1: GPU D2D & PCIe H2D / D2H Ceilings (96 MB, 112 MB, 128 MB)
    // =========================================================================
    fprintf(jf, "  \"pcie_and_gddr7_ceilings\": {\n");
    printf("[Part 1] Measuring GDDR7 D2D and PCIe H2D/D2H ceilings (free VRAM=%.1f MiB)...\n", free_b / (1024.0*1024.0));

    // 1A: 128 MiB D2D
    {
        size_t sz = 128ULL * 1024 * 1024;
        void *d_a = nullptr, *d_b = nullptr;
        CUDA_CHK(cudaMalloc(&d_a, sz));
        CUDA_CHK(cudaMalloc(&d_b, sz));
        CUDA_CHK(cudaMemset(d_a, 0x3C, sz));
        cudaEvent_t ev0, ev1;
        CUDA_CHK(cudaEventCreate(&ev0));
        CUDA_CHK(cudaEventCreate(&ev1));
        for (int i = 0; i < 3; ++i) CUDA_CHK(cudaMemcpy(d_b, d_a, sz, cudaMemcpyDeviceToDevice));
        CUDA_CHK(cudaDeviceSynchronize());
        std::vector<double> secs;
        for (int t = 0; t < 5; ++t) {
            CUDA_CHK(cudaEventRecord(ev0));
            CUDA_CHK(cudaMemcpy(d_b, d_a, sz, cudaMemcpyDeviceToDevice));
            CUDA_CHK(cudaEventRecord(ev1));
            CUDA_CHK(cudaEventSynchronize(ev1));
            float ms = 0.0f;
            CUDA_CHK(cudaEventElapsedTime(&ms, ev0, ev1));
            secs.push_back(ms / 1000.0);
        }
        // D2D moves read + write (2 * sz) physically across GDDR7
        Stats st = compute_stats(secs, (double)sz * 2.0, 0.0);
        Stats st_pay = compute_stats(secs, (double)sz, 0.0);
        fprintf(jf, "    \"gddr7_d2d_128mib\": {\"bytes\": %zu, \"mean_ms\": %.4f, \"std_ms\": %.4f, \"effective_2x_rw_gbps\": %.2f, \"payload_1x_gbps\": %.2f},\n",
                sz, st.mean_ms, st.std_ms, st.mean_gbps, st_pay.mean_gbps);
        printf("  GDDR7 D2D 128MiB: %.3f ms (2x RW = %.2f GB/s, 1x = %.2f GB/s)\n", st.mean_ms, st.mean_gbps, st_pay.mean_gbps);
        CUDA_CHK(cudaEventDestroy(ev0));
        CUDA_CHK(cudaEventDestroy(ev1));
        CUDA_CHK(cudaFree(d_a));
        CUDA_CHK(cudaFree(d_b));
    }

    // 1B: Preallocated Pinned H2D/D2H & Pageable H2D & Alloc-in-Loop H2D at 96 MiB & 112 MiB
    int pcie_sizes_mib[2] = {96, 112};
    for (int idx = 0; idx < 2; ++idx) {
        size_t sz = (size_t)pcie_sizes_mib[idx] * 1024 * 1024;
        void *d_buf = nullptr, *h_pin = nullptr, *h_page = nullptr;
        CUDA_CHK(cudaMalloc(&d_buf, sz));
        CUDA_CHK(cudaHostAlloc(&h_pin, sz, cudaHostAllocDefault));
        h_page = malloc(sz);
        memset(h_pin, 0x5A, sz);
        memset(h_page, 0x5A, sz);

        // Preallocated Pinned H2D
        for (int i = 0; i < 3; ++i) CUDA_CHK(cudaMemcpy(d_buf, h_pin, sz, cudaMemcpyHostToDevice));
        std::vector<double> s_h2d_pin, s_d2h_pin, s_h2d_page, s_alloc_h2d;
        for (int t = 0; t < 5; ++t) {
            double t0 = now_sec();
            CUDA_CHK(cudaMemcpy(d_buf, h_pin, sz, cudaMemcpyHostToDevice));
            double t1 = now_sec();
            s_h2d_pin.push_back(t1 - t0);
        }
        // Preallocated Pinned D2H
        for (int i = 0; i < 3; ++i) CUDA_CHK(cudaMemcpy(h_pin, d_buf, sz, cudaMemcpyDeviceToHost));
        for (int t = 0; t < 5; ++t) {
            double t0 = now_sec();
            CUDA_CHK(cudaMemcpy(h_pin, d_buf, sz, cudaMemcpyDeviceToHost));
            double t1 = now_sec();
            s_d2h_pin.push_back(t1 - t0);
        }
        // Pageable H2D
        for (int i = 0; i < 2; ++i) CUDA_CHK(cudaMemcpy(d_buf, h_page, sz, cudaMemcpyHostToDevice));
        for (int t = 0; t < 5; ++t) {
            double t0 = now_sec();
            CUDA_CHK(cudaMemcpy(d_buf, h_page, sz, cudaMemcpyHostToDevice));
            double t1 = now_sec();
            s_h2d_page.push_back(t1 - t0);
        }
        // Alloc+H2D+Free (reproducing benchmark_vram_swapper_latency.py mechanism)
        for (int t = 0; t < 5; ++t) {
            double t0 = now_sec();
            void* tmp_p = nullptr;
            CUDA_CHK(cudaHostAlloc(&tmp_p, sz, cudaHostAllocDefault));
            CUDA_CHK(cudaMemcpyAsync(d_buf, tmp_p, sz, cudaMemcpyHostToDevice, 0));
            CUDA_CHK(cudaDeviceSynchronize());
            double t1 = now_sec();
            CUDA_CHK(cudaFreeHost(tmp_p));
            s_alloc_h2d.push_back(t1 - t0);
        }

        Stats st1 = compute_stats(s_h2d_pin, (double)sz, 0.0);
        Stats st2 = compute_stats(s_d2h_pin, (double)sz, 0.0);
        Stats st3 = compute_stats(s_h2d_page, (double)sz, 0.0);
        Stats st4 = compute_stats(s_alloc_h2d, (double)sz, 0.0);

        fprintf(jf, "    \"pinned_h2d_%dmib\": {\"bytes\": %zu, \"mean_ms\": %.3f, \"std_ms\": %.3f, \"min_ms\": %.3f, \"max_ms\": %.3f, \"gbps\": %.2f},\n",
                pcie_sizes_mib[idx], sz, st1.mean_ms, st1.std_ms, st1.min_ms, st1.max_ms, st1.mean_gbps);
        fprintf(jf, "    \"pinned_d2h_%dmib\": {\"bytes\": %zu, \"mean_ms\": %.3f, \"std_ms\": %.3f, \"gbps\": %.2f},\n",
                pcie_sizes_mib[idx], sz, st2.mean_ms, st2.std_ms, st2.mean_gbps);
        fprintf(jf, "    \"pageable_h2d_%dmib\": {\"bytes\": %zu, \"mean_ms\": %.3f, \"std_ms\": %.3f, \"gbps\": %.2f},\n",
                pcie_sizes_mib[idx], sz, st3.mean_ms, st3.std_ms, st3.mean_gbps);
        fprintf(jf, "    \"alloc_in_loop_pinned_h2d_%dmib\": {\"bytes\": %zu, \"mean_ms\": %.3f, \"std_ms\": %.3f, \"gbps\": %.2f}%s\n",
                pcie_sizes_mib[idx], sz, st4.mean_ms, st4.std_ms, st4.mean_gbps, (idx == 0 ? "," : ""));

        printf("  PCIe %dMiB: pinned H2D=%.2f ms (%.2f GB/s), D2H=%.2f ms (%.2f GB/s), pageable=%.2f ms (%.2f GB/s), alloc+H2D=%.2f ms (%.2f GB/s)\n",
               pcie_sizes_mib[idx], st1.mean_ms, st1.mean_gbps, st2.mean_ms, st2.mean_gbps,
               st3.mean_ms, st3.mean_gbps, st4.mean_ms, st4.mean_gbps);

        CUDA_CHK(cudaFreeHost(h_pin));
        free(h_page);
        CUDA_CHK(cudaFree(d_buf));
    }
    fprintf(jf, "  },\n");

    // =========================================================================
    // PART 2: End-to-End Storage -> VRAM Pipelines (256 MiB NVMe, 128 MiB tmpfs)
    // =========================================================================
    const size_t BLOCK_1M = 1ULL * 1024 * 1024;
    const size_t NVME_BLOCKS = 256; // 256 MiB
    const size_t NVME_BYTES = BLOCK_1M * NVME_BLOCKS;
    const size_t TMPFS_BLOCKS = 128; // 128 MiB
    const size_t TMPFS_BYTES = BLOCK_1M * TMPFS_BLOCKS;

    printf("[Part 2] Creating 256 MiB NOCOW NVMe pattern file and 128 MiB tmpfs pattern file...\n");
    if (create_pattern_file(nvme_path, BLOCK_1M, NVME_BLOCKS, 1) != 0) {
        fprintf(stderr, "Failed to create %s\n", nvme_path);
        return 1;
    }
    if (create_pattern_file(tmpfs_path, BLOCK_1M, TMPFS_BLOCKS, 0) != 0) {
        fprintf(stderr, "Failed to create %s\n", tmpfs_path);
        unlink(nvme_path);
        return 1;
    }

    fprintf(jf, "  \"end_to_end_nvme_and_tmpfs_to_vram\": {\n");

    void* d_vram = nullptr;
    CUDA_CHK(cudaMalloc(&d_vram, NVME_BYTES)); // 256 MiB in VRAM

    // Tier 0: tmpfs RAM -> pinned -> cudaMemcpyAsync
    {
        void* h_pin = nullptr;
        CUDA_CHK(cudaHostAlloc(&h_pin, BLOCK_1M, cudaHostAllocDefault));
        cudaStream_t stream; CUDA_CHK(cudaStreamCreate(&stream));
        int fd = open(tmpfs_path, O_RDONLY);
        std::vector<double> secs;
        size_t corrupt = 0;
        for (int t = 0; t < 5; ++t) {
            corrupt = 0;
            double t0 = now_sec();
            for (size_t b = 0; b < TMPFS_BLOCKS; ++b) {
                ssize_t r = pread(fd, h_pin, BLOCK_1M, (off_t)(b * BLOCK_1M));
                if (r != (ssize_t)BLOCK_1M || !spot_verify_block((uint8_t*)h_pin, b, BLOCK_1M)) corrupt++;
                CUDA_CHK(cudaMemcpyAsync((char*)d_vram + b * BLOCK_1M, h_pin, BLOCK_1M, cudaMemcpyHostToDevice, stream));
            }
            CUDA_CHK(cudaStreamSynchronize(stream));
            secs.push_back(now_sec() - t0);
        }
        close(fd); CUDA_CHK(cudaStreamDestroy(stream)); CUDA_CHK(cudaFreeHost(h_pin));
        Stats st = compute_stats(secs, (double)TMPFS_BYTES, (double)TMPFS_BLOCKS);
        fprintf(jf, "    \"tier0_tmpfs_ram_pread_pinned_h2d_128mib\": {\"bytes\": %zu, \"mean_ms\": %.2f, \"std_ms\": %.2f, \"gbps\": %.3f, \"corrupt\": %zu},\n",
                TMPFS_BYTES, st.mean_ms, st.std_ms, st.mean_gbps, corrupt);
        printf("  Tier0 tmpfs RAM -> H2D 128MiB: %.2f ms (%.3f GB/s), corrupt=%zu\n", st.mean_ms, st.mean_gbps, corrupt);
    }

    // Tier A: Cold NVMe pread -> pageable -> cudaMemcpy
    {
        void* h_page = malloc(BLOCK_1M);
        std::vector<double> secs;
        size_t corrupt = 0;
        for (int t = 0; t < 5; ++t) {
            drop_cache_fd(nvme_path);
            int fd = open(nvme_path, O_RDONLY);
            corrupt = 0;
            double t0 = now_sec();
            for (size_t b = 0; b < NVME_BLOCKS; ++b) {
                ssize_t r = pread(fd, h_page, BLOCK_1M, (off_t)(b * BLOCK_1M));
                if (r != (ssize_t)BLOCK_1M || !spot_verify_block((uint8_t*)h_page, b, BLOCK_1M)) corrupt++;
                CUDA_CHK(cudaMemcpy((char*)d_vram + b * BLOCK_1M, h_page, BLOCK_1M, cudaMemcpyHostToDevice));
            }
            secs.push_back(now_sec() - t0);
            close(fd);
        }
        free(h_page);
        Stats st = compute_stats(secs, (double)NVME_BYTES, (double)NVME_BLOCKS);
        fprintf(jf, "    \"tierA_cold_nvme_pread_pageable_h2d_256mib\": {\"bytes\": %zu, \"mean_ms\": %.2f, \"std_ms\": %.2f, \"gbps\": %.3f, \"corrupt\": %zu},\n",
                NVME_BYTES, st.mean_ms, st.std_ms, st.mean_gbps, corrupt);
        printf("  TierA Cold NVMe pread->pageable->H2D 256MiB: %.2f ms (%.3f GB/s), corrupt=%zu\n", st.mean_ms, st.mean_gbps, corrupt);
    }

    // Tier B: Warm Page-Cache NVMe pread -> pinned -> cudaMemcpyAsync
    {
        void* h_pin = nullptr;
        CUDA_CHK(cudaHostAlloc(&h_pin, BLOCK_1M, cudaHostAllocDefault));
        cudaStream_t stream; CUDA_CHK(cudaStreamCreate(&stream));
        int fd = open(nvme_path, O_RDONLY);
        // Warm cache once
        for (size_t b = 0; b < NVME_BLOCKS; ++b) (void)pread(fd, h_pin, BLOCK_1M, (off_t)(b * BLOCK_1M));
        std::vector<double> secs;
        size_t corrupt = 0;
        for (int t = 0; t < 5; ++t) {
            corrupt = 0;
            double t0 = now_sec();
            for (size_t b = 0; b < NVME_BLOCKS; ++b) {
                ssize_t r = pread(fd, h_pin, BLOCK_1M, (off_t)(b * BLOCK_1M));
                if (r != (ssize_t)BLOCK_1M || !spot_verify_block((uint8_t*)h_pin, b, BLOCK_1M)) corrupt++;
                CUDA_CHK(cudaMemcpyAsync((char*)d_vram + b * BLOCK_1M, h_pin, BLOCK_1M, cudaMemcpyHostToDevice, stream));
            }
            CUDA_CHK(cudaStreamSynchronize(stream));
            secs.push_back(now_sec() - t0);
        }
        close(fd); CUDA_CHK(cudaStreamDestroy(stream)); CUDA_CHK(cudaFreeHost(h_pin));
        Stats st = compute_stats(secs, (double)NVME_BYTES, (double)NVME_BLOCKS);
        fprintf(jf, "    \"tierB_warm_cache_pread_pinned_h2d_256mib\": {\"bytes\": %zu, \"mean_ms\": %.2f, \"std_ms\": %.2f, \"gbps\": %.3f, \"corrupt\": %zu},\n",
                NVME_BYTES, st.mean_ms, st.std_ms, st.mean_gbps, corrupt);
        printf("  TierB Warm PageCache pread->pinned->H2D 256MiB: %.2f ms (%.3f GB/s), corrupt=%zu\n", st.mean_ms, st.mean_gbps, corrupt);
    }

    // Tier C: Cold NVMe O_DIRECT pread -> double-buffered pinned -> 2-stream H2D
    {
        void* h_pin[2] = {nullptr, nullptr};
        CUDA_CHK(cudaHostAlloc(&h_pin[0], BLOCK_1M, cudaHostAllocDefault));
        CUDA_CHK(cudaHostAlloc(&h_pin[1], BLOCK_1M, cudaHostAllocDefault));
        cudaStream_t strms[2];
        CUDA_CHK(cudaStreamCreate(&strms[0]));
        CUDA_CHK(cudaStreamCreate(&strms[1]));
        std::vector<double> secs;
        size_t corrupt = 0;
        for (int t = 0; t < 5; ++t) {
            int fd = open(nvme_path, O_RDONLY | O_DIRECT);
            if (fd < 0) { perror("O_DIRECT TierC"); return 1; }
            corrupt = 0;
            double t0 = now_sec();
            for (size_t b = 0; b < NVME_BLOCKS; ++b) {
                int s = (int)(b & 1);
                CUDA_CHK(cudaStreamSynchronize(strms[s]));
                ssize_t r = pread(fd, h_pin[s], BLOCK_1M, (off_t)(b * BLOCK_1M));
                if (r != (ssize_t)BLOCK_1M || !spot_verify_block((uint8_t*)h_pin[s], b, BLOCK_1M)) corrupt++;
                CUDA_CHK(cudaMemcpyAsync((char*)d_vram + b * BLOCK_1M, h_pin[s], BLOCK_1M, cudaMemcpyHostToDevice, strms[s]));
            }
            CUDA_CHK(cudaStreamSynchronize(strms[0]));
            CUDA_CHK(cudaStreamSynchronize(strms[1]));
            secs.push_back(now_sec() - t0);
            close(fd);
        }
        CUDA_CHK(cudaStreamDestroy(strms[0])); CUDA_CHK(cudaStreamDestroy(strms[1]));
        CUDA_CHK(cudaFreeHost(h_pin[0])); CUDA_CHK(cudaFreeHost(h_pin[1]));
        Stats st = compute_stats(secs, (double)NVME_BYTES, (double)NVME_BLOCKS);
        fprintf(jf, "    \"tierC_cold_nvme_odirect_pread_2xbuf_h2d_256mib\": {\"bytes\": %zu, \"mean_ms\": %.2f, \"std_ms\": %.2f, \"gbps\": %.3f, \"corrupt\": %zu},\n",
                NVME_BYTES, st.mean_ms, st.std_ms, st.mean_gbps, corrupt);
        printf("  TierC Cold NVMe O_DIRECT pread->2buf H2D 256MiB: %.2f ms (%.3f GB/s), corrupt=%zu\n", st.mean_ms, st.mean_gbps, corrupt);
    }

    // Tier D: Cold NVMe O_DIRECT io_uring (registered pinned buffers, overlapped CUDA streams)
    struct DConfig { const char* name; unsigned qd; int sqpoll; size_t block_sz; } dcfgs[] = {
        {"tierD_nvme_odirect_iouring_reg_qd8", 8, 0, BLOCK_1M},
        {"tierD_nvme_odirect_iouring_reg_qd32", 32, 0, BLOCK_1M},
        {"tierD_nvme_odirect_iouring_reg_sqpoll_qd8", 8, 1, BLOCK_1M},
        {"tierD_nvme_odirect_iouring_reg_qd32_128k", 32, 0, 128 * 1024}
    };
    for (int di = 0; di < 4; ++di) {
        unsigned qd = dcfgs[di].qd;
        size_t blk_sz = dcfgs[di].block_sz;
        size_t total_blocks = NVME_BYTES / blk_sz;
        std::vector<void*> bufs(qd, nullptr);
        std::vector<struct iovec> iov(qd);
        std::vector<cudaStream_t> strms(qd);
        for (unsigned i = 0; i < qd; ++i) {
            CUDA_CHK(cudaHostAlloc(&bufs[i], blk_sz, cudaHostAllocDefault));
            iov[i].iov_base = bufs[i];
            iov[i].iov_len = blk_sz;
            CUDA_CHK(cudaStreamCreate(&strms[i]));
        }

        struct io_uring ring;
        struct io_uring_params params{};
        int sqpoll_active = 0;
        if (dcfgs[di].sqpoll) {
            params.flags = IORING_SETUP_SQPOLL;
            params.sq_thread_idle = 2000;
        }
        int rc = io_uring_queue_init_params(qd * 2, &ring, &params);
        if (rc < 0 && dcfgs[di].sqpoll) {
            memset(&params, 0, sizeof(params));
            rc = io_uring_queue_init_params(qd * 2, &ring, &params);
        } else if (rc >= 0 && dcfgs[di].sqpoll) {
            sqpoll_active = 1;
        }
        int reg_active = (rc >= 0 && io_uring_register_buffers(&ring, iov.data(), qd) == 0) ? 1 : 0;

        std::vector<double> secs;
        size_t corrupt = 0;
        for (int t = 0; t < 5 && rc >= 0; ++t) {
            int fd = open(nvme_path, O_RDONLY | O_DIRECT);
            corrupt = 0;
            std::vector<unsigned> free_slots;
            for (unsigned i = 0; i < qd; ++i) free_slots.push_back(qd - 1 - i);
            size_t sub = 0, done = 0;

            double t0 = now_sec();
            while (done < total_blocks) {
                while (sub < total_blocks && !free_slots.empty()) {
                    unsigned slot = free_slots.back();
                    free_slots.pop_back();
                    CUDA_CHK(cudaStreamSynchronize(strms[slot]));
                    struct io_uring_sqe* sqe = io_uring_get_sqe(&ring);
                    if (!sqe) { free_slots.push_back(slot); break; }
                    if (reg_active) io_uring_prep_read_fixed(sqe, fd, bufs[slot], (unsigned)blk_sz, (off_t)(sub * blk_sz), (int)slot);
                    else            io_uring_prep_read(sqe, fd, bufs[slot], (unsigned)blk_sz, (off_t)(sub * blk_sz));
                    io_uring_sqe_set_data64(sqe, ((uint64_t)slot << 32) | (uint32_t)sub);
                    sub++;
                }
                io_uring_submit_and_wait(&ring, 1);
                struct io_uring_cqe* cqe = nullptr;
                unsigned head = 0, n = 0;
                io_uring_for_each_cqe(&ring, head, cqe) {
                    uint64_t ud = cqe->user_data;
                    unsigned slot = (unsigned)(ud >> 32);
                    size_t blk = (size_t)(ud & 0xFFFFFFFFu);
                    if (cqe->res != (int)blk_sz || (blk_sz == BLOCK_1M && !spot_verify_block((uint8_t*)bufs[slot], blk, BLOCK_1M))) {
                        corrupt++;
                    }
                    CUDA_CHK(cudaMemcpyAsync((char*)d_vram + blk * blk_sz, bufs[slot], blk_sz, cudaMemcpyHostToDevice, strms[slot]));
                    free_slots.push_back(slot);
                    n++;
                    done++;
                }
                io_uring_cq_advance(&ring, n);
            }
            for (unsigned i = 0; i < qd; ++i) CUDA_CHK(cudaStreamSynchronize(strms[i]));
            secs.push_back(now_sec() - t0);
            close(fd);
        }

        if (reg_active) io_uring_unregister_buffers(&ring);
        if (rc >= 0) io_uring_queue_exit(&ring);
        for (unsigned i = 0; i < qd; ++i) {
            CUDA_CHK(cudaStreamDestroy(strms[i]));
            CUDA_CHK(cudaFreeHost(bufs[i]));
        }

        Stats st = secs.empty() ? Stats{} : compute_stats(secs, (double)NVME_BYTES, (double)total_blocks);
        fprintf(jf, "    \"%s\": {\"bytes\": %zu, \"qd\": %u, \"sqpoll_active\": %d, \"fixed_active\": %d, \"mean_ms\": %.2f, \"std_ms\": %.2f, \"gbps\": %.3f, \"corrupt\": %zu},\n",
                dcfgs[di].name, NVME_BYTES, qd, sqpoll_active, reg_active, st.mean_ms, st.std_ms, st.mean_gbps, corrupt);
        printf("  TierD %s (sqpoll=%d, fixed=%d): %.2f ms (%.3f GB/s), corrupt=%zu\n",
               dcfgs[di].name, sqpoll_active, reg_active, st.mean_ms, st.mean_gbps, corrupt);
    }

    // Tier E: NVIDIA GPUDirect Storage (libcufile)
    {
        struct stat st_nvfs{};
        int nvidia_fs_loaded = (stat("/proc/driver/nvidia-fs/stats", &st_nvfs) == 0) ? 1 : 0;
        CUfileError_t err_open = cuFileDriverOpen();
        CUfileDrvProps_t drv_props{};
        if (err_open.err == CU_FILE_SUCCESS) cuFileDriverGetProperties(&drv_props);
        unsigned int compat_mode = (drv_props.nvfs.dcontrolflags & (1U << CU_FILE_ALLOW_COMPAT_MODE)) ? 1 : 0;
        unsigned int posix_mode = (drv_props.nvfs.dcontrolflags & (1U << CU_FILE_VANILLA_POSIX_IO_MODE)) ? 1 : 0;

        int fd = open(nvme_path, O_RDONLY | O_DIRECT);
        CUfileDescr_t cf_desc{};
        cf_desc.type = CU_FILE_HANDLE_TYPE_OPAQUE_FD;
        cf_desc.handle.fd = fd;
        CUfileHandle_t cf_handle = nullptr;
        CUfileError_t err_reg_f = cuFileHandleRegister(&cf_handle, &cf_desc);
        CUfileError_t err_reg_b = cuFileBufRegister(d_vram, NVME_BYTES, 0);

        std::vector<double> secs;
        ssize_t total_read_last = 0;
        for (int t = 0; t < 5 && err_open.err == CU_FILE_SUCCESS && err_reg_f.err == CU_FILE_SUCCESS; ++t) {
            drop_cache_fd(nvme_path);
            total_read_last = 0;
            double t0 = now_sec();
            for (size_t b = 0; b < NVME_BLOCKS; ++b) {
                ssize_t r = cuFileRead(cf_handle, d_vram, BLOCK_1M, (off_t)(b * BLOCK_1M), (off_t)(b * BLOCK_1M));
                if (r > 0) total_read_last += r;
            }
            CUDA_CHK(cudaDeviceSynchronize());
            secs.push_back(now_sec() - t0);
        }

        // Verify read data inside d_vram by copying 2 MiB sample blocks to host
        size_t cufile_corrupt = 0;
        uint8_t* verify_tmp = (uint8_t*)malloc(BLOCK_1M);
        for (size_t b : {(size_t)0, NVME_BLOCKS - 1}) {
            CUDA_CHK(cudaMemcpy(verify_tmp, (char*)d_vram + b * BLOCK_1M, BLOCK_1M, cudaMemcpyDeviceToHost));
            if (!spot_verify_block(verify_tmp, b, BLOCK_1M)) cufile_corrupt++;
        }
        free(verify_tmp);

        if (err_reg_b.err == CU_FILE_SUCCESS) cuFileBufDeregister(d_vram);
        if (err_reg_f.err == CU_FILE_SUCCESS) cuFileHandleDeregister(cf_handle);
        if (fd >= 0) close(fd);
        if (err_open.err == CU_FILE_SUCCESS) cuFileDriverClose();

        Stats st = secs.empty() ? Stats{} : compute_stats(secs, (double)NVME_BYTES, (double)NVME_BLOCKS);
        fprintf(jf, "    \"tierE_libcufile_nvme_256mib\": {\"bytes\": %zu, \"nvidia_fs_loaded\": %d, \"compat_mode_flag\": %u, \"posix_io_flag\": %u, \"dcontrolflags\": %u, \"dstatusflags\": %u, \"buf_reg_err\": %d, \"mean_ms\": %.2f, \"std_ms\": %.2f, \"gbps\": %.3f, \"sample_corrupt\": %zu}\n",
                NVME_BYTES, nvidia_fs_loaded, compat_mode, posix_mode,
                drv_props.nvfs.dcontrolflags, drv_props.nvfs.dstatusflags, (int)err_reg_b.err,
                st.mean_ms, st.std_ms, st.mean_gbps, cufile_corrupt);
        printf("  TierE libcufile 256MiB (nvidia_fs=%d, compat=%u, dctl=0x%x): %.2f ms (%.3f GB/s), sample_corrupt=%zu\n",
               nvidia_fs_loaded, compat_mode, drv_props.nvfs.dcontrolflags, st.mean_ms, st.mean_gbps, cufile_corrupt);
    }

    CUDA_CHK(cudaFree(d_vram));
    fprintf(jf, "  },\n");

    // =========================================================================
    // PART 3: 4 KiB Random Read IOPS & QD=1 Anomaly Diagnosis
    // =========================================================================
    fprintf(jf, "  \"random_4k_iops_and_qd1_diagnosis\": [\n");
    printf("[Part 3] Running 4 KiB random read sweep (Page Cache vs NVMe O_DIRECT)...\n");

    struct MediaCfg { const char* label; const char* path; int o_direct; size_t num_blks_avail; };
    MediaCfg media[] = {
        {"page_cache_tmpfs", tmpfs_path, 0, TMPFS_BYTES / 4096},
        {"nvme_o_direct",    nvme_path,  1, NVME_BYTES / 4096}
    };

    const char* modes[] = {"pread", "iouring_2syscall", "iouring_1syscall", "iouring_coop_single_issuer"};
    int qds[] = {1, 8, 32, 128};
    bool first_row = true;

    for (int m = 0; m < 2; ++m) {
        int fd = open(media[m].path, O_RDONLY | (media[m].o_direct ? O_DIRECT : 0));
        if (fd < 0) { perror("open random 4k"); continue; }

        for (int mi = 0; mi < 4; ++mi) {
            int nq = (mi == 0) ? 1 : 4;
            for (int qi = 0; qi < nq; ++qi) {
                int qd = (mi == 0) ? 1 : qds[qi];
                // Keep NVMe QD=1 fast (~0.6-1.0s/trial) and higher QDs crisp
                long ops = (m == 0) ? 100000L : ((qd == 1) ? 12000L : 40000L);
                void* buf = aligned_alloc(4096, (size_t)qd * 4096);

                // Pre-warm page cache if m==0
                if (m == 0 && mi == 0 && qi == 0) {
                    for (long i = 0; i < 4096; ++i) (void)pread(fd, buf, 4096, (off_t)(i * 4096));
                }

                std::vector<double> secs;
                for (int trial = 0; trial < 3; ++trial) {
                    unsigned seed = 42 + (unsigned)trial;
                    if (mi == 0) {
                        double t0 = now_sec();
                        for (long i = 0; i < ops; ++i) {
                            off_t off = (off_t)(rand_r(&seed) % media[m].num_blks_avail) * 4096;
                            if (pread(fd, buf, 4096, off) != 4096) { fprintf(stderr, "pread err\n"); break; }
                        }
                        secs.push_back(now_sec() - t0);
                    } else {
                        struct io_uring ring;
                        struct io_uring_params p{};
                        if (mi == 3) p.flags = IORING_SETUP_SINGLE_ISSUER | IORING_SETUP_COOP_TASKRUN;
                        if (io_uring_queue_init_params((unsigned)qd * 2, &ring, &p) < 0) {
                            fprintf(stderr, "ring init fail\n"); break;
                        }
                        struct iovec iov{buf, (size_t)qd * 4096};
                        int reg = (io_uring_register_buffers(&ring, &iov, 1) == 0);
                        long sub = 0, done = 0;
                        double t0 = now_sec();
                        while (done < ops) {
                            while ((sub - done) < qd && sub < ops) {
                                struct io_uring_sqe* sqe = io_uring_get_sqe(&ring);
                                if (!sqe) break;
                                off_t off = (off_t)(rand_r(&seed) % media[m].num_blks_avail) * 4096;
                                char* dst = (char*)buf + (sub % qd) * 4096;
                                if (reg) io_uring_prep_read_fixed(sqe, fd, dst, 4096, off, 0);
                                else     io_uring_prep_read(sqe, fd, dst, 4096, off);
                                sub++;
                            }
                            if (mi == 1) {
                                io_uring_submit(&ring);
                                struct io_uring_cqe* cqe = nullptr;
                                if (io_uring_wait_cqe(&ring, &cqe) == 0 && cqe) {
                                    unsigned h = 0, n = 0;
                                    io_uring_for_each_cqe(&ring, h, cqe) n++;
                                    io_uring_cq_advance(&ring, n);
                                    done += n;
                                }
                            } else {
                                io_uring_submit_and_wait(&ring, 1);
                                struct io_uring_cqe* cqe = nullptr;
                                unsigned h = 0, n = 0;
                                io_uring_for_each_cqe(&ring, h, cqe) n++;
                                io_uring_cq_advance(&ring, n);
                                done += n;
                            }
                        }
                        secs.push_back(now_sec() - t0);
                        if (reg) io_uring_unregister_buffers(&ring);
                        io_uring_queue_exit(&ring);
                    }
                }
                free(buf);
                Stats st = compute_stats(secs, (double)ops * 4096.0, (double)ops);
                fprintf(jf, "%s    {\"media\": \"%s\", \"mode\": \"%s\", \"qd\": %d, \"ops\": %ld, \"mean_ms\": %.2f, \"std_ms\": %.2f, \"iops\": %.0f, \"gbps\": %.3f}",
                        first_row ? "" : ",\n", media[m].label, modes[mi], qd, ops, st.mean_ms, st.std_ms, st.mean_iops, st.mean_gbps);
                first_row = false;
                printf("  %-16s %-26s QD=%-3d -> %8.0f IOPS (%.3f GB/s)\n",
                       media[m].label, modes[mi], qd, st.mean_iops, st.mean_gbps);
            }
        }
        close(fd);
    }

    fprintf(jf, "\n  ]\n}\n");
    fclose(jf);

    unlink(nvme_path);
    unlink(tmpfs_path);
    unlink("cufile.log");
    printf("[+] Forensic DMA & Storage report written to %s\n", out_json);
    return 0;
}

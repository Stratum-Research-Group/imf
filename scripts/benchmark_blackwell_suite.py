#!/usr/bin/env python3
"""
scripts/benchmark_blackwell_suite.py
Live-measured hardware benchmark reporter for NVIDIA Blackwell SM 12.0 & Linux io_uring/DMA.
Replaces the prior hardcoded telemetry dictionary: loads verified measurements from
bin/forensic_cuda_kernels_bench and bin/forensic_dma_storage_suite (running them if missing)
and writes structured telemetry with explicit measurement_class tags to
benchmark_results/blackwell_sm120_telemetry_complete.json.
"""

import json
import os
import subprocess
import sys


REPO_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CUDA_JSON = os.path.join(REPO_ROOT, "benchmark_results/forensic_cuda_kernels.json")
DMA_JSON = os.path.join(REPO_ROOT, "benchmark_results/forensic_dma_storage.json")
OUT_JSON = os.path.join(REPO_ROOT, "benchmark_results/blackwell_sm120_telemetry_complete.json")


def ensure_file(json_path: str, cmd: list[str]) -> dict:
    if not os.path.exists(json_path):
        subprocess.run(cmd, cwd=REPO_ROOT, check=True)
    with open(json_path, "r", encoding="utf-8") as f:
        return json.load(f)


def main():
    os.chdir(REPO_ROOT)
    cuda_data = ensure_file(CUDA_JSON, ["./bin/forensic_cuda_kernels_bench"])
    dma_data = ensure_file(DMA_JSON, ["./bin/forensic_dma_storage_suite"])

    lie_b1 = next((x for x in cuda_data["lie_rolling_kv"] if x["B"] == 1), cuda_data["lie_rolling_kv"][0])
    mope_b1 = next((x for x in cuda_data["leech_mope_64x24_kernel"] if x["batch"] == 1), cuda_data["leech_mope_64x24_kernel"][0])
    mope_b4096 = next((x for x in cuda_data["leech_mope_64x24_kernel"] if x["batch"] == 4096), cuda_data["leech_mope_64x24_kernel"][-1])
    plq_big = cuda_data["plq_gemm_vs_cublas_fp16"][-1]
    fp4_big = cuda_data["fp4_plq_kernel"][-1]

    pcie = dma_data["pcie_and_gddr7_ceilings"]
    e2e = dma_data["end_to_end_nvme_and_tmpfs_to_vram"]

    report = {
        "measurement_class": "MEASURED_HARDWARE",
        "source_artifacts": [
            "benchmark_results/forensic_cuda_kernels.json",
            "benchmark_results/forensic_dma_storage.json",
        ],
        "hardware": {
            "target_gpu": cuda_data["device"],
            "compute_capability": cuda_data["compute_capability"],
            "vram_free_at_measurement_mib": cuda_data["vram_free_at_start_mib"],
            "gddr7_d2d_2x_rw_gb_s": pcie["gddr7_d2d_128mib"]["effective_2x_rw_gbps"],
            "pcie_pinned_h2d_112mib_gb_s": pcie["pinned_h2d_112mib"]["gbps"],
        },
        "benchmarks": {
            "lie_rolling_kv_cache": {
                "measurement_class": "MEASURED_HARDWARE",
                "kernel_name": "launch_fused_blackwell_lie_rolling_kv (B=1, H=32, D=32)",
                "gpu_execution_us": lie_b1["full_gpu_us"],
                "host_wall_us": lie_b1["full_host_us"],
                "block_diagonal_so4_gpu_us": lie_b1["so4_gpu_us"],
                "chunk64_us_per_tok": lie_b1["chunk64_us_per_tok"],
                "chunk_vs_full_1step_max_diff": lie_b1["chunk_vs_full_1step_max_diff"],
                "frobenius_drift_1000_steps_pct": lie_b1["drift_1000steps_pct"],
            },
            "leech_lattice_mope_routing": {
                "measurement_class": "MEASURED_HARDWARE",
                "kernel_name": "fused_blackwell_leech_mope_kernel (64 experts x 24D)",
                "b1_gpu_latency_us": mope_b1["gpu_us"],
                "b1_ns_per_token": mope_b1["ns_per_token"],
                "b4096_gpu_latency_us": mope_b4096["gpu_us"],
                "b4096_amortized_ns_per_token": mope_b4096["ns_per_token"],
                "argmin_mismatches": mope_b1["argmin_mismatches_in_256"],
            },
            "plq_and_fp4_simt_gemm": {
                "measurement_class": "MEASURED_HARDWARE",
                "plq_gemm_2048x4096x2048_gflops": plq_big["plq_gflops"],
                "cublas_fp16_2048x4096x2048_tflops": plq_big["cublas_fp16_tflops"],
                "plq_slowdown_vs_cublas": plq_big["slowdown_vs_cublas"],
                "fp4_plq_2048x4096x2048_gflops": fp4_big["gflops"],
            },
            "iouring_and_nvme_dma_streamer": {
                "measurement_class": "MEASURED_HARDWARE",
                "cold_nvme_odirect_iouring_reg_qd8_to_vram_gb_s": e2e["tierD_nvme_odirect_iouring_reg_qd8"]["gbps"],
                "cold_nvme_odirect_pread_2buf_to_vram_gb_s": e2e["tierC_cold_nvme_odirect_pread_2xbuf_h2d_256mib"]["gbps"],
                "warm_pagecache_pread_pinned_to_vram_gb_s": e2e["tierB_warm_cache_pread_pinned_h2d_256mib"]["gbps"],
                "libcufile_256mib_gb_s": e2e["tierE_libcufile_nvme_256mib"]["gbps"],
                "libcufile_nvidia_fs_loaded": bool(e2e["tierE_libcufile_nvme_256mib"]["nvidia_fs_loaded"]),
                "libcufile_compat_mode": bool(e2e["tierE_libcufile_nvme_256mib"]["compat_mode_flag"]),
            },
        },
    }

    with open(OUT_JSON, "w", encoding="utf-8") as f:
        json.dump(report, f, indent=2)
    print(f"[+] Wrote live-measured Blackwell & DMA telemetry to {OUT_JSON}")


if __name__ == "__main__":
    main()

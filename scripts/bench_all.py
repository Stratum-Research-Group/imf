#!/usr/bin/env python3
"""
scripts/bench_all.py
Unified Forensic Hardware Benchmark Harness.
Orchestrates all C++/CUDA, Storage/io_uring, Triton, and Native Engine benchmarks and merges
them into benchmark_results/forensic_master_benchmark.json with explicit measurement_class tags
(MEASURED_HARDWARE, MEASURED_COMPAT_MODE, HOST_SIMULATION, ANALYTICAL_EXTRAPOLATION).

Usage:
  .venv/bin/python scripts/bench_all.py          # full rebuild/run of all 4 suites (~3 min)
  .venv/bin/python scripts/bench_all.py --fast   # reuses heavy C++/CUDA JSONs if fresh & runs Python/Triton/SO suites
"""

import argparse
import json
import os
import subprocess
import sys
import time


REPO_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def run_step(desc: str, cmd: list[str]) -> tuple[int, float, str]:
    print(f"[*] Running {desc}: {' '.join(cmd)}")
    t0 = time.perf_counter()
    res = subprocess.run(cmd, cwd=REPO_ROOT, capture_output=True, text=True)
    dt = round(time.perf_counter() - t0, 2)
    if res.returncode != 0:
        print(f"[-] FAILED ({dt}s): {desc}\n{res.stderr}\n{res.stdout[-500:]}")
    else:
        print(f"[+] PASSED ({dt}s): {desc}")
    return res.returncode, dt, res.stdout.strip()[-600:]


def main():
    ap = argparse.ArgumentParser(description="Forensic Hardware Master Benchmark Runner")
    ap.add_argument("--fast", action="store_true", help="Reuse heavy C++/NVMe JSONs if already present")
    ap.add_argument("--sweep", action="store_true", help="Run multi-shape permutation sweeps and generate Atlas")
    args = ap.parse_args()
    os.chdir(REPO_ROOT)

    dma_json = "benchmark_results/forensic_dma_storage.json"
    cu_json = "benchmark_results/forensic_cuda_kernels.json"
    so_json = "benchmark_results/forensic_csrc_so_kernels.json"
    tri_json = "benchmark_results/forensic_triton_and_engines.json"
    isa_json = "benchmark_results/cuda_kernel_integrity_report.json"

    statuses = {}

    # 1. C++ Storage / io_uring / cuFile DMA Suite
    if args.fast and os.path.exists(dma_json) and os.path.exists("bin/forensic_dma_storage_suite"):
        statuses["dma_storage_suite"] = {"rc": 0, "mode": "reused_cached"}
    else:
        rc, dt, _ = run_step("DMA & Storage Suite", ["./bin/forensic_dma_storage_suite"])
        statuses["dma_storage_suite"] = {"rc": rc, "wall_s": dt, "mode": "fresh_run"}
        if rc != 0:
            sys.exit(rc)

    # 2. C++ CUDA Headline Kernels Suite
    if args.fast and os.path.exists(cu_json) and os.path.exists("bin/forensic_cuda_kernels_bench"):
        statuses["cuda_headline_kernels"] = {"rc": 0, "mode": "reused_cached"}
    else:
        rc, dt, _ = run_step("CUDA Headline Kernels", ["./bin/forensic_cuda_kernels_bench"])
        statuses["cuda_headline_kernels"] = {"rc": rc, "wall_s": dt, "mode": "fresh_run"}
        if rc != 0:
            sys.exit(rc)

    # 3. 16 Compiled CUDA .so Kernels Suite
    rc, dt, _ = run_step("Compiled CUDA .so Suite", [sys.executable, "benchmarks/forensic_csrc_so_suite.py"])
    statuses["csrc_so_suite"] = {"rc": rc, "wall_s": dt, "mode": "fresh_run"}
    if rc != 0:
        sys.exit(rc)

    # 4. Triton 3.9, Roofline, Engines & Live Fleet Suite
    rc, dt, _ = run_step("Triton, Roofline & Engines Suite", [sys.executable, "benchmarks/forensic_triton_and_engines.py"])
    statuses["triton_and_engines"] = {"rc": rc, "wall_s": dt, "mode": "fresh_run"}
    if rc != 0:
        sys.exit(rc)

    # 5. Live-measured Blackwell suite JSON updater
    rc, dt, _ = run_step("Blackwell Telemetry Sync", [sys.executable, "scripts/benchmark_blackwell_suite.py"])
    statuses["blackwell_telemetry_sync"] = {"rc": rc, "wall_s": dt}
    if rc != 0:
        sys.exit(rc)

    # 6. Keep epoch micro-checks recorded with explicit measurement_class in benchmarks/results.json
    epoch_checks = [
        ("stokes_kernel", "benchmarks/benchmark_warp_wild_stokes_sm120.py", "MEASURED_HARDWARE"),
        ("ramified_hecke", "benchmarks/benchmark_warp_ramified_hecke_sm120.py", "MEASURED_HARDWARE"),
        ("ntt_tile_1106e18", "benchmarks/benchmark_ntt_1106_sextillion_sm120.py", "SAMPLE_MEASURED_TOTAL_EXTRAPOLATED"),
    ]
    res_legacy = {}
    for name, path, mclass in epoch_checks:
        rc, dt, sout = run_step(name, [sys.executable, path])
        res_legacy[name] = {"measurement_class": mclass, "rc": rc, "wall_s": dt, "stdout": sout}
        if rc != 0:
            sys.exit(rc)
    with open("benchmarks/results.json", "w", encoding="utf-8") as f:
        json.dump(res_legacy, f, indent=2)

    master = {
        "generated_at_utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        "fast_mode": args.fast,
        "execution_status": statuses,
        "measurement_taxonomy": {
            "MEASURED_HARDWARE": "Direct physical GPU/NVMe/CPU timing with numerical verification",
            "MEASURED_COMPAT_MODE": "Real API execution in software fallback mode (e.g. libcufile without nvidia-fs)",
            "HOST_SIMULATION": "Host-memory / tmpfs loop or Python stub without target DMA/io_uring I/O",
            "ANALYTICAL_EXTRAPOLATION": "Single-tile sample linearly extrapolated to multi-quintillion/sextillion counts",
        },
        "dma_and_storage": {
            "measurement_class": "MEASURED_HARDWARE (TierE libcufile: MEASURED_COMPAT_MODE)",
            "data": json.load(open(dma_json)),
        },
        "cuda_headline_kernels": {
            "measurement_class": "MEASURED_HARDWARE",
            "data": json.load(open(cu_json)),
        },
        "cuda_so_kernels": {
            "measurement_class": "MEASURED_HARDWARE",
            "data": json.load(open(so_json)),
        },
        "triton_roofline_and_engines": {
            "measurement_class": "MEASURED_HARDWARE",
            "data": json.load(open(tri_json)),
        },
        "isa_and_binary_audit": {
            "measurement_class": "MEASURED_HARDWARE",
            "summary": {k: v for k, v in json.load(open(isa_json)).items() if k != "kernels"} if os.path.exists(isa_json) else {},
        },
        "epoch_microchecks": res_legacy,
    }

    with open("benchmark_results/forensic_master_benchmark.json", "w", encoding="utf-8") as f:
        json.dump(master, f, indent=2)
    print("[+] Wrote benchmark_results/forensic_master_benchmark.json and benchmarks/results.json")

    if getattr(args, "sweep", False):
        print("\n=== Running Multi-Shape Permutation Sweeps & Generating Shape Atlas ===")
        subprocess.run([sys.executable, "benchmarks/sweep_cuda_so_shapes.py"], check=True)
        subprocess.run([sys.executable, "benchmarks/sweep_triton_jit_shapes.py"], check=True)
        subprocess.run([sys.executable, "scripts/generate_kernel_shape_atlas.py"], check=True)


if __name__ == "__main__":
    main()

#!/usr/bin/env python3
"""
benchmarks/test_all_cuda_kernels.py
Forensic integrity & ISA audit across ALL CUDA kernel sources in csrc/*.cu
and their compiled shared libraries (csrc/*.so and bin/lib*.so).
Checks:
- Source entry points (__global__ / extern "C" launchers)
- Corresponding compiled .so binary presence
- nm -D exported symbols
- cuobjdump --list-elf target SM architectures (e.g. sm_75 vs sm_120)
- cuobjdump --dump-sass instruction classification (Tensor Core MMA/HMMA/QMMA vs SIMT FFMA/HFMA2/IADD3)
"""

import glob
import json
import os
import re
import subprocess
from collections import Counter


CUOBJDUMP = "/opt/cuda/bin/cuobjdump" if os.path.exists("/opt/cuda/bin/cuobjdump") else "cuobjdump"


def find_so_for_cu(cu_path: str) -> str | None:
    stem = os.path.splitext(os.path.basename(cu_path))[0]
    candidates = [
        f"csrc/{stem}.so",
        f"csrc/lib{stem}.so",
        f"bin/{stem}.so",
        f"bin/lib{stem}.so",
    ]
    for c in candidates:
        if os.path.exists(c):
            return c
    return None


def inspect_binary(so_path: str) -> dict:
    info = {
        "so_path": so_path,
        "exported_symbols": [],
        "cubin_archs": [],
        "has_sm120": False,
        "has_ptx": False,
        "tensor_core_ops": 0,
        "simt_fp_ops": 0,
        "int_ops": 0,
        "sass_instructions_total": 0,
    }
    try:
        nm_res = subprocess.run(["nm", "-D", "--defined-only", so_path], capture_output=True, text=True, timeout=10)
        syms = []
        for line in nm_res.stdout.splitlines():
            parts = line.split()
            if len(parts) >= 3 and parts[1] in ("T", "W"):
                if not parts[2].startswith("_") and not parts[2].startswith("frame_dummy"):
                    syms.append(parts[2])
        info["exported_symbols"] = syms
    except Exception:
        pass

    try:
        elf_res = subprocess.run([CUOBJDUMP, "--list-elf", so_path], capture_output=True, text=True, timeout=10)
        archs = sorted(set(re.findall(r"\.(sm_\d+)\.cubin", elf_res.stdout)))
        info["cubin_archs"] = archs
        info["has_sm120"] = "sm_120" in archs
        ptx_res = subprocess.run([CUOBJDUMP, "--list-ptx", so_path], capture_output=True, text=True, timeout=10)
        info["has_ptx"] = ".ptx" in ptx_res.stdout
    except Exception:
        pass

    try:
        sass_res = subprocess.run([CUOBJDUMP, "--dump-sass", so_path], capture_output=True, text=True, timeout=15)
        tc_ops = 0
        fp_ops = 0
        i_ops = 0
        tot = 0
        for line in sass_res.stdout.splitlines():
            if "/*" in line and ";" in line:
                tot += 1
                m = re.search(r"\*/\s+(?:@\S+\s+)?([A-Z0-9_]+)", line)
                if m:
                    op = m.group(1)
                    if op.startswith(("HMMA", "MMA", "QMMA", "OMMA", "IMMA", "BMMA", "UTMMA", "UTC")):
                        tc_ops += 1
                    elif op.startswith(("FFMA", "FMUL", "FADD", "HFMA2", "HMUL2", "HADD2", "DFMA", "DMUL", "DADD")):
                        fp_ops += 1
                    elif op.startswith(("IADD", "IMAD", "LOP3", "SHF", "LEA", "ISETP")):
                        i_ops += 1
        info["tensor_core_ops"] = tc_ops
        info["simt_fp_ops"] = fp_ops
        info["int_ops"] = i_ops
        info["sass_instructions_total"] = tot
    except Exception:
        pass

    return info


def test_cuda_kernels():
    cu_files = sorted(glob.glob("csrc/*.cu"))
    print(f"Executing forensic ISA & binary audit across ALL {len(cu_files)} CUDA kernels...")

    results = []
    arch_counts = Counter()
    with_so = 0
    with_sm120 = 0
    with_tensor_core = 0
    total_entry_points = 0

    for cu in cu_files:
        fname = os.path.basename(cu)
        with open(cu, "r", encoding="utf-8", errors="ignore") as f:
            code = f.read()

        globals_found = re.findall(r"__global__\s+void\s+([A-Za-z0-9_]+)", code)
        externs_found = re.findall(r'extern\s+"C"\s+(?:int|void)\s+([A-Za-z0-9_]+)', code)
        entries = sorted(set(globals_found + externs_found))
        total_entry_points += len(entries)

        so_path = find_so_for_cu(cu)
        bin_info = inspect_binary(so_path) if so_path else None
        if bin_info:
            with_so += 1
            for a in bin_info["cubin_archs"]:
                arch_counts[a] += 1
            if bin_info["has_sm120"]:
                with_sm120 += 1
            if bin_info["tensor_core_ops"] > 0:
                with_tensor_core += 1

        results.append({
            "kernel": fname,
            "source_entries": entries,
            "warp_shuffle": ("__shfl" in code),
            "syncthreads": ("__syncthreads()" in code),
            "source_mma_intrinsics": bool(re.search(r"wmma|mma\.sync|tcgen05|cublas", code)),
            "binary": bin_info,
        })

    print(f"[+] Total CUDA .cu files:            {len(cu_files)}")
    print(f"[+] Kernels with compiled .so:       {with_so}")
    print(f"[+] Binaries containing sm_120 ELF:  {with_sm120}")
    print(f"[+] Binaries with Tensor Core SASS:  {with_tensor_core}")
    print(f"[+] ELF architectures found:         {dict(arch_counts)}")

    os.makedirs("benchmark_results", exist_ok=True)
    out_json = "benchmark_results/cuda_kernel_integrity_report.json"
    summary = {
        "total_cu_kernels": len(cu_files),
        "total_entry_points_cataloged": total_entry_points,
        "compiled_so_count": with_so,
        "sm120_cubin_count": with_sm120,
        "tensor_core_sass_count": with_tensor_core,
        "arch_distribution": dict(arch_counts),
        "kernels": results,
    }
    with open(out_json, "w", encoding="utf-8") as f:
        json.dump(summary, f, indent=2)
    print(f"[+] Saved complete un-truncated audit for {len(results)} kernels to {out_json}")


if __name__ == "__main__":
    test_cuda_kernels()

#!/usr/bin/env python3
"""
scripts/build_csrc_all.py
Reproducible build script for all CUDA (.cu -> .so) and C/C++ (.c/.cpp -> .so or ELF)
sources in csrc/ from a clean clone.

Handles:
  - Standard CUDA kernels (nvcc -O3 -arch=sm_120 --shared -Xcompiler -fPIC)
  - PyTorch CUDA C++ extensions (fused_leech24_*, fused_plq_*)
  - LibTorch C++20 executables & pybind11 bindings (imf_extension_bindings.so)
  - Rust-linked CLI (csrc/imf_cli -> imf_rs/target/release/libimf_rs.so)
  - Linux io_uring / host C++20 engines (-luring -lpthread)
"""

import argparse
import glob
import os
import shutil
import subprocess
import sys
import sysconfig
from concurrent.futures import ThreadPoolExecutor, as_completed


def find_nvcc() -> str:
    return shutil.which("nvcc") or ("/opt/cuda/bin/nvcc" if os.path.exists("/opt/cuda/bin/nvcc") else "nvcc")


def torch_flags():
    import torch
    import torch.utils.cpp_extension as cpp_ext

    incs = ["-I" + p for p in cpp_ext.include_paths() + [sysconfig.get_path("include")]]
    lib_dir = os.path.join(os.path.dirname(torch.__file__), "lib")
    return incs, lib_dir


def build_target_cmd(src: str, arch: str, nvcc: str, cxx: str, incs: list[str], lib_dir: str) -> tuple[str, list[str]]:
    ext = os.path.splitext(src)[1]
    base = os.path.splitext(src)[0]
    mod = os.path.basename(base)
    text = open(src, encoding="utf-8", errors="replace").read()

    if ext == ".cu":
        out = base + ".so"
        if "torch/extension.h" in text:
            libs = [
                "-L" + lib_dir,
                "-Xlinker",
                "-rpath," + lib_dir,
                "-ltorch",
                "-ltorch_cpu",
                "-ltorch_cuda",
                "-lc10",
                "-lc10_cuda",
                "-ltorch_python",
            ]
            cmd = [
                nvcc,
                "-O3",
                f"-arch={arch}",
                "--shared",
                "-Xcompiler",
                "-fPIC",
                f"-DTORCH_EXTENSION_NAME={mod}",
                "-DTORCH_API_INCLUDE_EXTENSION_H",
                *incs,
                src,
                "-o",
                out,
                *libs,
            ]
        else:
            cmd = [nvcc, "-O3", f"-arch={arch}", "--shared", "-Xcompiler", "-fPIC", src, "-o", out]
        return out, cmd

    is_so = "int main" not in text
    out = base + (".so" if is_so else "")

    if "imf_rs_" in text:
        rs_lib_dir = os.path.abspath("imf_rs/target/release")
        cmd = [cxx, "-O3", "-march=native", "-std=c++20", src, "-o", out, f"-L{rs_lib_dir}", f"-Wl,-rpath,{rs_lib_dir}", "-limf_rs", "-lpthread"]
        return out, cmd

    if "torch/torch.h" in text or "torch/extension.h" in text or "PYBIND11" in text:
        libs = ["-L" + lib_dir, "-Wl,-rpath," + lib_dir, "-ltorch", "-ltorch_cpu", "-lc10", "-lpthread"]
        if is_so:
            libs.append("-ltorch_python")
        flags = ["-shared", "-fPIC", "-DTORCH_API_INCLUDE_EXTENSION_H"] if is_so else []
        cmd = [cxx, "-O3", "-march=native", "-std=c++20", *flags, *incs, src, "-o", out, *libs]
        return out, cmd

    flags = ["-shared", "-fPIC"] if is_so else []
    cmd = [cxx, "-O3", "-march=native", "-std=c++20", *flags, src, "-o", out, "-luring", "-lpthread"]
    return out, cmd


def main() -> int:
    ap = argparse.ArgumentParser(description="Build all csrc/ CUDA and C/C++ targets.")
    ap.add_argument("--arch", default="sm_120", help="CUDA SM architecture (default: sm_120)")
    ap.add_argument("--jobs", type=int, default=max(1, (os.cpu_count() or 4) // 2))
    ap.add_argument("--only", choices=["all", "cuda", "cpp"], default="all")
    ap.add_argument("--skip-existing", action="store_true", help="Skip targets whose output binary already exists")
    ap.add_argument("--dry-run", action="store_true", help="Print build plan without executing compilers")
    args = ap.parse_args()

    cu_files = sorted(glob.glob("csrc/*.cu")) if args.only in ("all", "cuda") else []
    cpp_files = sorted(glob.glob("csrc/*.cpp") + glob.glob("csrc/*.c")) if args.only in ("all", "cpp") else []
    sources = cu_files + cpp_files

    nvcc = find_nvcc()
    cxx = shutil.which("g++") or "g++"
    incs, lib_dir = torch_flags()

    jobs = []
    for src in sources:
        out, cmd = build_target_cmd(src, args.arch, nvcc, cxx, incs, lib_dir)
        if args.skip_existing and os.path.exists(out):
            continue
        jobs.append((src, out, cmd))

    print(f"[*] csrc build plan: {len(jobs)}/{len(sources)} targets (arch={args.arch}, jobs={args.jobs})")
    if args.dry_run:
        for src, out, cmd in jobs[:10]:
            print(f"  {src} -> {out} ({cmd[0]})")
        if len(jobs) > 10:
            print(f"  ... ({len(jobs) - 10} more)")
        return 0

    if any("imf_rs_" in open(s, encoding="utf-8", errors="replace").read() for s, _, _ in jobs):
        if not os.path.exists("imf_rs/target/release/libimf_rs.so"):
            print("[*] Building imf_rs release library for csrc/imf_cli...")
            subprocess.run(["cargo", "build", "--release", "--manifest-path", "imf_rs/Cargo.toml"], check=True)

    ok, fail = 0, []
    with ThreadPoolExecutor(max_workers=args.jobs) as ex:
        futs = {ex.submit(subprocess.run, cmd, capture_output=True, text=True): (src, out) for src, out, cmd in jobs}
        for fut in as_completed(futs):
            src, out = futs[fut]
            res = fut.result()
            if res.returncode == 0:
                ok += 1
            else:
                fail.append((src, res.stderr.strip().splitlines()[:4]))

    print(f"[+] Built {ok}/{len(jobs)} targets successfully ({len(fail)} failed).")
    for src, err in fail:
        print(f"  [FAIL] {src}: {' | '.join(err)}")
    return 1 if fail else 0


if __name__ == "__main__":
    sys.exit(main())

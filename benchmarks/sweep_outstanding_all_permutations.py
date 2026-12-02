#!/usr/bin/env python3
"""
benchmarks/sweep_outstanding_all_permutations.py
Permutation benchmark suite for all newly compiled CUDA (.cu -> .so),
PyTorch C++/CUDA extensions, Linux io_uring (.cpp -> .so), and host CPU binaries.
Writes benchmark_results/outstanding_compiled_permutations.json.
"""

import ctypes
import glob
import importlib.util
import json
import os
import subprocess
import time
import torch


class IoUringConfig(ctypes.Structure):
    _fields_ = [
        ("ring_entries", ctypes.c_uint32),
        ("cycle_size_bytes", ctypes.c_uint32),
        ("num_cycles", ctypes.c_uint32),
        ("stream_passes", ctypes.c_uint32),
    ]


class IoUringStats(ctypes.Structure):
    _fields_ = [
        ("total_bytes_streamed", ctypes.c_uint64),
        ("cycles_processed", ctypes.c_uint32),
        ("ring_queue_depth", ctypes.c_uint32),
        ("verified", ctypes.c_uint32),
        ("engine_status", ctypes.c_uint32),
    ]


def find_exported_symbol(so_path: str, prefix: str) -> str | None:
    res = subprocess.run(["nm", "-D", "--defined-only", so_path], capture_output=True, text=True)
    for line in res.stdout.splitlines():
        parts = line.split()
        if len(parts) >= 3 and parts[1] in ("T", "W"):
            sym = parts[2]
            if sym.startswith(prefix):
                return sym
    return None


def sweep_cuda_benchmarks():
    targets = sorted(
        [
            "csrc/fused_blackwell_mope_sparse.so",
            "csrc/fused_blackwell_abelian_surface_modularity.so",
            "csrc/fused_blackwell_algebraic_cobordism.so",
            "csrc/fused_blackwell_bass_quillen.so",
            "csrc/fused_blackwell_beilinson_lichtenbaum.so",
            "csrc/fused_blackwell_beilinson_regulator.so",
            "csrc/fused_blackwell_bloch_kato_tamagawa.so",
            "csrc/fused_blackwell_bloch_suslin.so",
            "csrc/fused_blackwell_bsd_analytic_rank.so",
            "csrc/fused_blackwell_coleman_integration.so",
            "csrc/fused_blackwell_faltings_height_bound.so",
            "csrc/fused_blackwell_fontaine_mazur_rep.so",
            "csrc/fused_blackwell_fontaine_mazur_weights.so",
            "csrc/fused_blackwell_galois_deformation_ring.so",
            "csrc/fused_blackwell_gross_zagier_height.so",
            "csrc/fused_blackwell_hodge_algebraic_cycles.so",
            "csrc/fused_blackwell_khare_wintenberger_lifting.so",
            "csrc/fused_blackwell_langlands_tunnell_base_change.so",
            "csrc/fused_blackwell_mazur_torsion_bound.so",
            "csrc/fused_blackwell_milnor_witt_homotopy.so",
            "csrc/fused_blackwell_modular_symbols_manin.so",
            "csrc/fused_blackwell_motivic_adams_novikov.so",
            "csrc/fused_blackwell_motivic_bp.so",
            "csrc/fused_blackwell_motivic_goerss_hopkins.so",
            "csrc/fused_blackwell_motivic_gross_hopkins.so",
            "csrc/fused_blackwell_motivic_lubin_tate.so",
            "csrc/fused_blackwell_motivic_nilpotence.so",
            "csrc/fused_blackwell_motivic_smash_product.so",
            "csrc/fused_blackwell_motivic_tmf.so",
            "csrc/fused_blackwell_norm_residue_isomorphism.so",
            "csrc/fused_blackwell_quillen_lichtenbaum.so",
            "csrc/fused_blackwell_rost_invariant.so",
            "csrc/fused_blackwell_sato_tate_equidistribution.so",
            "csrc/fused_blackwell_serre_modularity_conductor.so",
            "csrc/fused_blackwell_standard_conjectures_cycles.so",
            "csrc/fused_blackwell_suslin_homology.so",
            "csrc/fused_blackwell_tate_etale_cycles.so",
            "csrc/fused_blackwell_taylor_wiles_patching.so",
            "csrc/fused_blackwell_voevodsky_motivic_cohomology.so",
            "csrc/fused_blackwell_weil_ii_mixed_weights.so",
        ]
    )
    sample_sizes = [64, 256, 1024, 4096, 16384, 65536, 262144, 1048576]
    results = {}

    for path in targets:
        kname = os.path.splitext(os.path.basename(path))[0]
        print(f"  --> CUDA permutation sweep: {kname}")
        sym = find_exported_symbol(path, "run_")
        direct_sym = None if sym else find_exported_symbol(path, "fused_blackwell_")
        if not sym and not direct_sym:
            results[kname] = {"status": "NO_BENCHMARK_SYMBOL", "permutations": {}}
            continue
        try:
            cdll = ctypes.CDLL(os.path.abspath(path))
            if sym:
                fn = getattr(cdll, sym)
                fn.argtypes = [ctypes.c_int]
                fn.restype = ctypes.c_int
        except Exception as e:
            results[kname] = {"status": f"LOAD_ERROR: {e}", "permutations": {}}
            continue

        perms = {}
        ok_count = 0
        min_lat_ms = float("inf")
        max_sps = 0.0
        for n in sample_sizes:
            pname = f"n_{n}"
            # Guard large host/device allocations on mope_sparse (dim=64 * float)
            if kname == "fused_blackwell_mope_sparse" and n > 262144:
                perms[pname] = {"status": "OOM_GUARDED", "reason": "Keep host+device buffers <= 256 MiB"}
                continue
            try:
                if sym:
                    t0 = time.perf_counter()
                    rc = fn(n)
                    t1 = time.perf_counter()
                else:
                    rc, t0, t1 = run_direct_cuda_wrapper(kname, cdll, direct_sym, n)
                lat_ms = (t1 - t0) * 1000.0
                sps = n / max(t1 - t0, 1e-9)
                perms[pname] = {
                    "status": "OK",
                    "rc": int(rc),
                    "latency_ms": round(lat_ms, 4),
                    "samples_per_sec": round(sps, 2),
                }
                ok_count += 1
                min_lat_ms = min(min_lat_ms, lat_ms)
                max_sps = max(max_sps, sps)
            except Exception as e:
                perms[pname] = {"status": f"ERROR: {e}"}

        results[kname] = {
            "status": "BENCHMARKED" if ok_count > 0 else "FAILED",
            "symbol": sym or direct_sym,
            "passed_permutations": ok_count,
            "total_permutations": len(sample_sizes),
            "min_latency_ms": round(min_lat_ms, 4) if ok_count > 0 else None,
            "peak_samples_per_sec": round(max_sps, 2) if ok_count > 0 else None,
            "permutations": perms,
        }
    return results


def run_direct_cuda_wrapper(kname: str, cdll, sym: str, n: int):
    import numpy as np
    fn = getattr(cdll, sym)
    fn.restype = ctypes.c_int

    def fp(arr):
        return arr.ctypes.data_as(ctypes.POINTER(ctypes.c_float))

    def ip(arr):
        return arr.ctypes.data_as(ctypes.POINTER(ctypes.c_int32))

    if kname == "fused_blackwell_coleman_integration":
        a = [np.ones(n, dtype=np.float32) * 5.0 for _ in range(5)]
        o = [np.empty(n, dtype=np.float32) for _ in range(4)]
        fn.argtypes = [ctypes.c_void_p] * 9 + [ctypes.c_int, ctypes.c_int]
        t0 = time.perf_counter()
        rc = fn(*(fp(x) for x in a + o), n, 8)
        t1 = time.perf_counter()
        return rc, t0, t1
    if kname == "fused_blackwell_fontaine_mazur_weights":
        dim_n = 4
        rep = np.ones(n * dim_n * dim_n, dtype=np.float32)
        frob = np.ones(n * dim_n * dim_n, dtype=np.float32)
        ht = np.empty(n * dim_n, dtype=np.float32)
        tr = np.empty(n, dtype=np.float32)
        flg = np.empty(n, dtype=np.float32)
        fn.argtypes = [ctypes.c_void_p] * 5 + [ctypes.c_int, ctypes.c_int, ctypes.c_float]
        t0 = time.perf_counter()
        rc = fn(fp(rep), fp(frob), fp(ht), fp(tr), fp(flg), n, dim_n, 5.0)
        t1 = time.perf_counter()
        return rc, t0, t1
    if kname == "fused_blackwell_galois_deformation_ring":
        dt, do = 4, 4
        tb = np.ones(n * dt * 16, dtype=np.float32) * 0.1
        oc = np.ones(n * do * dt, dtype=np.float32) * 0.05
        dm = np.empty(n * 16, dtype=np.float32)
        en = np.empty(n, dtype=np.float32)
        fn.argtypes = [ctypes.c_void_p] * 4 + [ctypes.c_int, ctypes.c_int, ctypes.c_int, ctypes.c_float]
        t0 = time.perf_counter()
        rc = fn(fp(tb), fp(oc), fp(dm), fp(en), n, dt, do, 0.1)
        t1 = time.perf_counter()
        return rc, t0, t1
    if kname == "fused_blackwell_gross_zagier_height":
        a = [np.ones(n, dtype=np.float32) * 2.0 for _ in range(4)]
        o = [np.empty(n, dtype=np.float32) for _ in range(3)]
        fn.argtypes = [ctypes.c_void_p] * 7 + [ctypes.c_int]
        t0 = time.perf_counter()
        rc = fn(*(fp(x) for x in a + o), n)
        t1 = time.perf_counter()
        return rc, t0, t1
    if kname == "fused_blackwell_khare_wintenberger_lifting":
        a = [np.ones(n, dtype=np.float32) * 3.0 for _ in range(4)]
        sl = np.empty(n * 2, dtype=np.float32)
        o1 = np.empty(n, dtype=np.float32)
        o2 = np.empty(n, dtype=np.float32)
        fn.argtypes = [ctypes.c_void_p] * 7 + [ctypes.c_int]
        t0 = time.perf_counter()
        rc = fn(*(fp(x) for x in a + [sl, o1, o2]), n)
        t1 = time.perf_counter()
        return rc, t0, t1
    if kname == "fused_blackwell_langlands_tunnell_base_change":
        np_p = 4
        bt = np.ones(n * np_p, dtype=np.float32)
        iner = np.ones(n * np_p, dtype=np.float32)
        bc = np.ones(n, dtype=np.float32) * 11.0
        rd = np.ones(n, dtype=np.float32) * 3.0
        po = np.ones(n, dtype=np.float32) * 6.0
        lt = np.empty(n * np_p, dtype=np.float32)
        lc = np.empty(n, dtype=np.float32)
        sf = np.empty(n, dtype=np.float32)
        fn.argtypes = [ctypes.c_void_p] * 8 + [ctypes.c_int, ctypes.c_int, ctypes.c_int]
        t0 = time.perf_counter()
        rc = fn(fp(bt), fp(iner), fp(bc), fp(rd), fp(po), fp(lt), fp(lc), fp(sf), n, np_p, 3)
        t1 = time.perf_counter()
        return rc, t0, t1
    if kname == "fused_blackwell_modular_symbols_manin":
        p = np.ones(n, dtype=np.int32) * 3
        q = np.ones(n, dtype=np.int32) * 7
        lvl = np.ones(n, dtype=np.int32) * 11
        o = [np.empty(n, dtype=np.float32) for _ in range(4)]
        fn.argtypes = [ctypes.c_void_p] * 7 + [ctypes.c_int]
        t0 = time.perf_counter()
        rc = fn(ip(p), ip(q), ip(lvl), *(fp(x) for x in o), n)
        t1 = time.perf_counter()
        return rc, t0, t1
    if kname == "fused_blackwell_serre_modularity_conductor":
        npr = 4
        cm = np.ones(n * 4, dtype=np.float32)
        cp = np.ones(n * npr, dtype=np.float32) * 3.0
        ce = np.ones(n * npr, dtype=np.float32)
        o = [np.empty(n, dtype=np.float32) for _ in range(3)]
        fn.argtypes = [ctypes.c_void_p] * 6 + [ctypes.c_int, ctypes.c_int, ctypes.c_float]
        t0 = time.perf_counter()
        rc = fn(fp(cm), fp(cp), fp(ce), *(fp(x) for x in o), n, npr, 5.0)
        t1 = time.perf_counter()
        return rc, t0, t1
    if kname == "fused_blackwell_taylor_wiles_patching":
        npr = 4
        pc = np.ones(n * npr, dtype=np.float32) * 13.0
        ft = np.ones(n * npr, dtype=np.float32) * 2.0
        tp = np.ones(n, dtype=np.float32) * 5.0
        tpr = np.ones(n, dtype=np.float32) * 5.0
        o = [np.empty(n, dtype=np.float32) for _ in range(3)]
        fn.argtypes = [ctypes.c_void_p] * 7 + [ctypes.c_int, ctypes.c_int, ctypes.c_int]
        t0 = time.perf_counter()
        rc = fn(fp(pc), fp(ft), fp(tp), fp(tpr), *(fp(x) for x in o), n, npr, 2)
        t1 = time.perf_counter()
        return rc, t0, t1
    raise ValueError(f"No wrapper for {kname}")


def sweep_torch_extensions():
    mods = ["fused_leech24_dequant", "fused_leech24_gemv", "fused_plq_dequant", "fused_plq_gemv"]
    shapes = [(64, 64), (256, 64), (1024, 128), (4096, 128), (4096, 256)]
    results = {}
    for mod in mods:
        so_path = os.path.abspath(f"csrc/{mod}.so")
        print(f"  --> Torch CUDA extension sweep: {mod}")
        try:
            spec = importlib.util.spec_from_file_location(mod, so_path)
            m = importlib.util.module_from_spec(spec)
            spec.loader.exec_module(m)
            perms = {}
            min_lat_ms = float("inf")
            for M, nv in shapes:
                sname = f"m{M}_nv{nv}"
                if mod == "fused_leech24_dequant":
                    idx = torch.randint(0, 256, (M * nv,), device="cuda", dtype=torch.int16)
                    sc = torch.ones((M * nv,), device="cuda", dtype=torch.float16)
                    cb = torch.randn((256, 24), device="cuda", dtype=torch.float32)
                    fn = lambda: m.fused_leech24_dequantize(idx, sc, cb)
                elif mod == "fused_leech24_gemv":
                    idx = torch.randint(0, 256, (M, nv), device="cuda", dtype=torch.int16)
                    sc = torch.ones((M, nv), device="cuda", dtype=torch.float16)
                    cb = torch.randn((256, 24), device="cuda", dtype=torch.float32)
                    vx = torch.randn((nv * 24,), device="cuda", dtype=torch.float16)
                    fn = lambda: m.fused_leech24_gemv(idx, sc, cb, vx)
                elif mod == "fused_plq_dequant":
                    idx = torch.randint(0, 256, (M * nv,), device="cuda", dtype=torch.uint8)
                    sc = torch.ones((M * nv,), device="cuda", dtype=torch.float16)
                    cb = torch.randn((256, 8), device="cuda", dtype=torch.float32)
                    fn = lambda: m.fused_plq_e8_dequantize(idx, sc, cb)
                else:
                    idx = torch.randint(0, 256, (M, nv), device="cuda", dtype=torch.uint8)
                    sc = torch.ones((M, nv), device="cuda", dtype=torch.float16)
                    cb = torch.randn((256, 8), device="cuda", dtype=torch.float32)
                    vx = torch.randn((nv * 8,), device="cuda", dtype=torch.float16)
                    fn = lambda: m.fused_plq_gemv(idx, sc, cb, vx)
                fn()
                torch.cuda.synchronize()
                s_ev = torch.cuda.Event(enable_timing=True)
                e_ev = torch.cuda.Event(enable_timing=True)
                s_ev.record()
                for _ in range(10):
                    fn()
                e_ev.record()
                torch.cuda.synchronize()
                lat = s_ev.elapsed_time(e_ev) / 10.0
                min_lat_ms = min(min_lat_ms, lat)
                perms[sname] = {"status": "OK", "latency_ms": round(lat, 4)}
            results[mod] = {
                "status": "BENCHMARKED",
                "passed_permutations": len(shapes),
                "total_permutations": len(shapes),
                "min_latency_ms": round(min_lat_ms, 4),
                "permutations": perms,
            }
        except Exception as e:
            results[mod] = {"status": f"ERROR: {e}"}
    return results


def sweep_iouring_engines():
    so_files = sorted(glob.glob("csrc/fused_iouring_*.so"))
    configs = [
        ("q16_4k", 16, 4096, 16, 4),
        ("q64_4k", 64, 4096, 16, 4),
        ("q256_4k", 256, 4096, 16, 4),
        ("q16_64k", 16, 65536, 16, 4),
        ("q64_64k", 64, 65536, 16, 4),
        ("q256_64k", 256, 65536, 16, 4),
    ]
    results = {}
    for path in so_files:
        ename = os.path.splitext(os.path.basename(path))[0]
        sym = find_exported_symbol(path, "run_")
        if not sym:
            results[ename] = {"status": "NO_RUN_SYMBOL"}
            continue
        try:
            cdll = ctypes.CDLL(os.path.abspath(path))
            fn = getattr(cdll, sym)
            fn.argtypes = [ctypes.POINTER(IoUringConfig), ctypes.POINTER(IoUringStats)]
            fn.restype = ctypes.c_int
        except Exception as e:
            results[ename] = {"status": f"LOAD_ERROR: {e}"}
            continue

        perms = {}
        ok_count = 0
        min_lat_ms = float("inf")
        max_gbps = 0.0
        for cname, ring_e, cyc_b, n_cyc, passes in configs:
            cfg = IoUringConfig(ring_e, cyc_b, n_cyc, passes)
            st = IoUringStats()
            try:
                t0 = time.perf_counter()
                rc = fn(ctypes.byref(cfg), ctypes.byref(st))
                t1 = time.perf_counter()
                dt = max(t1 - t0, 1e-9)
                lat_ms = dt * 1000.0
                bytes_moved = int(st.total_bytes_streamed) if st.total_bytes_streamed > 0 else (cyc_b * n_cyc * passes)
                gbps = (bytes_moved / 1e9) / dt
                perms[cname] = {
                    "status": "OK" if rc == 0 else f"RC_{rc}",
                    "rc": int(rc),
                    "latency_ms": round(lat_ms, 4),
                    "bytes_streamed": int(st.total_bytes_streamed),
                    "throughput_gb_s": round(gbps, 3),
                }
                if rc == 0:
                    ok_count += 1
                    min_lat_ms = min(min_lat_ms, lat_ms)
                    max_gbps = max(max_gbps, gbps)
            except Exception as e:
                perms[cname] = {"status": f"ERROR: {e}"}

        results[ename] = {
            "status": "BENCHMARKED" if ok_count > 0 else "NONZERO_RC",
            "symbol": sym,
            "passed_permutations": ok_count,
            "total_permutations": len(configs),
            "min_latency_ms": round(min_lat_ms, 4) if ok_count > 0 else None,
            "peak_throughput_gb_s": round(max_gbps, 3) if ok_count > 0 else None,
            "permutations": perms,
        }
    return results


def run_host_cpp_benchmarks():
    out = {}
    for exe in ["csrc/benchmark_leech24_kernel", "csrc/benchmark_subbit_kernel"]:
        if os.path.exists(exe):
            r = subprocess.run([f"./{exe}"], capture_output=True, text=True, timeout=60)
            out[os.path.basename(exe)] = {
                "rc": r.returncode,
                "stdout": r.stdout.strip(),
            }
    return out


def main():
    print("[*] Running Outstanding Compiled Permutation Benchmark Suite...")
    report = {
        "device": torch.cuda.get_device_name(0) if torch.cuda.is_available() else "CPU",
        "cuda_motivic_and_sparse": sweep_cuda_benchmarks(),
        "torch_cuda_extensions": sweep_torch_extensions(),
        "iouring_engines": sweep_iouring_engines(),
        "host_cpp_benchmarks": run_host_cpp_benchmarks(),
    }
    os.makedirs("benchmark_results", exist_ok=True)
    out_path = "benchmark_results/outstanding_compiled_permutations.json"
    with open(out_path, "w") as f:
        json.dump(report, f, indent=2)
    print(f"[+] Report written to {out_path}")


if __name__ == "__main__":
    main()

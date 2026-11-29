#!/usr/bin/env python3
"""
benchmarks/forensic_triton_and_engines.py
Comprehensive Forensic Benchmark & Audit Suite for:
A. Physical RTX 5060 Ti SM 12.0 Roofline Baselines (L2-resident vs GDDR7 DRAM bandwidth, FP32/TF32/FP16/BF16/FP8/INT8 TFLOPS)
B. Representative Triton 3.9 JIT Kernels across all 195 @triton.jit modules (triton.testing.do_bench quantiles + PyTorch diff)
C. Native C++, LibTorch, Rust engines, .imf checkpoints (metadata audit), and Live HTTP Server (127.0.0.1:8092)
D. Complete programmatic inventory of csrc/*.cu, csrc/*.cpp, imf/kernels/*.py, benchmarks/*.py, and rtl/
"""

import ctypes
import glob
import importlib
import json
import os
import re
import statistics
import subprocess
import sys
import time
import urllib.request
from collections import Counter

import torch
import triton

# Ensure repo root is on sys.path
REPO_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if REPO_ROOT not in sys.path:
    sys.path.insert(0, REPO_ROOT)


def bench_events(fn, warmup=20, repeats=5, iters=50):
    for _ in range(warmup):
        fn()
    torch.cuda.synchronize()
    e0 = torch.cuda.Event(enable_timing=True)
    e1 = torch.cuda.Event(enable_timing=True)
    vals = []
    for _ in range(repeats):
        e0.record()
        for _ in range(iters):
            fn()
        e1.record()
        torch.cuda.synchronize()
        vals.append((e0.elapsed_time(e1) * 1000.0) / iters)
    return {
        "mean_us": round(statistics.mean(vals), 2),
        "std_us": round(statistics.stdev(vals), 2),
        "min_us": round(min(vals), 2),
    }


def section_a_roofline():
    print("\n[Section A] Measuring RTX 5060 Ti SM 12.0 Physical Roofline Baselines...")
    out = {"bandwidth": [], "gemm": []}

    # 1. STREAM-like copy: c = a + b (reads 2, writes 1 -> 3 * bytes total)
    # Compare 4 MiB (L2-cache resident!) vs 128 MiB (GDDR7 DRAM resident!)
    for mb in [4, 128]:
        n_elem = (mb * 1024 * 1024) // 4
        a = torch.ones(n_elem, device="cuda", dtype=torch.float32)
        b = torch.ones(n_elem, device="cuda", dtype=torch.float32)
        c = torch.empty_like(a)
        total_bytes = n_elem * 4 * 3  # 2 reads + 1 write
        p50, p20, p80 = triton.testing.do_bench(lambda: torch.add(a, b, out=c), quantiles=[0.5, 0.2, 0.8])
        gbps = total_bytes / (p50 * 1e6)  # ms -> GB/s
        entry = {
            "buffer_mib": mb,
            "total_rw_mib": round(total_bytes / (1024 * 1024), 2),
            "p50_ms": round(p50, 4),
            "p20_ms": round(p20, 4),
            "p80_ms": round(p80, 4),
            "bandwidth_gbps": round(gbps, 2),
            "residency": "L2_cache_resident" if mb <= 16 else "GDDR7_DRAM_resident",
        }
        out["bandwidth"].append(entry)
        print(f"  STREAM add {mb:3d} MiB ({entry['residency']}): p50={p50:.4f} ms -> {gbps:.2f} GB/s")
        del a, b, c
        torch.cuda.empty_cache()

    # 2. GEMM TFLOPS at 2048^3 and 4096^3
    for N in [2048, 4096]:
        ops = 2.0 * N * N * N

        # FP32 IEEE (TF32 disabled)
        torch.backends.cuda.matmul.allow_tf32 = False
        A = torch.randn(N, N, device="cuda", dtype=torch.float32)
        B = torch.randn(N, N, device="cuda", dtype=torch.float32)
        iters = 30 if N == 2048 else 8
        st = bench_events(lambda: torch.matmul(A, B), warmup=5, repeats=5, iters=iters)
        tf_fp32 = ops / (st["mean_us"] * 1e6)
        out["gemm"].append({"dtype": "FP32_SIMT", "shape": f"{N}x{N}x{N}", "mean_us": st["mean_us"], "tflops_or_tops": round(tf_fp32, 2)})
        print(f"  GEMM {N}^3 FP32_SIMT : {st['mean_us']:8.1f} us -> {tf_fp32:6.2f} TFLOPS")

        # TF32 Tensor Core
        torch.backends.cuda.matmul.allow_tf32 = True
        st = bench_events(lambda: torch.matmul(A, B), warmup=5, repeats=5, iters=iters * 2)
        tf_tf32 = ops / (st["mean_us"] * 1e6)
        out["gemm"].append({"dtype": "TF32_TC", "shape": f"{N}x{N}x{N}", "mean_us": st["mean_us"], "tflops_or_tops": round(tf_tf32, 2)})
        print(f"  GEMM {N}^3 TF32_TC   : {st['mean_us']:8.1f} us -> {tf_tf32:6.2f} TFLOPS")
        del A, B
        torch.cuda.empty_cache()

        # FP16 & BF16 Tensor Core
        for name, dt in [("FP16_TC", torch.float16), ("BF16_TC", torch.bfloat16)]:
            A = torch.randn(N, N, device="cuda", dtype=dt)
            B = torch.randn(N, N, device="cuda", dtype=dt)
            st = bench_events(lambda: torch.matmul(A, B), warmup=10, repeats=5, iters=50)
            tf = ops / (st["mean_us"] * 1e6)
            out["gemm"].append({"dtype": name, "shape": f"{N}x{N}x{N}", "mean_us": st["mean_us"], "tflops_or_tops": round(tf, 2)})
            print(f"  GEMM {N}^3 {name:9s} : {st['mean_us']:8.1f} us -> {tf:6.2f} TFLOPS")
            del A, B
            torch.cuda.empty_cache()

        # FP8 e4m3fn scaled_mm
        try:
            A8 = torch.randn(N, N, device="cuda", dtype=torch.float16).to(torch.float8_e4m3fn)
            B8 = torch.randn(N, N, device="cuda", dtype=torch.float16).to(torch.float8_e4m3fn).t()
            sa = torch.tensor(1.0, device="cuda", dtype=torch.float32)
            sb = torch.tensor(1.0, device="cuda", dtype=torch.float32)
            st = bench_events(lambda: torch._scaled_mm(A8, B8, scale_a=sa, scale_b=sb, out_dtype=torch.bfloat16), warmup=10, repeats=5, iters=50)
            tf8 = ops / (st["mean_us"] * 1e6)
            out["gemm"].append({"dtype": "FP8_E4M3_TC", "shape": f"{N}x{N}x{N}", "mean_us": st["mean_us"], "tflops_or_tops": round(tf8, 2)})
            print(f"  GEMM {N}^3 FP8_E4M3  : {st['mean_us']:8.1f} us -> {tf8:6.2f} TFLOPS")
            del A8, B8, sa, sb
        except Exception as e:
            out["gemm"].append({"dtype": "FP8_E4M3_TC", "shape": f"{N}x{N}x{N}", "error": str(e)[:120]})
            print(f"  GEMM {N}^3 FP8_E4M3 err: {e}")
        torch.cuda.empty_cache()

        # INT8 _int_mm
        try:
            Ai = torch.randint(-64, 64, (N, N), device="cuda", dtype=torch.int8)
            Bi = torch.randint(-64, 64, (N, N), device="cuda", dtype=torch.int8).t()
            st = bench_events(lambda: torch._int_mm(Ai, Bi), warmup=10, repeats=5, iters=50)
            tops8 = ops / (st["mean_us"] * 1e6)
            out["gemm"].append({"dtype": "INT8_TC", "shape": f"{N}x{N}x{N}", "mean_us": st["mean_us"], "tflops_or_tops": round(tops8, 2)})
            print(f"  GEMM {N}^3 INT8_TC   : {st['mean_us']:8.1f} us -> {tops8:6.2f} TOPS")
            del Ai, Bi
        except Exception as e:
            out["gemm"].append({"dtype": "INT8_TC", "shape": f"{N}x{N}x{N}", "error": str(e)[:120]})
        torch.cuda.empty_cache()

    return out


def bench_triton_case(name, shape_str, fn_tri, fn_ref=None, bytes_rw=None):
    p50_tri, p20, p80 = triton.testing.do_bench(fn_tri, quantiles=[0.5, 0.2, 0.8])
    p50_ref = None
    speedup = None
    max_diff = None
    out_t = fn_tri()
    if fn_ref is not None:
        out_r = fn_ref()
        p50_ref, _, _ = triton.testing.do_bench(fn_ref, quantiles=[0.5, 0.2, 0.8])
        speedup = round(p50_ref / p50_tri, 3) if p50_tri > 0 else None
        if isinstance(out_t, tuple):
            diffs = [(a.float() - b.float()).abs().max().item() for a, b in zip(out_t, out_r) if torch.is_tensor(a)]
            max_diff = round(max(diffs), 6) if diffs else None
        elif torch.is_tensor(out_t):
            max_diff = round((out_t.float() - out_r.float()).abs().max().item(), 6)
    gbps = round(bytes_rw / (p50_tri * 1e6), 2) if (bytes_rw and p50_tri > 0) else None
    entry = {
        "name": name,
        "shape": shape_str,
        "triton_p50_us": round(p50_tri * 1000.0, 2),
        "triton_p20_us": round(p20 * 1000.0, 2),
        "triton_p80_us": round(p80 * 1000.0, 2),
        "pytorch_p50_us": round(p50_ref * 1000.0, 2) if p50_ref is not None else None,
        "speedup_vs_pytorch": speedup,
        "gbps": gbps,
        "max_abs_diff": max_diff,
    }
    print(f"  {name:34s} {shape_str:20s} tri={entry['triton_p50_us']:8.2f}us  ref={str(entry['pytorch_p50_us']):>8s}us  sp={str(speedup):>6s}x  gbps={str(gbps):>6s}  diff={max_diff}")
    return entry


def section_b_triton():
    print("\n[Section B] Benchmarking Representative Triton 3.9 JIT Kernels...")
    torch.manual_seed(42)
    results = []

    # 1. SAVG scan
    try:
        from triton_savg_kernel import SAVGScanFunction, pytorch_reference_savg_scan
        B, T, D = 8, 64, 32
        U = torch.randn(B, T, D, device="cuda") * 0.2
        V = torch.randn(B, T, D, device="cuda") * 0.2
        Q = torch.randn(B, T, D, device="cuda") * 0.2
        mod = torch.ones(B, T, device="cuda")
        results.append(bench_triton_case(
            "triton_savg_scan", f"B={B},T={T},D={D}",
            lambda: SAVGScanFunction.apply(U, V, Q, mod, 0.999, 0.990, True),
            lambda: pytorch_reference_savg_scan(U, V, Q, mod, 0.999, 0.990),
            bytes_rw=U.numel() * 4 * 5,
        ))
        del U, V, Q, mod
    except Exception as e:
        results.append({"name": "triton_savg_scan", "error": str(e)})
    torch.cuda.empty_cache()

    # 2. E8 quantizer
    try:
        from benchmarks.triton_e8_quantizer import e8_quantize_torch
        N = 1_048_576
        x = torch.randn(N, 8, device="cuda", dtype=torch.float32)
        results.append(bench_triton_case("triton_e8_quantizer", f"N={N}x8", lambda: e8_quantize_torch(x), bytes_rw=N*8*4*2))
        del x
    except Exception as e:
        results.append({"name": "triton_e8_quantizer", "error": str(e)})
    torch.cuda.empty_cache()

    # 3. Polytope lattice quant
    try:
        from imf.kernels.triton_fused_polytope_lattice_quant import fused_polytope_lattice_quant
        B, K = 256, 64
        x = torch.randn(B, K, 8, device="cuda", dtype=torch.float32)
        roots = torch.nn.functional.normalize(torch.randn(240, 8, device="cuda"), dim=-1)
        results.append(bench_triton_case("triton_polytope_lattice_quant", f"B={B},K={K},240roots", lambda: fused_polytope_lattice_quant(x, roots), bytes_rw=x.numel()*4 + B*K*5))
        del x, roots
    except Exception as e:
        results.append({"name": "triton_polytope_lattice_quant", "error": str(e)})
    torch.cuda.empty_cache()

    # 4. Polytope dequant
    try:
        from imf.kernels.triton_fused_polytope_dequant import triton_fused_polytope_dequant
        NB = 2_000_000
        cb = torch.randn(240, 8, device="cuda", dtype=torch.float16)
        idx = torch.randint(0, 240, (NB,), device="cuda", dtype=torch.int32)
        sc = torch.rand(NB, device="cuda", dtype=torch.float16) * 0.1 + 0.01
        of = torch.randn(NB, device="cuda", dtype=torch.float16) * 0.01
        results.append(bench_triton_case(
            "triton_polytope_dequant", f"2M_x_8_fp16",
            lambda: triton_fused_polytope_dequant(idx, sc, of, cb),
            lambda: cb[idx] * sc.unsqueeze(-1) + of.unsqueeze(-1),
            bytes_rw=NB*4 + NB*4 + NB*8*2,
        ))
        del cb, idx, sc, of
    except Exception as e:
        results.append({"name": "triton_polytope_dequant", "error": str(e)})
    torch.cuda.empty_cache()

    # 5. Cosine attention
    try:
        from imf.kernels.triton_fused_polytope_cosine_attn import triton_fused_cosine_attention
        B, H, S, D = 2, 8, 512, 64
        q = torch.randn(B, H, S, D, device="cuda", dtype=torch.float16)
        k = torch.randn(B, H, S, D, device="cuda", dtype=torch.float16)
        v = torch.randn(B, H, S, D, device="cuda", dtype=torch.float16)
        mask = torch.triu(torch.full((S, S), float("-inf"), device="cuda"), diagonal=1)
        def ref_cos():
            qn = torch.nn.functional.normalize(q.float(), p=2, dim=-1)
            kn = torch.nn.functional.normalize(k.float(), p=2, dim=-1)
            w = torch.softmax(torch.matmul(qn, kn.transpose(-1, -2)) / 0.25 + mask, dim=-1)
            return torch.matmul(w, v.float()).half()
        results.append(bench_triton_case("triton_polytope_cosine_attn", f"B={B},H={H},S={S},D={D}", lambda: triton_fused_cosine_attention(q, k, v, 0.25), ref_cos))
        del q, k, v, mask
    except Exception as e:
        results.append({"name": "triton_polytope_cosine_attn", "error": str(e)})
    torch.cuda.empty_cache()

    # 6. Poincare attention
    try:
        from imf.kernels.triton_fused_poincare_attention import triton_poincare_attention
        B, Nq, D = 16, 128, 128
        Q = torch.nn.functional.normalize(torch.randn(B, Nq, D, device="cuda", dtype=torch.float16), dim=-1) * 0.8
        K = torch.nn.functional.normalize(torch.randn(B, Nq, D, device="cuda", dtype=torch.float16), dim=-1) * 0.8
        V = torch.nn.functional.normalize(torch.randn(B, Nq, D, device="cuda", dtype=torch.float16), dim=-1) * 0.8
        results.append(bench_triton_case("triton_poincare_attention", f"B={B},N={Nq},D={D}", lambda: triton_poincare_attention(Q, K, V)))
        del Q, K, V
    except Exception as e:
        results.append({"name": "triton_poincare_attention", "error": str(e)})
    torch.cuda.empty_cache()

    # 7. Poincare RMSNorm
    try:
        from imf.kernels.triton_fused_poincare_rmsnorm import triton_fused_poincare_rmsnorm, poincare_rmsnorm_torch
        B, D = 8192, 1024
        x = torch.randn(B, D, device="cuda", dtype=torch.float32) * 0.1
        g = torch.ones(D, device="cuda", dtype=torch.float32)
        results.append(bench_triton_case(
            "triton_poincare_rmsnorm", f"B={B},D={D},fp32",
            lambda: triton_fused_poincare_rmsnorm(x, g),
            lambda: poincare_rmsnorm_torch(x, g),
            bytes_rw=B * D * 4 * 2,
        ))
        del x, g
    except Exception as e:
        results.append({"name": "triton_poincare_rmsnorm", "error": str(e)})
    torch.cuda.empty_cache()

    # 8. Poincare SwiGLU
    try:
        from imf.kernels.triton_fused_poincare_swiglu import triton_fused_poincare_swiglu, poincare_swiglu_torch
        B, D = 8192, 1024
        x = torch.randn(B, D, device="cuda", dtype=torch.float32) * 0.1
        g = torch.ones(D, device="cuda", dtype=torch.float32)
        b_t = torch.zeros(D, device="cuda", dtype=torch.float32)
        results.append(bench_triton_case(
            "triton_poincare_swiglu", f"B={B},D={D},fp32",
            lambda: triton_fused_poincare_swiglu(x, g, b_t),
            lambda: poincare_swiglu_torch(x, g, b_t),
            bytes_rw=B * D * 4 * 2,
        ))
        del x, g, b_t
    except Exception as e:
        results.append({"name": "triton_poincare_swiglu", "error": str(e)})
    torch.cuda.empty_cache()

    # 9. Poincare GQA RoPE v2
    try:
        from imf.kernels.triton_fused_poincare_rope_rotary_embedding_v2 import poincare_gqa_rope_triton, poincare_gqa_rope_pytorch
        B, Hq, Hkv, D = 64, 32, 8, 64
        Q = torch.randn(B, Hq, D, device="cuda", dtype=torch.float32) * 0.1
        K = torch.randn(B, Hkv, D, device="cuda", dtype=torch.float32) * 0.1
        results.append(bench_triton_case(
            "triton_poincare_gqa_rope_v2", f"B={B},Hq={Hq},D={D}",
            lambda: poincare_gqa_rope_triton(Q, K, 255),
            lambda: poincare_gqa_rope_pytorch(Q, K, 255),
            bytes_rw=(Q.numel() + K.numel()) * 4 * 2,
        ))
        del Q, K
    except Exception as e:
        results.append({"name": "triton_poincare_gqa_rope_v2", "error": str(e)})
    torch.cuda.empty_cache()

    # 10. Poincare SSM
    try:
        from imf.kernels.triton_fused_poincare_ssm_linear_state_space import poincare_ssm_triton, poincare_ssm_pytorch
        B, M, D, NS = 8, 512, 64, 16
        X = (torch.randn(B, M, D, device="cuda") * 0.05).half()
        A = torch.randn(D, NS, device="cuda") * 0.1
        Bm = (torch.randn(D, NS, device="cuda") * 0.1).half()
        Cm = (torch.randn(D, NS, device="cuda") * 0.1).half()
        Dr = torch.randn(D, device="cuda") * 0.1
        results.append(bench_triton_case(
            "triton_poincare_ssm", f"B={B},S={M},D={D}",
            lambda: poincare_ssm_triton(X, A, Bm, Cm, Dr, 1.0),
            lambda: poincare_ssm_pytorch(X, A, Bm, Cm, Dr, 1.0),
            bytes_rw=X.numel() * 2 * 2,
        ))
        del X, A, Bm, Cm, Dr
    except Exception as e:
        results.append({"name": "triton_poincare_ssm", "error": str(e)})
    torch.cuda.empty_cache()

    # 11. Soliton forward + backward
    try:
        from imf.kernels.triton_fused_soliton_backward import fused_soliton_rmsnorm
        B, D = 4096, 1024
        x = torch.randn(B, D, device="cuda", dtype=torch.float32, requires_grad=True)
        g = torch.ones(D, device="cuda", dtype=torch.float32)
        sc = torch.ones(D, device="cuda", dtype=torch.float32) * 0.1
        def fwd_bwd():
            if x.grad is not None:
                x.grad = None
            y = fused_soliton_rmsnorm(x, g, sc)
            y.sum().backward()
            return y
        def ref_fwd_bwd():
            if x.grad is not None:
                x.grad = None
            inv = torch.rsqrt(x.pow(2).mean(-1, keepdim=True) + 1e-5)
            nx = x * inv * g
            y = nx + torch.tanh(0.1 * nx) * sc
            y.sum().backward()
            return y
        results.append(bench_triton_case("triton_soliton_fwd_bwd", f"B={B},D={D}", fwd_bwd, ref_fwd_bwd, bytes_rw=B*D*4*4))
        del x, g, sc
    except Exception as e:
        results.append({"name": "triton_soliton_fwd_bwd", "error": str(e)})
    torch.cuda.empty_cache()

    # 12. Poincare Symplectic integrator
    try:
        from imf.kernels.triton_fused_poincare_symplectic_integrator import triton_poincare_symplectic_step, pytorch_poincare_symplectic_ref
        B, N, D = 16, 256, 128
        q = torch.randn(B, N, D, device="cuda", dtype=torch.float16) * 0.1
        q = q / (torch.norm(q, dim=-1, keepdim=True) + 1.2)
        p = torch.randn(B, N, D, device="cuda", dtype=torch.float16) * 0.05
        gv = torch.randn(B, N, D, device="cuda", dtype=torch.float16) * 0.01
        results.append(bench_triton_case(
            "triton_poincare_symplectic", f"B={B},N={N},D={D}",
            lambda: triton_poincare_symplectic_step(q, p, gv, 0.02, 1.0),
            lambda: pytorch_poincare_symplectic_ref(q, p, gv, 0.02, 1.0),
            bytes_rw=q.numel() * 2 * 5,
        ))
        del q, p, gv
    except Exception as e:
        results.append({"name": "triton_poincare_symplectic", "error": str(e)})
    torch.cuda.empty_cache()

    # 13. Sheaf router
    try:
        from imf.kernels.triton_fused_sheaf_router import triton_sheaf_router
        B, K, E, D = 8192, 16, 32, 128
        X = torch.randn(B, D, device="cuda", dtype=torch.float16)
        C = torch.randn(K, D, device="cuda", dtype=torch.float16)
        src = torch.randint(0, K, (E,), device="cuda", dtype=torch.int32)
        dst = torch.randint(0, K, (E,), device="cuda", dtype=torch.int32)
        results.append(bench_triton_case("triton_sheaf_router", f"B={B},K={K},D={D}", lambda: triton_sheaf_router(X, C, src, dst), bytes_rw=X.numel()*2 + B*K*2))
        del X, C, src, dst
    except Exception as e:
        results.append({"name": "triton_sheaf_router", "error": str(e)})
    torch.cuda.empty_cache()

    # 14. Simplex attention
    try:
        from imf.kernels.triton_fused_simplex_attention import fused_simplex_attention_forward
        B, H, S, D = 2, 8, 256, 64
        q = torch.randn(B, H, S, D, device="cuda", dtype=torch.float32)
        k = torch.randn(B, H, S, D, device="cuda", dtype=torch.float32)
        v = torch.randn(B, H, S, D, device="cuda", dtype=torch.float32)
        sm = torch.randn(9, D, device="cuda", dtype=torch.float32)
        results.append(bench_triton_case("triton_simplex_attention", f"B={B},H={H},S={S},D={D}", lambda: fused_simplex_attention_forward(q, k, v, sm)))
        del q, k, v, sm
    except Exception as e:
        results.append({"name": "triton_simplex_attention", "error": str(e)})
    torch.cuda.empty_cache()

    return results


def section_c_engines_and_checkpoints():
    print("\n[Section C] Benchmarking Native C++/Rust Engines, .imf Checkpoints & Live Server...")
    out = {}

    # 1. C++ Sub-Bit POPCOUNT binary
    r = subprocess.run(["./bin/benchmark_subbit_kernel"], capture_output=True, text=True, timeout=30)
    m = re.search(r"([0-9.]+)\s+microseconds per call", r.stdout)
    out["cpp_subbit_popcount"] = {
        "rc": r.returncode,
        "latency_us": float(m.group(1)) if m else None,
        "stdout_tail": r.stdout.strip().splitlines()[-4:],
    }
    print(f"  bin/benchmark_subbit_kernel: rc={r.returncode}, latency={out['cpp_subbit_popcount']['latency_us']} us")

    # 2. C++ Leech24 kernel binary
    r = subprocess.run(["./bin/benchmark_leech24_kernel"], capture_output=True, text=True, timeout=30)
    m_d = re.search(r"Dense FP16 Baseline\]\s+Latency:\s+([0-9.]+)\s+us\s+\|\s+Memory:\s+([0-9.]+)\s+MB", r.stdout)
    m_l = re.search(r"Leech 24D Sub-Bit\s+\]\s+Latency:\s+([0-9.]+)\s+us\s+\|\s+Memory:\s+([0-9.]+)\s+MB", r.stdout)
    out["cpp_leech24_kernel"] = {
        "rc": r.returncode,
        "dense_fp16_us": float(m_d.group(1)) if m_d else None,
        "dense_fp16_mb": float(m_d.group(2)) if m_d else None,
        "leech24_us": float(m_l.group(1)) if m_l else None,
        "leech24_mb": float(m_l.group(2)) if m_l else None,
        "stdout_tail": r.stdout.strip().splitlines()[-6:],
    }
    print(f"  bin/benchmark_leech24_kernel: rc={r.returncode}, dense={out['cpp_leech24_kernel']['dense_fp16_us']}us vs leech24={out['cpp_leech24_kernel']['leech24_us']}us")

    # 3. C++ LibTorch imf_inference_engine on 17MB v1 drafter (CPU & CUDA; v2 header rejected by v1-only C++ binary)
    eng_runs = {}
    for dev in ["cpu", "cuda"]:
        try:
            r = subprocess.run(["./bin/imf_inference_engine", "checkpoints/imf_drafter_distilled_15m.imf", dev], capture_output=True, text=True, timeout=20)
            eng_runs[dev] = {"rc": r.returncode, "stdout": r.stdout.strip()[-400:], "stderr": r.stderr.strip()[-200:]}
        except Exception as e:
            eng_runs[dev] = {"error": str(e)}
    out["cpp_imf_inference_engine"] = eng_runs
    print(f"  bin/imf_inference_engine (cpu/cuda rc): {eng_runs['cpu'].get('rc')}/{eng_runs['cuda'].get('rc')}")

    # 4. Rust bin/libimf_rs.so
    rust_res = {"telemetry_fallback": None, "cayley_cpu": []}
    try:
        rlib = ctypes.CDLL("bin/libimf_rs.so")
        class IMFTelemetry(ctypes.Structure):
            _fields_ = [("drift", ctypes.c_float), ("speedup", ctypes.c_float), ("success", ctypes.c_bool)]
        rlib.imf_get_telemetry.restype = IMFTelemetry
        tel = rlib.imf_get_telemetry()
        rust_res["telemetry_fallback"] = {"drift": round(tel.drift, 8), "speedup": round(tel.speedup, 4), "success": bool(tel.success)}

        rlib.imf_cayley_step_cpu.argtypes = [ctypes.c_void_p, ctypes.c_void_p, ctypes.c_void_p, ctypes.c_size_t]
        rlib.imf_cayley_step_cpu.restype = ctypes.c_int
        for dim in [8, 32, 128, 512]:
            xv = torch.randn(dim, dtype=torch.float32)
            am = torch.randn(dim, dim, dtype=torch.float32)
            yv = torch.zeros(dim, dtype=torch.float32)
            xp, ap, yp = xv.data_ptr(), am.data_ptr(), yv.data_ptr()
            iters = 10000 if dim <= 32 else (2000 if dim == 128 else 200)
            for _ in range(20):
                rlib.imf_cayley_step_cpu(xp, ap, yp, dim)
            t0 = time.perf_counter()
            for _ in range(iters):
                rlib.imf_cayley_step_cpu(xp, ap, yp, dim)
            us = ((time.perf_counter() - t0) / iters) * 1e6
            rust_res["cayley_cpu"].append({"dim": dim, "mean_us": round(us, 3), "gflops": round((2.0 * dim * dim) / (us * 1e3), 3)})
    except Exception as e:
        rust_res["error"] = str(e)
    out["rust_libimf_rs"] = rust_res
    print(f"  bin/libimf_rs.so: telemetry={rust_res['telemetry_fallback']}, dims={[x['mean_us'] for x in rust_res['cayley_cpu']]}")

    # 5. Inspect .imf checkpoints read-only via IMFReader
    from imf.imf_container import IMFReader
    ckpts = []
    for p in sorted(glob.glob("checkpoints/*.imf")):
        sz_mb = round(os.path.getsize(p) / (1024 * 1024), 2)
        try:
            rd = IMFReader(p, verify_checksums=False)
            n_tensors = len(rd.tensor_index)
            total_elements = 0
            encodings = Counter()
            for info in rd.tensor_index.values():
                shape = info.get("shape", [])
                prod = 1
                for s in shape:
                    prod *= s
                total_elements += prod
                encodings[info.get("encoding", info.get("dtype", "unknown"))] += 1
            ckpts.append({
                "file": os.path.basename(p),
                "size_mb": sz_mb,
                "format_version": rd.version,
                "tensors": n_tensors,
                "stored_elements": total_elements,
                "encodings": {str(k): v for k, v in encodings.items()},
                "sample_keys": list(rd.tensor_index.keys())[:3],
            })
            rd.mmap.close()
            rd.file.close()
        except Exception as e:
            ckpts.append({"file": os.path.basename(p), "size_mb": sz_mb, "error": str(e)[:120]})
    out["imf_checkpoints"] = ckpts
    print(f"  checkpoints/*.imf audited: {len(ckpts)} containers")

    # 6. Probe Live HTTP Server (127.0.0.1:8092) non-destructively
    live = {"reachable": False}
    try:
        with urllib.request.urlopen("http://127.0.0.1:8092/health", timeout=3) as resp:
            live["health"] = json.loads(resp.read().decode())
            live["reachable"] = True
        with urllib.request.urlopen("http://127.0.0.1:8092/v1/models", timeout=3) as resp:
            mdata = json.loads(resp.read().decode()).get("data", [])
            live["models_count"] = len(mdata)
            live["model_ids_sample"] = [m["id"] for m in mdata[:8]]
        live["chat_probes"] = []
        for mid in ["imf-drafter-15m-v2", "imf-foundation-1.14b", "imf-70b-plq"]:
            payload = json.dumps({"model": mid, "messages": [{"role": "user", "content": "State Fermat's little theorem in one sentence."}], "max_tokens": 24, "temperature": 0.0}).encode()
            req = urllib.request.Request("http://127.0.0.1:8092/v1/chat/completions", data=payload, headers={"Content-Type": "application/json"})
            t0 = time.perf_counter()
            with urllib.request.urlopen(req, timeout=20) as resp:
                dt = time.perf_counter() - t0
                body = json.loads(resp.read().decode())
            usage = body.get("usage", {})
            comp_tok = usage.get("completion_tokens") or len(body.get("choices", [{}])[0].get("message", {}).get("content", "").split())
            live["chat_probes"].append({
                "model": mid,
                "wall_ms": round(dt * 1000.0, 2),
                "completion_tokens": comp_tok,
                "tokens_per_sec": round(comp_tok / dt, 2) if dt > 0 else None,
            })
            print(f"  Live HTTP {mid:24s}: {dt*1000:.1f} ms, {comp_tok} tok ({comp_tok/dt:.1f} tok/s)")
    except Exception as e:
        live["probe_error"] = str(e)[:150]
    out["live_server_8092"] = live

    return out


def section_d_repo_inventory():
    print("\n[Section D] Auditing Repository File Classifications...")
    # benchmarks/*.py
    bench_py = sorted(glob.glob("benchmarks/*.py"))
    b_cats = Counter()
    for f in bench_py:
        txt = open(f, errors="ignore").read()
        bn = os.path.basename(f)
        if "mixed_radix" in bn or "sextillion" in bn or "Quintillion" in txt:
            b_cats["virtual_ntt_1tile_extrapolated"] += 1
        elif bn.startswith("benchmark_iouring_"):
            if "ctypes.CDLL" in txt:
                b_cats["iouring_ctypes_so"] += 1
            elif "import io_uring" in txt or "os.pread" in txt:
                b_cats["iouring_posix_pread_or_fallback"] += 1
            else:
                b_cats["iouring_python_memory_loop_sim"] += 1
        elif "ctypes.CDLL" in txt:
            b_cats["cuda_ctypes_so"] += 1
        elif "@triton.jit" in txt or "import triton" in txt:
            b_cats["triton_jit"] += 1
        elif bn.endswith("_sm120.py"):
            b_cats["pytorch_sm120_microbench"] += 1
        else:
            b_cats["other_pytorch_or_forensic"] += 1

    # csrc/*.cpp
    cpp_files = sorted(glob.glob("csrc/*.cpp"))
    cpp_cats = Counter()
    for f in cpp_files:
        txt = open(f, errors="ignore").read()
        calls_submit = any(k in txt for k in ["io_uring_submit", "io_uring_prep_read", "io_uring_prep_write", "io_uring_prep_splice", "SYS_io_uring_enter", "__NR_io_uring_enter"])
        only_setup = ("sys_io_uring_setup" in txt or "io_uring_queue_init" in txt) and not calls_submit
        has_pread = bool(re.search(r"\bpread\b|\bpwrite\b|\bmmap\b|\bsplice\b|\bsendfile\b", txt))
        has_cuda = "cuda" in txt.lower()
        if calls_submit:
            cpp_cats["real_liburing_io"] += 1
        elif only_setup:
            cpp_cats["setup_fd_only_mem_loop"] += 1
        elif has_cuda:
            cpp_cats["cuda_cpp_engine"] += 1
        elif has_pread:
            cpp_cats["posix_pread_mmap_splice"] += 1
        else:
            cpp_cats["in_memory_struct_sim"] += 1

    # imf/kernels/*.py + triton_savg_kernel.py
    triton_files = sorted(glob.glob("imf/kernels/*.py")) + ["triton_savg_kernel.py"]
    jit_cnt = sum(1 for f in triton_files if "@triton.jit" in open(f, errors="ignore").read())

    # rtl/
    rtl_v = sorted(glob.glob("rtl/*.v"))
    rtl_py = sorted(glob.glob("rtl/*.py"))
    eda_tools = {t: bool(subprocess.run(["which", t], capture_output=True).returncode == 0) for t in ["iverilog", "verilator", "yosys"]}

    inv = {
        "benchmarks_py_total": len(bench_py),
        "benchmarks_py_categories": dict(b_cats),
        "csrc_cu_total": len(glob.glob("csrc/*.cu")),
        "csrc_cpp_total": len(cpp_files),
        "csrc_cpp_categories": dict(cpp_cats),
        "triton_kernel_files_total": len(triton_files),
        "triton_jit_modules": jit_cnt,
        "rtl_verilog_files": [os.path.basename(x) for x in rtl_v],
        "rtl_python_scripts_count": len(rtl_py),
        "rtl_eda_tools_installed": eda_tools,
    }
    print("  Inventory:", json.dumps({k: v for k, v in inv.items() if k != "rtl_verilog_files"}))
    return inv


def main():
    assert torch.cuda.is_available(), "CUDA required"
    free_b, total_b = torch.cuda.mem_get_info()
    report = {
        "device": torch.cuda.get_device_name(0),
        "vram_free_at_start_mib": round(free_b / (1024 * 1024), 2),
        "vram_total_mib": round(total_b / (1024 * 1024), 2),
        "torch_version": torch.__version__,
        "triton_version": triton.__version__,
        "section_a_roofline": section_a_roofline(),
        "section_b_triton_kernels": section_b_triton(),
        "section_c_engines_and_checkpoints": section_c_engines_and_checkpoints(),
        "section_d_repo_inventory": section_d_repo_inventory(),
    }
    out_path = "benchmark_results/forensic_triton_and_engines.json"
    with open(out_path, "w") as f:
        json.dump(report, f, indent=2)
    print(f"\n[+] Wrote complete Triton, Roofline & Engine forensic report to {out_path}")


if __name__ == "__main__":
    main()

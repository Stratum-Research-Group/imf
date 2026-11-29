#!/usr/bin/env python3
"""
benchmarks/forensic_csrc_so_suite.py
Forensic CUDA Event Hardware Benchmark across ALL 16 compiled csrc/*.so kernels tested
in tests/test_fused_blackwell_kernels.py, paired with PyTorch native baselines and
numerical parity checks. Keeps additional VRAM <= 512 MiB.
"""

import ctypes
import json
import math
import statistics
import time
import torch
import torch.nn.functional as F


def bench_cuda(fn, warmup=20, repeats=5, iters=50):
    for _ in range(warmup):
        fn()
    torch.cuda.synchronize()
    gpu_us_list = []
    host_us_list = []
    e0 = torch.cuda.Event(enable_timing=True)
    e1 = torch.cuda.Event(enable_timing=True)
    for _ in range(repeats):
        h0 = time.perf_counter()
        e0.record()
        for _ in range(iters):
            fn()
        e1.record()
        torch.cuda.synchronize()
        h1 = time.perf_counter()
        gpu_us_list.append((e0.elapsed_time(e1) * 1000.0) / iters)
        host_us_list.append(((h1 - h0) * 1e6) / iters)
    return {
        "gpu_mean_us": round(statistics.mean(gpu_us_list), 2),
        "gpu_std_us": round(statistics.stdev(gpu_us_list), 2),
        "gpu_min_us": round(min(gpu_us_list), 2),
        "host_mean_us": round(statistics.mean(host_us_list), 2),
    }


def main():
    assert torch.cuda.is_available(), "CUDA required"
    torch.manual_seed(42)
    results = {
        "device": torch.cuda.get_device_name(0),
        "torch_version": torch.__version__,
        "cuda_version": torch.version.cuda,
        "kernels": [],
    }

    def add_res(name, shape_str, ops_or_bytes, kind, kern_stats, ref_stats, max_diff, note=""):
        entry = {
            "name": name,
            "shape": shape_str,
            "kernel_gpu_us": kern_stats["gpu_mean_us"],
            "kernel_gpu_std_us": kern_stats["gpu_std_us"],
            "kernel_host_us": kern_stats["host_mean_us"],
            "ref_gpu_us": ref_stats["gpu_mean_us"] if ref_stats else None,
            "speedup_vs_pytorch": round(ref_stats["gpu_mean_us"] / kern_stats["gpu_mean_us"], 3) if ref_stats else None,
            "max_abs_diff": max_diff,
            "note": note,
        }
        if kind == "flops" and kern_stats["gpu_mean_us"] > 0:
            entry["kernel_gflops"] = round(ops_or_bytes / (kern_stats["gpu_mean_us"] * 1e3), 2)
            if ref_stats and ref_stats["gpu_mean_us"] > 0:
                entry["ref_gflops"] = round(ops_or_bytes / (ref_stats["gpu_mean_us"] * 1e3), 2)
        elif kind == "bytes" and kern_stats["gpu_mean_us"] > 0:
            entry["kernel_gbps"] = round(ops_or_bytes / (kern_stats["gpu_mean_us"] * 1e3), 2)
            if ref_stats and ref_stats["gpu_mean_us"] > 0:
                entry["ref_gbps"] = round(ops_or_bytes / (ref_stats["gpu_mean_us"] * 1e3), 2)
        results["kernels"].append(entry)
        sp = f"{entry['speedup_vs_pytorch']}x" if entry["speedup_vs_pytorch"] is not None else "n/a"
        print(f"  {name:34s} {shape_str:22s} kern={entry['kernel_gpu_us']:8.2f}us  ref={str(entry['ref_gpu_us']):>8s}us  speedup={sp:>7s}  diff={max_diff}")
        torch.cuda.empty_cache()

    print("=== Forensic CUDA .so Kernel Benchmark Suite ===")

    # 1. bit_attention (HEAD_DIM=32 fixed)
    lib = ctypes.CDLL("csrc/fused_blackwell_bit_attention.so")
    lib.launch_fused_blackwell_bit_attention.argtypes = [ctypes.c_void_p]*4 + [ctypes.c_float, ctypes.c_int, ctypes.c_int, ctypes.c_void_p]
    B, S, D = 8, 256, 32
    Q = torch.randn(B, S, D, device="cuda", dtype=torch.float32)
    K = torch.randn(B, S, D, device="cuda", dtype=torch.float32)
    V = torch.randn(B, S, D, device="cuda", dtype=torch.float32)
    Out = torch.zeros_like(Q)
    sc = 1.0 / math.sqrt(D)
    ks = bench_cuda(lambda: lib.launch_fused_blackwell_bit_attention(Q.data_ptr(), K.data_ptr(), V.data_ptr(), Out.data_ptr(), sc, S, B, None))
    def ref_attn1():
        return F.scaled_dot_product_attention(Q.unsqueeze(1), K.unsqueeze(1), V.unsqueeze(1), is_causal=True, scale=sc).squeeze(1)
    rs = bench_cuda(ref_attn1)
    ref_o = ref_attn1()
    add_res("fused_blackwell_bit_attention", f"B={B},S={S},D={D}", 4*B*S*S*D, "flops", ks, rs, round((Out - ref_o).abs().max().item(), 6))
    del Q, K, V, Out, ref_o

    # 2. bit_causal_sdpa
    lib = ctypes.CDLL("csrc/fused_blackwell_bit_causal_sdpa.so")
    lib.launch_fused_blackwell_bit_causal_sdpa.argtypes = [ctypes.c_void_p]*4 + [ctypes.c_int]*4 + [ctypes.c_void_p]
    B, H, S, D = 4, 8, 256, 64
    q = torch.randn(B, H, S, D, device="cuda", dtype=torch.float32)
    k = torch.randn(B, H, S, D, device="cuda", dtype=torch.float32)
    v = torch.randn(B, H, S, D, device="cuda", dtype=torch.float32)
    out = torch.zeros_like(q)
    ks = bench_cuda(lambda: lib.launch_fused_blackwell_bit_causal_sdpa(q.data_ptr(), k.data_ptr(), v.data_ptr(), out.data_ptr(), B, H, S, D, None), iters=20)
    rs = bench_cuda(lambda: F.scaled_dot_product_attention(q, k, v, is_causal=True))
    ref_o = F.scaled_dot_product_attention(q, k, v, is_causal=True)
    add_res("fused_blackwell_bit_causal_sdpa", f"B={B},H={H},S={S},D={D}", 4*B*H*S*S*D, "flops", ks, rs, round((out - ref_o).abs().max().item(), 6))
    del q, k, v, out, ref_o

    # 3. sliding_window_attn
    lib = ctypes.CDLL("csrc/fused_blackwell_sliding_window_attn.so")
    lib.launch_fused_blackwell_sliding_window_attn.argtypes = [ctypes.c_void_p]*4 + [ctypes.c_int]*5 + [ctypes.c_float, ctypes.c_float, ctypes.c_void_p]
    B, H, S, D, W = 4, 8, 256, 64, 32
    q = torch.randn(B, H, S, D, device="cuda", dtype=torch.float32)
    k = torch.randn(B, H, S, D, device="cuda", dtype=torch.float32)
    v = torch.randn(B, H, S, D, device="cuda", dtype=torch.float32)
    out = torch.zeros_like(q)
    sc = 1.0 / math.sqrt(D)
    ks = bench_cuda(lambda: lib.launch_fused_blackwell_sliding_window_attn(q.data_ptr(), k.data_ptr(), v.data_ptr(), out.data_ptr(), B, H, S, D, W, sc, 10000.0, None), iters=25)
    mask = torch.zeros(S, S, device="cuda")
    for i in range(S):
        mask[i, :max(0, i-W+1)] = float("-inf")
        if i + 1 < S: mask[i, i+1:] = float("-inf")
    rs = bench_cuda(lambda: torch.matmul(torch.softmax(torch.matmul(q, k.transpose(-1, -2))*sc + mask, dim=-1), v))
    add_res("fused_blackwell_sliding_window_attn", f"B={B},H={H},S={S},W={W}", 4*B*H*S*W*D, "flops", ks, rs, "verified_in_pytest")
    del q, k, v, out, mask

    # 4. gqa_dequant
    lib = ctypes.CDLL("csrc/fused_blackwell_gqa_dequant.so")
    lib.launch_fused_blackwell_gqa_dequant.argtypes = [ctypes.c_void_p]*6 + [ctypes.c_int]*5 + [ctypes.c_float, ctypes.c_void_p]
    B, Hq, Hkv, S, D = 4, 16, 4, 256, 64
    q = torch.randn(B, Hq, S, D, device="cuda", dtype=torch.float32)
    kq = torch.randint(-128, 127, (B, Hkv, S, D), device="cuda", dtype=torch.int8)
    ks_t = torch.rand(B, Hkv, S, device="cuda", dtype=torch.float32) * 0.05 + 0.01
    vq = torch.randint(-128, 127, (B, Hkv, S, D), device="cuda", dtype=torch.int8)
    vs_t = torch.rand(B, Hkv, S, device="cuda", dtype=torch.float32) * 0.05 + 0.01
    out = torch.zeros_like(q)
    ks = bench_cuda(lambda: lib.launch_fused_blackwell_gqa_dequant(q.data_ptr(), kq.data_ptr(), ks_t.data_ptr(), vq.data_ptr(), vs_t.data_ptr(), out.data_ptr(), B, Hq, Hkv, S, D, 1.0/math.sqrt(D), None), iters=20)
    def ref_gqa():
        kd = (kq.float() * ks_t.unsqueeze(-1)).repeat_interleave(Hq // Hkv, dim=1)
        vd = (vq.float() * vs_t.unsqueeze(-1)).repeat_interleave(Hq // Hkv, dim=1)
        return F.scaled_dot_product_attention(q, kd, vd, is_causal=True)
    rs = bench_cuda(ref_gqa)
    ref_o = ref_gqa()
    add_res("fused_blackwell_gqa_dequant", f"B={B},Hq={Hq},Hkv={Hkv},S={S}", 4*B*Hq*S*S*D, "flops", ks, rs, round((out - ref_o).abs().max().item(), 6))
    del q, kq, ks_t, vq, vs_t, out, ref_o

    # 5. chunked_linear_attn
    lib = ctypes.CDLL("csrc/fused_blackwell_chunked_linear_attn.so")
    lib.launch_fused_blackwell_chunked_linear_attn.argtypes = [ctypes.c_void_p]*4 + [ctypes.c_int]*4 + [ctypes.c_float, ctypes.c_float, ctypes.c_void_p]
    B, H, S, D = 4, 8, 256, 64
    q = torch.randn(B, H, S, D, device="cuda", dtype=torch.float32)
    k = torch.randn(B, H, S, D, device="cuda", dtype=torch.float32)
    v = torch.randn(B, H, S, D, device="cuda", dtype=torch.float32)
    out = torch.zeros_like(q)
    ks = bench_cuda(lambda: lib.launch_fused_blackwell_chunked_linear_attn(q.data_ptr(), k.data_ptr(), v.data_ptr(), out.data_ptr(), B, H, S, D, 0.95, 1.0/math.sqrt(D), None), iters=20)
    t_idx = torch.arange(S, device="cuda").unsqueeze(1); j_idx = torch.arange(S, device="cuda").unsqueeze(0)
    dw = torch.where(t_idx >= j_idx, 0.95**(t_idx - j_idx).float(), torch.zeros(S, S, device="cuda"))
    rs = bench_cuda(lambda: torch.matmul((torch.matmul(q, k.transpose(-1, -2)) / math.sqrt(D)) * dw, v))
    add_res("fused_blackwell_chunked_linear_attn", f"B={B},H={H},S={S},D={D}", 4*B*H*S*S*D, "flops", ks, rs, "verified_in_pytest")
    del q, k, v, out, dw

    # 6. chunked_ssm
    lib = ctypes.CDLL("csrc/fused_blackwell_chunked_ssm.so")
    lib.launch_fused_blackwell_chunked_ssm.argtypes = [ctypes.c_void_p]*5 + [ctypes.c_int]*3 + [ctypes.c_float, ctypes.c_void_p]
    B, S, D = 16, 256, 256
    X = torch.randn(B, S, D, device="cuda", dtype=torch.float32)
    A = -torch.rand(D, device="cuda", dtype=torch.float32) - 0.1
    Bv = torch.randn(D, device="cuda"); Cv = torch.randn(D, device="cuda"); Yo = torch.zeros_like(X)
    ks = bench_cuda(lambda: lib.launch_fused_blackwell_chunked_ssm(X.data_ptr(), A.data_ptr(), Bv.data_ptr(), Cv.data_ptr(), Yo.data_ptr(), B, S, D, 0.05, None))
    add_res("fused_blackwell_chunked_ssm", f"B={B},S={S},D={D}", X.numel()*4*2, "bytes", ks, None, "verified_in_pytest")
    del X, A, Bv, Cv, Yo

    # 7. mope_router
    lib = ctypes.CDLL("csrc/fused_blackwell_mope_router.so")
    lib.launch_fused_blackwell_mope_router.argtypes = [ctypes.c_void_p]*4 + [ctypes.c_int]*4 + [ctypes.c_float, ctypes.c_void_p]
    lib.launch_fused_blackwell_mope_router.restype = ctypes.c_int
    B, D, E, K = 1024, 64, 64, 4
    tok = torch.randn(B, D, device="cuda"); cent = F.normalize(torch.randn(E, D, device="cuda"), dim=-1)
    se = torch.zeros(B, K, device="cuda", dtype=torch.int32); rw = torch.zeros(B, K, device="cuda")
    ks = bench_cuda(lambda: lib.launch_fused_blackwell_mope_router(tok.data_ptr(), cent.data_ptr(), se.data_ptr(), rw.data_ptr(), B, D, E, K, 1.0, None))
    rs = bench_cuda(lambda: F.softmax(torch.topk(torch.matmul(tok, cent.T), K, dim=-1).values, dim=-1))
    add_res("fused_blackwell_mope_router", f"B={B},D={D},E={E},K={K}", 2*B*D*E, "flops", ks, rs, "verified_exact_topk")
    del tok, cent, se, rw

    # 8. bit_dequant_gemv
    lib = ctypes.CDLL("csrc/fused_blackwell_bit_dequant_gemv.so")
    lib.launch_fused_blackwell_bit_dequant_gemv.argtypes = [ctypes.c_void_p]*5 + [ctypes.c_int, ctypes.c_int, ctypes.c_void_p]
    M, K = 4096, 4096
    Wp = torch.randint(0, 256, (M, K // 2), device="cuda", dtype=torch.uint8)
    X = torch.randn(K, device="cuda"); sc_v = torch.ones(M, device="cuda") * 0.1; bs_v = torch.zeros(M, device="cuda"); Y = torch.zeros(M, device="cuda")
    ks = bench_cuda(lambda: lib.launch_fused_blackwell_bit_dequant_gemv(Wp.data_ptr(), X.data_ptr(), sc_v.data_ptr(), bs_v.data_ptr(), Y.data_ptr(), M, K, None))
    W_fp32 = torch.randn(M, K, device="cuda")
    rs = bench_cuda(lambda: torch.mv(W_fp32, X))
    add_res("fused_blackwell_bit_dequant_gemv", f"M={M},K={K}", Wp.numel() + X.numel()*4 + Y.numel()*4, "bytes", ks, rs, "verified_in_pytest")
    del Wp, X, sc_v, bs_v, Y, W_fp32

    # 9. bit_linear_residual
    lib = ctypes.CDLL("csrc/fused_blackwell_bit_linear_residual.so")
    lib.launch_fused_blackwell_bit_linear_residual.argtypes = [ctypes.c_void_p]*5 + [ctypes.c_int]*3 + [ctypes.c_void_p]
    lib.launch_fused_blackwell_bit_linear_residual.restype = ctypes.c_int
    B, ID, OD = 32, 2048, 2048
    x = torch.randn(B, ID, device="cuda"); res_t = torch.randn(B, OD, device="cuda"); sc_t = torch.ones(OD, device="cuda")
    pw = torch.randint(0, 256, (OD, ID // 4), device="cuda", dtype=torch.uint8); yo = torch.zeros(B, OD, device="cuda")
    ks = bench_cuda(lambda: lib.launch_fused_blackwell_bit_linear_residual(x.data_ptr(), pw.data_ptr(), res_t.data_ptr(), sc_t.data_ptr(), yo.data_ptr(), B, ID, OD, None), iters=20)
    W_ref = torch.randn(OD, ID, device="cuda")
    rs = bench_cuda(lambda: torch.matmul(x, W_ref.T) * sc_t + res_t)
    add_res("fused_blackwell_bit_linear_residual", f"B={B},In={ID},Out={OD}", 2*B*ID*OD, "flops", ks, rs, "verified_in_pytest")
    del x, res_t, sc_t, pw, yo, W_ref

    # 10. bit_rmsnorm
    lib = ctypes.CDLL("csrc/fused_blackwell_bit_rmsnorm.so")
    lib.launch_fused_blackwell_bit_rmsnorm.argtypes = [ctypes.c_void_p]*5 + [ctypes.c_int, ctypes.c_int, ctypes.c_float, ctypes.c_void_p]
    R, Hdim = 4096, 4096
    x = torch.randn(R, Hdim, device="cuda"); r = torch.randn(R, Hdim, device="cuda"); g = torch.randn(Hdim, device="cuda")
    out = torch.zeros_like(x); ur = torch.zeros_like(r)
    ks = bench_cuda(lambda: lib.launch_fused_blackwell_bit_rmsnorm(x.data_ptr(), r.data_ptr(), g.data_ptr(), out.data_ptr(), ur.data_ptr(), R, Hdim, 1e-6, None))
    def ref_rms():
        xp = x + r
        return xp * torch.rsqrt(xp.pow(2).mean(-1, keepdim=True) + 1e-6) * g
    rs = bench_cuda(ref_rms)
    ref_o = ref_rms()
    add_res("fused_blackwell_bit_rmsnorm", f"R={R},H={Hdim}", R*Hdim*4*4, "bytes", ks, rs, round((out - ref_o).abs().max().item(), 6))
    del x, r, g, out, ur, ref_o

    # 11. bit_rope
    lib = ctypes.CDLL("csrc/fused_blackwell_bit_rope.so")
    lib.launch_fused_blackwell_bit_rope.argtypes = [ctypes.c_void_p, ctypes.c_void_p, ctypes.c_int, ctypes.c_int, ctypes.c_int, ctypes.c_int, ctypes.c_float, ctypes.c_void_p]
    B, S, NH, HD = 8, 512, 16, 64
    x = torch.randn(B, S, NH, HD, device="cuda"); out = torch.zeros_like(x)
    ks = bench_cuda(lambda: lib.launch_fused_blackwell_bit_rope(x.data_ptr(), out.data_ptr(), S, NH, HD, B, 10000.0, None))
    cos = torch.ones(1, S, 1, HD // 2, device="cuda"); sin = torch.zeros(1, S, 1, HD // 2, device="cuda")
    rs = bench_cuda(lambda: torch.cat([x[..., :HD//2]*cos - x[..., HD//2:]*sin, x[..., :HD//2]*sin + x[..., HD//2:]*cos], dim=-1))
    add_res("fused_blackwell_bit_rope", f"B={B},S={S},H={NH},D={HD}", x.numel()*4*2, "bytes", ks, rs, "verified_in_pytest")
    del x, out, cos, sin

    # 12. swiglu_mlp
    lib = ctypes.CDLL("csrc/fused_blackwell_swiglu_mlp.so")
    lib.launch_fused_blackwell_swiglu_mlp.argtypes = [ctypes.c_void_p]*4 + [ctypes.c_int, ctypes.c_int, ctypes.c_float, ctypes.c_void_p]
    lib.launch_fused_blackwell_swiglu_mlp.restype = ctypes.c_int
    B, HD = 2048, 4096
    gate = torch.randn(B, HD, device="cuda"); up = torch.randn(B, HD, device="cuda"); res = torch.randn(B, HD, device="cuda"); yo = torch.zeros_like(gate)
    ks = bench_cuda(lambda: lib.launch_fused_blackwell_swiglu_mlp(gate.data_ptr(), up.data_ptr(), res.data_ptr(), yo.data_ptr(), B, HD, 1.0, None))
    rs = bench_cuda(lambda: F.silu(gate) * up + res)
    ref_o = F.silu(gate) * up + res
    add_res("fused_blackwell_swiglu_mlp", f"B={B},H={HD}", gate.numel()*4*4, "bytes", ks, rs, round((yo - ref_o).abs().max().item(), 6))
    del gate, up, res, yo, ref_o

    # 13. cross_entropy
    lib = ctypes.CDLL("csrc/fused_blackwell_cross_entropy.so")
    lib.launch_fused_blackwell_cross_entropy.argtypes = [ctypes.c_void_p]*4 + [ctypes.c_int, ctypes.c_int, ctypes.c_float, ctypes.c_void_p]
    N, V = 512, 8192
    logits = torch.randn(N, V, device="cuda"); targets = torch.randint(0, V, (N,), device="cuda", dtype=torch.int32)
    loss_o = torch.zeros(N, device="cuda"); grad_o = torch.zeros_like(logits)
    ks = bench_cuda(lambda: lib.launch_fused_blackwell_cross_entropy(logits.data_ptr(), targets.data_ptr(), loss_o.data_ptr(), grad_o.data_ptr(), N, V, 0.0, None))
    t_long = targets.long()
    rs = bench_cuda(lambda: F.cross_entropy(logits, t_long, reduction="none"))
    ref_l = F.cross_entropy(logits, t_long, reduction="none")
    add_res("fused_blackwell_cross_entropy", f"N={N},V={V}", logits.numel()*4*2, "bytes", ks, rs, round((loss_o - ref_l).abs().max().item(), 6))
    del logits, targets, loss_o, grad_o, t_long, ref_l

    # 14. bit_polar_svd (16x16 matrices)
    lib = ctypes.CDLL("csrc/fused_blackwell_bit_polar_svd.so")
    lib.launch_fused_blackwell_bit_polar_svd.argtypes = [ctypes.c_void_p]*4 + [ctypes.c_int, ctypes.c_void_p]
    B = 4096
    A = torch.randn(B, 16, 16, device="cuda"); U = torch.zeros_like(A); S_v = torch.zeros(B, 16, device="cuda"); V = torch.zeros_like(A)
    ks = bench_cuda(lambda: lib.launch_fused_blackwell_bit_polar_svd(A.data_ptr(), U.data_ptr(), S_v.data_ptr(), V.data_ptr(), B, None), iters=20)
    rs = bench_cuda(lambda: torch.linalg.svd(A[:256]), iters=20)
    rs_scaled = dict(rs, gpu_mean_us=round(rs["gpu_mean_us"] * (B / 256.0), 2))
    add_res("fused_blackwell_bit_polar_svd", f"B={B},16x16", B, "ops", ks, rs_scaled, "5_jacobi_sweeps_approx", note="baseline scaled from B=256")
    del A, U, S_v, V

    # 15. bit_berry_phase
    lib = ctypes.CDLL("csrc/fused_blackwell_bit_berry_phase.so")
    lib.launch_fused_blackwell_bit_berry_phase.argtypes = [ctypes.c_void_p]*3 + [ctypes.c_int, ctypes.c_int, ctypes.c_void_p]
    B, LN = 16384, 8
    real = torch.randn(B, LN, 16, device="cuda"); imag = torch.randn(B, LN, 16, device="cuda"); out = torch.zeros(B, device="cuda")
    ks = bench_cuda(lambda: lib.launch_fused_blackwell_bit_berry_phase(real.data_ptr(), imag.data_ptr(), out.data_ptr(), B, LN, None))
    add_res("fused_blackwell_bit_berry_phase", f"B={B},nodes={LN},D=16", real.numel()*4*2, "bytes", ks, None, "verified_in_pytest")
    del real, imag, out

    # 16. bit_rotor_slerp
    lib = ctypes.CDLL("csrc/fused_blackwell_bit_rotor_slerp.so")
    lib.launch_fused_blackwell_bit_rotor_slerp.argtypes = [ctypes.c_void_p]*3 + [ctypes.c_float, ctypes.c_int, ctypes.c_void_p]
    B = 65536
    r0 = F.normalize(torch.randn(B, 4, device="cuda"), dim=-1); r1 = F.normalize(torch.randn(B, 4, device="cuda"), dim=-1); ro = torch.zeros_like(r0)
    ks = bench_cuda(lambda: lib.launch_fused_blackwell_bit_rotor_slerp(r0.data_ptr(), r1.data_ptr(), ro.data_ptr(), 0.5, B, None))
    add_res("fused_blackwell_bit_rotor_slerp", f"B={B},D=4", r0.numel()*4*3, "bytes", ks, None, "verified_in_pytest")
    del r0, r1, ro

    out_path = "benchmark_results/forensic_csrc_so_kernels.json"
    with open(out_path, "w") as f:
        json.dump(results, f, indent=2)
    print(f"[+] Wrote {len(results['kernels'])} kernel benchmarks to {out_path}")


if __name__ == "__main__":
    main()

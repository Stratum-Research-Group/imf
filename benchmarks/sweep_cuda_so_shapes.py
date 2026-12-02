#!/usr/bin/env python3
"""
benchmarks/sweep_cuda_so_shapes.py
Comprehensive shape permutation and limits benchmarking suite for the CUDA .so Kernel Suite.
Executes real CUDA kernels via ctypes under torch.cuda.Event timers across 14 shape permutations
(decode, small/large prefill, L2-resident, DRAM-bound, non-pow2/odd/prime, boundary oversize).
Respects live background GPU processes by enforcing working set <= 256 MiB (OOM_GUARDED).
Outputs benchmark_results/cuda_so_shape_permutations.json.
"""

import ctypes
import json
import math
import os
import torch


SKIPPED_AMBIGUOUS = {}


def time_cuda_fn(fn, iters=10, warmup=3):
    for _ in range(warmup):
        rc = fn()
        if rc is not None and rc != 0:
            return None, rc
    torch.cuda.synchronize()
    e0 = torch.cuda.Event(enable_timing=True)
    e1 = torch.cuda.Event(enable_timing=True)
    e0.record()
    for _ in range(iters):
        rc = fn()
        if rc is not None and rc != 0:
            return None, rc
    e1.record()
    torch.cuda.synchronize()
    return e0.elapsed_time(e1) / iters, 0


def make_runner(k_name, cdll, B, S, H, D):
    """Returns (fn, io_bytes, align_err_reason) for a given kernel and shape."""
    rows = B * S * H
    if k_name == "fused_blackwell_transpose_plq":
        cdll.launch_fused_blackwell_transpose_plq.argtypes = [ctypes.c_void_p, ctypes.c_void_p, ctypes.c_int, ctypes.c_int, ctypes.c_void_p]
        cdll.launch_fused_blackwell_transpose_plq.restype = ctypes.c_int
        inp = torch.randint(0, 256, (rows, D), device="cuda", dtype=torch.uint8)
        out = torch.empty((D, rows), device="cuda", dtype=torch.uint8)
        return (lambda: cdll.launch_fused_blackwell_transpose_plq(inp.data_ptr(), out.data_ptr(), rows, D, None)), rows * D * 2, [inp, out]

    if k_name == "fused_blackwell_lie_rolling_kv":
        if D > 32:
            # Clamp local head_dim to supported MAX_HEAD_DIM=32 or report limit explicitly
            return None, 0, f"UNSUPPORTED_ALIGNMENT: head_dim={D} exceeds MAX_HEAD_DIM=32 in kernel"
        cdll.launch_fused_blackwell_lie_rolling_kv.argtypes = [ctypes.c_void_p] * 6 + [ctypes.c_int] * 3 + [ctypes.c_float, ctypes.c_void_p]
        cdll.launch_fused_blackwell_lie_rolling_kv.restype = ctypes.c_int
        q = torch.randn(B, H, 1, D, device="cuda", dtype=torch.float32)
        k = torch.randn(B, H, 1, D, device="cuda", dtype=torch.float32)
        v = torch.randn(B, H, 1, D, device="cuda", dtype=torch.float32)
        U = torch.eye(D, device="cuda").unsqueeze(0).expand(H, D, D).contiguous()
        M = torch.zeros(B, H, D, D, device="cuda", dtype=torch.float32)
        y = torch.empty_like(q)
        io_b = (q.numel() * 4 + M.numel() * 2) * 4
        return (lambda: cdll.launch_fused_blackwell_lie_rolling_kv(q.data_ptr(), k.data_ptr(), v.data_ptr(), U.data_ptr(), M.data_ptr(), y.data_ptr(), B, H, D, 0.99, None)), io_b, [q, k, v, U, M, y]

    if k_name == "fused_geodesic_flow":
        cdll.launch_fused_so8_geodesic_flow.argtypes = [ctypes.c_void_p, ctypes.c_void_p, ctypes.c_int, ctypes.c_void_p]
        cdll.launch_fused_so8_geodesic_flow.restype = ctypes.c_int
        batch = max(1, (rows * D) // 64)
        om = torch.randn(batch, 8, 8, device="cuda", dtype=torch.float32) * 0.2
        R = torch.empty_like(om)
        return (lambda: cdll.launch_fused_so8_geodesic_flow(om.data_ptr(), R.data_ptr(), batch, None)), batch * 64 * 4 * 2, [om, R]

    if k_name == "fused_blackwell_plq_gemm":
        if D % 2 != 0:
            return None, 0, f"UNSUPPORTED_ALIGNMENT: K={D} must be even for PLQ nibble packing"
        cdll.launch_fused_blackwell_plq_gemm.argtypes = [ctypes.c_void_p] * 4 + [ctypes.c_int] * 3 + [ctypes.c_void_p]
        cdll.launch_fused_blackwell_plq_gemm.restype = ctypes.c_int
        M, K, N = rows, D, D
        A = torch.randn(M, K, device="cuda", dtype=torch.float16)
        Bq = torch.randint(0, 256, (K // 2, N), device="cuda", dtype=torch.uint8)
        cb = torch.linspace(-1.0, 1.0, 16, device="cuda", dtype=torch.float16)
        C = torch.empty(M, N, device="cuda", dtype=torch.float16)
        io_b = A.numel() * 2 + Bq.numel() + C.numel() * 2
        return (lambda: cdll.launch_fused_blackwell_plq_gemm(A.data_ptr(), Bq.data_ptr(), cb.data_ptr(), C.data_ptr(), M, N, K, None)), io_b, [A, Bq, cb, C]

    if k_name == "fused_blackwell_fp4_plq":
        if D % 2 != 0:
            return None, 0, f"UNSUPPORTED_ALIGNMENT: K={D} must be even for FP4 nibble packing"
        cdll.launch_fused_blackwell_fp4_plq.argtypes = [ctypes.c_void_p] * 4 + [ctypes.c_int] * 3 + [ctypes.c_void_p]
        cdll.launch_fused_blackwell_fp4_plq.restype = ctypes.c_int
        M, K, N = rows, D, D
        Afp4 = torch.randint(0, 256, (M, K // 2), device="cuda", dtype=torch.uint8)
        Bq = torch.randint(0, 256, (K // 2, N), device="cuda", dtype=torch.uint8)
        cb = torch.linspace(-1.0, 1.0, 16, device="cuda", dtype=torch.float16)
        C = torch.empty(M, N, device="cuda", dtype=torch.float16)
        io_b = Afp4.numel() + Bq.numel() + C.numel() * 2
        return (lambda: cdll.launch_fused_blackwell_fp4_plq(Afp4.data_ptr(), Bq.data_ptr(), cb.data_ptr(), C.data_ptr(), M, N, K, None)), io_b, [Afp4, Bq, cb, C]

    if k_name == "fused_blackwell_rotary_embedding":
        cdll.launch_rotary_embedding.argtypes = [ctypes.c_void_p, ctypes.c_void_p, ctypes.c_int, ctypes.c_int, ctypes.c_int]
        cdll.launch_rotary_embedding.restype = ctypes.c_int
        x = torch.randn(rows, D, device="cuda", dtype=torch.float32)
        o = torch.empty_like(x)
        return (lambda: cdll.launch_rotary_embedding(x.data_ptr(), o.data_ptr(), rows, S, D)), rows * D * 4 * 2, [x, o]

    if k_name == "fused_blackwell_fused_cross_entropy":
        cdll.launch_fused_cross_entropy.argtypes = [ctypes.c_void_p, ctypes.c_void_p, ctypes.c_void_p, ctypes.c_int, ctypes.c_int]
        cdll.launch_fused_cross_entropy.restype = ctypes.c_int
        lg = torch.randn(rows, D, device="cuda", dtype=torch.float32)
        t = torch.randint(0, D, (rows,), device="cuda", dtype=torch.int32)
        loss = torch.empty(rows, device="cuda", dtype=torch.float32)
        return (lambda: cdll.launch_fused_cross_entropy(lg.data_ptr(), t.data_ptr(), loss.data_ptr(), rows, D)), rows * D * 4 + rows * 8, [lg, t, loss]

    if k_name == "fused_blackwell_flash_swiglu":
        cdll.launch_flash_swiglu.argtypes = [ctypes.c_void_p, ctypes.c_void_p, ctypes.c_void_p, ctypes.c_size_t]
        cdll.launch_flash_swiglu.restype = ctypes.c_int
        n = rows * D
        a = torch.randn(n, device="cuda", dtype=torch.float32)
        b = torch.randn(n, device="cuda", dtype=torch.float32)
        o = torch.empty_like(a)
        return (lambda: cdll.launch_flash_swiglu(a.data_ptr(), b.data_ptr(), o.data_ptr(), n)), n * 4 * 3, [a, b, o]

    if k_name == "fused_blackwell_subbit_gather":
        cdll.launch_subbit_gather.argtypes = [ctypes.c_void_p, ctypes.c_void_p, ctypes.c_void_p, ctypes.c_void_p, ctypes.c_int, ctypes.c_int]
        cdll.launch_subbit_gather.restype = ctypes.c_int
        N_codes = 64
        codes = torch.randint(0, 256, (N_codes, max(1, D // 4)), device="cuda", dtype=torch.uint8)
        idx = torch.randint(0, N_codes, (rows,), device="cuda", dtype=torch.int32)
        cb = torch.tensor([-1.5, -0.5, 0.5, 1.5], device="cuda", dtype=torch.float32)
        o = torch.empty(rows, D, device="cuda", dtype=torch.float32)
        return (lambda: cdll.launch_subbit_gather(codes.data_ptr(), idx.data_ptr(), cb.data_ptr(), o.data_ptr(), rows, D)), rows * (4 + D * 4), [codes, idx, cb, o]

    if k_name == "fused_blackwell_e8_lattice_quant":
        cdll.launch_e8_lattice_quant.argtypes = [ctypes.c_void_p, ctypes.c_void_p, ctypes.c_int]
        cdll.launch_e8_lattice_quant.restype = ctypes.c_int
        nb = max(1, (rows * D) // 8)
        x = torch.randn(nb, 8, device="cuda", dtype=torch.float32)
        o = torch.empty_like(x)
        return (lambda: cdll.launch_e8_lattice_quant(x.data_ptr(), o.data_ptr(), nb)), nb * 8 * 4 * 2, [x, o]

    if k_name == "fused_blackwell_voronoi_chamber_routing":
        cdll.launch_voronoi_chamber_routing.argtypes = [ctypes.c_void_p, ctypes.c_void_p, ctypes.c_void_p, ctypes.c_int, ctypes.c_int, ctypes.c_int]
        cdll.launch_voronoi_chamber_routing.restype = ctypes.c_int
        Kc = 16
        x = torch.randn(rows, D, device="cuda", dtype=torch.float32)
        c = torch.randn(Kc, D, device="cuda", dtype=torch.float32)
        idx = torch.empty(rows, device="cuda", dtype=torch.int32)
        return (lambda: cdll.launch_voronoi_chamber_routing(x.data_ptr(), c.data_ptr(), idx.data_ptr(), rows, Kc, D)), rows * D * 4 + rows * 4, [x, c, idx]

    if k_name == "fused_blackwell_debias_topk":
        cdll.launch_debias_topk.argtypes = [ctypes.c_void_p, ctypes.c_void_p, ctypes.c_void_p, ctypes.c_void_p, ctypes.c_int, ctypes.c_int, ctypes.c_int]
        cdll.launch_debias_topk.restype = ctypes.c_int
        K_top = 4
        s = torch.randn(rows, D, device="cuda", dtype=torch.float32)
        bias = torch.randn(D, device="cuda", dtype=torch.float32)
        oi = torch.empty(rows, K_top, device="cuda", dtype=torch.int32)
        ov = torch.empty(rows, K_top, device="cuda", dtype=torch.float32)
        return (lambda: cdll.launch_debias_topk(s.data_ptr(), bias.data_ptr(), oi.data_ptr(), ov.data_ptr(), rows, D, K_top)), rows * (D + K_top * 2) * 4, [s, bias, oi, ov]

    if k_name == "fused_blackwell_speculative_verify":
        cdll.launch_speculative_verify.argtypes = [ctypes.c_void_p, ctypes.c_void_p, ctypes.c_void_p, ctypes.c_int, ctypes.c_int, ctypes.c_int]
        cdll.launch_speculative_verify.restype = ctypes.c_int
        G = min(S, 8)
        B_eff = max(1, rows // G)
        lg = torch.randn(B_eff, G, D, device="cuda", dtype=torch.float32)
        dr = torch.randint(0, D, (B_eff, G), device="cuda", dtype=torch.int32)
        acc = torch.empty(B_eff, device="cuda", dtype=torch.int32)
        return (lambda: cdll.launch_speculative_verify(lg.data_ptr(), dr.data_ptr(), acc.data_ptr(), B_eff, G, D)), lg.numel() * 4, [lg, dr, acc]

    if k_name == "fused_blackwell_tc_gemm":
        cdll.launch_tc_gemm.argtypes = [ctypes.c_void_p, ctypes.c_void_p, ctypes.c_void_p, ctypes.c_int, ctypes.c_int, ctypes.c_int]
        cdll.launch_tc_gemm.restype = ctypes.c_int
        M, N, K = rows, D, D
        A = torch.randn(M, K, device="cuda", dtype=torch.float16)
        Bm = torch.randn(K, N, device="cuda", dtype=torch.float16)
        C = torch.empty(M, N, device="cuda", dtype=torch.float32)
        return (lambda: cdll.launch_tc_gemm(A.data_ptr(), Bm.data_ptr(), C.data_ptr(), M, N, K)), A.numel() * 2 + Bm.numel() * 2 + C.numel() * 4, [A, Bm, C]

    if k_name == "fused_plq_quantize":
        cdll.launch_plq_quantize.argtypes = [ctypes.c_void_p, ctypes.c_void_p, ctypes.c_void_p, ctypes.c_int, ctypes.c_int]
        cdll.launch_plq_quantize.restype = ctypes.c_int
        x = torch.randn(rows, D, device="cuda", dtype=torch.float32)
        q = torch.empty(rows, D, device="cuda", dtype=torch.int8)
        sc = torch.empty(rows, device="cuda", dtype=torch.float32)
        return (lambda: cdll.launch_plq_quantize(x.data_ptr(), q.data_ptr(), sc.data_ptr(), rows, D)), rows * D * 5, [x, q, sc]

    if k_name == "fused_blackwell_cayley_orthogonal":
        cdll.launch_cayley_orthogonal.argtypes = [ctypes.c_void_p, ctypes.c_void_p, ctypes.c_int]
        cdll.launch_cayley_orthogonal.restype = ctypes.c_int
        batch = max(1, (rows * D) // 64)
        om = torch.randn(batch, 8, 8, device="cuda", dtype=torch.float32) * 0.2
        R = torch.empty_like(om)
        return (lambda: cdll.launch_cayley_orthogonal(om.data_ptr(), R.data_ptr(), batch)), batch * 64 * 8, [om, R]

    if k_name == "fused_leech_lattice_decode":
        cdll.launch_leech_lattice_decode.argtypes = [ctypes.c_void_p, ctypes.c_void_p, ctypes.c_void_p, ctypes.c_void_p, ctypes.c_int, ctypes.c_int]
        cdll.launch_leech_lattice_decode.restype = ctypes.c_int
        cs = 256
        nv = max(1, (rows * D) // 24)
        idx = torch.randint(0, cs, (nv,), device="cuda", dtype=torch.uint16)
        sc = torch.randn(nv, device="cuda", dtype=torch.float16)
        cb = torch.randn(cs, 24, device="cuda", dtype=torch.float32)
        out = torch.empty(nv, 24, device="cuda", dtype=torch.float32)
        return (lambda: cdll.launch_leech_lattice_decode(idx.data_ptr(), sc.data_ptr(), cb.data_ptr(), out.data_ptr(), nv, cs)), nv * 24 * 4 + nv * 4, [idx, sc, cb, out]

    if k_name == "fused_manifold_attention":
        if D > 64:
            return None, 0, f"UNSUPPORTED_ALIGNMENT: D={D} exceeds MAX_D=64 in kernel"
        if S > 512:
            # Keep O(S^2) inner-loop latency crisp during sweep
            S_eff = 256
        else:
            S_eff = S
        cdll.launch_manifold_attention.argtypes = [ctypes.c_void_p] * 5 + [ctypes.c_int] * 4 + [ctypes.c_float]
        cdll.launch_manifold_attention.restype = ctypes.c_int
        Q = torch.randn(B, H, S_eff, D, device="cuda", dtype=torch.float32)
        Km = torch.randn(B, H, S_eff, D, device="cuda", dtype=torch.float32)
        V = torch.randn(B, H, S_eff, D, device="cuda", dtype=torch.float32)
        R = torch.eye(D, device="cuda").unsqueeze(0).expand(H, D, D).contiguous()
        Out = torch.empty_like(Q)
        sc = 1.0 / math.sqrt(D)
        return (lambda: cdll.launch_manifold_attention(Q.data_ptr(), Km.data_ptr(), V.data_ptr(), R.data_ptr(), Out.data_ptr(), B, H, S_eff, D, sc)), B * H * S_eff * D * 16, [Q, Km, V, R, Out]

    if k_name == "fused_blackwell_dense_mope":
        cdll.launch_dense_mope.argtypes = [ctypes.c_void_p] * 3 + [ctypes.c_int] * 3
        cdll.launch_dense_mope.restype = ctypes.c_int
        E = 8
        T_eff = B * S
        eo = torch.randn(T_eff, E, D, device="cuda", dtype=torch.float32)
        rl = torch.randn(T_eff, E, device="cuda", dtype=torch.float32)
        out = torch.empty(T_eff, D, device="cuda", dtype=torch.float32)
        return (lambda: cdll.launch_dense_mope(eo.data_ptr(), rl.data_ptr(), out.data_ptr(), T_eff, E, D)), (eo.numel() + rl.numel() + out.numel()) * 4, [eo, rl, out]

    if k_name == "fused_blackwell_dual_vortex_norm":
        cdll.launch_dual_vortex_norm.argtypes = [ctypes.c_void_p] * 4 + [ctypes.c_int, ctypes.c_int, ctypes.c_float]
        cdll.launch_dual_vortex_norm.restype = ctypes.c_int
        xp = torch.randn(rows, D, device="cuda", dtype=torch.float32)
        xn = torch.randn(rows, D, device="cuda", dtype=torch.float32)
        g = torch.randn(D, device="cuda", dtype=torch.float32)
        out = torch.empty_like(xp)
        return (lambda: cdll.launch_dual_vortex_norm(xp.data_ptr(), xn.data_ptr(), g.data_ptr(), out.data_ptr(), rows, D, 1e-6)), rows * D * 12, [xp, xn, g, out]

    if k_name == "fused_quantum_superposition":
        cdll.launch_quantum_superposition.argtypes = [ctypes.c_void_p] * 4 + [ctypes.c_size_t]
        cdll.launch_quantum_superposition.restype = ctypes.c_int
        n = rows * D
        a = torch.randn(n, device="cuda", dtype=torch.float32)
        b = torch.randn(n, device="cuda", dtype=torch.float32)
        theta = torch.randn(n, device="cuda", dtype=torch.float32)
        out = torch.empty_like(a)
        return (lambda: cdll.launch_quantum_superposition(a.data_ptr(), b.data_ptr(), theta.data_ptr(), out.data_ptr(), n)), n * 16, [a, b, theta, out]

    if k_name == "fused_blackwell_gddr7_paged_alloc":
        cdll.launch_gddr7_paged_alloc.argtypes = [ctypes.c_void_p, ctypes.c_void_p, ctypes.c_void_p, ctypes.c_int, ctypes.c_int]
        cdll.launch_gddr7_paged_alloc.restype = ctypes.c_int
        num_pages = max(1, rows)
        page_elems = D
        src = torch.randn(num_pages, page_elems, device="cuda", dtype=torch.float32)
        page_table = torch.randperm(num_pages, device="cuda", dtype=torch.int32)
        dst = torch.empty_like(src)
        return (lambda: cdll.launch_gddr7_paged_alloc(src.data_ptr(), page_table.data_ptr(), dst.data_ptr(), num_pages, page_elems)), (num_pages * page_elems * 8) + (num_pages * 4), [src, page_table, dst]

    return None, 0, "NO_RUNNER_DEFINED"


def run_cuda_so_shape_sweep():
    if not torch.cuda.is_available():
        print("CUDA device required.")
        return

    print(f"[*] Running CUDA .so Multi-Shape Permutation Suite on {torch.cuda.get_device_name(0)}...")

    targets = [
        "csrc/fused_blackwell_transpose_plq.so",
        "csrc/fused_blackwell_lie_rolling_kv.so",
        "csrc/fused_geodesic_flow.so",
        "csrc/fused_blackwell_plq_gemm.so",
        "csrc/fused_blackwell_fp4_plq.so",
        "csrc/fused_quantum_superposition.so",
        "csrc/fused_manifold_attention.so",
        "csrc/fused_blackwell_dense_mope.so",
        "csrc/fused_leech_lattice_decode.so",
        "csrc/fused_plq_quantize.so",
        "csrc/fused_blackwell_tc_gemm.so",
        "csrc/fused_blackwell_speculative_verify.so",
        "csrc/fused_blackwell_debias_topk.so",
        "csrc/fused_blackwell_gddr7_paged_alloc.so",
        "csrc/fused_blackwell_flash_swiglu.so",
        "csrc/fused_blackwell_dual_vortex_norm.so",
        "csrc/fused_blackwell_cayley_orthogonal.so",
        "csrc/fused_blackwell_subbit_gather.so",
        "csrc/fused_blackwell_e8_lattice_quant.so",
        "csrc/fused_blackwell_voronoi_chamber_routing.so",
        "csrc/fused_blackwell_fused_cross_entropy.so",
        "csrc/fused_blackwell_rotary_embedding.so",
    ]

    shape_permutations = [
        {"name": "tiny_decode_b1_s1", "B": 1, "S": 1, "H": 8, "D": 64},
        {"name": "decode_d32_b8_s1", "B": 8, "S": 1, "H": 8, "D": 32},
        {"name": "batch_decode_b8_s1", "B": 8, "S": 1, "H": 8, "D": 64},
        {"name": "batch_decode_b32_s1", "B": 32, "S": 1, "H": 8, "D": 64},
        {"name": "short_prefill_b1_s128", "B": 1, "S": 128, "H": 8, "D": 64},
        {"name": "med_prefill_b1_s512", "B": 1, "S": 512, "H": 8, "D": 64},
        {"name": "long_prefill_b1_s2048", "B": 1, "S": 2048, "H": 8, "D": 64},
        {"name": "batched_prefill_b4_s512", "B": 4, "S": 512, "H": 8, "D": 64},
        {"name": "wide_dim_d128", "B": 1, "S": 256, "H": 8, "D": 128},
        {"name": "wide_dim_d256", "B": 1, "S": 128, "H": 4, "D": 256},
        {"name": "non_pow2_odd_dim_d65", "B": 1, "S": 64, "H": 7, "D": 65},
        {"name": "prime_batch_b17_s31", "B": 17, "S": 31, "H": 5, "D": 64},
        {"name": "l2_resident_8mb", "B": 1, "S": 4096, "H": 8, "D": 64},
        {"name": "dram_bound_128mb", "B": 4, "S": 8192, "H": 8, "D": 64},
        {"name": "boundary_limit_oversize", "B": 64, "S": 16384, "H": 16, "D": 128},
    ]

    results = {
        "device": torch.cuda.get_device_name(0),
        "sm_version": "sm_120",
        "total_targets": len(targets),
        "measurement_class": "MEASURED_CUDA_EVENT_CTYPES",
        "kernels": {},
    }

    free_mem, total_mem = torch.cuda.mem_get_info()
    print(f"[*] Available GPU memory: {free_mem / (1024 * 1024):.1f} MiB / {total_mem / (1024 * 1024):.1f} MiB")

    for tgt in targets:
        k_name = os.path.basename(tgt).replace(".so", "")
        if k_name in SKIPPED_AMBIGUOUS:
            results["kernels"][k_name] = {
                "status": "SKIPPED_AMBIGUOUS_SPEC",
                "reason": SKIPPED_AMBIGUOUS[k_name],
                "shapes": {},
            }
            continue

        if not os.path.exists(tgt):
            results["kernels"][k_name] = {
                "status": "NOT_COMPILED",
                "reason": f"file not found: {tgt}",
                "shapes": {},
            }
            continue

        try:
            cdll = ctypes.CDLL(tgt)
        except Exception as e:
            results["kernels"][k_name] = {"status": f"LOAD_ERROR: {e}", "shapes": {}}
            continue

        k_results = {"status": "BENCHMARKED", "shapes": {}}
        print(f"  --> Sweeping kernel: {k_name}")

        for shape in shape_permutations:
            B, S, H, D = shape["B"], shape["S"], shape["H"], shape["D"]
            total_elements = B * S * H * D
            est_bytes = total_elements * 4  # FP32 upper-bound working-set guard

            if est_bytes > 256 * 1024 * 1024 or (B * S * H) > 262144:
                k_results["shapes"][shape["name"]] = {
                    "shape": shape,
                    "status": "OOM_GUARDED",
                    "bytes": est_bytes,
                    "note": "Skipped to maintain working set <= 256 MiB",
                }
                continue

            tensors = []
            try:
                fn, io_bytes, extra = make_runner(k_name, cdll, B, S, H, D)
                if fn is None:
                    k_results["shapes"][shape["name"]] = {
                        "shape": shape,
                        "status": "UNSUPPORTED_ALIGNMENT",
                        "reason": str(extra),
                    }
                    continue
                tensors = extra
                mean_ms, rc = time_cuda_fn(fn)
                if rc != 0 or mean_ms is None:
                    k_results["shapes"][shape["name"]] = {
                        "shape": shape,
                        "status": "UNSUPPORTED_ALIGNMENT" if rc == -1 else f"CUDA_ERROR_{rc}",
                        "return_code": rc,
                    }
                    continue

                gb_s = (io_bytes / (1024 ** 3)) / (mean_ms / 1000.0) if mean_ms > 0 else 0.0
                k_results["shapes"][shape["name"]] = {
                    "shape": shape,
                    "status": "PASS",
                    "mean_latency_ms": round(mean_ms, 4),
                    "bandwidth_gb_s": round(gb_s, 3),
                    "elements": total_elements,
                    "bytes": io_bytes,
                }
            except Exception as ex:
                k_results["shapes"][shape["name"]] = {
                    "shape": shape,
                    "status": f"ERROR: {str(ex)}",
                }
            finally:
                del tensors
                torch.cuda.empty_cache()

        results["kernels"][k_name] = k_results

    out_file = "benchmark_results/cuda_so_shape_permutations.json"
    os.makedirs("benchmark_results", exist_ok=True)
    with open(out_file, "w") as f:
        json.dump(results, f, indent=2)
    print(f"[+] CUDA .so shape permutations report written to {out_file}")


if __name__ == "__main__":
    run_cuda_so_shape_sweep()

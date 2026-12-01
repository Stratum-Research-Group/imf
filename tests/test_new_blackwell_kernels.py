"""tests/test_new_blackwell_kernels.py
Correctness and boundary tests for the 15 compiled SM 12.0 CUDA .so kernels
built by scripts/build_new_kernels.py.
"""

import ctypes
import math
import torch
import torch.nn.functional as F
import pytest


@pytest.fixture(autouse=True)
def _require_cuda():
    if not torch.cuda.is_available():
        pytest.skip("CUDA unavailable")


def test_rotary_embedding():
    lib = ctypes.CDLL("csrc/fused_blackwell_rotary_embedding.so")
    lib.launch_rotary_embedding.argtypes = [ctypes.c_void_p, ctypes.c_void_p, ctypes.c_int, ctypes.c_int, ctypes.c_int]
    lib.launch_rotary_embedding.restype = ctypes.c_int

    B, S, D = 2, 16, 64
    x = torch.randn(B * S, D, device="cuda", dtype=torch.float32)
    o = torch.empty_like(x)
    rc = lib.launch_rotary_embedding(x.data_ptr(), o.data_ptr(), B * S, S, D)
    torch.cuda.synchronize()
    assert rc == 0

    half = D // 2
    pos = (torch.arange(B * S, device="cuda") % S).float().unsqueeze(1)
    freq = 10000.0 ** (-2.0 * torch.arange(half, device="cuda").float() / D)
    ang = pos * freq.unsqueeze(0)
    c, s = torch.cos(ang), torch.sin(ang)
    x1, x2 = x[:, :half], x[:, half:]
    ref = torch.cat([x1 * c - x2 * s, x2 * c + x1 * s], dim=1)
    assert (o - ref).abs().max().item() < 1e-4
    # Boundary rejection on odd D
    assert lib.launch_rotary_embedding(x.data_ptr(), o.data_ptr(), B * S, S, 65) == -1


def test_fused_cross_entropy():
    lib = ctypes.CDLL("csrc/fused_blackwell_fused_cross_entropy.so")
    lib.launch_fused_cross_entropy.argtypes = [ctypes.c_void_p, ctypes.c_void_p, ctypes.c_void_p, ctypes.c_int, ctypes.c_int]
    lib.launch_fused_cross_entropy.restype = ctypes.c_int

    rows, V = 32, 500
    lg = torch.randn(rows, V, device="cuda", dtype=torch.float32)
    t = torch.randint(0, V, (rows,), device="cuda", dtype=torch.int32)
    loss = torch.empty(rows, device="cuda", dtype=torch.float32)
    assert lib.launch_fused_cross_entropy(lg.data_ptr(), t.data_ptr(), loss.data_ptr(), rows, V) == 0
    torch.cuda.synchronize()
    ref = F.cross_entropy(lg, t.long(), reduction="none")
    assert (loss - ref).abs().max().item() < 1e-4
    assert lib.launch_fused_cross_entropy(lg.data_ptr(), t.data_ptr(), loss.data_ptr(), 0, V) == -1


def test_flash_swiglu():
    lib = ctypes.CDLL("csrc/fused_blackwell_flash_swiglu.so")
    lib.launch_flash_swiglu.argtypes = [ctypes.c_void_p, ctypes.c_void_p, ctypes.c_void_p, ctypes.c_size_t]
    lib.launch_flash_swiglu.restype = ctypes.c_int

    a = torch.randn(8192, device="cuda", dtype=torch.float32)
    b = torch.randn(8192, device="cuda", dtype=torch.float32)
    o = torch.empty_like(a)
    assert lib.launch_flash_swiglu(a.data_ptr(), b.data_ptr(), o.data_ptr(), a.numel()) == 0
    torch.cuda.synchronize()
    ref = F.silu(a) * b
    assert (o - ref).abs().max().item() < 1e-5
    assert lib.launch_flash_swiglu(a.data_ptr(), b.data_ptr(), o.data_ptr(), 0) == -1


def test_subbit_gather():
    lib = ctypes.CDLL("csrc/fused_blackwell_subbit_gather.so")
    lib.launch_subbit_gather.argtypes = [ctypes.c_void_p, ctypes.c_void_p, ctypes.c_void_p, ctypes.c_void_p, ctypes.c_int, ctypes.c_int]
    lib.launch_subbit_gather.restype = ctypes.c_int

    N_codes, M, D = 64, 32, 64
    codes = torch.randint(0, 256, (N_codes, D // 4), device="cuda", dtype=torch.uint8)
    idx = torch.randint(0, N_codes, (M,), device="cuda", dtype=torch.int32)
    cb = torch.tensor([-1.5, -0.5, 0.5, 1.5], device="cuda", dtype=torch.float32)
    o = torch.empty(M, D, device="cuda", dtype=torch.float32)
    assert lib.launch_subbit_gather(codes.data_ptr(), idx.data_ptr(), cb.data_ptr(), o.data_ptr(), M, D) == 0
    torch.cuda.synchronize()
    sel = codes[idx.long()]
    nib = torch.stack([((sel >> (2 * k)) & 3) for k in range(4)], dim=-1).view(M, D).long()
    ref = cb[nib]
    assert (o - ref).abs().max().item() == 0.0
    assert lib.launch_subbit_gather(codes.data_ptr(), idx.data_ptr(), cb.data_ptr(), o.data_ptr(), M, 65) == -1


def test_e8_lattice_quant():
    lib = ctypes.CDLL("csrc/fused_blackwell_e8_lattice_quant.so")
    lib.launch_e8_lattice_quant.argtypes = [ctypes.c_void_p, ctypes.c_void_p, ctypes.c_int]
    lib.launch_e8_lattice_quant.restype = ctypes.c_int

    nb = 256
    x = torch.randn(nb, 8, device="cuda", dtype=torch.float32) * 1.5
    o = torch.empty_like(x)
    assert lib.launch_e8_lattice_quant(x.data_ptr(), o.data_ptr(), nb) == 0
    torch.cuda.synchronize()
    # Check valid E8 coset: either all int & even sum OR all half-int & even sum of shifted
    oc = o.cpu()
    is_int = ((oc - oc.round()).abs().max(dim=1).values < 1e-5)
    even_sum = (oc.sum(dim=1).round().int() % 2 == 0)
    assert bool((is_int & even_sum | (~is_int & even_sum)).all())


def test_voronoi_chamber_routing():
    lib = ctypes.CDLL("csrc/fused_blackwell_voronoi_chamber_routing.so")
    lib.launch_voronoi_chamber_routing.argtypes = [ctypes.c_void_p, ctypes.c_void_p, ctypes.c_void_p, ctypes.c_int, ctypes.c_int, ctypes.c_int]
    lib.launch_voronoi_chamber_routing.restype = ctypes.c_int

    T, Kc, D = 64, 16, 32
    x = torch.randn(T, D, device="cuda", dtype=torch.float32)
    c = torch.randn(Kc, D, device="cuda", dtype=torch.float32)
    idx = torch.empty(T, device="cuda", dtype=torch.int32)
    assert lib.launch_voronoi_chamber_routing(x.data_ptr(), c.data_ptr(), idx.data_ptr(), T, Kc, D) == 0
    torch.cuda.synchronize()
    ref = (x @ c.T).argmax(dim=-1).int()
    assert torch.equal(idx, ref)


def test_debias_topk():
    lib = ctypes.CDLL("csrc/fused_blackwell_debias_topk.so")
    lib.launch_debias_topk.argtypes = [ctypes.c_void_p, ctypes.c_void_p, ctypes.c_void_p, ctypes.c_void_p, ctypes.c_int, ctypes.c_int, ctypes.c_int]
    lib.launch_debias_topk.restype = ctypes.c_int

    R, V, K = 32, 64, 4
    s = torch.randn(R, V, device="cuda", dtype=torch.float32)
    bias = torch.randn(V, device="cuda", dtype=torch.float32)
    oi = torch.empty(R, K, device="cuda", dtype=torch.int32)
    ov = torch.empty(R, K, device="cuda", dtype=torch.float32)
    assert lib.launch_debias_topk(s.data_ptr(), bias.data_ptr(), oi.data_ptr(), ov.data_ptr(), R, V, K) == 0
    torch.cuda.synchronize()
    ref_v, ref_i = torch.topk(s - bias.unsqueeze(0), K, dim=-1)
    assert torch.equal(oi, ref_i.int())
    assert (ov - ref_v).abs().max().item() < 1e-5
    assert lib.launch_debias_topk(s.data_ptr(), bias.data_ptr(), oi.data_ptr(), ov.data_ptr(), R, V, 9) == -1


def test_speculative_verify():
    lib = ctypes.CDLL("csrc/fused_blackwell_speculative_verify.so")
    lib.launch_speculative_verify.argtypes = [ctypes.c_void_p, ctypes.c_void_p, ctypes.c_void_p, ctypes.c_int, ctypes.c_int, ctypes.c_int]
    lib.launch_speculative_verify.restype = ctypes.c_int

    B, G, V = 16, 6, 128
    lg = torch.randn(B, G, V, device="cuda", dtype=torch.float32)
    greedy = lg.argmax(dim=-1).int()
    dr = greedy.clone()
    dr[:, 3:] = (dr[:, 3:] + 1) % V  # mismatch at position 3
    acc = torch.empty(B, device="cuda", dtype=torch.int32)
    assert lib.launch_speculative_verify(lg.data_ptr(), dr.data_ptr(), acc.data_ptr(), B, G, V) == 0
    torch.cuda.synchronize()
    assert torch.all(acc == 3)


def test_tc_gemm():
    lib = ctypes.CDLL("csrc/fused_blackwell_tc_gemm.so")
    lib.launch_tc_gemm.argtypes = [ctypes.c_void_p, ctypes.c_void_p, ctypes.c_void_p, ctypes.c_int, ctypes.c_int, ctypes.c_int]
    lib.launch_tc_gemm.restype = ctypes.c_int

    M, N, K = 64, 64, 64
    A = torch.randn(M, K, device="cuda", dtype=torch.float16)
    B = torch.randn(K, N, device="cuda", dtype=torch.float16)
    C = torch.empty(M, N, device="cuda", dtype=torch.float32)
    assert lib.launch_tc_gemm(A.data_ptr(), B.data_ptr(), C.data_ptr(), M, N, K) == 0
    torch.cuda.synchronize()
    ref = (A.float() @ B.float())
    assert (C - ref).abs().max().item() < 5e-2
    assert lib.launch_tc_gemm(A.data_ptr(), B.data_ptr(), C.data_ptr(), 65, N, K) == -1


def test_plq_quantize():
    lib = ctypes.CDLL("csrc/fused_plq_quantize.so")
    lib.launch_plq_quantize.argtypes = [ctypes.c_void_p, ctypes.c_void_p, ctypes.c_void_p, ctypes.c_int, ctypes.c_int]
    lib.launch_plq_quantize.restype = ctypes.c_int

    rows, D = 32, 128
    x = torch.randn(rows, D, device="cuda", dtype=torch.float32)
    q = torch.empty(rows, D, device="cuda", dtype=torch.int8)
    sc = torch.empty(rows, device="cuda", dtype=torch.float32)
    assert lib.launch_plq_quantize(x.data_ptr(), q.data_ptr(), sc.data_ptr(), rows, D) == 0
    torch.cuda.synchronize()
    deq = q.float() * sc.unsqueeze(1)
    assert (deq - x).abs().max().item() <= sc.max().item() * 0.55 + 1e-4


def test_cayley_orthogonal():
    lib = ctypes.CDLL("csrc/fused_blackwell_cayley_orthogonal.so")
    lib.launch_cayley_orthogonal.argtypes = [ctypes.c_void_p, ctypes.c_void_p, ctypes.c_int]
    lib.launch_cayley_orthogonal.restype = ctypes.c_int

    B = 32
    M = torch.randn(B, 8, 8, device="cuda", dtype=torch.float32) * 0.3
    omega = 0.5 * (M - M.transpose(-1, -2))
    R = torch.empty_like(omega)
    assert lib.launch_cayley_orthogonal(omega.data_ptr(), R.data_ptr(), B) == 0
    torch.cuda.synchronize()
    eye = torch.eye(8, device="cuda").unsqueeze(0).expand(B, 8, 8)
    ortho_err = (torch.bmm(R.transpose(-1, -2), R) - eye).abs().max().item()
    assert ortho_err < 1e-5


def test_leech_lattice_decode():
    lib = ctypes.CDLL("csrc/fused_leech_lattice_decode.so")
    lib.launch_leech_lattice_decode.argtypes = [ctypes.c_void_p, ctypes.c_void_p, ctypes.c_void_p, ctypes.c_void_p, ctypes.c_int, ctypes.c_int]
    lib.launch_leech_lattice_decode.restype = ctypes.c_int

    nv, cs = 64, 256
    idx = torch.randint(0, cs, (nv,), device="cuda", dtype=torch.uint16)
    scales = torch.randn(nv, device="cuda", dtype=torch.float16)
    cb = torch.randn(cs, 24, device="cuda", dtype=torch.float32)
    out = torch.empty(nv, 24, device="cuda", dtype=torch.float32)
    assert lib.launch_leech_lattice_decode(idx.data_ptr(), scales.data_ptr(), cb.data_ptr(), out.data_ptr(), nv, cs) == 0
    torch.cuda.synchronize()
    ref = cb[idx.long()] * scales.float().unsqueeze(1)
    assert (out - ref).abs().max().item() < 1e-5


def test_manifold_attention():
    lib = ctypes.CDLL("csrc/fused_manifold_attention.so")
    lib.launch_manifold_attention.argtypes = [ctypes.c_void_p]*5 + [ctypes.c_int]*4 + [ctypes.c_float]
    lib.launch_manifold_attention.restype = ctypes.c_int

    B, H, S, D = 2, 4, 32, 16
    Q = torch.randn(B, H, S, D, device="cuda", dtype=torch.float32)
    K = torch.randn(B, H, S, D, device="cuda", dtype=torch.float32)
    V = torch.randn(B, H, S, D, device="cuda", dtype=torch.float32)
    R, _ = torch.linalg.qr(torch.randn(H, D, D, device="cuda", dtype=torch.float32))
    R = R.contiguous()
    Out = torch.empty_like(Q)
    sc = 1.0 / math.sqrt(D)
    assert lib.launch_manifold_attention(Q.data_ptr(), K.data_ptr(), V.data_ptr(), R.data_ptr(), Out.data_ptr(), B, H, S, D, sc) == 0
    torch.cuda.synchronize()
    q_rot = torch.einsum("hdc,bhsc->bhsd", R, Q)
    ref = F.scaled_dot_product_attention(q_rot, K, V, is_causal=False, scale=sc)
    assert (Out - ref).abs().max().item() < 1e-4


def test_dense_mope():
    lib = ctypes.CDLL("csrc/fused_blackwell_dense_mope.so")
    lib.launch_dense_mope.argtypes = [ctypes.c_void_p]*3 + [ctypes.c_int]*3
    lib.launch_dense_mope.restype = ctypes.c_int

    T, E, D = 16, 8, 64
    eo = torch.randn(T, E, D, device="cuda", dtype=torch.float32)
    rl = torch.randn(T, E, device="cuda", dtype=torch.float32)
    out = torch.empty(T, D, device="cuda", dtype=torch.float32)
    assert lib.launch_dense_mope(eo.data_ptr(), rl.data_ptr(), out.data_ptr(), T, E, D) == 0
    torch.cuda.synchronize()
    w = torch.softmax(rl, dim=-1).unsqueeze(-1)
    ref = (eo * w).sum(dim=1)
    assert (out - ref).abs().max().item() < 1e-5


def test_dual_vortex_norm():
    lib = ctypes.CDLL("csrc/fused_blackwell_dual_vortex_norm.so")
    lib.launch_dual_vortex_norm.argtypes = [ctypes.c_void_p]*4 + [ctypes.c_int, ctypes.c_int, ctypes.c_float]
    lib.launch_dual_vortex_norm.restype = ctypes.c_int

    rows, D, eps = 32, 64, 1e-6
    xp = torch.randn(rows, D, device="cuda", dtype=torch.float32)
    xn = torch.randn(rows, D, device="cuda", dtype=torch.float32)
    g = torch.randn(D, device="cuda", dtype=torch.float32)
    out = torch.empty_like(xp)
    assert lib.launch_dual_vortex_norm(xp.data_ptr(), xn.data_ptr(), g.data_ptr(), out.data_ptr(), rows, D, eps) == 0
    torch.cuda.synchronize()
    d = xp - xn
    ref = d * torch.rsqrt((d * d).mean(dim=-1, keepdim=True) + eps) * g.unsqueeze(0)
    assert (out - ref).abs().max().item() < 1e-5

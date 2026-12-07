import pytest
import torch

from imf.savg_pertoken_gamma import (
    HAS_TRITON,
    analytic_savg_backward_pt,
    pytorch_reference_savg_scan_pt,
    savg_scan_pertoken,
)
from triton_savg_kernel import SAVGScanFunction, pytorch_reference_savg_scan

CUDA = torch.cuda.is_available() and HAS_TRITON
needs_cuda = pytest.mark.skipif(not CUDA, reason="CUDA + Triton required")


def _inputs(B=3, T=11, D=5, dtype=torch.float64, device="cpu", seed=0, grad=False):
    g = torch.Generator().manual_seed(seed)
    mk = lambda *s: torch.randn(*s, generator=g, dtype=dtype).to(device)
    U, V, Q = mk(B, T, D), mk(B, T, D), mk(B, T, D)
    gate = torch.rand(B, T, generator=g, dtype=dtype).to(device)
    gs = (0.5 + 0.49 * torch.rand(B, T, generator=g, dtype=dtype)).to(device)
    ga = (0.5 + 0.49 * torch.rand(B, T, generator=g, dtype=dtype)).to(device)
    out = [U, V, Q, gate, gs, ga]
    if grad:
        out = [x.clone().requires_grad_(True) for x in out]
    return out


def test_constant_gamma_matches_original_reference_scan():
    U, V, Q, gate, _, _ = _inputs()
    B, T, _ = U.shape
    ours = pytorch_reference_savg_scan_pt(U, V, Q, gate, torch.full((B, T), 0.93, dtype=U.dtype), torch.full((B, T), 0.71, dtype=U.dtype))
    ref = pytorch_reference_savg_scan(U, V, Q, gate, 0.93, 0.71)
    assert torch.allclose(ours, ref, atol=1e-12)


def test_analytic_backward_matches_autograd_float64_including_gamma_grads():
    ins = _inputs(grad=True)
    out = pytorch_reference_savg_scan_pt(*ins)
    do = torch.randn_like(out)
    (out * do).sum().backward()
    auto = [x.grad for x in ins]
    ana = analytic_savg_backward_pt(*[x.detach() for x in ins], do)
    for name, a, b in zip(["dU", "dV", "dQ", "dg", "dgs", "dga"], auto, ana):
        assert torch.allclose(a, b, atol=1e-9, rtol=1e-9), name


def test_autograd_function_cpu_path_matches_reference_grads():
    ins = _inputs(grad=True)
    ref_ins = [x.detach().clone().requires_grad_(True) for x in ins]
    out = savg_scan_pertoken(*ins, use_triton=False)
    out_ref = pytorch_reference_savg_scan_pt(*ref_ins)
    assert torch.allclose(out, out_ref, atol=1e-12)
    do = torch.randn_like(out)
    (out * do).sum().backward()
    (out_ref * do).sum().backward()
    for a, b in zip(ins, ref_ins):
        assert torch.allclose(a.grad, b.grad, atol=1e-9)


def test_first_step_gamma_gradients_are_zero_by_construction():
    # S_{-1} = 0, so dL/dgs_0 and dL/dga_0 must be exactly 0.
    ins = _inputs()
    do = torch.randn(ins[0].shape, dtype=ins[0].dtype)
    *_, dgs, dga = analytic_savg_backward_pt(*ins, do)
    assert float(dgs[:, 0].abs().max()) == 0.0 and float(dga[:, 0].abs().max()) == 0.0


def test_matches_probe_learned_gamma_scan():
    from benchmarks.probes.models import SAVGLearnedGamma
    U, V, Q, gate, gs, ga = _inputs(dtype=torch.float32)
    ours = pytorch_reference_savg_scan_pt(U, V, Q, gate, gs, ga)
    assert torch.allclose(ours, SAVGLearnedGamma.scan(U, V, Q, gate, gs, ga), atol=1e-5)


@needs_cuda
@pytest.mark.parametrize("D", [5, 22, 32])      # non-power-of-two sizes exercise the masking
def test_triton_forward_matches_reference(D):
    ins = _inputs(B=2, T=17, D=D, dtype=torch.float32, device="cuda")
    out = savg_scan_pertoken(*ins, use_triton=True)
    ref = pytorch_reference_savg_scan_pt(*ins)
    assert torch.allclose(out, ref, atol=1e-4, rtol=1e-4)


@needs_cuda
@pytest.mark.parametrize("D", [5, 22, 32])
def test_triton_backward_matches_analytic_including_gamma_grads(D):
    ins = _inputs(B=2, T=17, D=D, dtype=torch.float32, device="cuda", grad=True)
    out = savg_scan_pertoken(*ins, use_triton=True)
    do = torch.randn_like(out)
    (out * do).sum().backward()
    ana = analytic_savg_backward_pt(*[x.detach() for x in ins], do)
    for name, x, b in zip(["dU", "dV", "dQ", "dg", "dgs", "dga"], ins, ana):
        err = (x.grad - b).abs().max() / (b.abs().max() + 1e-8)
        assert float(err) < 1e-3, (name, float(err))


@needs_cuda
def test_constant_gamma_triton_matches_original_triton_kernel_forward_and_backward():
    B, T, D = 2, 33, 32
    U, V, Q, gate, _, _ = _inputs(B, T, D, torch.float32, "cuda")
    mine = [x.clone().requires_grad_(True) for x in (U, V, Q, gate)]
    orig = [x.clone().requires_grad_(True) for x in (U, V, Q, gate)]
    gs = torch.full((B, T), 0.999, device="cuda")
    ga = torch.full((B, T), 0.990, device="cuda")
    o1 = savg_scan_pertoken(*mine, gs, ga, use_triton=True)
    o2 = SAVGScanFunction.apply(*orig, 0.999, 0.990, True)
    assert torch.allclose(o1, o2, atol=1e-4, rtol=1e-4)
    do = torch.randn_like(o1)
    (o1 * do).sum().backward()
    (o2 * do).sum().backward()
    for a, b in zip(mine, orig):
        assert float((a.grad - b.grad).abs().max() / (b.grad.abs().max() + 1e-8)) < 1e-3


# ---- streaming step ------------------------------------------------------------------------
from imf.savg_pertoken_gamma import savg_step_pertoken


def _stream(U, V, Q, g, gs, ga, use_triton):
    B, T, D = U.shape
    S = U.new_zeros(B, D, D)
    A = U.new_zeros(B, D, D)
    outs = []
    for t in range(T):
        o, S, A = savg_step_pertoken(U[:, t], V[:, t], Q[:, t], g[:, t], gs[:, t], ga[:, t], S, A, use_triton)
        outs.append(o)
    return torch.stack(outs, 1), S, A


def test_step_cpu_equals_scan_outputs_and_final_state():
    U, V, Q, g, gs, ga = _inputs(dtype=torch.float64)
    out, S, A = _stream(U, V, Q, g, gs, ga, use_triton=False)
    assert torch.allclose(out, pytorch_reference_savg_scan_pt(U, V, Q, g, gs, ga), atol=1e-12)
    # final state: net memory must equal what the scan holds after the last token
    ref_out_last = torch.bmm(S + A, Q[:, -1].unsqueeze(2)).squeeze(2)
    assert torch.allclose(ref_out_last, out[:, -1], atol=1e-12)


@needs_cuda
@pytest.mark.parametrize("D", [5, 22, 32])
def test_step_triton_matches_cpu_step_and_scan(D):
    ins = _inputs(B=2, T=9, D=D, dtype=torch.float32, device="cuda")
    out_k, S_k, A_k = _stream(*ins, use_triton=True)
    out_t, S_t, A_t = _stream(*ins, use_triton=False)
    assert torch.allclose(out_k, out_t, atol=1e-4, rtol=1e-4)
    assert torch.allclose(S_k, S_t, atol=1e-4, rtol=1e-4) and torch.allclose(A_k, A_t, atol=1e-4, rtol=1e-4)
    assert torch.allclose(out_k, savg_scan_pertoken(*ins, use_triton=True), atol=1e-4, rtol=1e-4)


def test_savg_scan_pertoken_bfloat16():
    if not torch.cuda.is_available():
        pytest.skip("CUDA required for Triton bf16 test")
    from imf.savg_pertoken_gamma import savg_scan_pertoken
    torch.manual_seed(0)
    B, T, D = 4, 16, 32
    U = torch.randn(B, T, D, device="cuda", dtype=torch.bfloat16, requires_grad=True)
    V = torch.randn(B, T, D, device="cuda", dtype=torch.bfloat16, requires_grad=True)
    Q = torch.randn(B, T, D, device="cuda", dtype=torch.bfloat16, requires_grad=True)
    g = (torch.rand(B, T, device="cuda", dtype=torch.bfloat16) * 0.1 + 0.89).detach().requires_grad_(True)
    gs = (torch.rand(B, T, device="cuda", dtype=torch.bfloat16) * 0.1 + 0.89).detach().requires_grad_(True)
    ga = (torch.rand(B, T, device="cuda", dtype=torch.bfloat16) * 0.1 + 0.89).detach().requires_grad_(True)
    out = savg_scan_pertoken(U, V, Q, g, gs, ga)
    assert out.shape == (B, T, D)
    assert torch.isfinite(out).all()
    out.sum().backward()
    for t in (U, V, Q, g, gs, ga):
        assert t.grad is not None and torch.isfinite(t.grad).all()

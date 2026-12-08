import pytest
import torch

from imf.savg_erase import analytic_savg_backward_erase, pytorch_reference_savg_scan_erase
from imf.savg_pertoken_gamma import pytorch_reference_savg_scan_pt


def _inputs(B=3, T=9, D=6, dtype=torch.float64, seed=0, grad=False):
    g = torch.Generator().manual_seed(seed)
    mk = lambda *s: torch.randn(*s, generator=g, dtype=dtype)
    U, V, Q = mk(B, T, D), mk(B, T, D), mk(B, T, D)
    gate = torch.rand(B, T, generator=g, dtype=dtype)
    gs = 0.5 + 0.49 * torch.rand(B, T, generator=g, dtype=dtype)
    ga = 0.5 + 0.49 * torch.rand(B, T, generator=g, dtype=dtype)
    beta = torch.rand(B, T, generator=g, dtype=dtype)
    out = [U, V, Q, gate, gs, ga, beta]
    return [x.clone().requires_grad_(True) for x in out] if grad else out


def test_beta_zero_equals_pertoken_gamma_scan():
    U, V, Q, g, gs, ga, beta = _inputs()
    out = pytorch_reference_savg_scan_erase(U, V, Q, g, gs, ga, torch.zeros_like(beta))
    assert torch.allclose(out, pytorch_reference_savg_scan_pt(U, V, Q, g, gs, ga), atol=1e-12)


def test_matches_probe_erase_scan():
    from benchmarks.probes.models import SAVGErase
    U, V, Q, g, gs, ga, beta = _inputs()
    assert torch.allclose(pytorch_reference_savg_scan_erase(U, V, Q, g, gs, ga, beta),
                          SAVGErase.scan(U, V, Q, g, gs, ga, beta), atol=1e-10)


def test_analytic_backward_matches_autograd_float64_all_seven_inputs():
    ins = _inputs(grad=True)
    out = pytorch_reference_savg_scan_erase(*ins)
    do = torch.randn_like(out)
    (out * do).sum().backward()
    ana = analytic_savg_backward_erase(*[x.detach() for x in ins], do)
    for name, x, b in zip(["dU", "dV", "dQ", "dg", "dgs", "dga", "dbeta"], ins, ana):
        assert torch.allclose(x.grad, b, atol=1e-9, rtol=1e-9), (name, float((x.grad - b).abs().max()))


def test_first_step_decay_gradients_are_zero():
    ins = _inputs()
    do = torch.randn(ins[0].shape, dtype=ins[0].dtype)
    _, _, _, _, dgs, dga, _ = analytic_savg_backward_erase(*ins, do)
    assert float(dgs[:, 0].abs().max()) == 0.0 and float(dga[:, 0].abs().max()) == 0.0


# ---- Triton kernels, autograd wrapper, streaming step -----------------------------------------
from imf.savg_erase import HAS_TRITON, savg_scan_erase, savg_step_erase
from imf.savg_pertoken_gamma import savg_scan_pertoken

CUDA = torch.cuda.is_available() and HAS_TRITON
needs_cuda = pytest.mark.skipif(not CUDA, reason="CUDA + Triton required")


def test_autograd_function_cpu_path_matches_reference_grads():
    ins = _inputs(grad=True)
    ref = [x.detach().clone().requires_grad_(True) for x in ins]
    out = savg_scan_erase(*ins, use_triton=False)
    out_ref = pytorch_reference_savg_scan_erase(*ref)
    assert torch.allclose(out, out_ref, atol=1e-12)
    do = torch.randn_like(out)
    (out * do).sum().backward()
    (out_ref * do).sum().backward()
    for a, b in zip(ins, ref):
        assert torch.allclose(a.grad, b.grad, atol=1e-9, rtol=1e-9)


def test_streaming_step_equals_scan_cpu():
    U, V, Q, g, gs, ga, beta = _inputs(dtype=torch.float64)
    B, T, D = U.shape
    S = U.new_zeros(B, D, D)
    A = U.new_zeros(B, D, D)
    outs = []
    for t in range(T):
        o, S, A = savg_step_erase(U[:, t], V[:, t], Q[:, t], g[:, t], gs[:, t], ga[:, t], beta[:, t], S, A)
        outs.append(o)
    assert torch.allclose(torch.stack(outs, 1), pytorch_reference_savg_scan_erase(U, V, Q, g, gs, ga, beta), atol=1e-12)


@needs_cuda
@pytest.mark.parametrize("D", [5, 22, 32, 64])
def test_triton_forward_matches_reference(D):
    ins = _inputs(B=2, T=70, D=D, dtype=torch.float32)
    ins = [x.cuda() for x in ins]
    out = savg_scan_erase(*ins, use_triton=True)
    assert torch.allclose(out, pytorch_reference_savg_scan_erase(*ins), atol=1e-4, rtol=1e-4)


@needs_cuda
@pytest.mark.parametrize("D", [5, 22, 32, 64])
def test_triton_backward_matches_analytic_all_inputs(D):
    ins = [x.cuda().requires_grad_(True) for x in _inputs(B=2, T=70, D=D, dtype=torch.float32)]
    out = savg_scan_erase(*ins, use_triton=True)
    do = torch.randn_like(out)
    (out * do).sum().backward()
    ana = analytic_savg_backward_erase(*[x.detach() for x in ins], do)
    for name, x, b in zip(["dU", "dV", "dQ", "dg", "dgs", "dga", "dbeta"], ins, ana):
        err = float((x.grad - b).abs().max() / (b.abs().max() + 1e-8))
        assert err < 2e-3, (name, err)


@needs_cuda
def test_beta_zero_triton_matches_pertoken_gamma_kernel_forward_and_backward():
    U, V, Q, g, gs, ga, beta = [x.cuda() for x in _inputs(B=2, T=33, D=32, dtype=torch.float32)]
    a = [x.clone().requires_grad_(True) for x in (U, V, Q, g, gs, ga)]
    b = [x.clone().requires_grad_(True) for x in (U, V, Q, g, gs, ga)]
    o1 = savg_scan_erase(*a, torch.zeros_like(beta), use_triton=True)
    o2 = savg_scan_pertoken(*b, use_triton=True)
    assert torch.allclose(o1, o2, atol=1e-4, rtol=1e-4)
    do = torch.randn_like(o1)
    (o1 * do).sum().backward()
    (o2 * do).sum().backward()
    for x, y in zip(a, b):
        assert float((x.grad - y.grad).abs().max() / (y.grad.abs().max() + 1e-8)) < 2e-3


def test_savg_scan_erase_bfloat16():
    if not torch.cuda.is_available():
        pytest.skip("CUDA required for Triton bf16 test")
    from imf.savg_erase import savg_scan_erase
    torch.manual_seed(0)
    B, T, D = 4, 16, 32
    U = torch.randn(B, T, D, device="cuda", dtype=torch.bfloat16, requires_grad=True)
    V = torch.randn(B, T, D, device="cuda", dtype=torch.bfloat16, requires_grad=True)
    Q = torch.randn(B, T, D, device="cuda", dtype=torch.bfloat16, requires_grad=True)
    g = (torch.rand(B, T, device="cuda", dtype=torch.bfloat16) * 0.1 + 0.89).detach().requires_grad_(True)
    gs = (torch.rand(B, T, device="cuda", dtype=torch.bfloat16) * 0.1 + 0.89).detach().requires_grad_(True)
    ga = (torch.rand(B, T, device="cuda", dtype=torch.bfloat16) * 0.1 + 0.89).detach().requires_grad_(True)
    beta = torch.rand(B, T, device="cuda", dtype=torch.bfloat16, requires_grad=True)
    out = savg_scan_erase(U, V, Q, g, gs, ga, beta)
    assert out.shape == (B, T, D)
    assert torch.isfinite(out).all()
    out.sum().backward()
    for t in (U, V, Q, g, gs, ga, beta):
        assert t.grad is not None and torch.isfinite(t.grad).all()

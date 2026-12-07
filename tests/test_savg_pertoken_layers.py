import pytest
import torch

from imf.savg_pertoken_gamma import pytorch_reference_savg_scan_pt
from multihead_savg import MultiHeadSAVGLayer
from triton_savg_kernel import FusedSAVGLayer, pytorch_reference_savg_scan

DEV = "cuda" if torch.cuda.is_available() else "cpu"
TOL = dict(atol=1e-4, rtol=1e-4)
B, T, D, H = 2, 10, 32, 4


def _x(seed=0, grad=False):
    g = torch.Generator().manual_seed(seed)
    return torch.randn(B, T, D, generator=g).to(DEV).requires_grad_(grad)


def _fused(**kw):
    torch.manual_seed(0)
    return FusedSAVGLayer(d_model=D, preset="decayotton_orthoplex", **kw).to(DEV)


def _mh(**kw):
    torch.manual_seed(0)
    return MultiHeadSAVGLayer(d_model=D, num_heads=H, preset="tetrahedron", **kw).to(DEV)


# ---------------------------------------------------------------- default behaviour unchanged
@pytest.mark.parametrize("make", [_fused, _mh])
def test_default_has_no_gamma_head_and_unchanged_state_dict(make):
    layer = make()
    assert layer.per_token_gamma is False
    assert not any("gamma" in k for k in layer.state_dict())


def test_fused_default_forward_equals_manual_constant_gamma_composition():
    layer = _fused()
    x = _x()
    U, V, Q = layer.W_u(x), layer.W_v(x), layer.W_q(x)
    mod = layer.connector.compute_grid_modulation(x).squeeze(-1).squeeze(-1)
    ref = layer.out_proj(torch.sigmoid(layer.W_gate(x)) * pytorch_reference_savg_scan(U, V, Q, mod, 0.999, 0.990))
    assert torch.allclose(layer(x), ref, **TOL)


# ---------------------------------------------------------------- per-token mode
def test_fused_per_token_forward_matches_manual_composition_and_trains_gamma_head():
    layer = _fused(per_token_gamma=True)
    assert hasattr(layer, "gamma_head")
    x = _x(grad=True)
    U, V, Q = layer.W_u(x), layer.W_v(x), layer.W_q(x)
    mod = layer.connector.compute_grid_modulation(x).squeeze(-1).squeeze(-1)
    gam = torch.sigmoid(layer.gamma_head(x))
    ref = layer.out_proj(torch.sigmoid(layer.W_gate(x)) * pytorch_reference_savg_scan_pt(U, V, Q, mod, gam[..., 0], gam[..., 1]))
    out = layer(x)
    assert torch.allclose(out, ref, **TOL)
    out.sum().backward()
    assert layer.gamma_head.weight.grad is not None and layer.gamma_head.weight.grad.abs().sum() > 0
    for n, p in layer.named_parameters():
        assert p.grad is not None, n


def test_fused_per_token_with_constant_head_equals_constant_gamma_layer():
    base = _fused()
    pt = _fused(per_token_gamma=True)
    pt.load_state_dict(base.state_dict(), strict=False)          # share every weight except gamma_head
    with torch.no_grad():
        pt.gamma_head.weight.zero_()
        pt.gamma_head.bias.copy_(torch.logit(torch.tensor([0.999, 0.990])))
    x = _x(seed=3)
    assert torch.allclose(pt(x), base(x), **TOL)


def test_mh_per_token_with_constant_head_equals_constant_gamma_layer():
    base = _mh()
    pt = _mh(per_token_gamma=True)
    pt.load_state_dict(base.state_dict(), strict=False)
    with torch.no_grad():
        pt.gamma_head.weight.zero_()
        pt.gamma_head.bias.copy_(torch.logit(torch.tensor([0.999, 0.990])).repeat(H))
    x = _x(seed=4)
    assert torch.allclose(pt(x), base(x), **TOL)


def test_mh_per_token_grads_reach_gamma_head_and_heads_get_distinct_decays():
    layer = _mh(per_token_gamma=True)
    x = _x(seed=5, grad=True)
    layer(x).sum().backward()
    assert layer.gamma_head.weight.grad.abs().sum() > 0
    with torch.no_grad():
        layer.gamma_head.bias.copy_(torch.tensor([2.0, 1.0, -2.0, -1.0, 0.0, 0.0, 1.0, -1.0]))
    out_a = layer(x)
    with torch.no_grad():
        layer.gamma_head.bias.copy_(torch.tensor([2.0, 1.0, -2.0, -1.0, 0.0, 0.0, 1.0, -1.0]).flip(0))
    assert not torch.allclose(out_a, layer(x))      # per-head decays matter


# ---------------------------------------------------------------- streaming parity
def _stream_fused(layer, x):
    S, A = layer.init_state(B, x.device)
    outs = []
    for t in range(T):
        o, (S, A) = layer.step(x[:, t], (S, A))
        outs.append(o)
    return torch.stack(outs, 1)


def test_fused_per_token_streaming_step_equals_full_scan():
    layer = _fused(per_token_gamma=True)
    x = _x(seed=6)
    with torch.no_grad():
        assert torch.allclose(_stream_fused(layer, x), layer(x), **TOL)


def test_mh_per_token_streaming_step_equals_full_scan():
    layer = _mh(per_token_gamma=True)
    x = _x(seed=7)
    with torch.no_grad():
        S, A = layer.init_state(B, x.device)
        outs = []
        for t in range(T):
            o, (S, A) = layer.step(x[:, t], (S, A))
            outs.append(o)
        assert torch.allclose(torch.stack(outs, 1), layer(x), **TOL)


def test_default_modes_streaming_still_matches_scan_for_both_layers():
    # guards the untouched constant-gamma path: scan with gamma 0.999/0.990 vs step()
    x = _x(seed=8)
    with torch.no_grad():
        mh = _mh()
        S, A = mh.init_state(B, x.device)
        outs = []
        for t in range(T):
            o, (S, A) = mh.step(x[:, t], (S, A))
            outs.append(o)
        assert torch.allclose(torch.stack(outs, 1), mh(x), **TOL)
        fu = _fused()
        assert torch.allclose(_stream_fused(fu, x), fu(x), **TOL)


# ---------------------------------------------------------------- erase mode
from imf.savg_erase import pytorch_reference_savg_scan_erase


@pytest.mark.parametrize("make", [_fused, _mh])
def test_erase_requires_per_token_gamma(make):
    with pytest.raises(ValueError):
        make(erase=True)


@pytest.mark.parametrize("make", [_fused, _mh])
def test_beta_head_exists_only_in_erase_mode(make):
    assert not any("beta" in k for k in make().state_dict())
    assert not any("beta" in k for k in make(per_token_gamma=True).state_dict())
    assert any("beta_head" in k for k in make(per_token_gamma=True, erase=True).state_dict())


def test_fused_erase_forward_matches_manual_composition_and_trains_beta_head():
    layer = _fused(per_token_gamma=True, erase=True)
    x = _x(seed=11, grad=True)
    U, V, Q = layer.W_u(x), layer.W_v(x), layer.W_q(x)
    mod = layer.connector.compute_grid_modulation(x).squeeze(-1).squeeze(-1)
    gam = torch.sigmoid(layer.gamma_head(x))
    beta = torch.sigmoid(layer.beta_head(x)).squeeze(-1)
    ref = layer.out_proj(torch.sigmoid(layer.W_gate(x)) * pytorch_reference_savg_scan_erase(U, V, Q, mod, gam[..., 0], gam[..., 1], beta))
    out = layer(x)
    assert torch.allclose(out, ref, **TOL)
    out.sum().backward()
    assert layer.beta_head.weight.grad.abs().sum() > 0
    for n, p in layer.named_parameters():
        assert p.grad is not None, n


@pytest.mark.parametrize("make,kw", [(_fused, {}), (_mh, {})])
def test_erase_with_beta_near_zero_equals_per_token_layer(make, kw):
    base = make(per_token_gamma=True)
    er = make(per_token_gamma=True, erase=True)
    er.load_state_dict(base.state_dict(), strict=False)
    with torch.no_grad():
        er.beta_head.weight.zero_()
        er.beta_head.bias.fill_(-40.0)
    x = _x(seed=12)
    assert torch.allclose(er(x), base(x), **TOL)


def test_mh_erase_grads_reach_beta_head():
    layer = _mh(per_token_gamma=True, erase=True)
    x = _x(seed=13, grad=True)
    layer(x).sum().backward()
    assert layer.beta_head.weight.grad.abs().sum() > 0


def test_fused_erase_streaming_step_equals_full_scan():
    layer = _fused(per_token_gamma=True, erase=True)
    x = _x(seed=14)
    with torch.no_grad():
        assert torch.allclose(_stream_fused(layer, x), layer(x), **TOL)


def test_mh_erase_streaming_step_equals_full_scan():
    layer = _mh(per_token_gamma=True, erase=True)
    x = _x(seed=15)
    with torch.no_grad():
        S, A = layer.init_state(B, x.device)
        outs = []
        for t in range(T):
            o, (S, A) = layer.step(x[:, t], (S, A))
            outs.append(o)
        assert torch.allclose(torch.stack(outs, 1), layer(x), **TOL)


def test_multihead_savg_step_int8_state():
    torch.manual_seed(0)
    device = "cuda" if torch.cuda.is_available() else "cpu"
    layer = MultiHeadSAVGLayer(d_model=64, num_heads=4, per_token_gamma=True, erase=True).to(device).eval()
    x = torch.randn(2, 16, 64, device=device)
    with torch.no_grad():
        st_fp = layer.init_state(2, device=device, dtype=x.dtype)
        st_q8 = layer.init_state(2, device=device, dtype=x.dtype)
        for t in range(x.shape[1]):
            y_fp, st_fp = layer.step(x[:, t, :], st_fp, int8_state=False)
            y_q8, st_q8 = layer.step(x[:, t, :], st_q8, int8_state=True)
        cos = torch.nn.functional.cosine_similarity(y_fp, y_q8, dim=-1).mean().item()
        assert cos > 0.995, f"Expected high cosine similarity with int8_state, got {cos}"


def test_multihead_savg_step_int8_state_non_erase():
    torch.manual_seed(0)
    device = "cuda" if torch.cuda.is_available() else "cpu"
    layer = MultiHeadSAVGLayer(d_model=64, num_heads=4, per_token_gamma=True, erase=False).to(device).eval()
    x = torch.randn(2, 16, 64, device=device)
    with torch.no_grad():
        st_fp = layer.init_state(2, device=device, dtype=x.dtype)
        st_q8 = layer.init_state(2, device=device, dtype=x.dtype)
        for t in range(x.shape[1]):
            y_fp, st_fp = layer.step(x[:, t, :], st_fp, int8_state=False)
            y_q8, st_q8 = layer.step(x[:, t, :], st_q8, int8_state=True)
        cos = torch.nn.functional.cosine_similarity(y_fp, y_q8, dim=-1).mean().item()
        assert cos > 0.995, f"Expected high cosine similarity with int8_state (non-erase), got {cos}"


def test_fused_savg_step_int8_state():
    from triton_savg_kernel import FusedSAVGLayer
    torch.manual_seed(0)
    device = "cuda" if torch.cuda.is_available() else "cpu"
    layer = FusedSAVGLayer(d_model=32, per_token_gamma=True, erase=True).to(device).eval()
    x = torch.randn(2, 16, 32, device=device)
    with torch.no_grad():
        st_fp = layer.init_state(2, device=device, dtype=x.dtype)
        st_q8 = layer.init_state(2, device=device, dtype=x.dtype)
        for t in range(x.shape[1]):
            y_fp, st_fp = layer.step(x[:, t, :], st_fp, int8_state=False)
            y_q8, st_q8 = layer.step(x[:, t, :], st_q8, int8_state=True)
        cos = torch.nn.functional.cosine_similarity(y_fp, y_q8, dim=-1).mean().item()
        assert cos > 0.995, f"Expected high cosine similarity with int8_state on FusedSAVGLayer, got {cos}"


def test_multihead_savg_bfloat16():
    if not torch.cuda.is_available():
        pytest.skip("CUDA required for Triton bf16 test")
    torch.manual_seed(0)
    for erase in (False, True):
        layer = MultiHeadSAVGLayer(d_model=64, num_heads=4, per_token_gamma=True, erase=erase).cuda()
        x = torch.randn(2, 16, 64, device="cuda", requires_grad=True)
        with torch.amp.autocast("cuda", dtype=torch.bfloat16):
            out = layer(x)
        assert out.shape == (2, 16, 64) and torch.isfinite(out).all()
        out.sum().backward()
        assert x.grad is not None and torch.isfinite(x.grad).all()


def test_fused_savg_bfloat16():
    if not torch.cuda.is_available():
        pytest.skip("CUDA required for Triton bf16 test")
    from triton_savg_kernel import FusedSAVGLayer
    torch.manual_seed(0)
    layer = FusedSAVGLayer(d_model=32, per_token_gamma=True, erase=True).cuda()
    x = torch.randn(2, 16, 32, device="cuda", requires_grad=True)
    with torch.amp.autocast("cuda", dtype=torch.bfloat16):
        out = layer(x)
    assert out.shape == (2, 16, 32) and torch.isfinite(out).all()
    out.sum().backward()
    assert x.grad is not None and torch.isfinite(x.grad).all()

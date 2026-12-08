import pytest
import torch

from imf.savg_erase import pytorch_reference_savg_scan_erase
from imf.savg_pertoken_gamma import pytorch_reference_savg_scan_pt
from imf.savg_wy_chunked import (
    pytorch_reference_savg_scan_wy,
    savg_scan_wy_chunked,
    savg_step_wy,
)
from multihead_savg import MultiHeadSAVGLayer

DEV = "cuda" if torch.cuda.is_available() else "cpu"


@pytest.mark.parametrize("T,D", [(45, 16), (70, 32), (128, 32)])
def test_wy_chunked_matches_sequential_fp64_fwd_and_all_7_grads(T, D):
    torch.manual_seed(42)
    B = 2
    inputs64 = [
        torch.randn(B, T, D, device=DEV, dtype=torch.float64, requires_grad=True),
        torch.randn(B, T, D, device=DEV, dtype=torch.float64, requires_grad=True),
        torch.randn(B, T, D, device=DEV, dtype=torch.float64, requires_grad=True),
        torch.sigmoid(torch.randn(B, T, device=DEV, dtype=torch.float64)).detach().requires_grad_(True),
        torch.sigmoid(torch.randn(B, T, device=DEV, dtype=torch.float64) + 2.0).detach().requires_grad_(True),
        torch.sigmoid(torch.randn(B, T, device=DEV, dtype=torch.float64) + 1.0).detach().requires_grad_(True),
        torch.sigmoid(torch.randn(B, T, device=DEV, dtype=torch.float64)).detach().requires_grad_(True),
    ]
    inputs32 = [x.detach().float().requires_grad_(True) for x in inputs64]
    g_out = torch.randn(B, T, D, device=DEV, dtype=torch.float64)

    y64 = pytorch_reference_savg_scan_wy(*inputs64)
    (y64 * g_out).sum().backward()
    y32 = savg_scan_wy_chunked(*inputs32, chunk_size=32)
    (y32 * g_out.float()).sum().backward()

    assert torch.allclose(y64.float(), y32, atol=2e-4, rtol=2e-4)
    for a, b in zip(inputs64, inputs32):
        assert torch.allclose(a.grad.float(), b.grad, atol=8e-4, rtol=8e-4)


def test_wy_chunked_algebraic_identities_and_sym_only():
    torch.manual_seed(7)
    B, T, D = 2, 80, 24
    U = torch.randn(B, T, D, device=DEV)
    V = torch.randn(B, T, D, device=DEV)
    Q = torch.randn(B, T, D, device=DEV)
    g = torch.sigmoid(torch.randn(B, T, device=DEV))
    gs = torch.sigmoid(torch.randn(B, T, device=DEV) + 2.0)
    ga = torch.sigmoid(torch.randn(B, T, device=DEV) + 1.0)
    be = torch.sigmoid(torch.randn(B, T, device=DEV))

    # 1. beta == 0 -> exact savg_pertoken_gamma
    y_pt = pytorch_reference_savg_scan_pt(U, V, Q, g, gs, ga)
    y_wy0 = savg_scan_wy_chunked(U, V, Q, g, gs, ga, torch.zeros_like(be), chunk_size=32)
    assert torch.allclose(y_pt, y_wy0, atol=1e-4, rtol=1e-4)

    # 2. gs == ga -> exact savg_erase
    y_er = pytorch_reference_savg_scan_erase(U, V, Q, g, gs, gs, be)
    y_wyeq = savg_scan_wy_chunked(U, V, Q, g, gs, gs, be, chunk_size=32)
    assert torch.allclose(y_er, y_wyeq, atol=1e-4, rtol=1e-4)

    # 3. sym_only matches reference sym_only
    y_sym_ref = pytorch_reference_savg_scan_wy(U, V, Q, g, gs, ga, be, sym_only=True)
    y_sym_wy = savg_scan_wy_chunked(U, V, Q, g, gs, ga, be, chunk_size=32, sym_only=True)
    assert torch.allclose(y_sym_ref, y_sym_wy, atol=1e-4, rtol=1e-4)


def test_wy_streaming_step_and_multihead_modes():
    torch.manual_seed(11)
    layer = MultiHeadSAVGLayer(
        d_model=64, num_heads=4, per_token_gamma=True, erase=True,
        wy_chunked=True, decoupled_write=True, qk_norm=True,
    ).to(DEV)
    x = torch.randn(2, 35, 64, device=DEV, requires_grad=True)
    y = layer(x)
    y.sum().backward()
    assert layer.write_head.weight.grad is not None

    layer.eval()
    with torch.no_grad():
        y_full = layer(x[:1])
        st = layer.init_state(1, torch.device(DEV))
        steps = []
        for t in range(x.size(1)):
            yt, st = layer.step(x[:1, t], st)
            steps.append(yt)
        assert torch.allclose(y_full, torch.stack(steps, dim=1), atol=2e-4, rtol=2e-4)

        # Verify state_quant modes ("int8", "fp8", "int4") run cleanly with high cosine similarity
        for qmode, min_cos in [("int8", 0.995), ("fp8", 0.990), ("int4", 0.920)]:
            st_q = layer.init_state(1, torch.device(DEV))
            q_steps = []
            for t in range(x.size(1)):
                yt, st_q = layer.step(x[:1, t], st_q, state_quant=qmode)
                q_steps.append(yt)
            y_q = torch.stack(q_steps, dim=1)
            cos = torch.nn.functional.cosine_similarity(y_full.reshape(-1, 64), y_q.reshape(-1, 64), dim=-1).mean().item()
            assert cos > min_cos, f"{qmode} cos={cos:.4f} < {min_cos}"

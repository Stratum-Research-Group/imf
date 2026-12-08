import sys
from pathlib import Path

import pytest
import torch
import torch.nn.functional as F

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts" / "training"))

from imf.cayley_lie_channel import InputDependentCayleyLieChannel
from imf.packed_recurrent_state import PackedRecurrentState, count_state_tree_nbytes
from train_imf_corpus import IMFMultiHeadLM

DEV = "cuda" if torch.cuda.is_available() else "cpu"


def test_physical_packed_recurrent_state_byte_reduction_and_step():
    torch.manual_seed(0)
    m = IMFMultiHeadLM(
        vocab_size=64, d_model=128, num_heads=4, n_layers=2, mor_recursions=2,
        per_token_gamma=True, erase=True, rmsnorm=True, qk_norm=True,
        cayley_heads=4, cayley_d_head=8,
    ).to(DEV).eval()

    st_fp32 = m.init_streaming_states(batch_size=4, device=torch.device(DEV), state_quant="none")
    st_fp8 = m.init_streaming_states(batch_size=4, device=torch.device(DEV), state_quant="fp8")
    st_int8 = m.init_streaming_states(batch_size=4, device=torch.device(DEV), state_quant="int8")
    st_int4 = m.init_streaming_states(batch_size=4, device=torch.device(DEV), state_quant="int4")

    b_fp32 = count_state_tree_nbytes(st_fp32)
    b_fp8 = count_state_tree_nbytes(st_fp8)
    b_int8 = count_state_tree_nbytes(st_int8)
    b_int4 = count_state_tree_nbytes(st_int4)

    # Physical byte savings: ~4x for FP8/INT8, ~6.8x-7.5x for row-scaled packed INT4x2!
    assert 3.85 <= (b_fp32 / b_fp8) <= 4.05, f"Expected ~4x FP8 state savings, got {b_fp32 / b_fp8:.2f}x"
    assert 3.85 <= (b_fp32 / b_int8) <= 4.05, f"Expected ~4x INT8 state savings, got {b_fp32 / b_int8:.2f}x"
    assert 6.50 <= (b_fp32 / b_int4) <= 8.05, f"Expected ~7x INT4x2 state savings, got {b_fp32 / b_int4:.2f}x"

    # Verify streaming step preserves PackedRecurrentState physical containers and high fidelity
    idx = torch.randint(0, 64, (4, 16), device=DEV)
    with torch.no_grad():
        lg_fp32_list, lg_fp8_list, lg_int4_list = [], [], []
        for t in range(16):
            l32, st_fp32 = m.generate_step(idx[:, t], st_fp32, state_quant="none")
            l8, st_fp8 = m.generate_step(idx[:, t], st_fp8, state_quant="fp8")
            l4, st_int4 = m.generate_step(idx[:, t], st_int4, state_quant="int4")
            lg_fp32_list.append(l32)
            lg_fp8_list.append(l8)
            lg_int4_list.append(l4)

    assert isinstance(st_fp8[0][0][0], PackedRecurrentState)
    assert isinstance(st_int4[0][0][0], PackedRecurrentState)
    assert st_int4[0][0][0].s_data.dtype == torch.uint8
    assert count_state_tree_nbytes(st_int4) == b_int4

    ref = torch.stack(lg_fp32_list, dim=1)
    cos_fp8 = F.cosine_similarity(ref.reshape(-1, 64), torch.stack(lg_fp8_list, dim=1).reshape(-1, 64), dim=-1).mean().item()
    cos_int4 = F.cosine_similarity(ref.reshape(-1, 64), torch.stack(lg_int4_list, dim=1).reshape(-1, 64), dim=-1).mean().item()
    assert cos_fp8 > 0.995
    assert cos_int4 > 0.940


def test_cayley_lie_channel_parallel_scan_equals_streaming_step():
    torch.manual_seed(21)
    ch = InputDependentCayleyLieChannel(d_model=64, num_heads=4, d_head=8).to(DEV)
    x = torch.randn(2, 25, 64, device=DEV, requires_grad=True)
    y_fwd = ch(x)
    y_fwd.pow(2).sum().backward()
    assert ch.skew_proj.weight.grad is not None and float(ch.skew_proj.weight.grad.abs().sum().item()) > 0.0

    ch.eval()
    with torch.no_grad():
        y_full = ch(x[:1])
        st = ch.init_state(1, torch.device(DEV))
        steps = []
        for t in range(x.size(1)):
            yt, st = ch.step(x[:1, t], st)
            steps.append(yt)
        y_step = torch.stack(steps, dim=1)
    assert torch.allclose(y_full, y_step, atol=1e-4, rtol=1e-4)


def test_hybrid_savg_cayley_lm_forward_equals_generate_step():
    torch.manual_seed(99)
    m = IMFMultiHeadLM(
        vocab_size=32, d_model=64, num_heads=4, n_layers=2, mor_recursions=2,
        per_token_gamma=True, erase=True, cross_layer_kv=True,
        causal_conv=True, swiglu=True, rmsnorm=True, qk_norm=True,
        recursion_embed=True, layerscale_init=0.1, out_gate=True, v_residual=True,
        cayley_heads=4, cayley_d_head=8,
    ).to(DEV)
    idx = torch.randint(0, 32, (2, 14), device=DEV)
    out = m(idx)
    out.sum().backward()
    assert m.blocks[0].cayley.skew_proj.weight.grad is not None

    m.eval()
    with torch.no_grad():
        y_fwd = m(idx[:1])
        st = m.init_streaming_states(1, torch.device(DEV))
        steps = []
        for t in range(idx.size(1)):
            yt, st = m.generate_step(idx[:1, t], st)
            steps.append(yt)
        y_step = torch.stack(steps, dim=1)
    assert torch.allclose(y_fwd, y_step, atol=1e-4, rtol=1e-4)

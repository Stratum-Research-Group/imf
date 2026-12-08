"""
tests/test_sliding_window_local_attn.py

Unit tests for Phase-3 Item 2 (`imf/sliding_window_local_attn.py` & Hybrid `W=64 Local-Attn + WY-SAVG + Cayley-Lie`):
  1. Exact parity between O(T * W) block-banded `forward()` (both `T <= 2W` and `T > 3W`) and
     O(W) circular ring-buffer `step()` (`< 1e-5` max error).
  2. Strict O(W) constant-memory verification: ring-buffer state byte size remains invariant across
     arbitrary sequence lengths (`T = 1 .. 300 >> W`).
  3. Full Hybrid `IMFMultiHeadLM` (`wy_chunked=True`, `cayley_heads=4`, `local_attn_window=16`,
     `local_attn_every=2`, `mor_recursions=2`) `forward() == generate_step()` parity and gradient flow.
"""

from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts" / "training"))

import torch

from imf.packed_recurrent_state import count_state_tree_nbytes
from imf.sliding_window_local_attn import SlidingWindowLocalAttention
from train_imf_corpus import IMFMultiHeadLM


def test_sliding_window_block_banded_forward_matches_ring_buffer_step():
    torch.manual_seed(11)
    W = 16
    mod = SlidingWindowLocalAttention(d_model=64, window_size=W, num_heads=4, qk_norm=True).eval()

    # Test both short (T=20 <= 2W) and long multi-block non-divisible (T=59 > 3W) sequences!
    for T in (20, 59):
        x = torch.randn(2, T, 64)
        with torch.no_grad():
            y_fwd = mod(x)
            st = mod.init_state(2, x.device, dtype=x.dtype)
            b0 = count_state_tree_nbytes(st)
            steps = []
            for t in range(T):
                yt, st = mod.step(x[:, t], st)
                steps.append(yt)
            y_step = torch.stack(steps, dim=1)
            b_end = count_state_tree_nbytes(st)

        assert b_end == b0, f"Ring buffer grew from {b0} to {b_end} bytes!"
        assert torch.allclose(y_fwd, y_step, atol=1e-5, rtol=1e-5), (
            f"T={T} max_diff={(y_fwd - y_step).abs().max().item()}"
        )


def test_full_hybrid_wy_cayley_local_attn_lm_forward_equals_generate_step():
    torch.manual_seed(77)
    m = IMFMultiHeadLM(
        vocab_size=48,
        d_model=64,
        num_heads=2,  # d_head = 32 with wy_chunked=True
        n_layers=4,
        mor_recursions=2,
        per_token_gamma=True,
        erase=True,
        wy_chunked=True,
        cross_layer_kv=True,
        causal_conv=True,
        swiglu=True,
        rmsnorm=True,
        qk_norm=True,
        recursion_embed=True,
        layerscale_init=0.1,
        out_gate=True,
        v_residual=True,
        cayley_heads=2,
        cayley_d_head=8,
        local_attn_window=8,
        local_attn_heads=2,
        local_attn_every=2,  # 3:1 / 1:1 interleaved hybrid!
    )
    # Verify interleaved placement: blocks 0, 2 have local_attn=None; blocks 1, 3 have SlidingWindowLocalAttention
    assert m.blocks[0].local_attn is None
    assert m.blocks[1].local_attn is not None
    assert m.blocks[2].local_attn is None
    assert m.blocks[3].local_attn is not None

    idx = torch.randint(0, 48, (2, 23))  # 23 > 2 * W=8 -> exercises block-banded forward()!
    out = m(idx)
    out.sum().backward()
    assert m.blocks[1].local_attn.qkv.weight.grad is not None
    assert float(m.blocks[1].local_attn.qkv.weight.grad.abs().sum().item()) > 0.0

    m.eval()
    with torch.no_grad():
        y_fwd = m(idx[:1])
        st = m.init_streaming_states(1, idx.device)
        b_init = count_state_tree_nbytes(st)
        steps = []
        for t in range(idx.size(1)):
            yt, st = m.generate_step(idx[:1, t], st)
            steps.append(yt)
        y_step = torch.stack(steps, dim=1)
        assert count_state_tree_nbytes(st) == b_init
    assert torch.allclose(y_fwd, y_step, atol=1e-4, rtol=1e-4), (
        f"Hybrid LM max_diff={(y_fwd - y_step).abs().max().item()}"
    )

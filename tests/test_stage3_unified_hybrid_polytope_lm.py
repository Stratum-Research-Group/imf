"""
Unit tests for Stage 3 Unified `3:1` Hybrid `IMFNextGenPolytopeLM`
(`WY-SAVG + InputDependentCayleyLieChannel` recurrent blocks + `W=64`
`SlidingWindowLocalAttention` + `BlockDiagonalSymplecticClutch` + MoPE +
`2.67 bpw` Two-Shell `Λ_24` `.imf` serialization).
"""

from __future__ import annotations

import math
from pathlib import Path

import pytest
import torch

from imf.clutch_inspector import audit_router_and_init_gate
from imf.nextgen_polytope_lm import IMFNextGenPolytopeLM
from imf.triton_leech24_linear import (
    Leech24PackedLinear,
    export_model_to_leech24_imf,
    load_leech24_imf_checkpoint,
)
from scripts.run_proper_381m_pipeline import save_imf_atomic


def _sum_state_tensor_bytes(obj) -> int:
    if isinstance(obj, torch.Tensor):
        return int(obj.numel() * obj.element_size())
    if isinstance(obj, dict):
        return sum(_sum_state_tensor_bytes(v) for v in obj.values())
    if isinstance(obj, (list, tuple)):
        return sum(_sum_state_tensor_bytes(v) for v in obj)
    return 0


def test_default_non_hybrid_schedule_unchanged():
    m = IMFNextGenPolytopeLM(vocab_size=256, d_model=128, num_layers=4, num_heads=4, num_experts=4, top_k=2)
    assert not m.hybrid_recurrent_schedule
    assert all(blk.mixer_mode == "full_rope" for blk in m.layers)
    assert all(not hasattr(blk, "savg") and not hasattr(blk, "local_attn") for blk in m.layers)


def test_hybrid_3to1_schedule_init_and_streaming_forward_cached_parity():
    torch.manual_seed(202630)
    m = IMFNextGenPolytopeLM(
        vocab_size=256,
        d_model=128,
        num_layers=4,
        num_heads=4,
        num_experts=4,
        top_k=2,
        use_symplectic_clutch=True,
        use_block_diagonal_clutch=True,
        hybrid_recurrent_schedule=True,
        local_attn_every_n=4,
        local_window_size=16,
    ).eval()

    assert [blk.mixer_mode for blk in m.layers] == [
        "wy_savg_cayley",
        "wy_savg_cayley",
        "wy_savg_cayley",
        "local_window",
    ]
    # Verify `_init_weights` preserved long-horizon decay biases and causal identity `short_conv`
    g_bias = m.layers[0].savg.gamma_head.bias.detach()
    assert float(torch.sigmoid(g_bias[0]).item()) == pytest.approx(0.95, abs=1e-4)
    assert float(torch.sigmoid(g_bias[1]).item()) == pytest.approx(0.90, abs=1e-4)
    assert float(m.layers[0].cayley_lie.decay_head.bias[0].item()) == pytest.approx(3.0, abs=1e-5)
    assert float(m.layers[0].short_conv.weight[0, 0, -1].item()) == pytest.approx(1.0, abs=1e-6)
    assert float(m.layers[0].short_conv.weight[0, 0, :-1].abs().max().item()) == 0.0

    # Verify step-0 CE band [0.9 ln V, 1.5 ln V]
    ids = torch.randint(0, 256, (2, 72))
    logits_full, metrics = m(ids[:, :-1], targets=ids[:, 1:])
    ce0 = float(metrics["ce_loss"].item())
    ln_v = math.log(256.0)
    assert 0.9 * ln_v <= ce0 <= 1.5 * ln_v

    # Perturb short_conv + clutch_alpha/beta slightly so non-trivial conv & clutch paths are exercised too
    with torch.no_grad():
        m.layers[0].short_conv.weight.add_(0.05 * torch.randn_like(m.layers[0].short_conv.weight))
        m.clutch_alpha.fill_(0.25)
        m.clutch_beta.fill_(0.15)

    # Compare full parallel `forward()` across T=72 (> C=64 WY chunk boundary and > W=16 window!)
    # against incremental `forward_cached()` (prefill 11 tokens + 61 single-token steps)
    with torch.no_grad():
        lg_parallel, _ = m(ids)
        lg_chunks = []
        lg_pre, st = m.forward_cached(ids[:, :11], state=None)
        lg_chunks.append(lg_pre)
        bytes_at_32 = 0
        bytes_at_72 = 0
        for t in range(11, ids.size(1)):
            lg_t, st = m.forward_cached(ids[:, t : t + 1], state=st)
            lg_chunks.append(lg_t)
            if t == 31:
                bytes_at_32 = _sum_state_tensor_bytes(st)
            elif t == 71:
                bytes_at_72 = _sum_state_tensor_bytes(st)
        lg_stream = torch.cat(lg_chunks, dim=1)

    max_diff = float((lg_parallel - lg_stream).abs().max().item())
    assert max_diff < 2e-4, f"Parallel forward vs streaming forward_cached drift={max_diff}"
    # State footprint must remain strictly O(1) + O(W) constant once T >= max(W, 16)!
    assert bytes_at_32 == bytes_at_72 and bytes_at_72 > 0


@pytest.mark.skipif(
    not (Path("data/frontier_corpus").exists() or Path("data/expanded_corpus").exists()),
    reason="real token corpus not present in CI",
)
def test_hybrid_imf_and_leech24_2_67bpw_roundtrip_and_router_gate(tmp_path: Path):
    dev = torch.device("cuda" if torch.cuda.is_available() else "cpu")
    torch.manual_seed(202631)
    m = IMFNextGenPolytopeLM(
        vocab_size=256,
        d_model=128,
        num_layers=4,
        num_heads=4,
        num_experts=8,
        top_k=2,
        use_symplectic_clutch=True,
        use_block_diagonal_clutch=True,
        hybrid_recurrent_schedule=True,
        local_attn_every_n=4,
        local_window_size=32,
    ).to(dev)

    rg = audit_router_and_init_gate(m, probe_n=256, seq_len=32, raise_on_fail=True, device=dev)
    assert rg["passed"]

    cfg = {
        "architecture": "IMFNextGenPolytopeLM",
        "d_model": 128,
        "num_layers": 4,
        "num_heads": 4,
        "num_experts": 8,
        "top_k": 2,
        "vocab_size": 256,
        "max_seq_len": 512,
        "use_symplectic_clutch": True,
        "use_block_diagonal_clutch": True,
        "hybrid_recurrent_schedule": True,
        "local_attn_every_n": 4,
        "local_window_size": 32,
    }
    bf16_p = tmp_path / "hybrid_bf16.imf"
    save_imf_atomic(m, bf16_p, cfg)
    m_reloaded = IMFNextGenPolytopeLM.from_imf_checkpoint(str(bf16_p), device=dev)
    assert m_reloaded.hybrid_recurrent_schedule
    assert [b.mixer_mode for b in m_reloaded.layers] == [
        "wy_savg_cayley",
        "wy_savg_cayley",
        "wy_savg_cayley",
        "local_window",
    ]

    l24_p = tmp_path / "hybrid_leech24.imf"
    cal_ids = torch.randint(0, 256, (8, 32), device=dev)
    meta = export_model_to_leech24_imf(m, l24_p, cfg, calibration_input_ids=cal_ids, batch_size=4, omp_iters=1)
    assert meta["quantized_linear_layers"] > 0

    m_l24 = load_leech24_imf_checkpoint(l24_p, device=dev)
    assert m_l24.hybrid_recurrent_schedule
    assert any(isinstance(mod, Leech24PackedLinear) for mod in m_l24.modules())
    rg_l24 = audit_router_and_init_gate(m_l24, probe_n=256, seq_len=32, raise_on_fail=True, device=dev)
    assert rg_l24["passed"]
    lg_l24, st_l24 = m_l24.forward_cached(cal_ids[:2, :16], state=None)
    assert lg_l24.shape == (2, 16, 256) and st_l24["cur_len"] == 16

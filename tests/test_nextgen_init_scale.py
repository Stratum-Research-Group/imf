"""Regression tests for IMFNextGenPolytopeLM initialization scale (`_init_weights`)."""

from __future__ import annotations

import math
import torch

from imf.nextgen_polytope_lm import IMFNextGenPolytopeLM


def test_init_weights_logit_and_residual_scale_prevents_softmax_saturation():
    torch.manual_seed(123)
    vocab_size = 4096
    num_layers = 12
    model = IMFNextGenPolytopeLM(
        vocab_size=vocab_size,
        d_model=768,
        num_layers=num_layers,
        num_heads=8,
        num_experts=8,
        top_k=2,
        max_seq_len=64,
        use_nextgen_geometry=True,
        use_symplectic_clutch=True,
        use_block_diagonal_clutch=True,
    ).eval()

    assert model.lm_head.weight is model.tok_embed.weight
    emb_std = float(model.tok_embed.weight.detach().float().std().item())
    assert 0.018 <= emb_std <= 0.022, f"Expected N(0, 0.02) on tok_embed, got std={emb_std}"

    expected_resid_std = 0.02 / math.sqrt(2 * num_layers)
    oproj_std = float(model.layers[0].o_proj.weight.detach().float().std().item())
    wdown_std = float(model.layers[0].experts[0].w_down.weight.detach().float().std().item())
    assert 0.85 * expected_resid_std <= oproj_std <= 1.15 * expected_resid_std
    assert 0.85 * expected_resid_std <= wdown_std <= 1.15 * expected_resid_std

    xb = torch.randint(0, vocab_size, (4, 32))
    yb = torch.randint(0, vocab_size, (4, 32))
    with torch.no_grad():
        _, mt = model(xb, targets=yb)
    ce = float(mt["ce_loss"].item())
    log_v = math.log(vocab_size)
    assert 0.9 * log_v <= ce <= 1.5 * log_v, f"Step-0 CE {ce:.4f} outside [0.9*log(V), 1.5*log(V)] around {log_v:.4f}"

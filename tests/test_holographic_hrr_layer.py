"""
Unit and acceptance tests for Phase 1 Holographic HRR-Cayley layer.
Covers:
  - Exact HRR bind/unbind round-trip
  - Cayley SO(D) orthogonality and Lyapunov state-norm boundedness
  - "Cut-in-half" holographic graceful degradation under state masking
  - Drop-in sequence block forward/backward pass
"""

import pytest
import torch
import torch.nn.functional as F

from imf.holographic_hrr_layer import (
    HolographicHRRState,
    HolographicSequenceBlock,
    hrr_bind,
    hrr_unbind,
)


def test_hrr_exact_round_trip():
    torch.manual_seed(42)
    k = torch.randn(4, 256)
    v = torch.randn(4, 256)
    bound = hrr_bind(k, v, unitary_keys=True)
    recovered = hrr_unbind(k, bound, unitary_keys=True)
    assert torch.allclose(recovered, v, atol=1e-5)


def test_holographic_cut_in_half_graceful_degradation():
    """
    Core holographic acceptance test:
    Superpose multiple key-value pairs into a single 1D state vector, then
    zero out 25%, 50%, and 75% of the state dimensions.
    Because information is distributed across the entire spectrum, unbinding
    still recovers each value with high cosine similarity that degrades gracefully.
    """
    torch.manual_seed(7)
    dim = 1024
    num_items = 8
    keys = torch.randn(num_items, dim)
    vals = torch.randn(num_items, dim)

    # Superpose all items into a single holographic state vector.
    state = hrr_bind(keys, vals, unitary_keys=True).sum(dim=0)  # [dim]

    def mean_recall_cosine(masked_state: torch.Tensor) -> float:
        recalled = hrr_unbind(keys, masked_state.unsqueeze(0).expand_as(keys), unitary_keys=True)
        return F.cosine_similarity(recalled, vals, dim=-1).mean().item()

    sim_full = mean_recall_cosine(state)

    sims = [sim_full]
    for keep_frac in (0.75, 0.50, 0.25):
        keep_count = int(dim * keep_frac)
        masked = state.clone()
        masked[keep_count:] = 0.0  # Cut off the rest of the 1D hologram
        sims.append(mean_recall_cosine(masked))

    # Full superposition should recall cleanly, and cutting in half (50%) must still
    # retain strong positive correlation while degrading monotonically.
    assert sims[0] > 0.30
    assert sims[2] > 0.18  # 50% cut still preserves strong recall signal
    assert sims[3] > 0.10  # 75% cut still above noise floor
    assert sims[0] > sims[1] > sims[2] > sims[3]


def test_cayley_orthogonality_and_bounded_state():
    torch.manual_seed(0)
    dim = 64
    layer = HolographicHRRState(dim=dim, init_decay=0.90)
    rotor = layer.get_cayley_rotor()
    eye = torch.eye(dim)
    assert torch.allclose(rotor.T @ rotor, eye, atol=1e-5)

    x = torch.randn(2, 128, dim)
    out, final_state = layer(x, return_state=True)
    assert out.shape == (2, 128, dim)
    assert final_state.shape == (2, dim)
    assert torch.isfinite(out).all()
    assert torch.isfinite(final_state).all()
    assert final_state.norm(dim=-1).max().item() < 1e3


def test_holographic_sequence_block_gradients():
    device = "cuda" if torch.cuda.is_available() else "cpu"
    block = HolographicSequenceBlock(dim=64).to(device)
    x = torch.randn(2, 16, 64, device=device, requires_grad=True)
    out, state = block(x, return_state=True)
    assert out.shape == (2, 16, 64)
    assert state.shape == (2, 64)

    loss = out.pow(2).mean() + state.pow(2).mean()
    loss.backward()
    assert x.grad is not None
    assert torch.isfinite(x.grad).all()


@pytest.mark.skipif(not torch.cuda.is_available(), reason="CUDA required for Triton kernel")
def test_triton_fused_cayley_hrr_parity():
    from imf.kernels.triton_fused_hrr_cayley import fused_cayley_hrr_scan

    torch.manual_seed(123)
    bsz, seq_len, dim = 2, 64, 128
    layer = HolographicHRRState(dim=dim, init_decay=0.92).cuda().eval()
    x = torch.randn(bsz, seq_len, dim, device="cuda")

    with torch.no_grad():
        out_fused, st_fused = layer(x, return_state=True)

    # Compare against explicit PyTorch reference scan
    q = layer.q_proj(x)
    k = layer.k_proj(x)
    v = layer.v_proj(x)
    bound = hrr_bind(k, v, unitary_keys=layer.unitary_keys)
    rotor = layer.get_cayley_rotor()
    gamma = layer.gamma
    st = torch.zeros(bsz, dim, device="cuda")
    sts = []
    for t in range(seq_len):
        st = gamma * torch.matmul(st, rotor) + bound[:, t, :]
        sts.append(st)
    out_ref = layer.o_proj(hrr_unbind(q, torch.stack(sts, dim=1), unitary_keys=layer.unitary_keys))

    assert torch.allclose(out_fused, out_ref, atol=1e-4)
    assert torch.allclose(st_fused, st, atol=1e-4)

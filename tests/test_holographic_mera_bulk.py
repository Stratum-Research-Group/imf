"""
Unit and acceptance tests for Phase 2 Holographic MERA / RG Bulk Layer.
Covers:
  - Möbius gyroaddition Poincaré ball containment
  - Cayley SO(2D) disentangler orthogonality
  - Multi-scale RG tower shapes (including non-power-of-2 lengths)
  - Subregion-to-bulk signal retention when a boundary span is masked
  - End-to-end forward/backward gradient flow
"""

import torch

from imf.holographic_mera_bulk import (
    CayleyDisentangler,
    HolographicMERABulk,
    mobius_add,
)


def test_mobius_add_stays_in_poincare_ball():
    torch.manual_seed(11)
    u = torch.randn(8, 32) * 0.3
    v = torch.randn(8, 32) * 0.3
    res = mobius_add(u, v, c=1.0)
    assert res.norm(dim=-1).max().item() < 1.0


def test_cayley_disentangler_orthogonality():
    torch.manual_seed(3)
    dis = CayleyDisentangler(dim=16)
    rotor = dis.get_rotor()
    eye = torch.eye(32)
    assert torch.allclose(rotor.T @ rotor, eye, atol=1e-5)


def test_mera_rg_tower_shapes_and_ball_containment():
    torch.manual_seed(5)
    mera = HolographicMERABulk(dim=32, num_scales=3)
    # Non-power-of-2 length (13 -> padded to 16)
    x = torch.randn(2, 13, 32)
    out, scales = mera(x, return_scales=True)

    assert out.shape == (2, 13, 32)
    assert len(scales) == 4  # scale 0 (16), 1 (8), 2 (4), 3 (2)
    assert [s.shape[1] for s in scales] == [16, 8, 4, 2]
    for s in scales:
        assert s.norm(dim=-1).max().item() < 1.0


def test_subregion_masking_retains_bulk_entanglement_signal():
    """
    When a contiguous span of boundary tokens is zeroed out, the deeper RG bulk
    scales still carry non-zero information from unmasked neighbors in the same
    entanglement wedge.
    """
    torch.manual_seed(9)
    mera = HolographicMERABulk(dim=32, num_scales=3)
    x = torch.randn(1, 16, 32)
    # Zero out tokens [0:4] on the boundary, leaving [4:16] active.
    x_masked = x.clone()
    x_masked[:, :4, :] = 0.0

    out_masked, scales_masked = mera(x_masked, return_scales=True)
    # Even at deep scale 3 (length 2), the first coarse node covers [0:8], so it
    # still receives signal from unmasked tokens [4:8].
    assert scales_masked[3][:, 0, :].norm().item() > 1e-3
    assert out_masked[:, :4, :].norm().item() > 1e-3


def test_mera_bulk_gradients():
    device = "cuda" if torch.cuda.is_available() else "cpu"
    mera = HolographicMERABulk(dim=32, num_scales=3).to(device)
    x = torch.randn(2, 16, 32, device=device, requires_grad=True)
    out = mera(x)
    loss = out.pow(2).mean()
    loss.backward()
    assert x.grad is not None
    assert torch.isfinite(x.grad).all()

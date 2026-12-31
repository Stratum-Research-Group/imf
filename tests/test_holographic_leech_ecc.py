"""
Unit and acceptance tests for Phase 3 Holographic Golay (G_24) ECC.
Covers:
  - Codebook shape and unit norm
  - Exact recovery under 25% coordinate erasure (6/24 erased)
  - Strong denoising under Gaussian noise injection
  - Forward and STE backward gradient flow
"""

import torch
import torch.nn.functional as F

from imf.holographic_leech_ecc import HolographicGolayECC


def test_golay_codebook_properties():
    ecc = HolographicGolayECC(dim=48)
    assert ecc.codebook.shape == (4096, 24)
    norms = ecc.codebook.norm(dim=-1)
    assert torch.allclose(norms, torch.ones(4096), atol=1e-5)


def test_golay_erasure_recovery():
    """
    Zeroing out 25% (6 of 24 coordinates) of every encoded G_24 block should still
    allow exact codeword recovery via maximum-likelihood Golay decoding.
    """
    torch.manual_seed(17)
    ecc = HolographicGolayECC(dim=96)
    ecc.eval()

    x = torch.randn(16, 96)
    clean_blocks = ecc.encode_blocks(x)  # [16, 4, 24]

    # Erase 6 coordinates per 24D block (25% erasure)
    corrupted = clean_blocks.clone()
    corrupted[..., :6] = 0.0

    recovered = ecc.denoise_blocks(corrupted, hard=True)
    assert torch.allclose(recovered, clean_blocks, atol=1e-5)


def test_golay_gaussian_noise_denoising():
    torch.manual_seed(23)
    ecc = HolographicGolayECC(dim=48)
    ecc.eval()

    x = torch.randn(32, 48)
    clean_blocks = ecc.encode_blocks(x)
    noisy = clean_blocks + torch.randn_like(clean_blocks) * 0.12

    recovered = ecc.denoise_blocks(noisy, hard=True)
    cos_noisy = F.cosine_similarity(noisy, clean_blocks, dim=-1).mean().item()
    cos_rec = F.cosine_similarity(recovered, clean_blocks, dim=-1).mean().item()
    assert cos_rec > cos_noisy
    assert cos_rec > 0.98


def test_golay_ecc_ste_gradients():
    device = "cuda" if torch.cuda.is_available() else "cpu"
    ecc = HolographicGolayECC(dim=48).to(device)
    ecc.train()
    x = torch.randn(4, 16, 48, device=device, requires_grad=True)
    out = ecc(x, hard=True)
    assert out.shape == (4, 16, 48)

    loss = out.pow(2).mean()
    loss.backward()
    assert x.grad is not None
    assert torch.isfinite(x.grad).all()

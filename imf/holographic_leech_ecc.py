"""
Phase 3 Holographic LLM Prototype: Extended Binary Golay (G_24) / Leech Lattice
Holographic Error-Correcting Denoiser.

Reuses IMF's G_24 [24, 12, 8] generator from imf/leech_lattice.py to encode
latent blocks into redundant 24D bipolar codewords and recover clean states
under activation erasure or noise injection.
"""

import math
import torch
import torch.nn as nn
import torch.nn.functional as F

from imf.leech_lattice import generate_extended_golay_codewords


class HolographicGolayECC(nn.Module):
    """
    Holographic error-correcting projection and denoiser over 24D blocks
    using the 4,096 codewords of the extended binary Golay code G_24 [24, 12, 8].
    """

    def __init__(self, dim: int, temperature: float = 0.05):
        super().__init__()
        if dim % 24 != 0:
            raise ValueError(f"dim must be a multiple of 24 for G_24 blocks, got {dim}")
        self.dim = dim
        self.num_blocks = dim // 24
        self.temperature = temperature

        # Bipolar Golay codebook: {0, 1} -> {+1, -1} / sqrt(24)
        codewords = generate_extended_golay_codewords()  # (4096, 24)
        bipolar = torch.from_numpy(1.0 - 2.0 * codewords).float() / math.sqrt(24.0)
        self.register_buffer("codebook", bipolar)  # [4096, 24]

        self.in_proj = nn.Linear(dim, dim)
        self.out_proj = nn.Linear(dim, dim)

    def snap_to_codewords(self, blocks: torch.Tensor, hard: bool = True) -> torch.Tensor:
        """
        Args:
            blocks: [..., 24]
            hard: If True, uses argmax codeword with Straight-Through Estimator (STE);
                  if False, uses temperature-scaled soft attention over G_24.
        Returns:
            denoised blocks: [..., 24]
        """
        # Cosine / inner-product similarity against all 4,096 Golay codewords
        logits = torch.matmul(blocks, self.codebook.T)  # [..., 4096]
        if not hard:
            weights = F.softmax(logits / self.temperature, dim=-1)
            return torch.matmul(weights, self.codebook)

        idx = logits.argmax(dim=-1)
        hard_out = self.codebook[idx]
        if self.training:
            soft_out = torch.matmul(F.softmax(logits / self.temperature, dim=-1), self.codebook)
            return soft_out + (hard_out - soft_out).detach()
        return hard_out

    def encode_blocks(self, x: torch.Tensor) -> torch.Tensor:
        """
        Project x [..., dim] into valid G_24 codeword blocks [..., num_blocks, 24].
        """
        h = self.in_proj(x)
        blocks = h.reshape(*x.shape[:-1], self.num_blocks, 24)
        return self.snap_to_codewords(blocks, hard=True)

    def denoise_blocks(self, corrupted_blocks: torch.Tensor, hard: bool = True) -> torch.Tensor:
        """
        Recover clean G_24 codeword blocks from erased or noisy blocks [..., num_blocks, 24].
        """
        return self.snap_to_codewords(corrupted_blocks, hard=hard)

    def forward(self, x: torch.Tensor, hard: bool = True) -> torch.Tensor:
        """
        End-to-end holographic ECC residual block:
        projects input into G_24 codewords, snaps/denoises, and projects back.
        """
        blocks = self.in_proj(x).reshape(*x.shape[:-1], self.num_blocks, 24)
        denoised = self.snap_to_codewords(blocks, hard=hard)
        flat = denoised.reshape(*x.shape[:-1], self.dim)
        return x + self.out_proj(flat)

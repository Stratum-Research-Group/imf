"""
End-to-End Holographic Language Model (HolographicLM).

Composes all four phases of the IMF Holographic LLM architecture:
  - Phase 1 + 4: HolographicSequenceBlock (HRR superposition + Triton-fused Cayley SO(D) scan)
  - Phase 2: HolographicMERABulk (multi-scale RG tower on the Poincare ball)
  - Phase 3: HolographicGolayECC (G_24 [24, 12, 8] error-correcting projection)
"""

import torch
import torch.nn as nn
import torch.nn.functional as F

from imf.holographic_hrr_layer import HolographicSequenceBlock
from imf.holographic_leech_ecc import HolographicGolayECC
from imf.holographic_mera_bulk import HolographicMERABulk


class HolographicTransformerLayer(nn.Module):
    def __init__(self, dim: int, num_scales: int = 2, init_decay: float = 0.95):
        super().__init__()
        self.hrr_block = HolographicSequenceBlock(dim=dim, init_decay=init_decay)
        self.mera_bulk = HolographicMERABulk(dim=dim, num_scales=num_scales)
        self.golay_ecc = HolographicGolayECC(dim=dim)

    def forward(self, x: torch.Tensor) -> torch.Tensor:
        x = self.hrr_block(x)
        x = self.mera_bulk(x)
        x = self.golay_ecc(x, hard=not self.training)
        return x


class HolographicLM(nn.Module):
    """
    Lightweight end-to-end Holographic Language Model.
    `dim` must be a multiple of 24 for G_24 Golay ECC blocks.
    """

    def __init__(
        self,
        vocab_size: int = 256,
        dim: int = 96,
        num_layers: int = 2,
        num_scales: int = 2,
        init_decay: float = 0.95,
    ):
        super().__init__()
        if dim % 24 != 0:
            raise ValueError(f"dim must be divisible by 24 for Golay ECC, got {dim}")
        self.vocab_size = vocab_size
        self.dim = dim

        self.tok_emb = nn.Embedding(vocab_size, dim)
        self.layers = nn.ModuleList(
            [
                HolographicTransformerLayer(dim=dim, num_scales=num_scales, init_decay=init_decay)
                for _ in range(num_layers)
            ]
        )
        self.norm_f = nn.LayerNorm(dim)
        self.lm_head = nn.Linear(dim, vocab_size, bias=False)
        self.lm_head.weight = self.tok_emb.weight  # weight tying

    def forward(self, input_ids: torch.Tensor, prompt_mask: torch.Tensor | None = None) -> torch.Tensor:
        """
        Args:
            input_ids: [B, L] token IDs
            prompt_mask: optional [B, L] float mask in {0, 1} to simulate token erasure/dropouts
        Returns:
            logits: [B, L, vocab_size]
        """
        h = self.tok_emb(input_ids)
        if prompt_mask is not None:
            h = h * prompt_mask.unsqueeze(-1)
        for layer in self.layers:
            h = layer(h)
        h = self.norm_f(h)
        return self.lm_head(h)

    @torch.no_grad()
    def generate(self, prompt_ids: torch.Tensor, max_new_tokens: int = 16) -> torch.Tensor:
        self.eval()
        ids = prompt_ids
        for _ in range(max_new_tokens):
            logits = self(ids)
            next_tok = logits[:, -1, :].argmax(dim=-1, keepdim=True)
            ids = torch.cat([ids, next_tok], dim=1)
        return ids

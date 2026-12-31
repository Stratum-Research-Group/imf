"""
Direction 3: Hybrid Holographic + Sparse Exact Literal Router.

Combines:
  1. O(log L) ParallelComplexHRRState for distributed holographic semantics.
  2. Sparse top-K causal exact-attention cache (O(L * K), K << L) gated by
     learned token salience to resolve sqrt(d / N) superposition crosstalk on
     exact literals (IDs, numbers, needle-in-a-haystack keys).
"""

import math
import torch
import torch.nn as nn
import torch.nn.functional as F

from imf.holographic_parallel_scan import ParallelComplexHRRState


def apply_rope(x: torch.Tensor) -> torch.Tensor:
    """Apply Rotary Position Embeddings (RoPE) to [B, L, D] (D even)."""
    _, seq_len, dim = x.shape
    half = dim // 2
    inv_freq = 1.0 / (10000.0 ** (torch.arange(0, half, device=x.device, dtype=torch.float32) / max(1, half)))
    pos = torch.arange(seq_len, device=x.device, dtype=torch.float32)
    freqs = torch.outer(pos, inv_freq)  # [L, D/2]
    cos = freqs.cos().unsqueeze(0).to(x.dtype)
    sin = freqs.sin().unsqueeze(0).to(x.dtype)
    x1, x2 = x[..., :half], x[..., half:]
    return torch.cat([x1 * cos - x2 * sin, x2 * cos + x1 * sin], dim=-1)


class HybridHolographicLiteralLayer(nn.Module):
    """
    Dual-memory layer blending an O(log L) multi-head holographic state with a
    RoPE-enabled sparse top-K exact causal lookup cache.
    """

    def __init__(
        self,
        dim: int,
        top_k: int = 8,
        init_decay: float = 0.95,
        num_heads: int = 8,
        causal_shift: bool = False,
        use_rope: bool = False,
    ):
        super().__init__()
        self.dim = dim
        self.top_k = top_k
        self.use_rope = use_rope

        self.norm = nn.LayerNorm(dim)
        self.holo = ParallelComplexHRRState(
            dim=dim, init_decay=init_decay, num_heads=num_heads, causal_shift=causal_shift
        )

        # Sparse exact literal cache projections
        self.salience = nn.Linear(dim, 1)
        self.lit_q = nn.Linear(dim, dim, bias=False)
        self.lit_k = nn.Linear(dim, dim, bias=False)
        self.lit_v = nn.Linear(dim, dim, bias=False)
        self.lit_o = nn.Linear(dim, dim, bias=False)

        # Learned per-token blend gate between holographic and exact literal branches
        self.blend_gate = nn.Linear(dim, dim)

    def forward(self, x: torch.Tensor) -> torch.Tensor:
        """
        Args:
            x: [B, L, D]
        Returns:
            out: [B, L, D]
        """
        bsz, seq_len, dim = x.shape
        h = self.norm(x)

        holo_out = self.holo(h)

        # Select top-K salient positions to store in exact literal cache
        k_slots = min(self.top_k, seq_len)
        salience_logits = self.salience(h).squeeze(-1)  # [B, L]
        _, top_idx = torch.topk(salience_logits, k=k_slots, dim=-1, sorted=False)  # [B, K]

        q = self.lit_q(h)  # [B, L, D]
        k_all = self.lit_k(h)
        if self.use_rope:
            q = apply_rope(q)
            k_all = apply_rope(k_all)
        v_all = self.lit_v(h)

        idx_exp = top_idx.unsqueeze(-1).expand(-1, -1, dim)  # [B, K, D]
        k_sel = torch.gather(k_all, dim=1, index=idx_exp)  # [B, K, D]
        v_sel = torch.gather(v_all, dim=1, index=idx_exp)  # [B, K, D]

        # Strict causal mask: position t can only attend to selected slot j if top_idx[b, j] <= t
        t_pos = torch.arange(seq_len, device=x.device).view(1, seq_len, 1)  # [1, L, 1]
        j_pos = top_idx.unsqueeze(1)  # [B, 1, K]
        causal_allowed = j_pos <= t_pos  # [B, L, K]

        scores = torch.matmul(q, k_sel.transpose(-2, -1)) / math.sqrt(dim)  # [B, L, K]
        scores = scores.masked_fill(~causal_allowed, float("-inf"))
        # If a position has no allowed slots (all -inf), zero out softmax safely
        has_any = causal_allowed.any(dim=-1, keepdim=True)
        attn = torch.where(has_any, F.softmax(scores, dim=-1), torch.zeros_like(scores))
        lit_out = self.lit_o(torch.matmul(attn, v_sel))

        alpha = torch.sigmoid(self.blend_gate(h))
        mixed = (1.0 - alpha) * holo_out + alpha * lit_out
        return x + mixed

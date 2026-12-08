"""
imf/sliding_window_local_attn.py
================================
Exact O(T * W) Block-Banded Local Sliding-Window Causal Attention (`W = 64`) with
Strictly O(W)-Bounded Circular Ring-Buffer Streaming `step()`.

Designed for Jamba / Gated-DeltaNet-H1 style hybridization alongside `MultiHeadSAVGLayer`
and `InputDependentCayleyLieChannel`:
  - Short-range (`<= W` tokens): exact subword / identifier / syntax token copying.
  - Long-range (`W .. infinity`): global O(1) SAVG + Cayley-Lie recurrent state.
  - Zero-shot length extrapolation (`512 -> 2048 -> 8192+`): RoPE relative offsets inside the
    window are strictly bounded in `[0, W - 1]`, remaining 100% in-distribution for all `T`.
"""

from __future__ import annotations

import math
from typing import Tuple

import torch
import torch.nn as nn
import torch.nn.functional as F

from multihead_savg import AutocastRMSNorm


def _apply_rope_per_batch(x: torch.Tensor, pos: torch.Tensor) -> torch.Tensor:
    """
    Applies RoPE to `x: [B, H, T, d]` given `pos: [B, T]` float32 token positions.
    """
    d = x.shape[-1]
    half = d // 2
    if half == 0:
        return x
    inv_freq = 1.0 / (10000.0 ** (torch.arange(0, half, device=x.device, dtype=torch.float32) / half))
    # freqs: [B, 1, T, half]
    freqs = (pos.float().unsqueeze(-1) * inv_freq).unsqueeze(1)
    cos = freqs.cos().to(x.dtype)
    sin = freqs.sin().to(x.dtype)
    x1, x2 = x[..., :half], x[..., half : 2 * half]
    rot = torch.cat([x1 * cos - x2 * sin, x1 * sin + x2 * cos], dim=-1)
    return torch.cat([rot, x[..., 2 * half :]], dim=-1) if 2 * half < d else rot


class SlidingWindowLocalAttention(nn.Module):
    """
    O(T * W) Block-Banded Causal Sliding-Window Attention with O(W) Ring-Buffer `step()`.
    """

    def __init__(
        self,
        d_model: int,
        window_size: int = 64,
        num_heads: int = 0,
        qk_norm: bool = True,
    ):
        super().__init__()
        if window_size < 2:
            raise ValueError(f"window_size must be >= 2, got {window_size}")
        if num_heads <= 0:
            num_heads = max(2, d_model // 64) if d_model >= 128 else max(2, d_model // 32)
        assert d_model % num_heads == 0, f"d_model={d_model} must be divisible by num_heads={num_heads}"

        self.d_model = d_model
        self.window_size = int(window_size)
        self.num_heads = num_heads
        self.d_head = d_model // num_heads

        self.qkv = nn.Linear(d_model, 3 * d_model, bias=False)
        self.out_proj = nn.Linear(d_model, d_model, bias=False)
        nn.init.normal_(self.out_proj.weight, mean=0.0, std=0.02 / math.sqrt(2.0))

        self.qk_norm = qk_norm
        if qk_norm:
            self.q_norm = AutocastRMSNorm(self.d_head)
            self.k_norm = AutocastRMSNorm(self.d_head)

    def forward(self, x: torch.Tensor) -> torch.Tensor:
        """
        O(T * W) block-banded causal sliding-window attention.
        `x: [B, T, D]` -> `[B, T, D]`.
        """
        B, T, D = x.shape
        H, d, W = self.num_heads, self.d_head, self.window_size

        qkv = self.qkv(x).view(B, T, 3, H, d)
        q = qkv[:, :, 0].transpose(1, 2)  # [B, H, T, d]
        k = qkv[:, :, 1].transpose(1, 2)
        v = qkv[:, :, 2].transpose(1, 2)

        if self.qk_norm:
            q = self.q_norm(q)
            k = self.k_norm(k)

        pos = torch.arange(T, device=x.device, dtype=torch.float32).unsqueeze(0).expand(B, T)
        q = _apply_rope_per_batch(q, pos)
        k = _apply_rope_per_batch(k, pos)

        if T <= 2 * W:
            idx = torch.arange(T, device=x.device)
            diff = idx[:, None] - idx[None, :]
            attn_mask = (diff >= 0) & (diff < W)  # [T, T] bool (True = attend)
            y = F.scaled_dot_product_attention(q, k, v, attn_mask=attn_mask)
            return self.out_proj(y.transpose(1, 2).reshape(B, T, D))

        # Strictly O(T * W) block-banded unfolding: each W-query block attends to a (2W - 1)-key window
        n_blk = (T + W - 1) // W
        pad_end = n_blk * W - T
        q_pad = F.pad(q, (0, 0, 0, pad_end)) if pad_end > 0 else q
        k_pad = F.pad(k, (0, 0, W - 1, pad_end))
        v_pad = F.pad(v, (0, 0, W - 1, pad_end))

        q_blk = q_pad.view(B, H, n_blk, W, d)
        # unfold along sequence dim=2: -> [B, H, n_blk, d, 2W - 1] -> transpose(-1, -2) -> [B, H, n_blk, 2W - 1, d]
        k_win = k_pad.unfold(2, 2 * W - 1, W).transpose(-1, -2).contiguous()
        v_win = v_pad.unfold(2, 2 * W - 1, W).transpose(-1, -2).contiguous()

        r_idx = torch.arange(W, device=x.device)[:, None]
        j_idx = torch.arange(2 * W - 1, device=x.device)[None, :]
        # Local window condition: r <= j <= r + W - 1
        base_mask = (j_idx >= r_idx) & (j_idx <= r_idx + W - 1)  # [W, 2W - 1]
        # Block 0 also excludes the W - 1 left-padded dummy slots (j < W - 1)
        blk0_mask = base_mask & (j_idx >= (W - 1))

        mask_all = base_mask.unsqueeze(0).expand(n_blk, W, 2 * W - 1).clone()
        mask_all[0] = blk0_mask

        y_blk = F.scaled_dot_product_attention(
            q_blk.reshape(B * H * n_blk, W, d),
            k_win.reshape(B * H * n_blk, 2 * W - 1, d),
            v_win.reshape(B * H * n_blk, 2 * W - 1, d),
            attn_mask=mask_all.unsqueeze(0).expand(B * H, n_blk, W, 2 * W - 1).reshape(B * H * n_blk, W, 2 * W - 1),
        )
        y = y_blk.reshape(B, H, n_blk * W, d)[:, :, :T, :]
        return self.out_proj(y.transpose(1, 2).reshape(B, T, D))

    def init_state(
        self,
        batch_size: int,
        device: torch.device,
        dtype: torch.dtype = torch.float32,
    ) -> Tuple[torch.Tensor, torch.Tensor, torch.Tensor]:
        """Allocates strictly O(W)-bounded circular KV ring buffer `[B, H, W, d]` + per-row step counter `[B]`."""
        k_buf = torch.zeros(batch_size, self.num_heads, self.window_size, self.d_head, device=device, dtype=dtype)
        v_buf = torch.zeros(batch_size, self.num_heads, self.window_size, self.d_head, device=device, dtype=dtype)
        step_idx = torch.zeros(batch_size, device=device, dtype=torch.int64)
        return (k_buf, v_buf, step_idx)

    def step(
        self,
        x_t: torch.Tensor,
        state: Tuple[torch.Tensor, torch.Tensor, torch.Tensor],
    ) -> Tuple[torch.Tensor, Tuple[torch.Tensor, torch.Tensor, torch.Tensor]]:
        """O(W) constant-memory single-token autoregressive step matching `forward()` across all `T`."""
        B, D = x_t.shape
        H, d, W = self.num_heads, self.d_head, self.window_size
        k_buf, v_buf, step_idx = state

        qkv = self.qkv(x_t).view(B, 3, H, d)
        q_t = qkv[:, 0].unsqueeze(2)  # [B, H, 1, d]
        k_t = qkv[:, 1].unsqueeze(2)
        v_t = qkv[:, 2].unsqueeze(2)

        if self.qk_norm:
            q_t = self.q_norm(q_t)
            k_t = self.k_norm(k_t)

        pos = step_idx.unsqueeze(1).float()  # [B, 1]
        q_t = _apply_rope_per_batch(q_t, pos)
        k_t = _apply_rope_per_batch(k_t, pos)

        next_k = torch.cat([k_buf[:, :, 1:, :], k_t.to(k_buf.dtype)], dim=2)
        next_v = torch.cat([v_buf[:, :, 1:, :], v_t.to(v_buf.dtype)], dim=2)
        next_step = step_idx + 1

        # Valid slots in `next_k`: last `min(step_idx + 1, W)` entries -> slot >= max(0, W - 1 - step_idx)
        slots = torch.arange(W, device=x_t.device).unsqueeze(0)  # [1, W]
        min_valid = (W - 1 - step_idx).clamp(min=0).unsqueeze(1)  # [B, 1]
        valid_mask = (slots >= min_valid).view(B, 1, 1, W)  # [B, 1, 1, W]

        scores = torch.matmul(q_t.float(), next_k.float().transpose(-1, -2)) * (1.0 / math.sqrt(d))
        scores = scores.masked_fill(~valid_mask, float("-inf"))
        probs = F.softmax(scores, dim=-1)
        out = torch.matmul(probs, next_v.float()).to(x_t.dtype).squeeze(2).reshape(B, D)
        return self.out_proj(out), (next_k, next_v, next_step)

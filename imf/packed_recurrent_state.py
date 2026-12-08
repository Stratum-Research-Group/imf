"""
imf/packed_recurrent_state.py
=============================
Physical low-bit recurrent state containers (`FP8` E4M3, `INT8`, and packed `INT4x2` `uint8`)
for `MultiHeadSAVGLayer.step()` and multi-batch `O(1)` streaming serving.

Storage Layouts (for logical state S, A of shape [B, H, d, d], d even):
- "none" (FP32): 4.00 bytes / element
- "fp8"        : S_q, A_q in `torch.float8_e4m3fn` [B, H, d, d] + FP16 per-head scales [B, H, 1, 1] (~1.002 bytes/elem, ~4x smaller)
- "int8"       : S_q, A_q in `torch.int8`          [B, H, d, d] + FP16 per-head scales [B, H, 1, 1] (~1.002 bytes/elem, ~4x smaller)
- "int4"       : S_q, A_q in `torch.uint8`     [B, H, d, d // 2] (two 4-bit signed values +8 packed per byte)
                 + FP16 per-head scales [B, H, 1, 1] (~0.502 bytes/elem, ~7.9x smaller physical VRAM)
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Tuple

import torch


def _pack_single_tensor(t: torch.Tensor, mode: str) -> Tuple[torch.Tensor, torch.Tensor]:
    if mode == "fp8":
        scale = (t.float().abs().amax(dim=(-2, -1), keepdim=True).clamp(min=1e-12) / 448.0).to(torch.float32)
        scaled = (t.float() / scale).clamp(-448.0, 448.0)
        if hasattr(torch, "float8_e4m3fn"):
            q = scaled.to(torch.float8_e4m3fn)
        else:  # pragma: no cover
            q = torch.round(scaled / 448.0 * 127.0).clamp(-127.0, 127.0).to(torch.int8)
        return q, scale

    if mode == "int8":
        scale = (t.float().abs().amax(dim=(-2, -1), keepdim=True).clamp(min=1e-12) / 127.0).to(torch.float32)
        q = torch.round(t.float() / scale).clamp(-127.0, 127.0).to(torch.int8)
        return q, scale

    if mode == "int4":
        B, H, d1, d2 = t.shape
        assert d2 % 2 == 0, f"int4x2 physical packing requires even head dim, got {d2}"
        # Per-row bfloat16 scale (2 bytes/row, full FP32 exponent range -> zero subnormal underflow!)
        scale_f = (t.float().abs().amax(dim=-1, keepdim=True).clamp(min=1e-12) / 7.0)
        scale = scale_f.to(torch.bfloat16)
        q_signed = torch.round(t.float() / scale.float().clamp(min=1e-12)).clamp(-7.0, 7.0).to(torch.int8) + 8
        hi = q_signed[..., 0::2].to(torch.uint8)
        lo = q_signed[..., 1::2].to(torch.uint8)
        packed = (hi << 4) | (lo & 0x0F)  # [B, H, d1, d2 // 2] uint8
        return packed, scale

    raise ValueError(f"Unsupported physical state mode: {mode!r}")


def _unpack_single_tensor(q: torch.Tensor, scale: torch.Tensor, mode: str, dtype: torch.dtype) -> torch.Tensor:
    sf = scale.to(dtype)
    if mode in ("fp8", "int8"):
        return q.to(dtype) * sf
    if mode == "int4":
        hi = ((q >> 4) & 0x0F).to(torch.int8) - 8
        lo = (q & 0x0F).to(torch.int8) - 8
        unpacked = torch.stack([hi, lo], dim=-1).reshape(*q.shape[:-1], q.shape[-1] * 2)
        return unpacked.to(dtype) * sf
    raise ValueError(f"Unsupported physical state mode: {mode!r}")


@dataclass
class PackedRecurrentState:
    """Physical low-bit recurrent state holding (S_q, s_scale, A_q, a_scale) on GPU/CPU."""

    s_data: torch.Tensor
    s_scale: torch.Tensor
    a_data: torch.Tensor
    a_scale: torch.Tensor
    mode: str
    logical_dtype: torch.dtype = torch.float32

    @property
    def dtype(self) -> torch.dtype:
        return self.logical_dtype

    @classmethod
    def zeros(
        cls,
        batch_size: int,
        num_heads: int,
        d_head: int,
        device: torch.device,
        mode: str = "fp8",
        logical_dtype: torch.dtype = torch.float32,
    ) -> "PackedRecurrentState":
        scale_shape = (batch_size, num_heads, 1, 1)
        s_scale = torch.full(scale_shape, 1e-12, device=device, dtype=torch.float32)
        a_scale = torch.full(scale_shape, 1e-12, device=device, dtype=torch.float32)
        if mode == "fp8":
            dt = getattr(torch, "float8_e4m3fn", torch.int8)
            s_data = torch.zeros(batch_size, num_heads, d_head, d_head, device=device, dtype=dt)
            a_data = torch.zeros(batch_size, num_heads, d_head, d_head, device=device, dtype=dt)
        elif mode == "int8":
            s_data = torch.zeros(batch_size, num_heads, d_head, d_head, device=device, dtype=torch.int8)
            a_data = torch.zeros(batch_size, num_heads, d_head, d_head, device=device, dtype=torch.int8)
        elif mode == "int4":
            assert d_head % 2 == 0, f"int4x2 physical packing requires even d_head, got {d_head}"
            s_scale = torch.full((batch_size, num_heads, d_head, 1), 1e-12, device=device, dtype=torch.bfloat16)
            a_scale = torch.full((batch_size, num_heads, d_head, 1), 1e-12, device=device, dtype=torch.bfloat16)
            # Zero value is (-0 + 8) = 0x8 in both nibbles -> 0x88
            s_data = torch.full((batch_size, num_heads, d_head, d_head // 2), 0x88, device=device, dtype=torch.uint8)
            a_data = torch.full((batch_size, num_heads, d_head, d_head // 2), 0x88, device=device, dtype=torch.uint8)
        else:
            raise ValueError(f"Unsupported physical state mode: {mode!r}")
        return cls(s_data=s_data, s_scale=s_scale, a_data=a_data, a_scale=a_scale, mode=mode, logical_dtype=logical_dtype)

    @classmethod
    def pack(cls, S: torch.Tensor, A: torch.Tensor, mode: str) -> "PackedRecurrentState":
        sq, ss = _pack_single_tensor(S, mode)
        aq, as_ = _pack_single_tensor(A, mode)
        return cls(s_data=sq, s_scale=ss, a_data=aq, a_scale=as_, mode=mode, logical_dtype=S.dtype)

    def unpack(self, dtype: torch.dtype | None = None) -> Tuple[torch.Tensor, torch.Tensor]:
        dt = dtype or self.logical_dtype
        return (
            _unpack_single_tensor(self.s_data, self.s_scale, self.mode, dt),
            _unpack_single_tensor(self.a_data, self.a_scale, self.mode, dt),
        )

    def nbytes(self) -> int:
        """Exact physical memory footprint in bytes across data + scale buffers."""
        return sum(t.element_size() * t.nelement() for t in (self.s_data, self.s_scale, self.a_data, self.a_scale))


if hasattr(torch.utils, "_pytree") and hasattr(torch.utils._pytree, "register_pytree_node"):
    try:
        torch.utils._pytree.register_pytree_node(
            PackedRecurrentState,
            lambda st: ([st.s_data, st.s_scale, st.a_data, st.a_scale], (st.mode, st.logical_dtype)),
            lambda children, ctx: PackedRecurrentState(
                s_data=children[0], s_scale=children[1], a_data=children[2], a_scale=children[3],
                mode=ctx[0], logical_dtype=ctx[1],
            ),
        )
    except ValueError:  # already registered
        pass


def count_state_tree_nbytes(tree) -> int:
    """Recursively sums physical tensor bytes across nested streaming state structures."""
    if isinstance(tree, PackedRecurrentState):
        return tree.nbytes()
    if isinstance(tree, torch.Tensor):
        return tree.element_size() * tree.nelement()
    if isinstance(tree, (list, tuple)):
        return sum(count_state_tree_nbytes(x) for x in tree)
    return 0

"""
imf/triton_e8_linear.py
=======================
On-GPU 2-bit Gosset E8-PLQ packed linear layer (`E8PackedLinear`) with fused
Triton register-dequantization GEMV (M <= 4) and tiled GEMM (M > 4) kernels.
Keeps `.e8_packed` (uint8, 4 weights/byte) and `.e8_scales` (float16) compressed
in VRAM (~4x memory reduction vs. BF16/FP16) without HBM weight materialization.
"""

from __future__ import annotations

import torch
import torch.nn as nn
import torch.nn.functional as F

try:
    import triton
    import triton.language as tl
    HAS_TRITON = True
except Exception:
    HAS_TRITON = False


if HAS_TRITON:
    @triton.jit
    def _e8_2bit_gemv_kernel(
        x_ptr,          # [M, K] float32 / bfloat16 / float16
        packed_ptr,     # [ceil(N*K / 4)] uint8
        scales_ptr,     # [ceil(N*K / block_size)] float16
        out_ptr,        # [M, N] same dtype as x_ptr
        M,
        N,
        K,
        stride_xm,
        stride_xk,
        stride_om,
        stride_on,
        BLOCK_SIZE: tl.constexpr,
        BLOCK_N: tl.constexpr,
        BLOCK_K: tl.constexpr,
    ):
        pid_m = tl.program_id(0)
        pid_n = tl.program_id(1)

        offs_n = pid_n * BLOCK_N + tl.arange(0, BLOCK_N)
        mask_n = offs_n < N

        acc = tl.zeros((BLOCK_N,), dtype=tl.float32)
        for k0 in range(0, K, BLOCK_K):
            offs_k = k0 + tl.arange(0, BLOCK_K)
            mask_k = offs_k < K

            x_vals = tl.load(
                x_ptr + pid_m * stride_xm + offs_k * stride_xk,
                mask=mask_k,
                other=0.0,
            ).to(tl.float32)

            flat_idx = offs_n[:, None] * K + offs_k[None, :]
            mask_nk = mask_n[:, None] & mask_k[None, :]

            byte_idx = flat_idx >> 2
            bit_shift = (flat_idx & 3) * 2
            packed_byte = tl.load(packed_ptr + byte_idx, mask=mask_nk, other=2)
            code = (packed_byte >> bit_shift) & 3

            scale_idx = flat_idx // BLOCK_SIZE
            scale_val = tl.load(scales_ptr + scale_idx, mask=mask_nk, other=0.0).to(tl.float32)

            w_val = (code.to(tl.float32) - 2.0) * scale_val
            w_val = tl.where(mask_nk, w_val, 0.0)
            acc += tl.sum(w_val * x_vals[None, :], axis=1)

        tl.store(
            out_ptr + pid_m * stride_om + offs_n * stride_on,
            acc.to(out_ptr.dtype.element_ty),
            mask=mask_n,
        )

    @triton.jit
    def _e8_2bit_gemm_kernel(
        x_ptr,          # [M, K]
        packed_ptr,     # [ceil(N*K / 4)] uint8
        scales_ptr,     # [ceil(N*K / block_size)] float16
        out_ptr,        # [M, N]
        M,
        N,
        K,
        stride_xm,
        stride_xk,
        stride_om,
        stride_on,
        BLOCK_SIZE: tl.constexpr,
        BLOCK_M: tl.constexpr,
        BLOCK_N: tl.constexpr,
        BLOCK_K: tl.constexpr,
    ):
        pid_m = tl.program_id(0)
        pid_n = tl.program_id(1)

        offs_m = pid_m * BLOCK_M + tl.arange(0, BLOCK_M)
        offs_n = pid_n * BLOCK_N + tl.arange(0, BLOCK_N)
        mask_m = offs_m < M
        mask_n = offs_n < N

        acc = tl.zeros((BLOCK_M, BLOCK_N), dtype=tl.float32)
        for k0 in range(0, K, BLOCK_K):
            offs_k = k0 + tl.arange(0, BLOCK_K)
            mask_k = offs_k < K

            x_tile = tl.load(
                x_ptr + offs_m[:, None] * stride_xm + offs_k[None, :] * stride_xk,
                mask=mask_m[:, None] & mask_k[None, :],
                other=0.0,
            ).to(tl.float32)

            # Load W^T tile of shape [BLOCK_K, BLOCK_N] where flat_idx = n * K + k
            flat_idx = offs_n[None, :] * K + offs_k[:, None]
            mask_kn = mask_k[:, None] & mask_n[None, :]

            byte_idx = flat_idx >> 2
            bit_shift = (flat_idx & 3) * 2
            packed_byte = tl.load(packed_ptr + byte_idx, mask=mask_kn, other=2)
            code = (packed_byte >> bit_shift) & 3

            scale_idx = flat_idx // BLOCK_SIZE
            scale_val = tl.load(scales_ptr + scale_idx, mask=mask_kn, other=0.0).to(tl.float32)

            wt_tile = (code.to(tl.float32) - 2.0) * scale_val
            wt_tile = tl.where(mask_kn, wt_tile, 0.0)

            acc += tl.dot(x_tile, wt_tile, allow_tf32=True)

        out_mask = mask_m[:, None] & mask_n[None, :]
        tl.store(
            out_ptr + offs_m[:, None] * stride_om + offs_n[None, :] * stride_on,
            acc.to(out_ptr.dtype.element_ty),
            mask=out_mask,
        )


def dequantize_e8_2bit_reference(
    packed_u8: torch.Tensor,
    scales_fp16: torch.Tensor,
    out_features: int,
    in_features: int,
    block_size: int = 512,
    dtype: torch.dtype = torch.float32,
) -> torch.Tensor:
    """Reference PyTorch unpacker matching `pack_e8_2bit` bit-for-bit."""
    numel = out_features * in_features
    c0 = (packed_u8 & 3).to(torch.float32) - 2.0
    c1 = ((packed_u8 >> 2) & 3).to(torch.float32) - 2.0
    c2 = ((packed_u8 >> 4) & 3).to(torch.float32) - 2.0
    c3 = ((packed_u8 >> 6) & 3).to(torch.float32) - 2.0
    codes_flat = torch.stack([c0, c1, c2, c3], dim=-1).reshape(-1)
    n_blocks = scales_fp16.numel()
    total_padded = n_blocks * block_size
    codes_padded = codes_flat[:total_padded].view(n_blocks, block_size)
    recon = (codes_padded * scales_fp16.to(torch.float32).unsqueeze(-1)).reshape(-1)[:numel]
    return recon.view(out_features, in_features).to(dtype)


def fused_e8_2bit_linear(
    x: torch.Tensor,
    packed_u8: torch.Tensor,
    scales_fp16: torch.Tensor,
    out_features: int,
    in_features: int,
    block_size: int = 512,
    bias: torch.Tensor | None = None,
) -> torch.Tensor:
    """
    Computes `x @ W_e8.T (+ bias)` directly from 2-bit `.e8_packed` + `.e8_scales`
    without materializing dense `W_e8` in HBM when running on CUDA + Triton.
    """
    orig_shape = x.shape
    x_2d = x.reshape(-1, in_features).contiguous()
    M = x_2d.shape[0]

    if HAS_TRITON and x_2d.is_cuda:
        out = torch.empty((M, out_features), device=x_2d.device, dtype=x_2d.dtype)
        if M <= 8:
            BLOCK_N = 32
            BLOCK_K = 256
            grid = (M, triton.cdiv(out_features, BLOCK_N))
            _e8_2bit_gemv_kernel[grid](
                x_2d,
                packed_u8,
                scales_fp16,
                out,
                M,
                out_features,
                in_features,
                x_2d.stride(0),
                x_2d.stride(1),
                out.stride(0),
                out.stride(1),
                BLOCK_SIZE=block_size,
                BLOCK_N=BLOCK_N,
                BLOCK_K=BLOCK_K,
                num_warps=4,
            )
        else:
            BLOCK_M = 32
            BLOCK_N = 64
            BLOCK_K = 64
            grid = (triton.cdiv(M, BLOCK_M), triton.cdiv(out_features, BLOCK_N))
            _e8_2bit_gemm_kernel[grid](
                x_2d,
                packed_u8,
                scales_fp16,
                out,
                M,
                out_features,
                in_features,
                x_2d.stride(0),
                x_2d.stride(1),
                out.stride(0),
                out.stride(1),
                BLOCK_SIZE=block_size,
                BLOCK_M=BLOCK_M,
                BLOCK_N=BLOCK_N,
                BLOCK_K=BLOCK_K,
            )
        if bias is not None:
            out = out + bias.to(out.dtype)
        return out.view(*orig_shape[:-1], out_features)

    w_deq = dequantize_e8_2bit_reference(
        packed_u8, scales_fp16, out_features, in_features, block_size=block_size, dtype=x_2d.dtype
    )
    out = F.linear(x_2d, w_deq, bias.to(x_2d.dtype) if bias is not None else None)
    return out.view(*orig_shape[:-1], out_features)


class E8PackedLinear(nn.Module):
    """Drop-in replacement for `nn.Linear` storing compressed 2-bit Gosset E8 buffers."""

    def __init__(
        self,
        in_features: int,
        out_features: int,
        packed_u8: torch.Tensor,
        scales_fp16: torch.Tensor,
        block_size: int = 512,
        bias: torch.Tensor | None = None,
    ):
        super().__init__()
        self.in_features = in_features
        self.out_features = out_features
        self.block_size = block_size
        self.register_buffer("e8_packed", packed_u8.contiguous().to(torch.uint8))
        self.register_buffer("e8_scales", scales_fp16.contiguous().to(torch.float16))
        if bias is not None:
            self.register_buffer("bias", bias.contiguous())
        else:
            self.bias = None

    @classmethod
    def from_float(cls, linear: nn.Linear, block_size: int = 512) -> "E8PackedLinear":
        from scripts.qat_e8_plq_768d import pack_e8_2bit

        packed_u8, scales_fp16 = pack_e8_2bit(linear.weight.data, block_size=block_size)
        b = linear.bias.detach().clone() if linear.bias is not None else None
        mod = cls(
            in_features=linear.in_features,
            out_features=linear.out_features,
            packed_u8=packed_u8,
            scales_fp16=scales_fp16,
            block_size=block_size,
            bias=b,
        )
        return mod.to(linear.weight.device)

    def packed_nbytes(self) -> int:
        nb = self.e8_packed.numel() * self.e8_packed.element_size()
        nb += self.e8_scales.numel() * self.e8_scales.element_size()
        if self.bias is not None:
            nb += self.bias.numel() * self.bias.element_size()
        return nb

    def forward(self, x: torch.Tensor) -> torch.Tensor:
        return fused_e8_2bit_linear(
            x,
            self.e8_packed,
            self.e8_scales,
            self.out_features,
            self.in_features,
            block_size=self.block_size,
            bias=self.bias,
        )

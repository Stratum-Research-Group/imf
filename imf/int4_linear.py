"""Fused group-wise int4 x bf16/fp16/fp32 linear layer."""

import torch
import torch.nn as nn
import torch.nn.functional as F

try:
    import triton
    import triton.language as tl
    HAS_TRITON = True
except ImportError:  # pragma: no cover
    HAS_TRITON = False


if HAS_TRITON:
    @triton.jit
    def _int4_linear_kernel(
        X_ptr, QW_ptr, S_ptr, Y_ptr,
        M, N, K,
        stride_xm, stride_xk,
        stride_ym, stride_yn,
        GROUP_SIZE: tl.constexpr,
        BLOCK_M: tl.constexpr,
        BLOCK_N: tl.constexpr,
        BLOCK_K: tl.constexpr,
    ):
        pid_m = tl.program_id(0)
        pid_n = tl.program_id(1)
        offs_m = pid_m * BLOCK_M + tl.arange(0, BLOCK_M)
        offs_n = pid_n * BLOCK_N + tl.arange(0, BLOCK_N)
        acc = tl.zeros((BLOCK_M, BLOCK_N), dtype=tl.float32)

        for k0 in range(0, K, BLOCK_K):
            offs_k = k0 + tl.arange(0, BLOCK_K)
            x_mask = (offs_m[:, None] < M) & (offs_k[None, :] < K)
            x = tl.load(X_ptr + offs_m[:, None] * stride_xm + offs_k[None, :] * stride_xk, mask=x_mask, other=0.0).to(tl.float32)

            flat_idx = offs_n[:, None] * K + offs_k[None, :]
            byte_idx = flat_idx // 2
            is_lo = (flat_idx % 2) == 1
            w_mask = (offs_n[:, None] < N) & (offs_k[None, :] < K)
            packed = tl.load(QW_ptr + byte_idx, mask=w_mask, other=0)
            nib = tl.where(is_lo, packed & 0x0F, (packed >> 4) & 0x0F).to(tl.int32) - 8
            grp_idx = flat_idx // GROUP_SIZE
            scale = tl.load(S_ptr + grp_idx, mask=w_mask, other=1.0).to(tl.float32)
            w = nib.to(tl.float32) * scale

            acc += tl.dot(x, tl.trans(w))

        y_mask = (offs_m[:, None] < M) & (offs_n[None, :] < N)
        tl.store(Y_ptr + offs_m[:, None] * stride_ym + offs_n[None, :] * stride_yn, acc, mask=y_mask)


class Int4Linear(nn.Module):
    """Group-wise int4 quantized linear layer (packs 2 int4 weights per uint8)."""

    def __init__(self, in_features: int, out_features: int, group_size: int = 32, bias: bool = False):
        super().__init__()
        self.in_features = in_features
        self.out_features = out_features
        self.group_size = group_size
        numel = out_features * in_features
        pad = (-numel) % group_size
        n_groups = (numel + pad) // group_size
        self.register_buffer("qweight", torch.zeros((numel + pad) // 2, dtype=torch.uint8))
        self.register_buffer("scales", torch.ones(n_groups, dtype=torch.float32))
        self.bias = nn.Parameter(torch.zeros(out_features)) if bias else None

    @classmethod
    def from_linear(cls, linear: nn.Linear, group_size: int = 32) -> "Int4Linear":
        layer = cls(linear.in_features, linear.out_features, group_size=group_size, bias=linear.bias is not None)
        w = linear.weight.detach().float().reshape(-1)
        pad = (-w.numel()) % group_size
        if pad > 0:
            w = torch.cat([w, torch.zeros(pad, device=w.device, dtype=w.dtype)])
        groups = w.view(-1, group_size)
        scales = (groups.abs().max(dim=1, keepdim=True).values / 7.0).clamp(min=1e-8)
        q = (groups / scales).round().clamp(-7, 7).to(torch.int8) + 8
        q_flat = q.reshape(-1)
        packed = (q_flat[0::2].to(torch.uint8) << 4) | (q_flat[1::2].to(torch.uint8) & 0x0F)
        layer.qweight.copy_(packed)
        layer.scales.copy_(scales.squeeze(1))
        if linear.bias is not None and layer.bias is not None:
            layer.bias.data.copy_(linear.bias.detach())
        return layer.to(linear.weight.device)

    def dequantize(self, dtype: torch.dtype) -> torch.Tensor:
        hi = ((self.qweight >> 4) & 0x0F).to(torch.int8) - 8
        lo = (self.qweight & 0x0F).to(torch.int8) - 8
        q = torch.stack([hi, lo], dim=-1).reshape(-1).view(-1, self.group_size).float()
        w = (q * self.scales.unsqueeze(1)).reshape(-1)[: self.out_features * self.in_features]
        return w.view(self.out_features, self.in_features).to(dtype)

    def forward(self, x: torch.Tensor) -> torch.Tensor:
        if HAS_TRITON and x.is_cuda and self.in_features % 32 == 0 and self.out_features % 16 == 0:
            orig_shape = x.shape
            x2d = x.reshape(-1, self.in_features).contiguous()
            M, K = x2d.shape
            N = self.out_features
            y = torch.empty((M, N), device=x.device, dtype=x.dtype)
            BLOCK_M, BLOCK_N, BLOCK_K = 16, 32, 32
            grid = (triton.cdiv(M, BLOCK_M), triton.cdiv(N, BLOCK_N))
            _int4_linear_kernel[grid](
                x2d, self.qweight, self.scales, y,
                M, N, K,
                x2d.stride(0), x2d.stride(1),
                y.stride(0), y.stride(1),
                GROUP_SIZE=self.group_size,
                BLOCK_M=BLOCK_M, BLOCK_N=BLOCK_N, BLOCK_K=BLOCK_K,
            )
            if self.bias is not None:
                y = y + self.bias.to(x.dtype)
            return y.view(*orig_shape[:-1], N)
        w = self.dequantize(x.dtype)
        return F.linear(x, w, self.bias.to(x.dtype) if self.bias is not None else None)

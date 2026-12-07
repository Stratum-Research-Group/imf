"""Fused group-wise int4 x bf16/fp16/fp32 linear layer."""

import torch
import torch.nn as nn
import torch.nn.functional as F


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
        w = self.dequantize(x.dtype)
        return F.linear(x, w, self.bias.to(x.dtype) if self.bias is not None else None)

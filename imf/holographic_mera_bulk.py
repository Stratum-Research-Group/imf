"""
Phase 2 Holographic LLM Prototype: Multi-Scale MERA / Renormalization Group (RG)
Bulk Architecture on the Poincaré Ball D_kappa^n.

Maps a 1D boundary token sequence into a multi-scale hyperbolic bulk using:
  1. Unitary Cayley SO(2D) disentanglers across adjacent pairs.
  2. Ungar Möbius gyroaddition coarse-graining into deeper Poincaré ball scales.
  3. Multi-scale Entanglement Wedge readout using hyperbolic geodesic distances.
"""

import math
import torch
import torch.nn as nn
import torch.nn.functional as F

from imf.hyperbolic_polytope_tiling import hyperbolic_distance, poincare_project


def mobius_add(u: torch.Tensor, v: torch.Tensor, c: float = 1.0, eps: float = 1e-6) -> torch.Tensor:
    """
    Ungar's Möbius gyroaddition on the Poincaré ball D_c^n = {x : c ||x||^2 < 1}.
    """
    uv = torch.sum(u * v, dim=-1, keepdim=True)
    u_sq = torch.sum(u * u, dim=-1, keepdim=True)
    v_sq = torch.sum(v * v, dim=-1, keepdim=True)

    num = (1.0 + 2.0 * c * uv + c * v_sq) * u + (1.0 - c * u_sq) * v
    den = 1.0 + 2.0 * c * uv + (c * c) * u_sq * v_sq
    out = num / den.clamp_min(eps)
    max_norm = (1.0 - 1e-3) / math.sqrt(c)
    return poincare_project(out, max_norm=max_norm)


class CayleyDisentangler(nn.Module):
    """
    Unitary block-diagonal SO(4)^k Cayley disentangler operating on adjacent
    token pairs [B, L/2, 2D] in O(D) instead of dense O(D^3) linalg.solve.
    Falls back to dense SO(2D) if 2*dim is not divisible by 4.
    """

    def __init__(self, dim: int):
        super().__init__()
        self.dim = dim
        self.use_so4_blocks = (2 * dim) % 4 == 0
        if self.use_so4_blocks:
            self.num_blocks = (2 * dim) // 4
            self.skew_gen = nn.Parameter(torch.randn(self.num_blocks, 4, 4) * 0.01)
        else:
            self.skew_gen = nn.Parameter(torch.randn(2 * dim, 2 * dim) * 0.01)

    def get_rotor(self) -> torch.Tensor:
        if self.use_so4_blocks:
            eye = torch.eye(4, device=self.skew_gen.device, dtype=self.skew_gen.dtype).unsqueeze(0)
            skew = 0.5 * (self.skew_gen - self.skew_gen.transpose(-2, -1))
            blocks = torch.linalg.solve(eye + skew, eye - skew)  # [K, 4, 4]
            return torch.block_diag(*blocks.unbind(0))
        eye = torch.eye(2 * self.dim, device=self.skew_gen.device, dtype=self.skew_gen.dtype)
        skew = 0.5 * (self.skew_gen - self.skew_gen.T)
        return torch.linalg.solve(eye + skew, eye - skew)

    def forward(self, pairs: torch.Tensor) -> torch.Tensor:
        """
        Args:
            pairs: [B, L // 2, 2, D]
        Returns:
            disentangled pairs: [B, L // 2, 2, D]
        """
        bsz, n_pairs, _, d = pairs.shape
        if self.use_so4_blocks:
            eye = torch.eye(4, device=self.skew_gen.device, dtype=pairs.dtype).unsqueeze(0)
            skew = 0.5 * (self.skew_gen - self.skew_gen.transpose(-2, -1)).to(pairs.dtype)
            blocks = torch.linalg.solve(eye + skew, eye - skew)  # [K, 4, 4]
            flat = pairs.reshape(bsz, n_pairs, self.num_blocks, 4)
            out = torch.einsum("bnki,kij->bnkj", flat, blocks)
            return out.reshape(bsz, n_pairs, 2, d)

        flat = pairs.reshape(bsz, n_pairs, 2 * d)
        rotor = self.get_rotor().to(pairs.dtype)
        out = torch.matmul(flat, rotor)
        return out.reshape(bsz, n_pairs, 2, d)


class HyperbolicCoarseGrainer(nn.Module):
    """
    Coarse-grains pairs of disentangled states (a, b) into a single bulk node
    on the Poincaré ball via Möbius gyroaddition and a learned tangent projection.
    """

    def __init__(self, dim: int, curvature: float = 1.0):
        super().__init__()
        self.dim = dim
        self.curvature = curvature
        self.proj = nn.Linear(dim, dim, bias=False)

    def forward(self, pairs: torch.Tensor) -> torch.Tensor:
        """
        Args:
            pairs: [B, L // 2, 2, D]
        Returns:
            coarse: [B, L // 2, D] inside Poincaré ball
        """
        a = poincare_project(pairs[:, :, 0, :], max_norm=(1.0 - 1e-3) / math.sqrt(self.curvature))
        b = poincare_project(pairs[:, :, 1, :], max_norm=(1.0 - 1e-3) / math.sqrt(self.curvature))
        # Gyro-midpoint: combine pair in hyperbolic space, then project to next scale.
        combined = mobius_add(a, b, c=self.curvature)
        projected = self.proj(combined)
        return poincare_project(projected, max_norm=(1.0 - 1e-3) / math.sqrt(self.curvature))


class HolographicMERABulk(nn.Module):
    """
    Multi-scale MERA / Renormalization Group (RG) Bulk Layer on D_kappa^n.
    Constructs a tower of coarse-grained hyperbolic bulk scales from a 1D boundary
    sequence and performs multi-scale entanglement-wedge readout per boundary token.
    """

    def __init__(self, dim: int, num_scales: int = 3, curvature: float = 1.0, temperature: float = 1.0):
        super().__init__()
        self.dim = dim
        self.num_scales = num_scales
        self.curvature = curvature
        self.temperature = temperature

        self.in_proj = nn.Linear(dim, dim)
        self.disentanglers = nn.ModuleList([CayleyDisentangler(dim) for _ in range(num_scales)])
        self.coarse_grainers = nn.ModuleList([HyperbolicCoarseGrainer(dim, curvature=curvature) for _ in range(num_scales)])
        self.scale_proj = nn.Linear(dim, dim)
        self.out_norm = nn.LayerNorm(dim)

    def build_rg_tower(self, x: torch.Tensor) -> tuple[list[torch.Tensor], int]:
        """
        Args:
            x: [B, L, D]
        Returns:
            scales: list of tensors [s_0 (boundary), s_1, ..., s_num_scales (deep bulk)]
            orig_len: original sequence length L before power-of-2 padding
        """
        bsz, orig_len, dim = x.shape
        unit = 1 << self.num_scales
        pad_len = (unit - (orig_len % unit)) % unit
        if pad_len > 0:
            x = F.pad(x, (0, 0, 0, pad_len))

        max_norm = (1.0 - 1e-3) / math.sqrt(self.curvature)
        curr = poincare_project(self.in_proj(x), max_norm=max_norm)
        scales = [curr]

        for disentangle, coarse in zip(self.disentanglers, self.coarse_grainers):
            cur_len = curr.shape[1]
            pairs = curr.reshape(bsz, cur_len // 2, 2, dim)
            disentangled = disentangle(pairs)
            curr = coarse(disentangled)
            scales.append(curr)

        return scales, orig_len

    def forward(
        self,
        x: torch.Tensor,
        return_scales: bool = False,
    ) -> torch.Tensor | tuple[torch.Tensor, list[torch.Tensor]]:
        """
        Args:
            x: Boundary sequence [B, L, D]
            return_scales: If True, returns (output, scales_list)
        """
        scales, orig_len = self.build_rg_tower(x)
        boundary = scales[0]  # [B, L_pad, D]
        l_pad = boundary.shape[1]

        # Gather each boundary token's multi-scale ancestor wedge [B, L_pad, S+1, D]
        aligned_scales = [boundary]
        for s_idx in range(1, len(scales)):
            repeat_factor = 1 << s_idx
            expanded = scales[s_idx].repeat_interleave(repeat_factor, dim=1)[:, :l_pad, :]
            aligned_scales.append(expanded)

        wedge = torch.stack(aligned_scales, dim=2)  # [B, L_pad, S+1, D]
        # Hyperbolic geodesic attention across scales for each boundary position.
        q_pos = boundary.unsqueeze(2).expand_as(wedge)
        dists = hyperbolic_distance(q_pos, wedge)  # [B, L_pad, S+1]
        weights = F.softmax(-dists / self.temperature, dim=-1).unsqueeze(-1)  # [B, L_pad, S+1, 1]

        aggregated = torch.sum(weights * wedge, dim=2)[:, :orig_len, :]  # [B, L, D]
        out = self.out_norm(x + self.scale_proj(aggregated))

        if return_scales:
            return out, scales
        return out


class CausalHolographicMERABulk(nn.Module):
    """
    Strictly Causal Multi-Scale MERA / RG Bulk Layer on D_kappa^n.
    At scale s with dilation d = 2^s, position t pairs only with causal
    past position (t - d), guaranteeing zero future token leakage for
    autoregressive language modeling.
    """

    def __init__(self, dim: int, num_scales: int = 3, curvature: float = 1.0, temperature: float = 1.0):
        super().__init__()
        self.dim = dim
        self.num_scales = num_scales
        self.curvature = curvature
        self.temperature = temperature

        self.in_proj = nn.Linear(dim, dim)
        self.disentanglers = nn.ModuleList([CayleyDisentangler(dim) for _ in range(num_scales)])
        self.coarse_grainers = nn.ModuleList([HyperbolicCoarseGrainer(dim, curvature=curvature) for _ in range(num_scales)])
        self.scale_proj = nn.Linear(dim, dim)
        self.out_norm = nn.LayerNorm(dim)

    def forward(
        self,
        x: torch.Tensor,
        return_scales: bool = False,
    ) -> torch.Tensor | tuple[torch.Tensor, list[torch.Tensor]]:
        max_norm = (1.0 - 1e-3) / math.sqrt(self.curvature)
        curr = poincare_project(self.in_proj(x), max_norm=max_norm)  # [B, L, D]
        scales = [curr]

        for s_idx, (disentangle, coarse) in enumerate(zip(self.disentanglers, self.coarse_grainers)):
            dilation = 1 << s_idx
            # Causal left-shift by `dilation`: pad zeros on the left, drop rightmost `dilation`
            left = F.pad(curr, (0, 0, dilation, 0))[:, : curr.shape[1], :]
            pairs = torch.stack([left, curr], dim=2)  # [B, L, 2, D]
            disentangled = disentangle(pairs)
            curr = coarse(disentangled)  # [B, L, D]
            scales.append(curr)

        boundary = scales[0]
        wedge = torch.stack(scales, dim=2)  # [B, L, S+1, D]
        q_pos = boundary.unsqueeze(2).expand_as(wedge)
        dists = hyperbolic_distance(q_pos, wedge)  # [B, L, S+1]
        weights = F.softmax(-dists / self.temperature, dim=-1).unsqueeze(-1)

        aggregated = torch.sum(weights * wedge, dim=2)
        out = self.out_norm(x + self.scale_proj(aggregated))

        if return_scales:
            return out, scales
        return out

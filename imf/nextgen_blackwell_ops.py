"""
imf/nextgen_blackwell_ops.py

Next-Generation SM 12.0 Blackwell Kernels & High-Dimensional Polytope Training Primitives:
1. Autograd wrappers for compiled csrc/*.so CUDA kernels:
   - BlackwellFusedRoPE (csrc/fused_blackwell_rotary_embedding.so)
   - BlackwellFusedSwiGLU (csrc/fused_blackwell_flash_swiglu.so)
   - BlackwellDualVortexRMSNorm (csrc/fused_blackwell_dual_vortex_norm.so)
   - BlackwellFusedCrossEntropy (csrc/fused_blackwell_fused_cross_entropy.so)
2. Geometric High-Dimensional Primitives:
   - CayleyStiefelOrthogonal8x8 (exact SO(8)^k via csrc/fused_blackwell_cayley_orthogonal.so + autograd solve)
   - DebiasedE8ProductVoronoiRouter (Product-of-E8 Voronoi routing + Aux-Loss-Free dual bias debiasing via csrc/fused_blackwell_e8_lattice_quant.so & fused_blackwell_debias_topk.so)
   - RiemannianMuonCayleyOptimizer (Newton-Schulz orthogonalized Muon for 2D matrices, skew-tangent updates for so(8), AdamW for embeddings/1D)
   - GeodesicLatentJEPALoss (EMA stop-grad geodesic sphere prediction across latent polytope states)
"""

import ctypes
import math
import os
from typing import Dict, Iterable, Optional, Tuple

import torch
import torch.nn as nn
import torch.nn.functional as F

_LIB_CACHE: Dict[str, Optional[ctypes.CDLL]] = {}

_SO_SIGNATURES = {
    "csrc/fused_blackwell_rotary_embedding.so": (
        "launch_rotary_embedding",
        [ctypes.c_void_p, ctypes.c_void_p, ctypes.c_int, ctypes.c_int, ctypes.c_int],
        ctypes.c_int,
    ),
    "csrc/fused_blackwell_flash_swiglu.so": (
        "launch_flash_swiglu",
        [ctypes.c_void_p, ctypes.c_void_p, ctypes.c_void_p, ctypes.c_size_t],
        ctypes.c_int,
    ),
    "csrc/fused_blackwell_dual_vortex_norm.so": (
        "launch_dual_vortex_norm",
        [ctypes.c_void_p] * 4 + [ctypes.c_int, ctypes.c_int, ctypes.c_float],
        ctypes.c_int,
    ),
    "csrc/fused_blackwell_fused_cross_entropy.so": (
        "launch_fused_cross_entropy",
        [ctypes.c_void_p] * 3 + [ctypes.c_int, ctypes.c_int],
        ctypes.c_int,
    ),
    "csrc/fused_blackwell_cayley_orthogonal.so": (
        "launch_cayley_orthogonal",
        [ctypes.c_void_p, ctypes.c_void_p, ctypes.c_int],
        ctypes.c_int,
    ),
    "csrc/fused_blackwell_e8_lattice_quant.so": (
        "launch_e8_lattice_quant",
        [ctypes.c_void_p, ctypes.c_void_p, ctypes.c_int],
        ctypes.c_int,
    ),
    "csrc/fused_blackwell_debias_topk.so": (
        "launch_debias_topk",
        [ctypes.c_void_p] * 4 + [ctypes.c_int] * 3,
        ctypes.c_int,
    ),
    "build/libfused_blackwell_leech24_full_shell.so": (
        "launch_leech24_full_shell_snap",
        [ctypes.c_void_p, ctypes.c_void_p, ctypes.c_void_p, ctypes.c_void_p, ctypes.c_int],
        ctypes.c_int,
    ),
    "csrc/fused_blackwell_leech24_full_shell.so": (
        "launch_leech24_full_shell_snap",
        [ctypes.c_void_p, ctypes.c_void_p, ctypes.c_void_p, ctypes.c_void_p, ctypes.c_int],
        ctypes.c_int,
    ),
}


def _load_so(rel_path: str) -> Optional[ctypes.CDLL]:
    if rel_path not in _LIB_CACHE:
        if os.path.exists(rel_path):
            lib = ctypes.CDLL(rel_path)
            sig = _SO_SIGNATURES.get(rel_path)
            if sig is not None:
                fn_name, argtypes, restype = sig
                fn = getattr(lib, fn_name, None)
                if fn is not None:
                    fn.argtypes = argtypes
                    fn.restype = restype
            _LIB_CACHE[rel_path] = lib
        else:
            _LIB_CACHE[rel_path] = None
    return _LIB_CACHE[rel_path]


# ------------------------------------------------------------------------------
# 1. Blackwell Fused RoPE (Autograd + SM120 CUDA)
# ------------------------------------------------------------------------------
class _BlackwellRoPEFn(torch.autograd.Function):
    @staticmethod
    def forward(ctx, x: torch.Tensor) -> torch.Tensor:
        # x: [..., S, D]
        S, D = x.size(-2), x.size(-1)
        ctx.shape = x.shape
        ctx.S = S
        ctx.D = D
        if S == 0 or D == 0:
            return x.clone()
        rows = x.numel() // D

        lib = _load_so("csrc/fused_blackwell_rotary_embedding.so")
        if lib is not None and x.is_cuda and (not torch.cuda.is_current_stream_capturing()) and D % 2 == 0:
            xf = x.float().contiguous()
            out = torch.empty_like(xf)
            rc = lib.launch_rotary_embedding(xf.data_ptr(), out.data_ptr(), rows, S, D)
            if rc == 0:
                return out.to(x.dtype)

        # Fallback PyTorch exact match
        half = D // 2
        pos = torch.arange(S, device=x.device, dtype=torch.float32).unsqueeze(1)
        freq = 10000.0 ** (-2.0 * torch.arange(half, device=x.device, dtype=torch.float32) / D)
        ang = pos * freq.unsqueeze(0)
        c, s = torch.cos(ang), torch.sin(ang)
        xf = x.float()
        x1, x2 = xf[..., :half], xf[..., half:]
        return torch.cat([x1 * c - x2 * s, x2 * c + x1 * s], dim=-1).to(x.dtype)

    @staticmethod
    def backward(ctx, grad_out: torch.Tensor) -> torch.Tensor:
        S, D = ctx.S, ctx.D
        if S == 0 or D == 0:
            return grad_out.clone()
        half = D // 2
        pos = torch.arange(S, device=grad_out.device, dtype=torch.float32).unsqueeze(1)
        freq = 10000.0 ** (-2.0 * torch.arange(half, device=grad_out.device, dtype=torch.float32) / D)
        ang = pos * freq.unsqueeze(0)
        c, s = torch.cos(ang), torch.sin(ang)
        gf = grad_out.float()
        g1, g2 = gf[..., :half], gf[..., half:]
        # Exact transpose of [c -s; s c] is [c s; -s c]
        gx1 = g1 * c + g2 * s
        gx2 = g2 * c - g1 * s
        return torch.cat([gx1, gx2], dim=-1).to(grad_out.dtype)


def blackwell_rope(x: torch.Tensor) -> torch.Tensor:
    return _BlackwellRoPEFn.apply(x)


# ------------------------------------------------------------------------------
# 2. Blackwell Fused SwiGLU (Autograd + SM120 CUDA)
# ------------------------------------------------------------------------------
class _BlackwellSwiGLUFn(torch.autograd.Function):
    @staticmethod
    def forward(ctx, a: torch.Tensor, b: torch.Tensor) -> torch.Tensor:
        ctx.save_for_backward(a, b)
        lib = _load_so("csrc/fused_blackwell_flash_swiglu.so")
        if lib is not None and a.is_cuda and b.is_cuda and (not torch.cuda.is_current_stream_capturing()) and a.numel() > 0:
            af = a.float().contiguous()
            bf = b.float().contiguous()
            out = torch.empty_like(af)
            if lib.launch_flash_swiglu(af.data_ptr(), bf.data_ptr(), out.data_ptr(), af.numel()) == 0:
                return out.to(a.dtype)
        return (F.silu(a.float()) * b.float()).to(a.dtype)

    @staticmethod
    def backward(ctx, grad_out: torch.Tensor) -> Tuple[torch.Tensor, torch.Tensor]:
        a, b = ctx.saved_tensors
        af, bf, gf = a.float(), b.float(), grad_out.float()
        sig = torch.sigmoid(af)
        silu_a = af * sig
        dsilu_a = sig * (1.0 + af * (1.0 - sig))
        ga = gf * bf * dsilu_a
        gb = gf * silu_a
        return ga.to(a.dtype), gb.to(b.dtype)


def blackwell_swiglu(a: torch.Tensor, b: torch.Tensor) -> torch.Tensor:
    return _BlackwellSwiGLUFn.apply(a, b)


# ------------------------------------------------------------------------------
# 3. Blackwell Dual-Vortex Antipodal RMSNorm (Autograd + SM120 CUDA)
# ------------------------------------------------------------------------------
class _BlackwellDualVortexNormFn(torch.autograd.Function):
    @staticmethod
    def forward(ctx, x_pos: torch.Tensor, x_neg: torch.Tensor, gamma: torch.Tensor, eps: float) -> torch.Tensor:
        D = x_pos.size(-1)
        xp_f = x_pos.float().contiguous().view(-1, D)
        xn_f = x_neg.float().contiguous().view(-1, D)
        g_f = gamma.float().contiguous()
        rows = xp_f.size(0)

        safe_eps = max(float(eps), 1e-12)
        ctx.orig_shape = x_pos.shape
        ctx.in_dtype = x_pos.dtype
        ctx.eps = safe_eps

        lib = _load_so("csrc/fused_blackwell_dual_vortex_norm.so")
        out = None
        if lib is not None and x_pos.is_cuda and (not torch.cuda.is_current_stream_capturing()) and rows > 0:
            out_buf = torch.empty_like(xp_f)
            if lib.launch_dual_vortex_norm(xp_f.data_ptr(), xn_f.data_ptr(), g_f.data_ptr(), out_buf.data_ptr(), rows, D, safe_eps) == 0:
                out = out_buf

        diff = xp_f - xn_f
        inv_rms = torch.rsqrt(diff.pow(2).mean(dim=-1, keepdim=True) + safe_eps)
        if out is None:
            out = diff * inv_rms * g_f.unsqueeze(0)

        ctx.save_for_backward(diff, inv_rms, g_f)
        return out.view(*x_pos.shape).to(x_pos.dtype)

    @staticmethod
    def backward(ctx, grad_out: torch.Tensor) -> Tuple[torch.Tensor, torch.Tensor, torch.Tensor, None]:
        diff, inv_rms, g_f = ctx.saved_tensors
        D = diff.size(-1)
        gf = grad_out.float().contiguous().view(-1, D)
        d_hat = diff * inv_rms
        grad_gamma = (gf * d_hat).sum(dim=0)
        dy_g = gf * g_f.unsqueeze(0)
        grad_diff = inv_rms * (dy_g - d_hat * (dy_g * d_hat).mean(dim=-1, keepdim=True))
        return (
            grad_diff.view(*ctx.orig_shape).to(ctx.in_dtype),
            (-grad_diff).view(*ctx.orig_shape).to(ctx.in_dtype),
            grad_gamma.to(g_f.dtype),
            None,
        )


class BlackwellDualVortexRMSNorm(nn.Module):
    """Antipodal residual RMSNorm using SM 12.0 fused_blackwell_dual_vortex_norm.so."""

    def __init__(self, d_model: int, eps: float = 1e-6):
        super().__init__()
        self.weight = nn.Parameter(torch.ones(d_model))
        self.eps = eps

    def forward(self, x_pos: torch.Tensor, x_neg: Optional[torch.Tensor] = None) -> torch.Tensor:
        if x_neg is None:
            x_neg = torch.zeros_like(x_pos)
        return _BlackwellDualVortexNormFn.apply(x_pos, x_neg, self.weight, self.eps)


# ------------------------------------------------------------------------------
# 4. Blackwell Fused Cross-Entropy (Autograd + SM120 CUDA)
# ------------------------------------------------------------------------------
class _BlackwellCrossEntropyFn(torch.autograd.Function):
    @staticmethod
    def forward(ctx, logits: torch.Tensor, targets: torch.Tensor) -> torch.Tensor:
        N, V = logits.shape
        lf = logits.float().contiguous()
        t_i32 = targets.to(dtype=torch.int32).contiguous()
        ctx.save_for_backward(lf, targets.long())

        lib = _load_so("csrc/fused_blackwell_fused_cross_entropy.so")
        if lib is not None and logits.is_cuda and N > 0:
            losses = torch.empty(N, device=logits.device, dtype=torch.float32)
            if lib.launch_fused_cross_entropy(lf.data_ptr(), t_i32.data_ptr(), losses.data_ptr(), N, V) == 0:
                return losses.mean()
        return F.cross_entropy(lf, targets.long())

    @staticmethod
    def backward(ctx, grad_loss: torch.Tensor) -> Tuple[torch.Tensor, None]:
        lf, targets_l = ctx.saved_tensors
        N = lf.size(0)
        probs = torch.softmax(lf, dim=-1)
        probs.scatter_add_(1, targets_l.unsqueeze(1), torch.full((N, 1), -1.0, device=lf.device, dtype=lf.dtype))
        probs.mul_(grad_loss.float() / max(N, 1))
        return probs, None


def blackwell_cross_entropy(logits: torch.Tensor, targets: torch.Tensor, ignore_index: int = -100) -> torch.Tensor:
    flat_logits = logits.reshape(-1, logits.size(-1))
    flat_targets = targets.reshape(-1)
    valid = flat_targets != ignore_index
    if not bool(valid.any().item()):
        return flat_logits.sum() * 0.0
    return _BlackwellCrossEntropyFn.apply(flat_logits[valid], flat_targets[valid])


# ------------------------------------------------------------------------------
# 5. Cayley Stiefel SO(8)^k Orthogonal Rotator
# ------------------------------------------------------------------------------
class CayleyStiefelOrthogonal8x8(nn.Module):
    """Exact SO(8)^k orthogonal transform R = (I - Omega)(I + Omega)^(-1) on skew-symmetric generators."""

    def __init__(self, dim: int, init_std: float = 0.05):
        super().__init__()
        assert dim % 8 == 0, f"CayleyStiefelOrthogonal8x8 requires dim % 8 == 0, got {dim}"
        self.dim = dim
        self.num_blocks = dim // 8
        self.raw_omega = nn.Parameter(torch.randn(self.num_blocks, 8, 8) * init_std)
        self.register_buffer("eye8", torch.eye(8))
        self._cached_eval_R: Optional[torch.Tensor] = None

    def train(self, mode: bool = True):
        if mode:
            self._cached_eval_R = None
        return super().train(mode)

    def skew_omega(self) -> torch.Tensor:
        w = self.raw_omega
        return 0.5 * (w - w.transpose(-1, -2))

    def rotation_matrices(self) -> torch.Tensor:
        if (
            not self.training
            and not torch.is_grad_enabled()
            and self._cached_eval_R is not None
            and self._cached_eval_R.device == self.raw_omega.device
            and self._cached_eval_R.dtype == self.raw_omega.dtype
        ):
            return self._cached_eval_R

        omega = self.skew_omega()
        lib = _load_so("csrc/fused_blackwell_cayley_orthogonal.so")
        if (not torch.is_grad_enabled()) and lib is not None and omega.is_cuda and (not torch.cuda.is_current_stream_capturing()):
            of = omega.float().contiguous()
            R = torch.empty_like(of)
            if lib.launch_cayley_orthogonal(of.data_ptr(), R.data_ptr(), self.num_blocks) == 0:
                R_out = R.to(omega.dtype)
                if not self.training:
                    self._cached_eval_R = R_out
                return R_out

        if omega.is_cuda and torch.cuda.is_current_stream_capturing():
            # Stream-capture-safe 6th-order Neumann series `(I - Ω)(I + Ω)^(-1) = I + 2(-Ω + Ω² - Ω³ + Ω⁴ - Ω⁵ + Ω⁶)`
            I8 = self.eye8.to(device=omega.device, dtype=torch.float32).unsqueeze(0)
            om = omega.float()
            om2 = om @ om
            om3 = om2 @ om
            om4 = om2 @ om2
            om5 = om4 @ om
            om6 = om3 @ om3
            return (I8 + 2.0 * (-om + om2 - om3 + om4 - om5 + om6)).to(omega.dtype)

        I8 = self.eye8.to(device=omega.device, dtype=torch.float32).unsqueeze(0)
        om32 = omega.float()
        R_out = torch.linalg.solve(I8 + om32, I8 - om32).to(omega.dtype)
        if not self.training and not torch.is_grad_enabled():
            self._cached_eval_R = R_out
        return R_out

    def forward(self, x: torch.Tensor) -> torch.Tensor:
        R = self.rotation_matrices()  # [k, 8, 8]
        orig_shape = x.shape
        xb = x.reshape(-1, self.num_blocks, 8)
        yb = torch.einsum("kij,bkj->bki", R.to(xb.dtype), xb)
        return yb.reshape(orig_shape)


# ------------------------------------------------------------------------------
# 6. Product-of-E8 Spherical Voronoi Router with Aux-Loss-Free Dual Debiasing
# ------------------------------------------------------------------------------
def _e8_hard_quantize(x: torch.Tensor) -> torch.Tensor:
    """Projects [N, 8] vectors to nearest E8 lattice point via SM120 CUDA kernel or exact Conway-Sloane D8 union."""
    n = x.size(0)
    if n == 0:
        return x.clone()
    lib = _load_so("csrc/fused_blackwell_e8_lattice_quant.so")
    if lib is not None and x.is_cuda and (not torch.cuda.is_current_stream_capturing()):
        xf = x.float().contiguous()
        q = torch.empty_like(xf)
        if lib.launch_e8_lattice_quant(xf.data_ptr(), q.data_ptr(), n) == 0:
            return q.to(x.dtype)

    # Exact Conway-Sloane E8 = D8 U (D8 + 1/2) nearest-point decoding (100% static control-flow for CUDA Graph capture)
    xf = x.float()
    def _d8_round(v: torch.Tensor) -> torch.Tensor:
        r = torch.round(v)
        odd = ((r.sum(dim=-1).to(torch.int64) & 1) != 0).unsqueeze(-1)
        err = (v - r).abs()
        idx = err.argmax(dim=-1, keepdim=True)
        step = torch.where(v >= r, 1.0, -1.0)
        delta = torch.zeros_like(r).scatter_(1, idx, step.gather(1, idx))
        return torch.where(odd, r + delta, r)

    f0 = _d8_round(xf)
    f1 = _d8_round(xf - 0.5) + 0.5
    d0 = (xf - f0).pow(2).sum(dim=-1, keepdim=True)
    d1 = (xf - f1).pow(2).sum(dim=-1, keepdim=True)
    return torch.where(d0 <= d1, f0, f1).to(x.dtype)


def matryoshka_e8_ste_quantize(
    x: torch.Tensor, shells: int = 2, residual_scale: float = 0.25
) -> Tuple[torch.Tensor, torch.Tensor]:
    """
    Two-shell Matryoshka E8 residual lattice quantizer with straight-through gradient.
    Returns (q_ste, q_hard) so callers reuse q_hard for commitment loss in one pass.
    """
    q1_hard = _e8_hard_quantize(x).detach()
    if shells >= 2:
        residual = x.detach() - q1_hard
        q2_hard = (_e8_hard_quantize(residual / residual_scale) * residual_scale).detach()
        q_total_hard = q1_hard + q2_hard
    else:
        q_total_hard = q1_hard
    q_ste = x + (q_total_hard - x).detach()
    return q_ste, q_total_hard


class DebiasedE8ProductVoronoiRouter(nn.Module):
    """
    High-Dimensional Polytope Mixture-of-Experts Router:
    - Projects D -> num_subspaces x 8 and applies unit-sphere normalization + Matryoshka multi-shell E8 snapping
      (avoiding radial magnitude domination & Voronoi collapse in high dimensions).
    - Scales logits by sqrt(dim_r) so softmax sharpness remains invariant as D grows.
    - Auxiliary-loss-free load balancing via detached dual bias buffer `expert_bias` (via
      csrc/fused_blackwell_debias_topk.so on CUDA when top_k <= 8), keeping task gradients pure.
    """

    def __init__(
        self,
        d_model: int,
        num_experts: int,
        top_k: int = 2,
        num_subspaces: int = 4,
        matryoshka_shells: int = 2,
    ):
        super().__init__()
        self.d_model = d_model
        self.num_experts = num_experts
        self.top_k = min(top_k, num_experts)
        self.num_subspaces = num_subspaces
        self.matryoshka_shells = matryoshka_shells
        self.r_dim = num_subspaces * 8

        self.proj = nn.Linear(d_model, self.r_dim, bias=False)
        self.centroids = nn.Parameter(F.normalize(torch.randn(num_experts, self.r_dim), dim=-1))
        self.logit_scale = nn.Parameter(torch.tensor(math.sqrt(self.r_dim) * 0.5))

        self.register_buffer("expert_bias", torch.zeros(num_experts))
        self.register_buffer("last_expert_counts", torch.zeros(num_experts))

    def forward(self, x: torch.Tensor) -> Tuple[torch.Tensor, torch.Tensor, torch.Tensor]:
        # x: [B, T, D]
        N = x.size(0) * x.size(1)
        z = self.proj(x.reshape(N, self.d_model))  # [N, num_subspaces * 8]
        z_blocks = F.normalize(z.view(N * self.num_subspaces, 8), dim=-1, eps=1e-6)
        # Single-pass Matryoshka E8 quantization reusing q_hard for commitment loss
        q_ste, q_hard = matryoshka_e8_ste_quantize(z_blocks * 1.4142135, shells=self.matryoshka_shells)
        z_q = 0.5 * z_blocks + 0.5 * (q_ste / 1.4142135)
        z_lat = F.normalize(z_q.view(N, self.r_dim), dim=-1, eps=1e-6)

        c_norm = F.normalize(self.centroids, dim=-1, eps=1e-6)
        raw_logits = (z_lat @ c_norm.T) * self.logit_scale.abs().clamp(min=1.0, max=32.0)

        # Debiased Top-K selection: select with (raw_logits + expert_bias)
        lib = _load_so("csrc/fused_blackwell_debias_topk.so")
        bias_sum = raw_logits + self.expert_bias.unsqueeze(0)
        if (
            lib is not None
            and raw_logits.is_cuda
            and (not torch.cuda.is_current_stream_capturing())
            and 1 <= self.top_k <= 8
            and N > 0
            and bool(torch.isfinite(bias_sum).all().item())
        ):
            rf = raw_logits.float().contiguous()
            neg_bias = (-self.expert_bias).float().contiguous()
            oi = torch.empty(N, self.top_k, device=raw_logits.device, dtype=torch.int32)
            ov = torch.empty(N, self.top_k, device=raw_logits.device, dtype=torch.float32)
            rc = lib.launch_debias_topk(rf.data_ptr(), neg_bias.data_ptr(), oi.data_ptr(), ov.data_ptr(), N, self.num_experts, self.top_k)
            if rc == 0:
                topk_idx = oi.long().clamp(0, self.num_experts - 1)
            else:
                _, topk_idx = torch.topk(bias_sum.nan_to_num(0.0), self.top_k, dim=-1)
        else:
            _, topk_idx = torch.topk(bias_sum.nan_to_num(0.0), self.top_k, dim=-1)

        # Gating weights strictly from UNBIASED raw_logits so gradients stay uncorrupted!
        sel_logits = torch.gather(raw_logits, dim=-1, index=topk_idx)
        topk_weights = torch.softmax(sel_logits, dim=-1)

        with torch.no_grad():
            if self.training and not (raw_logits.is_cuda and torch.cuda.is_current_stream_capturing()):
                counts = torch.bincount(topk_idx.reshape(-1), minlength=self.num_experts).float()
                self.last_expert_counts.add_(counts)

        # Reuse q_hard without launching a second E8 kernel
        e8_targets = q_hard / 1.4142135
        commit_loss = F.mse_loss(z_blocks, F.normalize(e8_targets, dim=-1, eps=1e-6))
        return topk_idx, topk_weights, commit_loss

    @torch.no_grad()
    def update_expert_biases(self, gamma: float = 0.15, clamp: float = 1.0):
        total = self.last_expert_counts.sum().item()
        if total <= 0:
            return
        avg = total / self.num_experts
        rel_err = ((avg - self.last_expert_counts) / (avg + 1e-6)).clamp(-abs(clamp), abs(clamp))
        scale = float(self.logit_scale.abs().clamp(min=1.0, max=32.0).item())
        step = gamma * (scale / 2.8284271247461903) * rel_err
        self.expert_bias.add_(step)
        self.expert_bias.sub_(self.expert_bias.mean())
        self.expert_bias.clamp_(-8.0, 8.0)
        self.last_expert_counts.zero_()


class DebiasedLeech24VoronoiRouter(nn.Module):
    """
    24-Dimensional & Direct-Sum Product-of-Leech (`Λ_24^⊕k`, `k × 24D`) Mixture-of-Polytope-Experts Router:
    - Projects `d_model -> num_subspaces * 24` (`24D` at `k=1`, `48D` at `k=2`) and performs two-shell
      Matryoshka STE snapping on each 24D block onto the exact `196,560`-vector minimal kissing shell of
      `Λ_24` on CUDA (`csrc/fused_blackwell_leech24_full_shell.cu`, `196,560^2 ≈ 3.86e10` virtual product
      cells at `k=2` using only `19 KiB` of bitmasks, certified by Theorems 19, 22, & 23!).
    - Seeds expert centroids from evenly spaced genuine `Λ_24` minimal vectors across all `k` blocks and uses
      detached auxiliary-loss-free `expert_bias` load balancing (`csrc/fused_blackwell_debias_topk.so` when available).
    """

    def __init__(
        self,
        d_model: int,
        num_experts: int,
        top_k: int = 2,
        num_subspaces: int = 1,
        leech_slice_size: int = 1024,
        matryoshka_shells: int = 2,
        use_full_shell_cuda: bool = True,
    ):
        super().__init__()
        from imf.leech_roots import golay_and_octad_bitmasks_u32, leech_minimal_vectors_int

        self.d_model = d_model
        self.num_experts = num_experts
        self.top_k = min(top_k, num_experts)
        self.num_subspaces = max(1, int(num_subspaces))
        self.matryoshka_shells = matryoshka_shells
        self.use_full_shell_cuda = use_full_shell_cuda
        self.r_dim = 24 * self.num_subspaces

        roots_i8 = leech_minimal_vectors_int()  # [196560, 24] int8, norm^2 = 32
        if leech_slice_size >= roots_i8.size(0):
            sel = roots_i8.float() / math.sqrt(32.0)
        else:
            idx_s = torch.linspace(0, roots_i8.size(0) - 1, leech_slice_size).round().long()
            sel = roots_i8[idx_s].float() / math.sqrt(32.0)  # unit-norm minimal Leech vectors on S^23
        self.register_buffer("leech_unit_roots", sel)
        golay_m, octad_m = golay_and_octad_bitmasks_u32()
        self.register_buffer("golay_masks_u32", golay_m, persistent=False)
        self.register_buffer("octad_masks_u32", octad_m, persistent=False)

        self.proj = nn.Linear(d_model, self.r_dim, bias=False)
        blocks_init = []
        for s_i in range(self.num_subspaces):
            offset = (s_i * (sel.size(0) // max(1, self.num_subspaces + 1))) % sel.size(0)
            c_idx = (torch.linspace(0, sel.size(0) - 1, num_experts).round().long() + offset) % sel.size(0)
            blocks_init.append(sel[c_idx].clone())
        c_cat = torch.cat(blocks_init, dim=-1)  # [num_experts, 24 * num_subspaces]
        self.centroids = nn.Parameter(F.normalize(c_cat, dim=-1))
        self.logit_scale = nn.Parameter(torch.tensor(math.sqrt(float(self.r_dim)) * 0.5))

        self.register_buffer("expert_bias", torch.zeros(num_experts))
        self.register_buffer("last_expert_counts", torch.zeros(num_experts))

    def _snap_single_shell(self, vec24: torch.Tensor) -> torch.Tensor:
        if (
            self.use_full_shell_cuda
            and vec24.is_cuda
            and (not torch.cuda.is_current_stream_capturing())
            and vec24.size(0) > 0
        ):
            lib = _load_so("build/libfused_blackwell_leech24_full_shell.so") or _load_so(
                "csrc/fused_blackwell_leech24_full_shell.so"
            )
            if lib is not None:
                vf = vec24.detach().float().contiguous()
                gm = self.golay_masks_u32.contiguous()
                om = self.octad_masks_u32.contiguous()
                q_out = torch.empty_like(vf)
                rc = lib.launch_leech24_full_shell_snap(
                    vf.data_ptr(), gm.data_ptr(), om.data_ptr(), q_out.data_ptr(), vf.size(0)
                )
                if rc == 0:
                    return q_out.to(dtype=vec24.dtype)
        roots = self.leech_unit_roots.to(dtype=vec24.dtype, device=vec24.device)
        idx = (vec24 @ roots.T).argmax(dim=-1)
        return roots[idx]

    def _leech_snap_unit(self, z_unit: torch.Tensor) -> Tuple[torch.Tensor, torch.Tensor]:
        q1 = self._snap_single_shell(z_unit)
        if self.matryoshka_shells >= 2:
            res = z_unit.detach() - q1
            q2 = self._snap_single_shell(res)
            q_hard = F.normalize(q1 + 0.25 * q2, dim=-1, eps=1e-6).detach()
        else:
            q_hard = q1.detach()
        q_ste = z_unit + (q_hard - z_unit).detach()
        return q_ste, q_hard

    def forward(self, x: torch.Tensor) -> Tuple[torch.Tensor, torch.Tensor, torch.Tensor]:
        N = x.size(0) * x.size(1)
        z_raw = self.proj(x.reshape(N, self.d_model)).float()  # [N, num_subspaces * 24]
        z_blocks = F.normalize(z_raw.view(N * self.num_subspaces, 24), dim=-1, eps=1e-6)
        q_ste, q_hard = self._leech_snap_unit(z_blocks)
        z_q = 0.5 * z_blocks + 0.5 * q_ste
        z_lat = F.normalize(z_q.view(N, self.r_dim), dim=-1, eps=1e-6)

        c_norm = F.normalize(self.centroids.float(), dim=-1, eps=1e-6)
        raw_logits = (z_lat @ c_norm.T) * self.logit_scale.float().abs().clamp(min=1.0, max=32.0)

        lib_topk = _load_so("csrc/fused_blackwell_debias_topk.so")
        bias_sum = raw_logits + self.expert_bias.float().unsqueeze(0)
        if (
            lib_topk is not None
            and raw_logits.is_cuda
            and (not torch.cuda.is_current_stream_capturing())
            and 1 <= self.top_k <= 8
            and N > 0
            and bool(torch.isfinite(bias_sum).all().item())
        ):
            rf = raw_logits.float().contiguous()
            neg_bias = (-self.expert_bias).float().contiguous()
            oi = torch.empty(N, self.top_k, device=raw_logits.device, dtype=torch.int32)
            ov = torch.empty(N, self.top_k, device=raw_logits.device, dtype=torch.float32)
            rc = lib_topk.launch_debias_topk(rf.data_ptr(), neg_bias.data_ptr(), oi.data_ptr(), ov.data_ptr(), N, self.num_experts, self.top_k)
            if rc == 0:
                topk_idx = oi.long().clamp(0, self.num_experts - 1)
            else:
                _, topk_idx = torch.topk(bias_sum.nan_to_num(0.0), self.top_k, dim=-1)
        else:
            _, topk_idx = torch.topk(bias_sum.nan_to_num(0.0), self.top_k, dim=-1)

        sel_logits = torch.gather(raw_logits, dim=-1, index=topk_idx)
        topk_weights = torch.softmax(sel_logits, dim=-1)

        with torch.no_grad():
            if self.training and not (raw_logits.is_cuda and torch.cuda.is_current_stream_capturing()):
                counts = torch.bincount(topk_idx.reshape(-1), minlength=self.num_experts).float()
                self.last_expert_counts.add_(counts)

        commit_loss = F.mse_loss(z_blocks, q_hard)
        return topk_idx, topk_weights, commit_loss

    @torch.no_grad()
    def update_expert_biases(self, gamma: float = 0.15, clamp: float = 1.0):
        total = self.last_expert_counts.sum().item()
        if total <= 0:
            return
        avg = total / self.num_experts
        rel_err = ((avg - self.last_expert_counts) / (avg + 1e-6)).clamp(-abs(clamp), abs(clamp))
        scale = float(self.logit_scale.abs().clamp(min=1.0, max=32.0).item())
        step = gamma * (scale / math.sqrt(float(self.r_dim))) * rel_err
        self.expert_bias.add_(step)
        self.expert_bias.sub_(self.expert_bias.mean())
        self.expert_bias.clamp_(-8.0, 8.0)
        self.last_expert_counts.zero_()


# ------------------------------------------------------------------------------
# 7. Riemannian Muon-Cayley + AdamW Hybrid Optimizer
# ------------------------------------------------------------------------------
def _newton_schulz_orthogonalize(G: torch.Tensor, steps: int = 5) -> torch.Tensor:
    """5-step Muon Newton-Schulz orthogonalization of 2D gradient momentum (BF16 Tensor Cores on CUDA)."""
    a, b, c = (3.4445, -4.7750, 2.0315)
    X = G.float()
    transposed = False
    if X.size(0) > X.size(1):
        X = X.T
        transposed = True
    X = X / (X.norm() + 1e-7)
    if G.is_cuda:
        X = X.to(torch.bfloat16)
    for _ in range(steps):
        A = X @ X.T
        B = b * A + c * (A @ A)
        X = a * X + B @ X
    if transposed:
        X = X.T
    return X.to(G.dtype)


class RiemannianMuonCayleyOptimizer(torch.optim.Optimizer):
    """
    Separates parameters into three geometric parameter manifolds:
    - `muon`: 2D hidden matrices -> Newton-Schulz orthogonalized momentum + decoupled weight decay
    - `cayley`: Skew-symmetric generators in so(8)^k -> projected skew-tangent momentum
    - `adamw`: Embeddings, heads, norms, 1D scalars -> standard decoupled AdamW
    """

    def __init__(
        self,
        param_groups: Iterable[dict],
        lr_muon: float = 0.01,
        lr_adamw: float = 3e-4,
        momentum: float = 0.95,
        weight_decay: float = 0.01,
        ns_steps: int = 5,
    ):
        defaults = dict(
            lr_muon=lr_muon,
            lr_adamw=lr_adamw,
            momentum=momentum,
            weight_decay=weight_decay,
            ns_steps=ns_steps,
        )
        super().__init__(param_groups, defaults)

    @torch.no_grad()
    def step(self, closure=None):
        loss = None
        if closure is not None:
            with torch.enable_grad():
                loss = closure()

        for group in self.param_groups:
            kind = group.get("kind", "adamw")
            wd = group.get("weight_decay", 0.01)

            if kind == "muon":
                lr = group.get("lr_muon", 0.01)
                beta = group.get("momentum", 0.95)
                ns = group.get("ns_steps", 5)
                for p in group["params"]:
                    if p.grad is None:
                        continue
                    g = p.grad
                    st = self.state[p]
                    if "buf" not in st:
                        st["buf"] = torch.zeros_like(g)
                    buf = st["buf"]
                    buf.mul_(beta).add_(g)
                    upd = _newton_schulz_orthogonalize(g + beta * buf, steps=ns)
                    scale = math.sqrt(max(1.0, p.size(0) / max(p.size(1), 1)))
                    if wd > 0:
                        p.mul_(1.0 - lr * wd)
                    p.add_(upd, alpha=-lr * scale)

            elif kind == "cayley":
                lr = group.get("lr_adamw", 3e-4) * 2.0
                beta = 0.9
                for p in group["params"]:
                    if p.grad is None:
                        continue
                    # Project gradient onto skew-symmetric Lie algebra tangent space so(8)
                    g = 0.5 * (p.grad - p.grad.transpose(-1, -2))
                    st = self.state[p]
                    if "buf" not in st:
                        st["buf"] = torch.zeros_like(g)
                    buf = st["buf"]
                    buf.mul_(beta).add_(g, alpha=1.0 - beta)
                    p.add_(buf, alpha=-lr)
                    # Enforce exact skew-symmetry on weights
                    p.copy_(0.5 * (p - p.transpose(-1, -2)))

            else:
                lr = group.get("lr_adamw", 3e-4)
                beta1, beta2, eps = 0.9, 0.95, 1e-8
                for p in group["params"]:
                    if p.grad is None:
                        continue
                    g = p.grad
                    st = self.state[p]
                    if "step" not in st:
                        st["step"] = 0
                        st["exp_avg"] = torch.zeros_like(p)
                        st["exp_avg_sq"] = torch.zeros_like(p)
                    st["step"] += 1
                    t = st["step"]
                    st["exp_avg"].mul_(beta1).add_(g, alpha=1.0 - beta1)
                    st["exp_avg_sq"].mul_(beta2).addcmul_(g, g, value=1.0 - beta2)
                    m_hat = st["exp_avg"] / (1.0 - beta1 ** t)
                    v_hat = st["exp_avg_sq"] / (1.0 - beta2 ** t)
                    if wd > 0 and p.ndim >= 2:
                        p.mul_(1.0 - lr * wd)
                    p.addcdiv_(m_hat, v_hat.sqrt().add_(eps), value=-lr)

        return loss


# ------------------------------------------------------------------------------
# 8. Geodesic Latent JEPA Multi-Horizon Loss
# ------------------------------------------------------------------------------
class GeodesicLatentJEPALoss(nn.Module):
    """Predicts momentum-EMA target manifold state at multi-step horizons on S^(D-1)."""

    def __init__(self, d_model: int, horizons: Tuple[int, ...] = (1, 2, 4)):
        super().__init__()
        self.horizons = tuple(h for h in horizons if h >= 1)
        self.online_proj = nn.Linear(d_model, d_model, bias=False)
        self.target_proj = nn.Linear(d_model, d_model, bias=False)
        self.target_proj.load_state_dict(self.online_proj.state_dict())
        for p in self.target_proj.parameters():
            p.requires_grad_(False)
        self.predictor = nn.Sequential(
            nn.Linear(d_model, d_model, bias=False),
            nn.SiLU(),
            nn.Linear(d_model, d_model, bias=False),
        )

    @torch.no_grad()
    def update_ema(self, tau: float = 0.99):
        for p_t, p_o in zip(self.target_proj.parameters(), self.online_proj.parameters()):
            p_t.mul_(tau).add_(p_o.detach(), alpha=1.0 - tau)

    def forward(self, online_latents: torch.Tensor, target_latents: Optional[torch.Tensor] = None) -> torch.Tensor:
        T = online_latents.size(1)
        if not self.horizons or T <= min(self.horizons):
            return online_latents.new_zeros(())
        src_tgt = target_latents if target_latents is not None else online_latents
        z_on = self.predictor(self.online_proj(online_latents))
        with torch.no_grad():
            z_tgt = F.normalize(self.target_proj(src_tgt.detach()), dim=-1, eps=1e-6)

        total_loss = online_latents.new_zeros(())
        total_w = 0.0
        for h in self.horizons:
            if T <= h:
                continue
            pred_h = F.normalize(z_on[:, :-h, :], dim=-1, eps=1e-6)
            tgt_h = z_tgt[:, h:, :]
            w = 1.0 / h
            total_loss = total_loss + w * (1.0 - (pred_h * tgt_h).sum(dim=-1)).mean()
            total_w += w
        return total_loss / max(total_w, 1e-6)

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


def _load_so(rel_path: str) -> Optional[ctypes.CDLL]:
    if rel_path not in _LIB_CACHE:
        if os.path.exists(rel_path):
            _LIB_CACHE[rel_path] = ctypes.CDLL(rel_path)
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
        B_flat = x[..., 0, :].numel() // x.size(-1)
        S, D = x.size(-2), x.size(-1)
        rows = B_flat * S
        ctx.shape = x.shape
        ctx.S = S
        ctx.D = D

        lib = _load_so("csrc/fused_blackwell_rotary_embedding.so")
        if lib is not None and x.is_cuda and D % 2 == 0:
            xf = x.float().contiguous()
            out = torch.empty_like(xf)
            lib.launch_rotary_embedding.argtypes = [ctypes.c_void_p, ctypes.c_void_p, ctypes.c_int, ctypes.c_int, ctypes.c_int]
            lib.launch_rotary_embedding.restype = ctypes.c_int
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
        if lib is not None and a.is_cuda and b.is_cuda and a.numel() > 0:
            af = a.float().contiguous()
            bf = b.float().contiguous()
            out = torch.empty_like(af)
            lib.launch_flash_swiglu.argtypes = [ctypes.c_void_p, ctypes.c_void_p, ctypes.c_void_p, ctypes.c_size_t]
            lib.launch_flash_swiglu.restype = ctypes.c_int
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

        ctx.orig_shape = x_pos.shape
        ctx.in_dtype = x_pos.dtype
        ctx.eps = eps

        lib = _load_so("csrc/fused_blackwell_dual_vortex_norm.so")
        out = None
        if lib is not None and x_pos.is_cuda and rows > 0:
            out_buf = torch.empty_like(xp_f)
            lib.launch_dual_vortex_norm.argtypes = [ctypes.c_void_p] * 4 + [ctypes.c_int, ctypes.c_int, ctypes.c_float]
            lib.launch_dual_vortex_norm.restype = ctypes.c_int
            if lib.launch_dual_vortex_norm(xp_f.data_ptr(), xn_f.data_ptr(), g_f.data_ptr(), out_buf.data_ptr(), rows, D, eps) == 0:
                out = out_buf

        diff = xp_f - xn_f
        inv_rms = torch.rsqrt(diff.pow(2).mean(dim=-1, keepdim=True) + eps)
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
            lib.launch_fused_cross_entropy.argtypes = [ctypes.c_void_p] * 3 + [ctypes.c_int, ctypes.c_int]
            lib.launch_fused_cross_entropy.restype = ctypes.c_int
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


def blackwell_cross_entropy(logits: torch.Tensor, targets: torch.Tensor) -> torch.Tensor:
    return _BlackwellCrossEntropyFn.apply(logits.view(-1, logits.size(-1)), targets.reshape(-1))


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

    def skew_omega(self) -> torch.Tensor:
        w = self.raw_omega
        return 0.5 * (w - w.transpose(-1, -2))

    def rotation_matrices(self) -> torch.Tensor:
        omega = self.skew_omega()
        lib = _load_so("csrc/fused_blackwell_cayley_orthogonal.so")
        if (not torch.is_grad_enabled()) and lib is not None and omega.is_cuda:
            of = omega.float().contiguous()
            R = torch.empty_like(of)
            lib.launch_cayley_orthogonal.argtypes = [ctypes.c_void_p, ctypes.c_void_p, ctypes.c_int]
            lib.launch_cayley_orthogonal.restype = ctypes.c_int
            if lib.launch_cayley_orthogonal(of.data_ptr(), R.data_ptr(), self.num_blocks) == 0:
                return R.to(omega.dtype)

        I8 = self.eye8.to(device=omega.device, dtype=torch.float32).unsqueeze(0)
        om32 = omega.float()
        return torch.linalg.solve(I8 + om32, I8 - om32).to(omega.dtype)

    def forward(self, x: torch.Tensor) -> torch.Tensor:
        R = self.rotation_matrices()  # [k, 8, 8]
        orig_shape = x.shape
        xb = x.reshape(-1, self.num_blocks, 8)
        yb = torch.einsum("kij,bkj->bki", R.to(xb.dtype), xb)
        return yb.reshape(orig_shape)


# ------------------------------------------------------------------------------
# 6. Product-of-E8 Spherical Voronoi Router with Aux-Loss-Free Dual Debiasing
# ------------------------------------------------------------------------------
def _e8_ste_quantize(x: torch.Tensor) -> torch.Tensor:
    """Projects [N, 8] vectors to nearest E8 lattice point via CUDA kernel with STE backward."""
    n = x.size(0)
    lib = _load_so("csrc/fused_blackwell_e8_lattice_quant.so")
    if lib is not None and x.is_cuda and n > 0:
        xf = x.float().contiguous()
        q = torch.empty_like(xf)
        lib.launch_e8_lattice_quant.argtypes = [ctypes.c_void_p, ctypes.c_void_p, ctypes.c_int]
        lib.launch_e8_lattice_quant.restype = ctypes.c_int
        if lib.launch_e8_lattice_quant(xf.data_ptr(), q.data_ptr(), n) == 0:
            q = q.to(x.dtype)
            return x + (q - x).detach()
    return x


class DebiasedE8ProductVoronoiRouter(nn.Module):
    """
    High-Dimensional Polytope Mixture-of-Experts Router:
    - Projects D -> num_subspaces x 8 and applies unit-sphere normalization + straight-through E8 snapping
      (avoiding radial magnitude domination & Voronoi collapse in high dimensions).
    - Scales logits by sqrt(dim_r) so softmax sharpness remains invariant as D grows.
    - Auxiliary-loss-free load balancing via detached dual bias buffer `expert_bias` (via
      csrc/fused_blackwell_debias_topk.so on CUDA when top_k <= 8), keeping task gradients pure.
    """

    def __init__(self, d_model: int, num_experts: int, top_k: int = 2, num_subspaces: int = 4):
        super().__init__()
        self.d_model = d_model
        self.num_experts = num_experts
        self.top_k = min(top_k, num_experts)
        self.num_subspaces = num_subspaces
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
        # Straight-through E8 quantization anchor mixed 0.5/0.5 to preserve smooth spherical direction + lattice snap
        z_q = 0.5 * z_blocks + 0.5 * _e8_ste_quantize(z_blocks * 1.4142135)
        z_lat = F.normalize(z_q.view(N, self.r_dim), dim=-1, eps=1e-6)

        c_norm = F.normalize(self.centroids, dim=-1, eps=1e-6)
        raw_logits = (z_lat @ c_norm.T) * self.logit_scale.abs().clamp(min=1.0, max=32.0)

        # Debiased Top-K selection: select with (raw_logits + expert_bias)
        lib = _load_so("csrc/fused_blackwell_debias_topk.so")
        if lib is not None and raw_logits.is_cuda and 1 <= self.top_k <= 8 and N > 0:
            rf = raw_logits.float().contiguous()
            neg_bias = (-self.expert_bias).float().contiguous()
            oi = torch.empty(N, self.top_k, device=raw_logits.device, dtype=torch.int32)
            ov = torch.empty(N, self.top_k, device=raw_logits.device, dtype=torch.float32)
            lib.launch_debias_topk.argtypes = [ctypes.c_void_p] * 4 + [ctypes.c_int] * 3
            lib.launch_debias_topk.restype = ctypes.c_int
            rc = lib.launch_debias_topk(rf.data_ptr(), neg_bias.data_ptr(), oi.data_ptr(), ov.data_ptr(), N, self.num_experts, self.top_k)
            if rc == 0:
                topk_idx = oi.long()
            else:
                _, topk_idx = torch.topk(raw_logits + self.expert_bias.unsqueeze(0), self.top_k, dim=-1)
        else:
            _, topk_idx = torch.topk(raw_logits + self.expert_bias.unsqueeze(0), self.top_k, dim=-1)

        # Gating weights strictly from UNBIASED raw_logits so gradients stay uncorrupted!
        sel_logits = torch.gather(raw_logits, dim=-1, index=topk_idx)
        topk_weights = torch.softmax(sel_logits, dim=-1)

        with torch.no_grad():
            counts = torch.bincount(topk_idx.reshape(-1), minlength=self.num_experts).float()
            self.last_expert_counts.add_(counts)

        # Compute quantization commitment loss on latent blocks
        e8_targets = _e8_ste_quantize(z_blocks.detach() * 1.4142135).detach() / 1.4142135
        commit_loss = F.mse_loss(z_blocks, F.normalize(e8_targets, dim=-1, eps=1e-6))
        return topk_idx, topk_weights, commit_loss

    @torch.no_grad()
    def update_expert_biases(self, gamma: float = 0.05):
        total = self.last_expert_counts.sum().item()
        if total <= 0:
            return
        avg = total / self.num_experts
        delta = avg - self.last_expert_counts
        self.expert_bias.add_(gamma * torch.sign(delta)).clamp_(-4.0, 4.0)
        self.last_expert_counts.zero_()


# ------------------------------------------------------------------------------
# 7. Riemannian Muon-Cayley + AdamW Hybrid Optimizer
# ------------------------------------------------------------------------------
def _newton_schulz_orthogonalize(G: torch.Tensor, steps: int = 5) -> torch.Tensor:
    """5-step Muon Newton-Schulz orthogonalization of 2D gradient momentum."""
    a, b, c = (3.4445, -4.7750, 2.0315)
    X = G.float()
    transposed = False
    if X.size(0) > X.size(1):
        X = X.T
        transposed = True
    X = X / (X.norm() + 1e-7)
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
    """Predicts normalized target manifold state at t+delta from latent z_t on S^(D-1)."""

    def __init__(self, d_model: int):
        super().__init__()
        self.predictor = nn.Sequential(
            nn.Linear(d_model, d_model, bias=False),
            nn.SiLU(),
            nn.Linear(d_model, d_model, bias=False),
        )

    def forward(self, online_latents: torch.Tensor, target_latents: torch.Tensor) -> torch.Tensor:
        if online_latents.size(1) < 2:
            return online_latents.new_zeros(())
        pred = F.normalize(self.predictor(online_latents[:, :-1, :]), dim=-1, eps=1e-6)
        tgt = F.normalize(target_latents[:, 1:, :].detach(), dim=-1, eps=1e-6)
        return (1.0 - (pred * tgt).sum(dim=-1)).mean()

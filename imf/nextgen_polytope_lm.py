"""
imf/nextgen_polytope_lm.py

Next-Generation High-Dimensional Polytope Language Model (`IMFNextGenPolytopeLM`).
Combines:
- SM 12.0 Fused RoPE (`BlackwellFusedRoPE`) + Cayley SO(8)^k orthogonal attention (`CayleyStiefelOrthogonal8x8`)
- Antipodal Dual-Vortex RMSNorm (`BlackwellDualVortexRMSNorm`)
- Product-of-E8 Spherical Voronoi MoPE (`DebiasedE8ProductVoronoiRouter`) + SwiGLU experts (`blackwell_swiglu`)
- SM 12.0 Fused Cross-Entropy (`blackwell_cross_entropy`)
- Geodesic Latent JEPA multi-horizon prediction (`GeodesicLatentJEPALoss`)
"""

import ast
import math
import operator
import re
import subprocess
import sys
import warnings
from typing import Any, Callable, Dict, List, Optional, Tuple

import torch
import torch.nn as nn
import torch.nn.functional as F

from imf.symplectic_clutch import (
    BlockDiagonalSymplecticClutch,
    ImpedanceMatchedAmplifierCodec,
    NestedDimensionalClutchTower,
    Sym2AssociativeMemory,
    SymplecticCayleyClutch,
)
from imf.nextgen_blackwell_ops import (
    BlackwellDualVortexRMSNorm,
    CayleyStiefelOrthogonal8x8,
    DebiasedE8ProductVoronoiRouter,
    DebiasedLeech24VoronoiRouter,
    GeodesicLatentJEPALoss,
    RiemannianMuonCayleyOptimizer,
    blackwell_cross_entropy,
    blackwell_rope,
    blackwell_swiglu,
)


def _apply_rope_offset(
    x: torch.Tensor,
    pos_offset: int | torch.Tensor = 0,
    rope_base: float = 10000.0,
) -> torch.Tensor:
    if isinstance(pos_offset, int) and pos_offset == 0 and rope_base == 10000.0:
        return blackwell_rope(x)
    S, D = x.size(-2), x.size(-1)
    if S == 0 or D == 0:
        return x.clone()
    half = D // 2
    arange_s = torch.arange(S, device=x.device, dtype=torch.float32)
    pos = (arange_s + (pos_offset.float() if isinstance(pos_offset, torch.Tensor) else float(pos_offset))).unsqueeze(1)
    freq = float(rope_base) ** (-2.0 * torch.arange(half, device=x.device, dtype=torch.float32) / D)
    ang = pos * freq.unsqueeze(0)
    c, s = torch.cos(ang), torch.sin(ang)
    xf = x.float()
    x1, x2 = xf[..., :half], xf[..., half:]
    return torch.cat([x1 * c - x2 * s, x2 * c + x1 * s], dim=-1).to(x.dtype)


_SAFE_BIN_OPS = {
    ast.Add: operator.add,
    ast.Sub: operator.sub,
    ast.Mult: operator.mul,
    ast.Div: operator.truediv,
    ast.FloorDiv: operator.floordiv,
    ast.Mod: operator.mod,
    ast.Pow: operator.pow,
}
_SAFE_UNARY_OPS = {
    ast.UAdd: operator.pos,
    ast.USub: operator.neg,
}


def safe_eval_arith_expr(expr: str) -> Optional[str]:
    """
    Evaluates a pure numeric expression (e.g. `16 - 3 - 4` or `(9 * 2) / 3`) via a
    strictly whitelisted Python AST walker (zero names, zero calls, bounded exponents).
    Returns clean integer/decimal string (`"18"` or `"4.5"`) or `None` if invalid.
    """
    cleaned = expr.strip().replace(",", "")
    if not cleaned or len(cleaned) > 80:
        return None
    cleaned = re.sub(r"(?<=\d)\s*[xX]\s*(?=\d)", "*", cleaned)
    try:
        tree = ast.parse(cleaned, mode="eval")
    except SyntaxError:
        return None

    def _walk(node: ast.AST, depth: int = 0) -> float:
        if depth > 16:
            raise ValueError("Expression too deep")
        if isinstance(node, ast.Expression):
            return _walk(node.body, depth + 1)
        if isinstance(node, ast.Constant) and isinstance(node.value, (int, float)) and not isinstance(node.value, bool):
            return float(node.value)
        if isinstance(node, ast.UnaryOp) and type(node.op) in _SAFE_UNARY_OPS:
            return float(_SAFE_UNARY_OPS[type(node.op)](_walk(node.operand, depth + 1)))
        if isinstance(node, ast.BinOp) and type(node.op) in _SAFE_BIN_OPS:
            lhs = _walk(node.left, depth + 1)
            rhs = _walk(node.right, depth + 1)
            if isinstance(node.op, ast.Pow) and abs(rhs) > 20:
                raise ValueError("Exponent out of range")
            if isinstance(node.op, (ast.Div, ast.FloorDiv, ast.Mod)) and abs(rhs) < 1e-12:
                raise ZeroDivisionError
            val = float(_SAFE_BIN_OPS[type(node.op)](lhs, rhs))
            if not math.isfinite(val) or abs(val) > 1e15:
                raise ValueError("Non-finite result")
            return val
        raise ValueError("Disallowed AST node")

    try:
        res = _walk(tree)
    except Exception:
        return None
    if abs(res - round(res)) < 1e-9:
        return str(int(round(res)))
    return f"{res:.4f}".rstrip("0").rstrip(".")


def execute_pal_solver(code_or_text: str) -> Optional[str]:
    """
    Executes a Program-Aided Language Model (`def solve(): ...`) snippet inside an
    isolated Python subprocess (`python -I -c`, no imports allowed, 1.5s timeout)
    and returns its formatted numeric result (`"18"` or `"4.5"`), or `None` on failure.
    """
    body = code_or_text.strip()
    if "```python" in body:
        body = body.split("```python", 1)[1].split("```", 1)[0].strip()
    elif "```" in body:
        body = body.split("```", 1)[1].split("```", 1)[0].strip()
    if "def solve" not in body:
        return None
    try:
        with warnings.catch_warnings():
            warnings.simplefilter("ignore", SyntaxWarning)
            tree = ast.parse(body)
    except SyntaxError:
        return None
    # Block imports / dunder attribute access for strict isolation
    for node in ast.walk(tree):
        if isinstance(node, (ast.Import, ast.ImportFrom)):
            return None
        if isinstance(node, ast.Attribute) and node.attr.startswith("__"):
            return None
        if isinstance(node, ast.Name) and node.id in {"__import__", "open", "exec", "eval", "compile"}:
            return None
    harness = f"{body}\n_ans = solve()\nprint(_ans)\n"
    try:
        res = subprocess.run(
            [sys.executable, "-I", "-c", harness],
            capture_output=True,
            text=True,
            timeout=1.5,
        )
        if res.returncode != 0:
            return None
        raw = res.stdout.strip().splitlines()[-1].strip()
        val = float(raw)
        if not math.isfinite(val):
            return None
        if abs(val - round(val)) < 1e-9:
            return str(int(round(val)))
        return f"{val:.4f}".rstrip("0").rstrip(".")
    except Exception:
        return None


def apply_repetition_penalty_inplace(
    logits_2d: torch.Tensor,
    seen_ids: torch.Tensor,
    penalty: float,
) -> torch.Tensor:
    """
    Applies standard Ctrl/HuggingFace repetition penalty (`scores / p` if > 0 else `scores * p`)
    completely vectorized on GPU across batch dimension `B` (zero `.unique()` CPU/GPU stream syncs!).
    """
    if penalty <= 1.0 or seen_ids.numel() == 0:
        return logits_2d
    valid = (seen_ids >= 0) & (seen_ids < logits_2d.size(-1))
    safe_ids = torch.where(valid, seen_ids, torch.zeros_like(seen_ids))
    seen_mask = torch.zeros_like(logits_2d, dtype=torch.bool)
    seen_mask.scatter_(1, safe_ids, valid)
    penalized = torch.where(logits_2d < 0, logits_2d * penalty, logits_2d / penalty)
    logits_2d.copy_(torch.where(seen_mask, penalized, logits_2d))
    return logits_2d


def isotropic_spectral_covariance_loss(
    latents: torch.Tensor,
    max_tokens: int = 512,
    var_target: float = 0.20,
) -> torch.Tensor:
    """
    VICReg-style Variance + Frobenius Covariance Isotropy Loss (`O(n^2 d)` Gram trick when `n < d`):
      1. Variance hinge: prevents per-coordinate variance collapse below `var_target`.
      2. Scale-invariant anisotropy penalty `D * ||C||_F^2 / (tr C)^2 - 1 >= 0`:
         Equals `(D / PR) - 1` (`0` iff `participation_ratio == D`, directly suppressing PC1 dominance `top1_ratio`
         and maximizing `participation_ratio` & `effective_rank` monitored by `imf.spectral_diagnostics`).
    """
    z = latents.reshape(-1, latents.size(-1)).float()
    if z.size(0) > max_tokens:
        step = max(1, z.size(0) // max_tokens)
        z = z[::step][:max_tokens]
    n, d = z.shape
    if n < 8:
        return latents.new_zeros(())
    zc = z - z.mean(dim=0, keepdim=True)
    std = torch.sqrt(zc.var(dim=0, unbiased=False) + 1e-5)
    var_hinge = F.relu(var_target - std).mean()
    # Trace(C) = ||zc||_F^2 / (n-1); ||C||_F^2 = ||zc @ zc.T||_F^2 / (n-1)^2 (n x n instead of d x d!)
    tr_c = zc.pow(2).sum()
    if tr_c <= 1e-8:
        return var_hinge
    gram = zc @ zc.T  # [n, n]
    frob_sq = gram.pow(2).sum()
    inv_pr = frob_sq / (tr_c.pow(2) + 1e-8)  # 1 / participation_ratio in [1/min(n,d), 1]
    ceil_r = float(min(n - 1, d))
    aniso_loss = (ceil_r * inv_pr - 1.0).clamp(min=0.0) / max(1.0, ceil_r - 1.0)
    return aniso_loss + 0.5 * var_hinge


class NextGenPolytopeExpert(nn.Module):
    def __init__(self, d_model: int, d_ff: int):
        super().__init__()
        self.w_gate = nn.Linear(d_model, d_ff, bias=False)
        self.w_up = nn.Linear(d_model, d_ff, bias=False)
        self.w_down = nn.Linear(d_ff, d_model, bias=False)

    def forward(self, x: torch.Tensor) -> torch.Tensor:
        from imf.triton_e8_linear import E8PackedLinear, fused_e8_2bit_gate_up_swiglu

        if isinstance(self.w_gate, E8PackedLinear) and isinstance(self.w_up, E8PackedLinear):
            return self.w_down(fused_e8_2bit_gate_up_swiglu(x, self.w_gate, self.w_up))
        return self.w_down(blackwell_swiglu(self.w_gate(x), self.w_up(x)))


class NextGenPolytopeBlock(nn.Module):
    def __init__(
        self,
        d_model: int,
        num_heads: int,
        num_experts: int = 8,
        top_k: int = 2,
        d_ff_expert: Optional[int] = None,
        use_cayley: bool = True,
        use_debiased_e8: bool = True,
        use_leech24_router: bool = False,
        leech_num_subspaces: int = 1,
        use_sym2: bool = False,
        rope_base: float = 10000.0,
        mixer_mode: str = "full_rope",
        local_window_size: int = 64,
    ):
        super().__init__()
        self.d_model = d_model
        self.num_heads = num_heads
        self.head_dim = d_model // num_heads
        self.num_experts = num_experts
        self.top_k = min(top_k, num_experts)
        self.rope_base = rope_base
        self.mixer_mode = mixer_mode
        self.local_window_size = int(local_window_size)
        d_ff = d_ff_expert or (2 * d_model)
        self.sym2 = Sym2AssociativeMemory(d_model, num_heads=num_heads) if use_sym2 else None
        if self.sym2 is not None:
            self.sym2.alpha.data.fill_(0.1)

        self.norm1 = BlackwellDualVortexRMSNorm(d_model)
        self.norm2 = BlackwellDualVortexRMSNorm(d_model)

        if mixer_mode == "wy_savg_cayley":
            from imf.cayley_lie_channel import InputDependentCayleyLieChannel
            from multihead_savg import MultiHeadSAVGLayer

            # Keep SAVG head dimension <= 64 so chunkwise WY SRAM Tensor-Core scan runs spill-free
            savg_heads = num_heads
            if d_model // savg_heads > 64 and (d_model % 64 == 0):
                savg_heads = d_model // 64
            self.short_conv = nn.Conv1d(d_model, d_model, kernel_size=4, groups=d_model, bias=False)
            nn.init.zeros_(self.short_conv.weight)
            self.short_conv.weight.data[:, 0, -1] = 1.0
            self.savg = MultiHeadSAVGLayer(
                d_model=d_model,
                num_heads=savg_heads,
                per_token_gamma=True,
                erase=True,
                qk_norm=True,
                wy_chunked=True,
                decoupled_write=True,
            )
            cay_heads = min(4, num_heads) if num_heads >= 1 else 4
            self.cayley_lie = InputDependentCayleyLieChannel(d_model=d_model, num_heads=cay_heads, d_head=8)
            self.cayley = None
        elif mixer_mode == "local_window":
            from imf.sliding_window_local_attn import SlidingWindowLocalAttention

            self.local_attn = SlidingWindowLocalAttention(
                d_model=d_model,
                window_size=self.local_window_size,
                num_heads=num_heads,
                qk_norm=True,
            )
            self.cayley = None
        elif mixer_mode == "full_rope":
            self.qkv = nn.Linear(d_model, 3 * d_model, bias=False)
            self.o_proj = nn.Linear(d_model, d_model, bias=False)
            self.cayley = CayleyStiefelOrthogonal8x8(d_model) if use_cayley else None
        else:
            raise ValueError(f"Unsupported mixer_mode={mixer_mode!r}")

        self.use_leech24_router = use_leech24_router
        self.use_debiased_e8 = use_debiased_e8 or use_leech24_router
        if use_leech24_router:
            self.router = DebiasedLeech24VoronoiRouter(
                d_model, num_experts=num_experts, top_k=self.top_k, num_subspaces=leech_num_subspaces
            )
        elif use_debiased_e8:
            self.router = DebiasedE8ProductVoronoiRouter(d_model, num_experts=num_experts, top_k=self.top_k)
        else:
            self.baseline_gate = nn.Linear(d_model, num_experts, bias=False)

        self.experts = nn.ModuleList([NextGenPolytopeExpert(d_model, d_ff) for _ in range(num_experts)])
        self._e8_moe_ptr_table: Optional[dict] = None
        self._leech24_moe_ptr_table: Optional[dict] = None

    def get_e8_moe_ptr_table(self) -> Optional[dict]:
        from imf.triton_e8_linear import E8PackedLinear, build_e8_moe_ptr_table

        e0 = self.experts[0] if len(self.experts) > 0 else None
        if e0 is None or not isinstance(getattr(e0, "w_gate", None), E8PackedLinear):
            self._e8_moe_ptr_table = None
            return None
        cur_ptr = e0.w_gate.e8_packed.data_ptr()
        if self._e8_moe_ptr_table is None or self._e8_moe_ptr_table.get("first_ptr") != cur_ptr:
            self._e8_moe_ptr_table = build_e8_moe_ptr_table(self.experts)
        return self._e8_moe_ptr_table

    def get_leech24_moe_ptr_table(self) -> Optional[dict]:
        from imf.triton_leech24_linear import Leech24PackedLinear, build_leech24_moe_ptr_table

        e0 = self.experts[0] if len(self.experts) > 0 else None
        if e0 is None or not isinstance(getattr(e0, "w_gate", None), Leech24PackedLinear):
            self._leech24_moe_ptr_table = None
            return None
        cur_ptr = e0.w_gate.leech_u64_bytes.data_ptr()
        if self._leech24_moe_ptr_table is None or self._leech24_moe_ptr_table.get("first_ptr") != cur_ptr:
            self._leech24_moe_ptr_table = build_leech24_moe_ptr_table(self.experts)
        return self._leech24_moe_ptr_table

    def forward(
        self,
        x: torch.Tensor,
        x_antipodal: Optional[torch.Tensor] = None,
        molt_kv: Optional["MoLTKVMemory"] = None,
        use_lie_rolling: bool = False,
    ) -> Tuple[torch.Tensor, Dict[str, torch.Tensor]]:
        B, T, D = x.shape
        h = self.norm1(x, x_antipodal)
        if self.mixer_mode == "wy_savg_cayley":
            h_conv = self.short_conv(F.pad(h.transpose(1, 2), (3, 0))).transpose(1, 2)
            mixer_out = self.savg(h_conv) + self.cayley_lie(h_conv)
            x_mid = x + mixer_out
        elif self.mixer_mode == "local_window":
            x_mid = x + self.local_attn(h)
        else:
            qkv = self.qkv(h).view(B, T, 3, self.num_heads, self.head_dim)
            q, k, v = qkv[:, :, 0], qkv[:, :, 1], qkv[:, :, 2]  # [B, T, H, hd]

            q = q.transpose(1, 2)  # [B, H, T, hd]
            k = k.transpose(1, 2)
            v = v.transpose(1, 2)

            q = _apply_rope_offset(q, 0, rope_base=self.rope_base)
            k = _apply_rope_offset(k, 0, rope_base=self.rope_base)

            if self.cayley is not None:
                q_flat = self.cayley(q.transpose(1, 2).reshape(B, T, D))
                q = q_flat.view(B, T, self.num_heads, self.head_dim).transpose(1, 2)

            if molt_kv is not None:
                molt_kv.push(k, v)
                k_attn, v_attn = molt_kv.read_fused()
                n_bank = len(molt_kv._bank)
                causal_t = torch.tril(torch.ones(T, T, device=q.device, dtype=torch.bool))
                attn_mask = causal_t.repeat(1, n_bank)
                attn_out = F.scaled_dot_product_attention(q, k_attn, v_attn, attn_mask=attn_mask)
            elif use_lie_rolling:
                # Chunked O(T) Lie-rolling associative scan (chunk_size=16) without T-step Python loop
                chunk_size = 16
                pad_t = (chunk_size - (T % chunk_size)) % chunk_size
                qf, kf, vf = q.float(), k.float(), v.float()
                if pad_t > 0:
                    qf = F.pad(qf, (0, 0, 0, pad_t))
                    kf = F.pad(kf, (0, 0, 0, pad_t))
                    vf = F.pad(vf, (0, 0, 0, pad_t))
                T_pad = qf.shape[2]
                n_c = T_pad // chunk_size
                qc = qf.view(B, self.num_heads, n_c, chunk_size, self.head_dim)
                kc = kf.view(B, self.num_heads, n_c, chunk_size, self.head_dim)
                vc = vf.view(B, self.num_heads, n_c, chunk_size, self.head_dim)
                causal_c = torch.tril(torch.ones(chunk_size, chunk_size, device=q.device), diagonal=0)
                state = torch.zeros(B, self.num_heads, self.head_dim, self.head_dim, device=q.device, dtype=torch.float32)
                out_chunks = []
                decay = 0.95
                for c_idx in range(n_c):
                    q_i, k_i, v_i = qc[:, :, c_idx], kc[:, :, c_idx], vc[:, :, c_idx]
                    intra = torch.matmul(torch.matmul(q_i, k_i.transpose(-1, -2)) * causal_c, v_i)
                    inter = torch.matmul(q_i, state)
                    out_chunks.append((intra + inter) / math.sqrt(self.head_dim))
                    state = (decay ** chunk_size) * state + torch.matmul(k_i.transpose(-1, -2), v_i) / chunk_size
                attn_out = torch.cat(out_chunks, dim=2)[:, :, :T, :].to(x.dtype)
            else:
                attn_out = F.scaled_dot_product_attention(q, k, v, is_causal=True)
            attn_out = attn_out.transpose(1, 2).contiguous().view(B, T, D)
            x_mid = x + self.o_proj(attn_out)

        # Dual-vortex antipodal residual RMSNorm using -0.1*x shift
        h_moe = self.norm2(x_mid, -0.1 * x)

        aux_loss = x.new_zeros(())
        if self.use_debiased_e8:
            topk_idx, topk_weights, commit_loss = self.router(h_moe)
            aux_loss = 0.01 * commit_loss
        else:
            logits = self.baseline_gate(h_moe.reshape(-1, D))
            probs = torch.softmax(logits, dim=-1)
            topk_weights, topk_idx = torch.topk(probs, self.top_k, dim=-1)
            topk_weights = topk_weights / topk_weights.sum(dim=-1, keepdim=True).clamp(min=1e-6)
            # Standard baseline aux balance loss
            frac = F.one_hot(topk_idx[:, 0], self.num_experts).float().mean(dim=0)
            aux_loss = 0.05 * self.num_experts * (frac * probs.mean(dim=0)).sum()

        # Grouped token permutation dispatch (single bincount D2H sync vs per-expert .any() stalls)
        h_flat = h_moe.reshape(-1, D)
        out_flat = torch.zeros_like(h_flat)
        flat_idx = topk_idx.reshape(-1)
        flat_w = topk_weights.reshape(-1).to(h_flat.dtype)
        order = torch.argsort(flat_idx)
        tok_ids = torch.div(order, self.top_k, rounding_mode="floor")
        counts = torch.bincount(flat_idx, minlength=self.num_experts).tolist()
        offset = 0
        for e_id, cnt in enumerate(counts):
            if cnt == 0:
                continue
            sel = order[offset : offset + cnt]
            t_idx = tok_ids[offset : offset + cnt]
            w_sel = flat_w.index_select(0, sel).unsqueeze(-1)
            y_exp = self.experts[e_id](h_flat.index_select(0, t_idx)) * w_sel
            out_flat.index_add_(0, t_idx, y_exp)
            offset += cnt

        out = x_mid + out_flat.view(B, T, D)
        if self.sym2 is not None:
            out = self.sym2(out)
        return out, {"aux_loss": aux_loss, "topk_idx": topk_idx}

    def forward_cached(
        self,
        x: torch.Tensor,
        x_antipodal: Optional[torch.Tensor] = None,
        past_kv: Optional[Any] = None,
        pos_offset: int = 0,
    ) -> Tuple[torch.Tensor, Any]:
        B, S, D = x.shape
        h = self.norm1(x, x_antipodal)
        if self.mixer_mode == "wy_savg_cayley":
            if past_kv is None:
                conv_buf = torch.zeros((B, D, 3), device=x.device, dtype=torch.float32)
                savg_st = self.savg.init_state(B, x.device, dtype=torch.float32)
                cay_st = self.cayley_lie.init_state(B, x.device, dtype=torch.float32)
            else:
                conv_buf, savg_st, cay_st = past_kv
            h_cat = torch.cat([conv_buf.to(h.dtype), h.transpose(1, 2)], dim=-1)
            h_conv = self.short_conv(h_cat).transpose(1, 2)
            next_conv_buf = h_cat[:, :, -3:].detach().float().clone()
            ys: List[torch.Tensor] = []
            for t in range(S):
                ht = h_conv[:, t, :]
                y_s, savg_st = self.savg.step(ht, savg_st)
                y_c, cay_st = self.cayley_lie.step(ht, cay_st)
                ys.append(y_s + y_c)
            mixer_out = torch.stack(ys, dim=1)
            x_mid = x + mixer_out
            next_state: Any = (next_conv_buf, savg_st, cay_st)
        elif self.mixer_mode == "local_window":
            loc_st = self.local_attn.init_state(B, x.device, dtype=torch.float32) if past_kv is None else past_kv
            ys_loc: List[torch.Tensor] = []
            for t in range(S):
                y_l, loc_st = self.local_attn.step(h[:, t, :], loc_st)
                ys_loc.append(y_l)
            x_mid = x + torch.stack(ys_loc, dim=1)
            next_state = loc_st
        else:
            qkv = self.qkv(h).view(B, S, 3, self.num_heads, self.head_dim)
            q, k, v = qkv[:, :, 0].transpose(1, 2), qkv[:, :, 1].transpose(1, 2), qkv[:, :, 2].transpose(1, 2)

            q = _apply_rope_offset(q, pos_offset, rope_base=self.rope_base)
            k = _apply_rope_offset(k, pos_offset, rope_base=self.rope_base)
            if self.cayley is not None:
                q_flat = self.cayley(q.transpose(1, 2).reshape(B, S, D))
                q = q_flat.view(B, S, self.num_heads, self.head_dim).transpose(1, 2)

            if past_kv is not None:
                k_buf, v_buf = past_kv
                end_pos = pos_offset + S
                if end_pos > k_buf.size(2):
                    grow = max(end_pos - k_buf.size(2), 256)
                    pad_k = torch.empty((B, self.num_heads, grow, self.head_dim), device=k.device, dtype=k.dtype)
                    pad_v = torch.empty((B, self.num_heads, grow, self.head_dim), device=v.device, dtype=v.dtype)
                    k_buf = torch.cat([k_buf, pad_k], dim=2)
                    v_buf = torch.cat([v_buf, pad_v], dim=2)
                k_buf[:, :, pos_offset:end_pos, :] = k
                v_buf[:, :, pos_offset:end_pos, :] = v
                k_full = k_buf[:, :, :end_pos, :]
                v_full = v_buf[:, :, :end_pos, :]
            else:
                cap = max(S + 128, 256)
                k_buf = torch.empty((B, self.num_heads, cap, self.head_dim), device=k.device, dtype=k.dtype)
                v_buf = torch.empty((B, self.num_heads, cap, self.head_dim), device=v.device, dtype=v.dtype)
                k_buf[:, :, :S, :] = k
                v_buf[:, :, :S, :] = v
                k_full = k_buf[:, :, :S, :]
                v_full = v_buf[:, :, :S, :]

            if S == 1:
                attn_out = F.scaled_dot_product_attention(q, k_full, v_full, is_causal=False)
            elif pos_offset == 0:
                attn_out = F.scaled_dot_product_attention(q, k_full, v_full, is_causal=True)
            else:
                prefix_mask = torch.ones((S, pos_offset), device=q.device, dtype=torch.bool)
                causal_mask = torch.tril(torch.ones((S, S), device=q.device, dtype=torch.bool))
                attn_mask = torch.cat([prefix_mask, causal_mask], dim=1)
                attn_out = F.scaled_dot_product_attention(q, k_full, v_full, attn_mask=attn_mask)

            attn_out = attn_out.transpose(1, 2).contiguous().view(B, S, D)
            x_mid = x + self.o_proj(attn_out)
            next_state = (k_buf, v_buf)
        h_moe = self.norm2(x_mid, -0.1 * x)

        if self.use_debiased_e8:
            topk_idx, topk_weights, _ = self.router(h_moe)
        else:
            logits = self.baseline_gate(h_moe.reshape(-1, D))
            probs = torch.softmax(logits, dim=-1)
            topk_weights, topk_idx = torch.topk(probs, self.top_k, dim=-1)
            topk_weights = topk_weights / topk_weights.sum(dim=-1, keepdim=True).clamp(min=1e-6)

        h_flat = h_moe.reshape(-1, D)
        flat_idx = topk_idx.reshape(-1)
        flat_w = topk_weights.reshape(-1).to(h_flat.dtype)
        use_sparse_ptr = h_flat.is_cuda and h_flat.size(0) <= 16 and not self.training
        ptr_tbl = self.get_e8_moe_ptr_table() if use_sparse_ptr else None
        l24_tbl = self.get_leech24_moe_ptr_table() if (use_sparse_ptr and ptr_tbl is None) else None
        if ptr_tbl is not None:
            from imf.triton_e8_linear import fused_e8_sparse_moe_topk

            out_flat = fused_e8_sparse_moe_topk(h_flat, topk_idx, topk_weights.to(h_flat.dtype), ptr_tbl)
            out = x_mid + out_flat.view(B, S, D)
        elif l24_tbl is not None:
            from imf.triton_leech24_linear import fused_leech24_sparse_moe_topk

            out_flat = fused_leech24_sparse_moe_topk(h_flat, topk_idx, topk_weights.to(h_flat.dtype), l24_tbl)
            out = x_mid + out_flat.view(B, S, D)
        elif h_flat.is_cuda and torch.cuda.is_current_stream_capturing():
            # Static control-flow MoE dispatch (zero `.tolist()` / `.item()` D2H syncs) for float CUDA Graph capture
            out_flat = torch.zeros_like(h_flat)
            for e_id in range(self.num_experts):
                y_e = self.experts[e_id](h_flat)
                w_e = torch.where(topk_idx == e_id, topk_weights.to(h_flat.dtype), torch.zeros_like(topk_weights, dtype=h_flat.dtype)).sum(dim=-1, keepdim=True)
                out_flat = out_flat + y_e * w_e
            out = x_mid + out_flat.view(B, S, D)
        elif h_flat.size(0) == 1 and self.top_k == 2:
            e0, e1 = flat_idx.tolist()
            y_moe = self.experts[e0](h_flat) * flat_w[0] + self.experts[e1](h_flat) * flat_w[1]
            out = x_mid + y_moe.view(B, S, D)
        elif h_flat.is_cuda and not self.training:
            # Zero-CPU-sync batched eval MoE dispatch (eliminates 12 x `bincount().tolist()` D2H stalls per token!)
            out_flat = torch.zeros_like(h_flat)
            tw_dt = topk_weights.to(h_flat.dtype)
            z_tw = torch.zeros_like(tw_dt)
            for e_id in range(self.num_experts):
                y_e = self.experts[e_id](h_flat)
                w_e = torch.where(topk_idx == e_id, tw_dt, z_tw).sum(dim=-1, keepdim=True)
                out_flat = out_flat + y_e * w_e
            out = x_mid + out_flat.view(B, S, D)
        else:
            out_flat = torch.zeros_like(h_flat)
            order = torch.argsort(flat_idx)
            tok_ids = torch.div(order, self.top_k, rounding_mode="floor")
            counts = torch.bincount(flat_idx, minlength=self.num_experts).tolist()
            offset = 0
            for e_id, cnt in enumerate(counts):
                if cnt == 0:
                    continue
                sel = order[offset : offset + cnt]
                t_idx = tok_ids[offset : offset + cnt]
                w_sel = flat_w.index_select(0, sel).unsqueeze(-1)
                y_exp = self.experts[e_id](h_flat.index_select(0, t_idx)) * w_sel
                out_flat.index_add_(0, t_idx, y_exp)
                offset += cnt
            out = x_mid + out_flat.view(B, S, D)
        if self.sym2 is not None:
            out = self.sym2(out)
        return out, next_state


class IMFNextGenPolytopeLM(nn.Module):
    def __init__(
        self,
        vocab_size: int = 4096,
        d_model: int = 256,
        num_layers: int = 4,
        num_heads: int = 8,
        num_experts: int = 8,
        top_k: int = 2,
        max_seq_len: int = 512,
        use_nextgen_geometry: bool = True,
        jepa_weight: float = 0.1,
        use_symplectic_clutch: bool = False,
        clutch_d_high: Optional[int] = None,
        use_nested_tower: bool = False,
        inter_layer_clutch: bool = False,
        clutch_solver_mode: str = "pade2",
        clutch_rank: Optional[int] = 8,
        clutch_dilations: Optional[Tuple[int, ...]] = None,
        e8_voronoi_snap: bool = False,
        use_lie_rolling_train: bool = False,
        use_sym2_memory: bool = False,
        use_block_diagonal_clutch: bool = False,
        per_block_weights: bool = False,
        use_leech24_router: bool = False,
        leech_num_subspaces: int = 1,
        rope_base: float = 10000.0,
        hybrid_recurrent_schedule: bool = False,
        local_attn_every_n: int = 4,
        local_window_size: int = 64,
        _skip_init: bool = False,
    ):
        super().__init__()
        self.vocab_size = vocab_size
        self.d_model = d_model
        self.max_seq_len = max_seq_len
        self.rope_base = rope_base
        self.hybrid_recurrent_schedule = bool(hybrid_recurrent_schedule)
        self.local_attn_every_n = int(local_attn_every_n)
        self.local_window_size = int(local_window_size)
        self.use_nextgen_geometry = use_nextgen_geometry
        self.use_leech24_router = use_leech24_router
        self.jepa_weight = jepa_weight
        self.isotropy_weight: float = 0.0
        self.use_symplectic_clutch = use_symplectic_clutch
        self.use_nested_tower = use_nested_tower
        self.inter_layer_clutch = inter_layer_clutch
        self.use_lie_rolling_train = use_lie_rolling_train
        self.use_sym2_memory = use_sym2_memory
        self.gradient_checkpointing = False
        self.spectral_monitor: Optional[Any] = None
        self._cuda_graph_step_cache: Dict[Tuple[int, int], Dict[str, Any]] = {}

        def _layer_mixer_mode(layer_idx: int) -> str:
            if not self.hybrid_recurrent_schedule:
                return "full_rope"
            is_local = self.local_attn_every_n > 0 and (
                ((layer_idx + 1) % self.local_attn_every_n == 0)
                or (num_layers < self.local_attn_every_n and layer_idx == num_layers - 1)
            )
            return "local_window" if is_local else "wy_savg_cayley"

        self.tok_embed = nn.Embedding(vocab_size, d_model)
        self.layers = nn.ModuleList([
            NextGenPolytopeBlock(
                d_model=d_model,
                num_heads=num_heads,
                num_experts=num_experts,
                top_k=top_k,
                use_cayley=use_nextgen_geometry,
                use_debiased_e8=use_nextgen_geometry,
                use_leech24_router=use_leech24_router,
                leech_num_subspaces=leech_num_subspaces,
                use_sym2=use_sym2_memory,
                rope_base=rope_base,
                mixer_mode=_layer_mixer_mode(l_i),
                local_window_size=self.local_window_size,
            )
            for l_i in range(num_layers)
        ])
        self.norm_f = BlackwellDualVortexRMSNorm(d_model)
        self.lm_head = nn.Linear(d_model, vocab_size, bias=False)
        self.lm_head.weight = self.tok_embed.weight

        self.jepa_loss_fn = GeodesicLatentJEPALoss(d_model) if use_nextgen_geometry else None

        if use_symplectic_clutch:
            d_high = clutch_d_high or (2 * d_model)
            self.clutch_codec = ImpedanceMatchedAmplifierCodec(
                d_low=d_model, d_high=d_high, window_size=4, use_fft_lift=True, dilations=clutch_dilations
            )
            if use_block_diagonal_clutch and (d_high % 16 == 0) and (d_model % 16 == 0) and (d_high == 2 * d_model):
                # 24+8 or 16+16 blocks (here b_high=16, b_low=8 -> wait: d_high=2*d_model -> b_high=16, b_low=8 gives 2:1 ratio, b_tot=24 <= 32)
                self.symplectic_clutch = BlockDiagonalSymplecticClutch(
                    d_high=d_high, d_low=d_model, b_high=16, b_low=8, dt=0.1, per_block_weights=per_block_weights
                )
            else:
                self.symplectic_clutch = SymplecticCayleyClutch(
                    d_high=d_high,
                    d_low=d_model,
                    dt=0.1,
                    coupling_rank=clutch_rank,
                    solver_mode=clutch_solver_mode,
                    e8_voronoi_snap=e8_voronoi_snap,
                )
            self.sym2_mem = Sym2AssociativeMemory(d_high, num_heads=4) if use_sym2_memory else None
            # Note: NextGenPolytopeBlock already equips each layer with `blk.sym2` when `use_sym2_memory=True`!
            # ReZero gates initialized at 0 so training starts at the exact NoClutch optimum
            self.clutch_alpha = nn.Parameter(torch.zeros(()))
            self.clutch_beta = nn.Parameter(torch.zeros(()))
        else:
            self.clutch_codec = None
            self.symplectic_clutch = None
            self.sym2_mem = None
            self.clutch_alpha = None
            self.clutch_beta = None

        if use_nested_tower:
            self.nested_tower = NestedDimensionalClutchTower(
                dims=(d_model, 2 * d_model, 3 * d_model),
                window_size=4,
                use_fft_lift=True,
                per_token_gate=False,
                coupling_rank=clutch_rank,
                solver_mode=clutch_solver_mode,
            )
        else:
            self.nested_tower = None

        if inter_layer_clutch:
            d_inter = clutch_d_high or (2 * d_model)
            self.inter_codecs = nn.ModuleList([
                ImpedanceMatchedAmplifierCodec(d_low=d_model, d_high=d_inter, window_size=4, use_fft_lift=True)
                for _ in range(num_layers)
            ])
            self.inter_clutches = nn.ModuleList([
                SymplecticCayleyClutch(
                    d_high=d_inter, d_low=d_model, dt=0.1, coupling_rank=clutch_rank, solver_mode=clutch_solver_mode
                )
                for _ in range(num_layers)
            ])
        else:
            self.inter_codecs = None
            self.inter_clutches = None

        if not _skip_init:
            self._init_weights(num_layers=num_layers)

    def _init_weights(self, num_layers: int) -> None:
        """
        Standard transformer initialization (N(0, 0.02) on embeddings and linears,
        residual projections `o_proj` and expert `w_down` scaled by `1 / sqrt(2 * num_layers)`),
        preventing tied-embedding logit saturation (`std ~ sqrt(d_model)`) at step 0.
        """
        base_std = 0.02
        resid_std = base_std / math.sqrt(max(1, 2 * num_layers))

        # Preserve bespoke long-horizon decay & SO(8) skew-generator initializations on recurrent blocks
        preserved_linears = set()
        for blk in self.layers:
            savg_m = getattr(blk, "savg", None)
            if savg_m is not None and getattr(savg_m, "gamma_head", None) is not None:
                preserved_linears.add(savg_m.gamma_head)
            cay_m = getattr(blk, "cayley_lie", None)
            if cay_m is not None:
                preserved_linears.add(cay_m.decay_head)
                preserved_linears.add(cay_m.skew_proj)

        for module in self.modules():
            if isinstance(module, nn.Linear):
                if module in preserved_linears:
                    continue
                nn.init.normal_(module.weight, mean=0.0, std=base_std)
                if module.bias is not None:
                    nn.init.zeros_(module.bias)
            elif isinstance(module, nn.Embedding):
                nn.init.normal_(module.weight, mean=0.0, std=base_std)

        for blk in self.layers:
            if hasattr(blk, "o_proj") and isinstance(blk.o_proj, nn.Linear):
                nn.init.normal_(blk.o_proj.weight, mean=0.0, std=resid_std)
            if hasattr(blk, "savg") and isinstance(getattr(blk.savg, "out_proj", None), nn.Linear):
                nn.init.normal_(blk.savg.out_proj.weight, mean=0.0, std=resid_std)
            if hasattr(blk, "cayley_lie") and isinstance(getattr(blk.cayley_lie, "out_proj", None), nn.Linear):
                nn.init.normal_(blk.cayley_lie.out_proj.weight, mean=0.0, std=resid_std)
            if hasattr(blk, "local_attn") and isinstance(getattr(blk.local_attn, "out_proj", None), nn.Linear):
                nn.init.normal_(blk.local_attn.out_proj.weight, mean=0.0, std=resid_std)
            if hasattr(blk, "short_conv") and isinstance(blk.short_conv, nn.Conv1d):
                nn.init.zeros_(blk.short_conv.weight)
                blk.short_conv.weight.data[:, 0, -1] = 1.0
            if hasattr(blk, "experts"):
                for exp in blk.experts:
                    if hasattr(exp, "w_down") and isinstance(exp.w_down, nn.Linear):
                        nn.init.normal_(exp.w_down.weight, mean=0.0, std=resid_std)

        # Preserve exact weight tying after initializing tok_embed and lm_head
        self.lm_head.weight = self.tok_embed.weight

    def forward(
        self,
        input_ids: torch.Tensor,
        targets: Optional[torch.Tensor] = None,
        use_molt_kv: bool = False,
        molt_loops: int = 2,
    ) -> Tuple[torch.Tensor, Dict[str, torch.Tensor]]:
        x = self.tok_embed(input_ids)
        prev_x = torch.zeros_like(x)
        n_loops = max(1, molt_loops) if use_molt_kv else 1
        layer_mems = [MoLTKVMemory(max_loops=n_loops) for _ in self.layers] if use_molt_kv else None
        aux_total = x.new_zeros(())
        last_topk = None

        for _loop in range(n_loops):
            for l_idx, blk in enumerate(self.layers):
                mem = layer_mems[l_idx] if layer_mems is not None else None
                anti = -0.1 * prev_x if self.use_nextgen_geometry else None
                if self.gradient_checkpointing and self.training and mem is None:
                    x_next, b_metrics = torch.utils.checkpoint.checkpoint(
                        blk, x, anti, None, self.use_lie_rolling_train, use_reentrant=False
                    )
                else:
                    x_next, b_metrics = blk(
                        x,
                        anti,
                        molt_kv=mem,
                        use_lie_rolling=self.use_lie_rolling_train,
                    )
                if self.inter_clutches is not None and self.inter_codecs is not None:
                    hh_i = self.inter_codecs[l_idx].encode(x_next)
                    hh_ic, x_ic, _ = self.inter_clutches[l_idx](hh_i, x_next)
                    x_next = x_next + 0.25 * (x_ic - x_next) + 0.15 * self.inter_codecs[l_idx].decode(hh_ic)
                prev_x = x
                x = x_next
                aux_total = aux_total + b_metrics["aux_loss"]
                last_topk = b_metrics["topk_idx"]

        metrics: Dict[str, torch.Tensor] = {"aux_loss": aux_total}
        if self.nested_tower is not None:
            _, x_tower, tel = self.nested_tower(x)
            x = x + 0.5 * (x_tower - x)
            metrics["clutch_norm_drift"] = tel["max_norm_drift"]
            metrics["clutch_gate_k"] = tel["mean_gate_k"]
        elif self.symplectic_clutch is not None and self.clutch_codec is not None:
            h_high = self.clutch_codec.encode(x)
            if self.sym2_mem is not None:
                h_high = self.sym2_mem(h_high)
            pre_norm = torch.sqrt((h_high ** 2).sum(dim=-1) + (x ** 2).sum(dim=-1) + 1e-12)
            h_high_c, x_c, k_gate = self.symplectic_clutch(h_high, x)
            post_norm = torch.sqrt((h_high_c ** 2).sum(dim=-1) + (x_c ** 2).sum(dim=-1) + 1e-12)
            metrics["clutch_norm_drift"] = (post_norm - pre_norm).abs().mean()
            metrics["clutch_gate_k"] = k_gate
            alpha_g = torch.tanh(self.clutch_alpha)
            beta_g = torch.tanh(self.clutch_beta)
            x = x + alpha_g * (x_c - x) + beta_g * self.clutch_codec.decode(h_high_c)

        latents = self.norm_f(x)
        if self.spectral_monitor is not None:
            with torch.no_grad():
                self.spectral_monitor.update(latents.reshape(-1, self.d_model))
        logits = self.lm_head(latents)

        if last_topk is not None:
            metrics["last_topk"] = last_topk
        iso_l = (
            isotropic_spectral_covariance_loss(latents)
            if (self.training and self.isotropy_weight > 0.0)
            else latents.new_zeros(())
        )
        metrics["isotropy_loss"] = iso_l
        if targets is not None:
            ce_loss = blackwell_cross_entropy(logits, targets)
            jepa_l = self.jepa_loss_fn(latents, latents) if (self.jepa_loss_fn is not None and self.jepa_weight > 0.0) else ce_loss.new_zeros(())
            total = ce_loss + aux_total + self.jepa_weight * jepa_l + self.isotropy_weight * iso_l
            metrics.update({"ce_loss": ce_loss, "jepa_loss": jepa_l, "total_loss": total})
        return logits, metrics

    def update_router_biases(self, gamma: float = 0.15, clamp: float = 1.0):
        for blk in self.layers:
            if getattr(blk, "router", None) is not None:
                blk.router.update_expert_biases(gamma=gamma, clamp=clamp)

    def update_jepa_ema(self, tau: float = 0.99):
        if self.jepa_loss_fn is not None:
            self.jepa_loss_fn.update_ema(tau=tau)

    @torch.no_grad()
    def generate_rolling(
        self,
        prompt_ids: torch.Tensor,
        max_new_tokens: int = 32,
        repetition_penalty: float = 1.15,
        temperature: float = 0.7,
        top_p: float = 0.9,
        use_molt_kv: bool = False,
    ) -> torch.Tensor:
        """O(1)-memory autoregressive generation backed by LieAlgebraicRollingKVCache per layer."""
        from imf.omni_block import LieAlgebraicRollingKVCache

        B, T = prompt_ids.shape
        device = prompt_ids.device
        num_heads = self.layers[0].num_heads
        head_dim = self.layers[0].head_dim
        caches = [
            LieAlgebraicRollingKVCache(B, num_heads, head_dim, device=device, dtype=torch.float32)
            for _ in self.layers
        ]
        eye_U = torch.eye(head_dim, device=device, dtype=torch.float32).unsqueeze(0).expand(num_heads, head_dim, head_dim)

        out_ids = prompt_ids.clone()
        rolling_buf = torch.zeros(B, 4, self.d_model, device=device, dtype=self.tok_embed.weight.dtype)
        # Prime caches across prompt tokens, then decode max_new_tokens
        for step_idx in range(T + max_new_tokens):
            tok = out_ids[:, step_idx : step_idx + 1]
            x = self.tok_embed(tok)
            for l_idx, blk in enumerate(self.layers):
                h = blk.norm1(x)
                qkv = blk.qkv(h).view(B, 1, 3, num_heads, head_dim)
                q, k, v = qkv[:, :, 0].transpose(1, 2), qkv[:, :, 1].transpose(1, 2), qkv[:, :, 2].transpose(1, 2)
                attn_y = caches[l_idx].step(q, k, v, eye_U, detach_state=True).transpose(1, 2).reshape(B, 1, self.d_model)
                x = x + blk.o_proj(attn_y)
            rolling_buf = torch.cat([rolling_buf[:, 1:, :], x], dim=1)
            if self.nested_tower is not None:
                _, x_tw, _ = self.nested_tower(rolling_buf)
                x = x + 0.5 * (x_tw[:, -1:, :] - x)
            elif self.symplectic_clutch is not None and self.clutch_codec is not None:
                hh_r = self.clutch_codec.encode(rolling_buf)[:, -1:, :]
                hh_rc, x_rc, _ = self.symplectic_clutch(hh_r, x)
                x = x + 0.5 * (x_rc - x) + 0.25 * self.clutch_codec.decode(hh_rc)
            if step_idx >= T - 1 and step_idx < T + max_new_tokens - 1:
                logits = self.lm_head(self.norm_f(x))[:, -1, :].float()
                if repetition_penalty > 1.0:
                    for b in range(B):
                        seen = out_ids[b].unique()
                        scores = logits[b, seen]
                        logits[b, seen] = torch.where(scores < 0, scores * repetition_penalty, scores / repetition_penalty)
                if temperature > 0.0 and top_p < 1.0:
                    probs = torch.softmax(logits / temperature, dim=-1)
                    sorted_probs, sorted_idx = torch.sort(probs, descending=True, dim=-1)
                    cum_probs = torch.cumsum(sorted_probs, dim=-1)
                    mask = cum_probs - sorted_probs > top_p
                    sorted_probs = sorted_probs.masked_fill(mask, 0.0)
                    sorted_probs = sorted_probs / sorted_probs.sum(dim=-1, keepdim=True).clamp(min=1e-8)
                    next_tok = sorted_idx.gather(-1, torch.multinomial(sorted_probs, num_samples=1))
                else:
                    next_tok = logits.argmax(dim=-1, keepdim=True)
                out_ids = torch.cat([out_ids, next_tok], dim=1)
        return out_ids

    @staticmethod
    def crop_kv_state(state: Optional[Dict[str, object]], keep_len: int) -> Optional[Dict[str, object]]:
        if state is None or keep_len <= 0:
            return None
        ch = state.get("clutch_hist")
        new_ch = ch[:, :keep_len, :] if isinstance(ch, torch.Tensor) else None
        return {"kvs": state["kvs"], "cur_len": int(keep_len), "clutch_hist": new_ch}

    @torch.no_grad()
    def forward_cached(
        self,
        input_ids: torch.Tensor,
        state: Optional[Dict[str, object]] = None,
    ) -> Tuple[torch.Tensor, Dict[str, object]]:
        """Exact incremental static-buffer KV + rolling-clutch forward pass with O(1) rollback."""
        B, S = input_ids.shape
        x = self.tok_embed(input_ids)
        prev_x = torch.zeros_like(x)
        old_kvs: Optional[List[Any]] = (
            state["kvs"] if state is not None else None  # type: ignore[assignment]
        )
        pos_offset = 0 if state is None else int(state.get("cur_len", 0))  # type: ignore[arg-type]
        new_kvs: List[Any] = []

        for l_idx, blk in enumerate(self.layers):
            pkv = old_kvs[l_idx] if old_kvs is not None else None
            x_next, kv_next = blk.forward_cached(
                x,
                -0.1 * prev_x if self.use_nextgen_geometry else None,
                past_kv=pkv,
                pos_offset=pos_offset,
            )
            new_kvs.append(kv_next)
            prev_x = x
            x = x_next

        old_hist = state.get("clutch_hist") if state is not None else None
        if isinstance(old_hist, torch.Tensor):
            if not self.hybrid_recurrent_schedule:
                old_hist = old_hist[:, :pos_offset, :]
            clutch_hist = torch.cat([old_hist, x], dim=1)
        else:
            clutch_hist = x
        if self.hybrid_recurrent_schedule:
            w_cap = max(16, (self.clutch_codec.window_size + 8) if self.clutch_codec is not None else 16)
            if clutch_hist.size(1) > w_cap:
                clutch_hist = clutch_hist[:, -w_cap:, :]

        if self.symplectic_clutch is not None and self.clutch_codec is not None:
            W = self.clutch_codec.window_size
            need_prev = max(0, W - 1)
            if isinstance(old_hist, torch.Tensor) and need_prev > 0:
                avail = old_hist.size(1)
                if avail >= need_prev:
                    prefix = old_hist[:, -need_prev:, :]
                else:
                    pad_z = torch.zeros(B, need_prev - avail, self.d_model, device=x.device, dtype=x.dtype)
                    prefix = torch.cat([pad_z, old_hist], dim=1)
                x_win = torch.cat([prefix, x], dim=1)
            else:
                x_win = x
            h_high = self.clutch_codec.encode(x_win)[:, -S:, :]
            if self.sym2_mem is not None:
                h_high = self.sym2_mem(h_high)
            h_high_c, x_c, _ = self.symplectic_clutch(h_high, x)
            alpha_g = torch.tanh(self.clutch_alpha)
            beta_g = torch.tanh(self.clutch_beta)
            x = x + alpha_g * (x_c - x) + beta_g * self.clutch_codec.decode(h_high_c)

        logits = self.lm_head(self.norm_f(x))
        return logits, {"kvs": new_kvs, "cur_len": pos_offset + S, "clutch_hist": clutch_hist}

    @torch.no_grad()
    def _forward_static_graph_body(
        self,
        input_ids: torch.Tensor,      # [1, S]
        pos_offset_t: torch.Tensor,   # [1] int64
        k_bufs: List[torch.Tensor],   # num_layers * [1, H, max_cache_len, hd]
        v_bufs: List[torch.Tensor],   # num_layers * [1, H, max_cache_len, hd]
        hist_buf: torch.Tensor,       # [1, max_cache_len, D]
        valid_mask_2d: torch.Tensor,  # [S, max_cache_len] bool
    ) -> torch.Tensor:
        """Zero-CPU-sync static-buffer forward body suitable for `torch.cuda.CUDAGraph` capture."""
        B, S = input_ids.shape
        D = self.d_model
        x = self.tok_embed(input_ids)
        prev_x = torch.zeros_like(x)
        slot_idx = pos_offset_t + torch.arange(S, device=x.device, dtype=torch.long)  # [S]

        for l_idx, blk in enumerate(self.layers):
            h = blk.norm1(x, -0.1 * prev_x if self.use_nextgen_geometry else None)
            qkv = blk.qkv(h).view(B, S, 3, blk.num_heads, blk.head_dim)
            q = _apply_rope_offset(qkv[:, :, 0].transpose(1, 2), pos_offset_t, rope_base=blk.rope_base)
            k = _apply_rope_offset(qkv[:, :, 1].transpose(1, 2), pos_offset_t, rope_base=blk.rope_base)
            v = qkv[:, :, 2].transpose(1, 2)
            if blk.cayley is not None:
                q_flat = blk.cayley(q.transpose(1, 2).reshape(B, S, D))
                q = q_flat.view(B, S, blk.num_heads, blk.head_dim).transpose(1, 2)

            k_bufs[l_idx].index_copy_(2, slot_idx, k.to(k_bufs[l_idx].dtype))
            v_bufs[l_idx].index_copy_(2, slot_idx, v.to(v_bufs[l_idx].dtype))
            attn_out = F.scaled_dot_product_attention(
                q.to(k_bufs[l_idx].dtype),
                k_bufs[l_idx],
                v_bufs[l_idx],
                attn_mask=valid_mask_2d,
            ).to(x.dtype)
            attn_out = attn_out.transpose(1, 2).contiguous().view(B, S, D)
            x_mid = x + blk.o_proj(attn_out)
            h_moe = blk.norm2(x_mid, -0.1 * x)

            if blk.use_debiased_e8:
                topk_idx, topk_weights, _ = blk.router(h_moe)
            else:
                lg_g = blk.baseline_gate(h_moe.reshape(-1, D))
                pr_g = torch.softmax(lg_g, dim=-1)
                topk_weights, topk_idx = torch.topk(pr_g, blk.top_k, dim=-1)
                topk_weights = topk_weights / topk_weights.sum(dim=-1, keepdim=True).clamp(min=1e-6)

            h_flat = h_moe.reshape(-1, D)
            ptr_tbl = blk.get_e8_moe_ptr_table()
            l24_tbl = blk.get_leech24_moe_ptr_table() if ptr_tbl is None else None
            if ptr_tbl is not None and h_flat.size(0) <= 16:
                from imf.triton_e8_linear import fused_e8_sparse_moe_topk

                out_flat = fused_e8_sparse_moe_topk(h_flat, topk_idx, topk_weights.to(h_flat.dtype), ptr_tbl)
            elif l24_tbl is not None and h_flat.size(0) <= 16:
                from imf.triton_leech24_linear import fused_leech24_sparse_moe_topk

                out_flat = fused_leech24_sparse_moe_topk(h_flat, topk_idx, topk_weights.to(h_flat.dtype), l24_tbl)
            else:
                out_flat = torch.zeros_like(h_flat)
                tw_dt = topk_weights.to(h_flat.dtype)
                z_tw = torch.zeros_like(tw_dt)
                for e_id in range(blk.num_experts):
                    y_e = blk.experts[e_id](h_flat)
                    w_e = torch.where(topk_idx == e_id, tw_dt, z_tw).sum(dim=-1, keepdim=True)
                    out_flat = out_flat + y_e * w_e
            x_next = x_mid + out_flat.view(B, S, D)
            if blk.sym2 is not None:
                x_next = blk.sym2(x_next)
            prev_x = x
            x = x_next

        hist_buf.index_copy_(1, slot_idx, x.to(hist_buf.dtype))
        if self.symplectic_clutch is not None and self.clutch_codec is not None:
            W = self.clutch_codec.window_size
            need_prev = max(0, W - 1)
            if need_prev > 0:
                raw_win = pos_offset_t + torch.arange(-need_prev, S, device=x.device, dtype=torch.long)
                clamped = raw_win.clamp(min=0)
                x_win = hist_buf.index_select(1, clamped).to(x.dtype)
                valid_w = (raw_win >= 0).view(1, -1, 1)
                x_win = torch.where(valid_w, x_win, torch.zeros_like(x_win))
            else:
                x_win = x
            h_high = self.clutch_codec.encode(x_win)[:, -S:, :]
            if self.sym2_mem is not None:
                h_high = self.sym2_mem(h_high)
            h_high_c, x_c, _ = self.symplectic_clutch(h_high, x)
            alpha_g = torch.tanh(self.clutch_alpha)
            beta_g = torch.tanh(self.clutch_beta)
            x = x + alpha_g * (x_c - x) + beta_g * self.clutch_codec.decode(h_high_c)

        return self.lm_head(self.norm_f(x))

    @torch.no_grad()
    def forward_cudagraph_step(
        self,
        input_ids: torch.Tensor,
        graph_state: Dict[str, Any],
    ) -> torch.Tensor:
        """
        Executes a captured `torch.cuda.CUDAGraph` for fixed chunk size `S = input_ids.size(1)`
        over preallocated static KV + clutch history buffers (`graph_state`), advancing
        `graph_state['cur_len']` in O(1) without dynamic allocations or Python layer loops.
        """
        assert input_ids.is_cuda and input_ids.size(0) == 1
        S = int(input_ids.size(1))
        max_len = int(graph_state["max_len"])
        pos = int(graph_state["cur_len"])
        assert pos + S <= max_len, f"Position {pos}+{S} exceeds graph max_len={max_len}"

        key = (S, max_len)
        runners = graph_state.setdefault("runners", {})
        if key not in runners:
            for blk_init in self.layers:
                blk_init.get_e8_moe_ptr_table()
                blk_init.get_leech24_moe_ptr_table()
            static_in = torch.zeros((1, S), dtype=torch.long, device=input_ids.device)
            static_pos = torch.zeros((1,), dtype=torch.long, device=input_ids.device)
            static_mask = torch.zeros((S, max_len), dtype=torch.bool, device=input_ids.device)
            static_mask[:, :S] = torch.tril(torch.ones((S, S), dtype=torch.bool, device=input_ids.device))
            # Save & restore first `S` slots so warmup/capture at pos=0 does not overwrite live prompt KV!
            saved_k = [kb[:, :, :S, :].clone() for kb in graph_state["k_bufs"]]
            saved_v = [vb[:, :, :S, :].clone() for vb in graph_state["v_bufs"]]
            saved_h = graph_state["hist_buf"][:, :S, :].clone()

            s = torch.cuda.Stream(device=input_ids.device)
            s.wait_stream(torch.cuda.current_stream(input_ids.device))
            with torch.cuda.stream(s):
                for _ in range(2):
                    with torch.amp.autocast("cuda", dtype=torch.bfloat16):
                        _ = self._forward_static_graph_body(
                            static_in,
                            static_pos,
                            graph_state["k_bufs"],
                            graph_state["v_bufs"],
                            graph_state["hist_buf"],
                            static_mask,
                        )
            torch.cuda.current_stream(input_ids.device).wait_stream(s)

            g = torch.cuda.CUDAGraph()
            with torch.cuda.graph(g, stream=s):
                with torch.amp.autocast("cuda", dtype=torch.bfloat16):
                    static_out = self._forward_static_graph_body(
                        static_in,
                        static_pos,
                        graph_state["k_bufs"],
                        graph_state["v_bufs"],
                        graph_state["hist_buf"],
                        static_mask,
                    )
            for li_s in range(len(self.layers)):
                graph_state["k_bufs"][li_s][:, :, :S, :].copy_(saved_k[li_s])
                graph_state["v_bufs"][li_s][:, :, :S, :].copy_(saved_v[li_s])
            graph_state["hist_buf"][:, :S, :].copy_(saved_h)
            runners[key] = {
                "graph": g,
                "in": static_in,
                "pos": static_pos,
                "mask": static_mask,
                "out": static_out,
            }

        r = runners[key]
        r["in"].copy_(input_ids)
        r["pos"].fill_(pos)
        cols = torch.arange(max_len, device=input_ids.device).unsqueeze(0)  # [1, max_len]
        rows = pos + torch.arange(S, device=input_ids.device).unsqueeze(1)  # [S, 1]
        r["mask"].copy_(cols <= rows)
        r["graph"].replay()
        graph_state["cur_len"] = pos + S
        return r["out"]

    @torch.no_grad()
    def init_cudagraph_state(self, max_len: int = 512, device: str | torch.device = "cuda") -> Dict[str, Any]:
        dev = torch.device(device)
        dt = torch.bfloat16 if dev.type == "cuda" else torch.float32
        H = self.layers[0].num_heads
        hd = self.layers[0].head_dim
        return {
            "max_len": max_len,
            "cur_len": 0,
            "k_bufs": [torch.zeros((1, H, max_len, hd), dtype=dt, device=dev) for _ in self.layers],
            "v_bufs": [torch.zeros((1, H, max_len, hd), dtype=dt, device=dev) for _ in self.layers],
            "hist_buf": torch.zeros((1, max_len, self.d_model), dtype=dt, device=dev),
            "runners": {},
        }

    @torch.no_grad()
    def generate_speculative(
        self,
        drafter: "IMFNextGenPolytopeLM",
        prompt_ids: torch.Tensor,
        max_new_tokens: int = 32,
        K: int = 4,
        temperature: float = 0.0,
        repetition_penalty: float = 1.0,
        tokenizer: Optional[Any] = None,
        enable_calculator: bool = False,
        use_cudagraph: bool = False,
        graph_states: Optional[Tuple[Dict[str, Any], Dict[str, Any]]] = None,
        return_stats: bool = False,
    ):
        """
        KV-cached lossless speculative decoding (greedy exact match for temperature <= 0,
        Leviathan–Kalmanovich–Matias rejection sampling for temperature > 0), with optional:
          - `repetition_penalty` (> 1.0) to prevent degenerate phrase loops,
          - `enable_calculator=True` (`<<expr=val>>` safe AST arithmetic injection),
          - `use_cudagraph=True` (zero-CPU-launch-overhead CUDA Graph replay for M=1 draft & M=K+1 verify).
        """
        assert prompt_ids.size(0) == 1, "generate_speculative expects batch_size=1"
        device = prompt_ids.device
        if enable_calculator and tokenizer is not None:
            p_txt = tokenizer.decode(prompt_ids[0].tolist())
            m_init = re.search(r"<<([^<>=\n]{1,64})=$", p_txt)
            if m_init is not None:
                v_init = safe_eval_arith_expr(m_init.group(1))
                if v_init is not None:
                    inj0 = tokenizer.encode(f"{v_init}>>")
                    if inj0:
                        prompt_ids = torch.cat([prompt_ids, torch.tensor([inj0], dtype=torch.long, device=device)], dim=1)
        prompt_len = prompt_ids.size(1)
        out_ids = prompt_ids.clone()
        target_len = prompt_len + max_new_tokens

        can_graph = bool(use_cudagraph and device.type == "cuda" and target_len + K + 8 <= 1024)
        t_gstate: Optional[Dict[str, Any]] = None
        d_gstate: Optional[Dict[str, Any]] = None
        d_state: Optional[Dict[str, object]] = None
        t_state: Optional[Dict[str, object]] = None

        if can_graph:
            max_cap = max(256, ((target_len + K + 32 + 127) // 128) * 128)
            if graph_states is not None and graph_states[0]["max_len"] >= max_cap:
                t_gstate, d_gstate = graph_states
                t_gstate["cur_len"] = 0
                d_gstate["cur_len"] = 0
            else:
                t_gstate = self.init_cudagraph_state(max_len=max_cap, device=device)
                d_gstate = drafter.init_cudagraph_state(max_len=max_cap, device=device)

            if out_ids.size(1) > 1:
                with torch.amp.autocast("cuda", dtype=torch.bfloat16):
                    _, t_pref = self.forward_cached(out_ids[:, :-1], state=None)
                    _, d_pref = drafter.forward_cached(out_ids[:, :-1], state=None)
                plen = out_ids.size(1) - 1
                for li in range(len(self.layers)):
                    t_gstate["k_bufs"][li][:, :, :plen, :].copy_(t_pref["kvs"][li][0][:, :, :plen, :])  # type: ignore[index]
                    t_gstate["v_bufs"][li][:, :, :plen, :].copy_(t_pref["kvs"][li][1][:, :, :plen, :])  # type: ignore[index]
                t_gstate["hist_buf"][:, :plen, :].copy_(t_pref["clutch_hist"][:, :plen, :])  # type: ignore[index]
                t_gstate["cur_len"] = plen
                for li in range(len(drafter.layers)):
                    d_gstate["k_bufs"][li][:, :, :plen, :].copy_(d_pref["kvs"][li][0][:, :, :plen, :])  # type: ignore[index]
                    d_gstate["v_bufs"][li][:, :, :plen, :].copy_(d_pref["kvs"][li][1][:, :, :plen, :])  # type: ignore[index]
                d_gstate["hist_buf"][:, :plen, :].copy_(d_pref["clutch_hist"][:, :plen, :])  # type: ignore[index]
                d_gstate["cur_len"] = plen
        else:
            if out_ids.size(1) > 1:
                _, d_state = drafter.forward_cached(out_ids[:, :-1], state=None)
                _, t_state = self.forward_cached(out_ids[:, :-1], state=None)

        def _t_fwd(toks: torch.Tensor):
            nonlocal t_state
            if can_graph and t_gstate is not None and toks.size(1) in (1, K + 1):
                return self.forward_cudagraph_step(toks, t_gstate)
            if can_graph and t_gstate is not None:
                lg_parts = [
                    self.forward_cudagraph_step(toks[:, idx_s : idx_s + 1], t_gstate).clone()
                    for idx_s in range(toks.size(1))
                ]
                return torch.cat(lg_parts, dim=1)
            lg, t_state = self.forward_cached(toks, state=t_state)
            return lg

        def _d_fwd(toks: torch.Tensor):
            nonlocal d_state
            if can_graph and d_gstate is not None:
                lg_s = None
                for idx_s in range(toks.size(1)):
                    lg_s = drafter.forward_cudagraph_step(toks[:, idx_s : idx_s + 1], d_gstate)
                return lg_s
            lg, d_state = drafter.forward_cached(toks, state=d_state)
            return lg

        def _crop_both(keep_len: int):
            nonlocal t_state, d_state
            if can_graph and t_gstate is not None and d_gstate is not None:
                t_gstate["cur_len"] = min(int(t_gstate["cur_len"]), keep_len)
                d_gstate["cur_len"] = min(int(d_gstate["cur_len"]), keep_len)
            else:
                t_state = self.crop_kv_state(t_state, keep_len)
                if d_state is not None and int(d_state.get("cur_len", 0)) > keep_len:  # type: ignore[arg-type]
                    d_state = self.crop_kv_state(d_state, keep_len)

        def _d_cur_len() -> int:
            if can_graph and d_gstate is not None:
                return int(d_gstate["cur_len"])
            return 0 if d_state is None else int(d_state.get("cur_len", 0))  # type: ignore[arg-type]

        accepted_total = 0
        drafted_total = 0
        rounds = 0
        calc_evals = 0
        handled_calc_spans: set[int] = set()

        while out_ids.size(1) < target_len:
            rounds += 1
            cur_L = out_ids.size(1)
            rem = target_len - cur_L
            k_step = min(K, max(1, rem - 1)) if rem > 1 else 0

            if k_step == 0:
                t_logits = _t_fwd(out_ids[:, -1:])
                row_lg = t_logits[:, -1, :].float().clone()
                if repetition_penalty > 1.0:
                    apply_repetition_penalty_inplace(row_lg, out_ids[:, prompt_len:], repetition_penalty)
                if temperature <= 0.0:
                    nxt = row_lg.argmax(dim=-1, keepdim=True)
                else:
                    probs = torch.softmax(row_lg / temperature, dim=-1)
                    nxt = torch.multinomial(probs, num_samples=1)
                out_ids = torch.cat([out_ids, nxt], dim=1)
                break

            d_cached = _d_cur_len()
            if d_cached < cur_L - 1:
                _ = _d_fwd(out_ids[:, d_cached : cur_L - 1])

            draft_toks: List[torch.Tensor] = []
            draft_probs_list: List[torch.Tensor] = []
            cur_tok = out_ids[:, -1:]
            sim_seen = out_ids[:, prompt_len:].clone()
            for _ in range(k_step):
                d_logits = _d_fwd(cur_tok)
                d_row = d_logits[:, -1, :].float().clone()
                if repetition_penalty > 1.0:
                    apply_repetition_penalty_inplace(d_row, sim_seen, repetition_penalty)
                if temperature <= 0.0:
                    nxt = d_row.argmax(dim=-1, keepdim=True)
                else:
                    q_probs = torch.softmax(d_row / temperature, dim=-1)
                    nxt = torch.multinomial(q_probs, num_samples=1)
                    draft_probs_list.append(q_probs)
                draft_toks.append(nxt)
                sim_seen = torch.cat([sim_seen, nxt], dim=1)
                cur_tok = nxt

            draft_seq = torch.cat(draft_toks, dim=1)
            verify_in = torch.cat([out_ids[:, -1:], draft_seq], dim=1)
            t_logits = _t_fwd(verify_in)

            n_acc = 0
            bonus_tok: Optional[torch.Tensor] = None
            ver_seen = out_ids[:, prompt_len:].clone()
            if temperature <= 0.0:
                for i in range(k_step):
                    t_row = t_logits[:, i, :].float().clone()
                    if repetition_penalty > 1.0:
                        apply_repetition_penalty_inplace(t_row, ver_seen, repetition_penalty)
                    top_t = t_row.argmax(dim=-1, keepdim=True)
                    if int(top_t.item()) == int(draft_toks[i].item()):
                        n_acc += 1
                        ver_seen = torch.cat([ver_seen, top_t], dim=1)
                    else:
                        bonus_tok = top_t
                        break
            else:
                for i in range(k_step):
                    cand = draft_toks[i]
                    t_row = t_logits[:, i, :].float().clone()
                    if repetition_penalty > 1.0:
                        apply_repetition_penalty_inplace(t_row, ver_seen, repetition_penalty)
                    p_probs = torch.softmax(t_row / temperature, dim=-1)
                    q_probs = draft_probs_list[i]
                    tok_id = int(cand.item())
                    p_val = float(p_probs[0, tok_id].item())
                    q_val = max(float(q_probs[0, tok_id].item()), 1e-12)
                    u = float(torch.rand((), device=device).item())
                    if u <= min(1.0, p_val / q_val):
                        n_acc += 1
                        ver_seen = torch.cat([ver_seen, cand], dim=1)
                    else:
                        resid = torch.clamp(p_probs - q_probs, min=0.0)
                        r_sum = resid.sum(dim=-1, keepdim=True)
                        dist = resid / r_sum if float(r_sum.item()) > 1e-12 else p_probs
                        bonus_tok = torch.multinomial(dist, num_samples=1)
                        break

            if bonus_tok is None:
                t_end = t_logits[:, k_step, :].float().clone()
                if repetition_penalty > 1.0:
                    apply_repetition_penalty_inplace(t_end, ver_seen, repetition_penalty)
                if temperature <= 0.0:
                    bonus_tok = t_end.argmax(dim=-1, keepdim=True)
                else:
                    p_end = torch.softmax(t_end / temperature, dim=-1)
                    bonus_tok = torch.multinomial(p_end, num_samples=1)

            accepted_total += n_acc
            drafted_total += k_step

            emitted = torch.cat(draft_toks[:n_acc] + [bonus_tok], dim=1)
            if out_ids.size(1) + emitted.size(1) > target_len:
                emitted = emitted[:, : target_len - out_ids.size(1)]
            out_ids = torch.cat([out_ids, emitted], dim=1)

            # Immediate-trigger `<<expr=` AST calculator interception (`<<expr=val>>val` GSM8K format)!
            if enable_calculator and tokenizer is not None:
                gen_txt = tokenizer.decode(out_ids[0, prompt_len:].tolist())
                for m in re.finditer(r"<<([^<>=\n]{1,64})=([0-9.,\s-]*)(?:>>[0-9.,]*)?", gen_txt):
                    if m.start() in handled_calc_spans:
                        continue
                    val_str = safe_eval_arith_expr(m.group(1))
                    if val_str is not None:
                        handled_calc_spans.add(m.start())
                        prefix_clean = gen_txt[: m.start()] + f"<<{m.group(1)}={val_str}>>{val_str}"
                        new_gen_ids = tokenizer.encode(prefix_clean)
                        out_ids = torch.cat(
                            [prompt_ids, torch.tensor([new_gen_ids], dtype=torch.long, device=device)],
                            dim=1,
                        )[:, :target_len]
                        calc_evals += 1
                        break

            keep_len = out_ids.size(1) - 1
            _crop_both(keep_len)
            # Re-prime caches if calculator rewrote or appended multiple tokens beyond cur_len
            if can_graph and t_gstate is not None:
                while int(t_gstate["cur_len"]) < keep_len:
                    pos_c = int(t_gstate["cur_len"])
                    _ = self.forward_cudagraph_step(out_ids[:, pos_c : pos_c + 1], t_gstate)
                while d_gstate is not None and int(d_gstate["cur_len"]) < keep_len:
                    pos_d = int(d_gstate["cur_len"])
                    _ = drafter.forward_cudagraph_step(out_ids[:, pos_d : pos_d + 1], d_gstate)
            elif t_state is not None:
                t_cur = int(t_state.get("cur_len", 0))  # type: ignore[arg-type]
                if t_cur < keep_len:
                    _, t_state = self.forward_cached(out_ids[:, t_cur:keep_len], state=t_state)

        if return_stats:
            stats = {
                "accepted": accepted_total,
                "drafted": drafted_total,
                "accept_rate": accepted_total / max(1, drafted_total),
                "rounds": rounds,
                "calculator_evals": calc_evals,
                "used_cudagraph": can_graph,
            }
            return out_ids, stats
        return out_ids

    @torch.no_grad()
    def generate_verified_best_of_n(
        self,
        tokenizer: Any,
        instruction: str,
        drafter: Optional["IMFNextGenPolytopeLM"] = None,
        n_candidates: int = 4,
        max_new_tokens: int = 96,
        repetition_penalty: float = 1.08,
        enable_calculator: bool = True,
        unit_test_code: Optional[str] = None,
    ) -> Tuple[str, Dict[str, Any]]:
        """
        Execution-guided Best-of-N sampler:
          - Candidate 0 is greedy (`temperature=0.0`); Candidates 1..N-1 sample at `temperature=0.35..0.65`.
          - Scores each candidate via AST syntax validity + isolated subprocess execution (`python -I -c`),
            returning the highest-scoring verified completion immediately when a candidate passes all checks.
        """
        device = next(self.parameters()).device
        prompt = (
            instruction
            if "### Instruction:" in instruction
            else f"### Instruction:\n{instruction}\n### Response:\n"
        )
        p_ids = torch.tensor([tokenizer.encode(prompt)], dtype=torch.long, device=device)

        best_txt = ""
        best_score = -1
        candidates_meta: List[Dict[str, Any]] = []

        for idx in range(max(1, n_candidates)):
            temp = 0.0 if idx == 0 else (0.30 + 0.12 * idx)
            rep = 1.0 if idx == 0 else repetition_penalty
            with torch.inference_mode(), torch.amp.autocast("cuda", dtype=torch.bfloat16, enabled=(device.type == "cuda")):
                if drafter is not None:
                    oids = self.generate_speculative(
                        drafter,
                        p_ids,
                        max_new_tokens=max_new_tokens,
                        K=4,
                        temperature=temp,
                        repetition_penalty=rep,
                        tokenizer=tokenizer,
                        enable_calculator=enable_calculator,
                    )
                else:
                    _, st = self.forward_cached(p_ids[:, :-1], state=None)
                    cur = p_ids.clone()
                    for _ in range(max_new_tokens):
                        lg, st = self.forward_cached(cur[:, -1:], state=st)
                        row = lg[:, -1, :].float().clone()
                        if rep > 1.0:
                            apply_repetition_penalty_inplace(row, cur[:, p_ids.size(1) :], rep)
                        if temp <= 0.0:
                            nxt = row.argmax(dim=-1, keepdim=True)
                        else:
                            nxt = torch.multinomial(torch.softmax(row / temp, dim=-1), num_samples=1)
                        cur = torch.cat([cur, nxt], dim=1)
                        dec_cur = tokenizer.decode(cur[0, p_ids.size(1) :].tolist())
                        if enable_calculator:
                            m_op = re.search(r"<<([^<>=\n]{1,64})=$", dec_cur)
                            if m_op is not None:
                                v_str = safe_eval_arith_expr(m_op.group(1))
                                if v_str is not None:
                                    inj = tokenizer.encode(f"{v_str}>>")
                                    if inj:
                                        inj_t = torch.tensor([inj], dtype=torch.long, device=device)
                                        if inj_t.size(1) > 1:
                                            _, st = self.forward_cached(torch.cat([cur[:, -1:], inj_t[:, :-1]], dim=1), state=st)
                                        else:
                                            _, st = self.forward_cached(cur[:, -1:], state=st)
                                        cur = torch.cat([cur, inj_t], dim=1)
                        if "### END" in dec_cur or "### Instruction:" in dec_cur:
                            break
                    oids = cur

            txt = tokenizer.decode(oids[0, p_ids.size(1) :].tolist())
            for stop_m in ("### END", "### Instruction:"):
                if stop_m in txt:
                    txt = txt.split(stop_m)[0]
            txt = txt.strip()

            code_body = txt
            if "```python" in code_body:
                code_body = code_body.split("```python", 1)[1].split("```", 1)[0].strip()
            elif "```" in code_body:
                code_body = code_body.split("```", 1)[1].split("```", 1)[0].strip()

            score = 0
            ast_ok = False
            exec_ok = False
            try:
                with warnings.catch_warnings():
                    warnings.simplefilter("ignore", SyntaxWarning)
                    tree = ast.parse(code_body)
                ast_ok = True
                score += 2
                fn_defs = [nd.name for nd in tree.body if isinstance(nd, ast.FunctionDef)]
                if fn_defs:
                    score += 1
                    harness = code_body + "\n"
                    if unit_test_code:
                        harness += f"fn = {fn_defs[0]}\n{unit_test_code}\n"
                    res = subprocess.run(
                        [sys.executable, "-I", "-c", harness],
                        capture_output=True,
                        text=True,
                        timeout=2.0,
                    )
                    if res.returncode == 0:
                        exec_ok = True
                        score += 4
            except Exception:
                pass

            candidates_meta.append({"idx": idx, "temp": temp, "ast_valid": ast_ok, "exec_ok": exec_ok, "score": score})
            if score > best_score:
                best_score = score
                best_txt = txt
            if unit_test_code and exec_ok:
                break

        return best_txt, {"best_score": best_score, "candidates": candidates_meta}

    @classmethod
    def from_imf_checkpoint(cls, ckpt_path: str, device: str | torch.device = "cuda") -> "IMFNextGenPolytopeLM":
        """
        Loads either a standard FP16/FP32 `.imf` container or a 2-bit Gosset E8-PLQ
        `.e8_packed` container, replacing `nn.Linear` layers in-place with `E8PackedLinear`
        so quantized weights remain compressed in GPU VRAM.
        """
        from imf.imf_container import IMFReader
        from imf.triton_e8_linear import (
            E8PackedLinear,
            dequantize_e8_2bit_reference,
            dequantize_e8_4bit_reference,
        )

        dev = torch.device(device)
        reader = IMFReader(str(ckpt_path))
        try:
            cfg = reader.get_config()
            names = reader.list_tensors()
            if any(k.endswith(".leech24_u64") for k in names):
                reader.close()
                from imf.triton_leech24_linear import load_leech24_imf_checkpoint

                return load_leech24_imf_checkpoint(ckpt_path, device=dev)
            raw_tensors = {k: reader.read_tensor(k) for k in names}
        finally:
            reader.close()

        tok_w = raw_tensors["tok_embed.weight"]
        vocab_size, d_model = int(tok_w.shape[0]), int(cfg.get("d_model", tok_w.shape[1]))
        layer_ids = {int(k.split(".")[1]) for k in names if k.startswith("layers.") and k.split(".")[1].isdigit()}
        num_layers = int(cfg.get("num_layers", len(layer_ids) if layer_ids else 4))
        exp_ids = {
            int(k.split(".")[3])
            for k in names
            if k.startswith("layers.0.experts.") and k.split(".")[3].isdigit()
        }
        num_experts = int(cfg.get("num_experts", len(exp_ids) if exp_ids else 8))
        num_heads = int(cfg.get("num_heads", 8))
        max_seq_len = int(cfg.get("max_seq_len", 512))
        rope_base = float(cfg.get("rope_base", 10000.0))

        def _strip_e8_suffix(k: str) -> str:
            for suf in (".e8_packed", ".e8_scales", ".e8_4b_packed", ".e8_4b_scales"):
                if k.endswith(suf):
                    return k[: -len(suf)]
            return k

        norm_names = {_strip_e8_suffix(k) for k in names}
        has_clutch = any(k.startswith("symplectic_clutch.") or k == "clutch_alpha" for k in norm_names)
        has_bd_clutch = any(
            k in ("symplectic_clutch.a_high", "symplectic_clutch.a_high_b") for k in norm_names
        ) and not any(k == "symplectic_clutch.u_coupling" for k in norm_names)
        per_block = any(k == "symplectic_clutch.a_high_b" for k in norm_names)
        has_leech24 = bool(cfg.get("use_leech24_router", False)) or ("layers.0.router.leech_unit_roots" in norm_names)
        has_hybrid = bool(cfg.get("hybrid_recurrent_schedule", False)) or any(
            ".savg." in k or ".local_attn." in k for k in norm_names
        )

        model = cls(
            vocab_size=vocab_size,
            d_model=d_model,
            num_layers=num_layers,
            num_heads=num_heads,
            num_experts=num_experts,
            top_k=2,
            max_seq_len=max_seq_len,
            use_symplectic_clutch=has_clutch,
            use_block_diagonal_clutch=has_bd_clutch,
            per_block_weights=per_block,
            use_leech24_router=has_leech24,
            rope_base=rope_base,
            hybrid_recurrent_schedule=has_hybrid,
            local_attn_every_n=int(cfg.get("local_attn_every_n", 4)),
            local_window_size=int(cfg.get("local_window_size", 64)),
            _skip_init=True,
        )

        e8_2b_bases = {k[:-10] for k in names if k.endswith(".e8_packed")}
        e8_4b_bases = {k[:-13] for k in names if k.endswith(".e8_4b_packed")}
        e8_all = [(b, 2) for b in sorted(e8_2b_bases)] + [(b, 4) for b in sorted(e8_4b_bases)]

        target_param_dtype = torch.bfloat16 if dev.type == "cuda" else torch.float32
        model.lean4_ascii_bridge = bool(cfg.get("lean4_ascii_bridge", False))  # type: ignore[attr-defined]
        if not e8_all:
            state = {k: v.to(dtype=torch.float32) for k, v in raw_tensors.items()}
            if "lm_head.weight" not in state and "tok_embed.weight" in state:
                state["lm_head.weight"] = state["tok_embed.weight"]
            model.load_state_dict(state, strict=False)
            return model.to(device=dev, dtype=target_param_dtype).eval()

        plain_state = {
            k: v.to(dtype=torch.float32)
            for k, v in raw_tensors.items()
            if not any(k.endswith(s) for s in (".e8_packed", ".e8_scales", ".e8_4b_packed", ".e8_4b_scales"))
        }
        model.load_state_dict(plain_state, strict=False)

        def _infer_bs(packed_len: int, n_scales: int, bits: int) -> int:
            vals_per_byte = 8 // bits
            return max(8, (packed_len * vals_per_byte) // max(1, n_scales))

        for base, bits in e8_all:
            pk_key = f"{base}.e8_4b_packed" if bits == 4 else f"{base}.e8_packed"
            sc_key = f"{base}.e8_4b_scales" if bits == 4 else f"{base}.e8_scales"
            packed = raw_tensors[pk_key]
            scales = raw_tensors[sc_key]
            bs = _infer_bs(packed.numel(), scales.numel(), bits)
            if base.endswith(".weight"):
                mod_path = base[: -len(".weight")]
                parent = model
                parts = mod_path.split(".")
                for part in parts[:-1]:
                    parent = getattr(parent, part)
                leaf_name = parts[-1]
                orig_mod = getattr(parent, leaf_name)
                if isinstance(orig_mod, nn.Linear):
                    out_f, in_f = orig_mod.out_features, orig_mod.in_features
                    b_ten = plain_state.get(f"{mod_path}.bias")
                    e8_mod = E8PackedLinear(
                        in_features=in_f,
                        out_features=out_f,
                        packed_u8=packed,
                        scales_fp16=scales,
                        block_size=bs,
                        bias=b_ten,
                        bits=bits,
                    )
                    setattr(parent, leaf_name, e8_mod)
                    if parent is getattr(model, "clutch_codec", None) and leaf_name == "spectral_proj":
                        parent.encoder = e8_mod
                    continue

            parent = model
            parts = base.split(".")
            for part in parts[:-1]:
                parent = getattr(parent, part)
            param_obj = getattr(parent, parts[-1])
            out_f, in_f = int(param_obj.shape[0]), int(param_obj.shape[1])
            deq_fn = dequantize_e8_4bit_reference if bits == 4 else dequantize_e8_2bit_reference
            param_obj.data.copy_(
                deq_fn(packed, scales, out_f, in_f, block_size=bs, dtype=param_obj.dtype)
            )

        for p in model.parameters():
            p.data = p.data.to(dtype=target_param_dtype)
        model.lm_head.weight = model.tok_embed.weight
        return model.to(dev).eval()

    def make_optimizer(self, lr_muon: float = 0.008, lr_adamw: float = 4e-4) -> torch.optim.Optimizer:
        if not self.use_nextgen_geometry:
            return torch.optim.AdamW(self.parameters(), lr=lr_adamw, betas=(0.9, 0.95), weight_decay=0.01)

        muon_params, cayley_params, adamw_params = [], [], []
        tied_id = id(self.tok_embed.weight)
        seen = set()
        for name, p in self.named_parameters():
            if not p.requires_grad or id(p) in seen:
                continue
            seen.add(id(p))
            if "raw_omega" in name or "a_high" in name or "a_low" in name:
                cayley_params.append(p)
            elif (
                p.ndim == 2
                and id(p) != tied_id
                and "tok_embed" not in name
                and "lm_head" not in name
                and not any(
                    tag in name
                    for tag in ("router", "gamma_head", "beta_head", "write_head", "decay_head", "skew_proj")
                )
                and p.size(0) >= 16
                and p.size(1) >= 16
            ):
                muon_params.append(p)
            else:
                adamw_params.append(p)

        groups = [
            {"params": muon_params, "kind": "muon", "lr_muon": lr_muon, "weight_decay": 0.01},
            {"params": cayley_params, "kind": "cayley", "lr_adamw": lr_adamw, "weight_decay": 0.0},
            {"params": adamw_params, "kind": "adamw", "lr_adamw": lr_adamw, "weight_decay": 0.01},
        ]
        return RiemannianMuonCayleyOptimizer(groups, lr_muon=lr_muon, lr_adamw=lr_adamw)


class MoLTKVMemory:
    """Selective cross-loop KV memory reuse (Mixture-of-Loops Transformer, arXiv:2611.34923)."""

    def __init__(self, max_loops: int = 4):
        self.max_loops = max_loops
        self._bank: list[tuple[torch.Tensor, torch.Tensor]] = []

    def push(self, k: torch.Tensor, v: torch.Tensor) -> None:
        self._bank.append((k, v))
        if len(self._bank) > self.max_loops:
            self._bank.pop(0)

    def read_fused(self) -> tuple[torch.Tensor, torch.Tensor]:
        ks = torch.cat([kv[0] for kv in self._bank], dim=-2)
        vs = torch.cat([kv[1] for kv in self._bank], dim=-2)
        return ks, vs

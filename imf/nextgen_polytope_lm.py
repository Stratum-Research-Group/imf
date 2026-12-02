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

import math
from typing import Dict, List, Optional, Tuple

import torch
import torch.nn as nn
import torch.nn.functional as F

from imf.nextgen_blackwell_ops import (
    BlackwellDualVortexRMSNorm,
    CayleyStiefelOrthogonal8x8,
    DebiasedE8ProductVoronoiRouter,
    GeodesicLatentJEPALoss,
    RiemannianMuonCayleyOptimizer,
    blackwell_cross_entropy,
    blackwell_rope,
    blackwell_swiglu,
)


class NextGenPolytopeExpert(nn.Module):
    def __init__(self, d_model: int, d_ff: int):
        super().__init__()
        self.w_gate = nn.Linear(d_model, d_ff, bias=False)
        self.w_up = nn.Linear(d_model, d_ff, bias=False)
        self.w_down = nn.Linear(d_ff, d_model, bias=False)

    def forward(self, x: torch.Tensor) -> torch.Tensor:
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
    ):
        super().__init__()
        self.d_model = d_model
        self.num_heads = num_heads
        self.head_dim = d_model // num_heads
        self.num_experts = num_experts
        self.top_k = min(top_k, num_experts)
        d_ff = d_ff_expert or (2 * d_model)

        self.norm1 = BlackwellDualVortexRMSNorm(d_model)
        self.norm2 = BlackwellDualVortexRMSNorm(d_model)

        self.qkv = nn.Linear(d_model, 3 * d_model, bias=False)
        self.o_proj = nn.Linear(d_model, d_model, bias=False)
        self.cayley = CayleyStiefelOrthogonal8x8(d_model) if use_cayley else None

        self.use_debiased_e8 = use_debiased_e8
        if use_debiased_e8:
            self.router = DebiasedE8ProductVoronoiRouter(d_model, num_experts=num_experts, top_k=self.top_k)
        else:
            self.baseline_gate = nn.Linear(d_model, num_experts, bias=False)

        self.experts = nn.ModuleList([NextGenPolytopeExpert(d_model, d_ff) for _ in range(num_experts)])

    def forward(
        self,
        x: torch.Tensor,
        x_antipodal: Optional[torch.Tensor] = None,
        molt_kv: Optional["MoLTKVMemory"] = None,
    ) -> Tuple[torch.Tensor, Dict[str, torch.Tensor]]:
        B, T, D = x.shape
        h = self.norm1(x, x_antipodal)
        qkv = self.qkv(h).view(B, T, 3, self.num_heads, self.head_dim)
        q, k, v = qkv[:, :, 0], qkv[:, :, 1], qkv[:, :, 2]  # [B, T, H, hd]

        q = q.transpose(1, 2)  # [B, H, T, hd]
        k = k.transpose(1, 2)
        v = v.transpose(1, 2)

        q = blackwell_rope(q)
        k = blackwell_rope(k)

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
        return out, {"aux_loss": aux_loss, "topk_idx": topk_idx}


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
    ):
        super().__init__()
        self.vocab_size = vocab_size
        self.d_model = d_model
        self.use_nextgen_geometry = use_nextgen_geometry
        self.jepa_weight = jepa_weight

        self.tok_embed = nn.Embedding(vocab_size, d_model)
        self.layers = nn.ModuleList([
            NextGenPolytopeBlock(
                d_model=d_model,
                num_heads=num_heads,
                num_experts=num_experts,
                top_k=top_k,
                use_cayley=use_nextgen_geometry,
                use_debiased_e8=use_nextgen_geometry,
            )
            for _ in range(num_layers)
        ])
        self.norm_f = BlackwellDualVortexRMSNorm(d_model)
        self.lm_head = nn.Linear(d_model, vocab_size, bias=False)
        self.lm_head.weight = self.tok_embed.weight

        self.jepa_loss_fn = GeodesicLatentJEPALoss(d_model) if use_nextgen_geometry else None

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
                x_next, b_metrics = blk(x, -0.1 * prev_x if self.use_nextgen_geometry else None, molt_kv=mem)
                prev_x = x
                x = x_next
                aux_total = aux_total + b_metrics["aux_loss"]
                last_topk = b_metrics["topk_idx"]

        latents = self.norm_f(x)
        logits = self.lm_head(latents)

        metrics: Dict[str, torch.Tensor] = {"aux_loss": aux_total}
        if last_topk is not None:
            metrics["last_topk"] = last_topk
        if targets is not None:
            ce_loss = blackwell_cross_entropy(logits, targets)
            jepa_l = self.jepa_loss_fn(latents, latents) if self.jepa_loss_fn is not None else ce_loss.new_zeros(())
            total = ce_loss + aux_total + self.jepa_weight * jepa_l
            metrics.update({"ce_loss": ce_loss, "jepa_loss": jepa_l, "total_loss": total})
        return logits, metrics

    def update_router_biases(self, gamma: float = 0.15):
        for blk in self.layers:
            if getattr(blk, "router", None) is not None:
                blk.router.update_expert_biases(gamma=gamma)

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
            if "raw_omega" in name:
                cayley_params.append(p)
            elif p.ndim == 2 and id(p) != tied_id and "tok_embed" not in name and "lm_head" not in name and p.size(0) >= 16 and p.size(1) >= 16:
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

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
    GeodesicLatentJEPALoss,
    RiemannianMuonCayleyOptimizer,
    blackwell_cross_entropy,
    blackwell_rope,
    blackwell_swiglu,
)


def _apply_rope_offset(x: torch.Tensor, pos_offset: int = 0) -> torch.Tensor:
    if pos_offset == 0:
        return blackwell_rope(x)
    S, D = x.size(-2), x.size(-1)
    if S == 0 or D == 0:
        return x.clone()
    half = D // 2
    pos = torch.arange(pos_offset, pos_offset + S, device=x.device, dtype=torch.float32).unsqueeze(1)
    freq = 10000.0 ** (-2.0 * torch.arange(half, device=x.device, dtype=torch.float32) / D)
    ang = pos * freq.unsqueeze(0)
    c, s = torch.cos(ang), torch.sin(ang)
    xf = x.float()
    x1, x2 = xf[..., :half], xf[..., half:]
    return torch.cat([x1 * c - x2 * s, x2 * c + x1 * s], dim=-1).to(x.dtype)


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
        use_sym2: bool = False,
    ):
        super().__init__()
        self.d_model = d_model
        self.num_heads = num_heads
        self.head_dim = d_model // num_heads
        self.num_experts = num_experts
        self.top_k = min(top_k, num_experts)
        d_ff = d_ff_expert or (2 * d_model)
        self.sym2 = Sym2AssociativeMemory(d_model, num_heads=num_heads) if use_sym2 else None
        if self.sym2 is not None:
            self.sym2.alpha.data.fill_(0.1)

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
        use_lie_rolling: bool = False,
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
        past_kv: Optional[Tuple[torch.Tensor, torch.Tensor]] = None,
        pos_offset: int = 0,
    ) -> Tuple[torch.Tensor, Tuple[torch.Tensor, torch.Tensor]]:
        B, S, D = x.shape
        h = self.norm1(x, x_antipodal)
        qkv = self.qkv(h).view(B, S, 3, self.num_heads, self.head_dim)
        q, k, v = qkv[:, :, 0].transpose(1, 2), qkv[:, :, 1].transpose(1, 2), qkv[:, :, 2].transpose(1, 2)

        q = _apply_rope_offset(q, pos_offset)
        k = _apply_rope_offset(k, pos_offset)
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
        if h_flat.size(0) == 1 and self.top_k == 2:
            e0, e1 = flat_idx.tolist()
            y_moe = self.experts[e0](h_flat) * flat_w[0] + self.experts[e1](h_flat) * flat_w[1]
            out = x_mid + y_moe.view(B, S, D)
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
        return out, (k_buf, v_buf)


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
    ):
        super().__init__()
        self.vocab_size = vocab_size
        self.d_model = d_model
        self.use_nextgen_geometry = use_nextgen_geometry
        self.jepa_weight = jepa_weight
        self.use_symplectic_clutch = use_symplectic_clutch
        self.use_nested_tower = use_nested_tower
        self.inter_layer_clutch = inter_layer_clutch
        self.use_lie_rolling_train = use_lie_rolling_train
        self.use_sym2_memory = use_sym2_memory
        self.gradient_checkpointing = False

        self.tok_embed = nn.Embedding(vocab_size, d_model)
        self.layers = nn.ModuleList([
            NextGenPolytopeBlock(
                d_model=d_model,
                num_heads=num_heads,
                num_experts=num_experts,
                top_k=top_k,
                use_cayley=use_nextgen_geometry,
                use_debiased_e8=use_nextgen_geometry,
                use_sym2=use_sym2_memory,
            )
            for _ in range(num_layers)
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
        logits = self.lm_head(latents)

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
        old_kvs: Optional[List[Tuple[torch.Tensor, torch.Tensor]]] = (
            state["kvs"] if state is not None else None  # type: ignore[assignment]
        )
        pos_offset = 0 if state is None else int(state.get("cur_len", old_kvs[0][0].size(2)))  # type: ignore[arg-type,index]
        new_kvs: List[Tuple[torch.Tensor, torch.Tensor]] = []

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
            old_hist = old_hist[:, :pos_offset, :]
            clutch_hist = torch.cat([old_hist, x], dim=1)
        else:
            clutch_hist = x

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
    def generate_speculative(
        self,
        drafter: "IMFNextGenPolytopeLM",
        prompt_ids: torch.Tensor,
        max_new_tokens: int = 32,
        K: int = 4,
        temperature: float = 0.0,
        return_stats: bool = False,
    ):
        """
        KV-cached lossless speculative decoding (greedy exact match for temperature <= 0,
        Leviathan–Kalmanovich–Matias rejection sampling for temperature > 0).
        """
        assert prompt_ids.size(0) == 1, "generate_speculative expects batch_size=1"
        device = prompt_ids.device
        out_ids = prompt_ids.clone()
        target_len = out_ids.size(1) + max_new_tokens

        d_state: Optional[Dict[str, object]] = None
        t_state: Optional[Dict[str, object]] = None
        if out_ids.size(1) > 1:
            _, d_state = drafter.forward_cached(out_ids[:, :-1], state=None)
            _, t_state = self.forward_cached(out_ids[:, :-1], state=None)

        accepted_total = 0
        drafted_total = 0
        rounds = 0

        while out_ids.size(1) < target_len:
            rounds += 1
            cur_L = out_ids.size(1)
            rem = target_len - cur_L
            k_step = min(K, max(1, rem - 1)) if rem > 1 else 0

            if k_step == 0:
                t_logits, t_state = self.forward_cached(out_ids[:, -1:], state=t_state)
                if temperature <= 0.0:
                    nxt = t_logits[:, -1:, :].argmax(dim=-1)
                else:
                    probs = torch.softmax(t_logits[:, -1, :].float() / temperature, dim=-1)
                    nxt = torch.multinomial(probs, num_samples=1)
                out_ids = torch.cat([out_ids, nxt], dim=1)
                break

            # Ensure d_state is caught up to cur_L - 1 (needed if previous round accepted all K tokens)
            d_cached = 0 if d_state is None else int(d_state.get("cur_len", 0))  # type: ignore[arg-type]
            if d_cached < cur_L - 1:
                _, d_state = drafter.forward_cached(out_ids[:, d_cached : cur_L - 1], state=d_state)

            draft_toks: List[torch.Tensor] = []
            draft_probs_list: List[torch.Tensor] = []
            cur_tok = out_ids[:, -1:]
            for _ in range(k_step):
                d_logits, d_state = drafter.forward_cached(cur_tok, state=d_state)
                if temperature <= 0.0:
                    nxt = d_logits[:, -1:, :].argmax(dim=-1)
                else:
                    q_probs = torch.softmax(d_logits[:, -1, :].float() / temperature, dim=-1)
                    nxt = torch.multinomial(q_probs, num_samples=1)
                    draft_probs_list.append(q_probs)
                draft_toks.append(nxt)
                cur_tok = nxt

            draft_seq = torch.cat(draft_toks, dim=1)  # [1, k_step]
            verify_in = torch.cat([out_ids[:, -1:], draft_seq], dim=1)  # [1, k_step + 1]
            t_logits, t_state = self.forward_cached(verify_in, state=t_state)

            n_acc = 0
            bonus_tok: Optional[torch.Tensor] = None
            if temperature <= 0.0:
                t_tops = t_logits[:, :k_step, :].argmax(dim=-1)  # [1, k_step]
                matches = (draft_seq == t_tops)[0].tolist()
                for i, ok in enumerate(matches):
                    if ok:
                        n_acc += 1
                    else:
                        bonus_tok = t_tops[:, i : i + 1]
                        break
            else:
                for i in range(k_step):
                    cand = draft_toks[i]
                    p_probs = torch.softmax(t_logits[:, i, :].float() / temperature, dim=-1)
                    q_probs = draft_probs_list[i]
                    tok_id = int(cand.item())
                    p_val = float(p_probs[0, tok_id].item())
                    q_val = max(float(q_probs[0, tok_id].item()), 1e-12)
                    u = float(torch.rand((), device=device).item())
                    if u <= min(1.0, p_val / q_val):
                        n_acc += 1
                    else:
                        resid = torch.clamp(p_probs - q_probs, min=0.0)
                        r_sum = resid.sum(dim=-1, keepdim=True)
                        dist = resid / r_sum if float(r_sum.item()) > 1e-12 else p_probs
                        bonus_tok = torch.multinomial(dist, num_samples=1)
                        break

            if bonus_tok is None:
                if temperature <= 0.0:
                    bonus_tok = t_logits[:, k_step : k_step + 1, :].argmax(dim=-1)
                else:
                    p_end = torch.softmax(t_logits[:, k_step, :].float() / temperature, dim=-1)
                    bonus_tok = torch.multinomial(p_end, num_samples=1)

            accepted_total += n_acc
            drafted_total += k_step

            emitted = torch.cat(draft_toks[:n_acc] + [bonus_tok], dim=1)
            if out_ids.size(1) + emitted.size(1) > target_len:
                emitted = emitted[:, : target_len - out_ids.size(1)]
            out_ids = torch.cat([out_ids, emitted], dim=1)

            keep_len = out_ids.size(1) - 1
            t_state = self.crop_kv_state(t_state, keep_len)
            if d_state is not None:
                d_cur = int(d_state.get("cur_len", 0))  # type: ignore[arg-type]
                if d_cur > keep_len:
                    d_state = self.crop_kv_state(d_state, keep_len)

        if return_stats:
            stats = {
                "accepted": accepted_total,
                "drafted": drafted_total,
                "accept_rate": accepted_total / max(1, drafted_total),
                "rounds": rounds,
            }
            return out_ids, stats
        return out_ids

    @classmethod
    def from_imf_checkpoint(cls, ckpt_path: str, device: str | torch.device = "cuda") -> "IMFNextGenPolytopeLM":
        """
        Loads either a standard FP16/FP32 `.imf` container or a 2-bit Gosset E8-PLQ
        `.e8_packed` container, replacing `nn.Linear` layers in-place with `E8PackedLinear`
        so quantized weights remain compressed in GPU VRAM.
        """
        from imf.imf_container import IMFReader
        from imf.triton_e8_linear import E8PackedLinear, dequantize_e8_2bit_reference

        dev = torch.device(device)
        reader = IMFReader(str(ckpt_path))
        try:
            cfg = reader.get_config()
            names = reader.list_tensors()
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
        norm_names = {
            k[:-10] if k.endswith(".e8_packed") else (k[:-10] if k.endswith(".e8_scales") else k)
            for k in names
        }
        has_clutch = any(k.startswith("symplectic_clutch.") or k == "clutch_alpha" for k in norm_names)
        has_bd_clutch = any(
            k in ("symplectic_clutch.a_high", "symplectic_clutch.a_high_b") for k in norm_names
        ) and not any(k == "symplectic_clutch.u_coupling" for k in norm_names)
        per_block = any(k == "symplectic_clutch.a_high_b" for k in norm_names)

        model = cls(
            vocab_size=vocab_size,
            d_model=d_model,
            num_layers=num_layers,
            num_heads=num_heads,
            num_experts=num_experts,
            top_k=2,
            use_symplectic_clutch=has_clutch,
            use_block_diagonal_clutch=has_bd_clutch,
            per_block_weights=per_block,
        )

        e8_bases = {k[:-10] for k in names if k.endswith(".e8_packed")}
        target_param_dtype = torch.bfloat16 if dev.type == "cuda" else torch.float32
        if not e8_bases:
            state = {k: v.to(dtype=torch.float32) for k, v in raw_tensors.items()}
            if "lm_head.weight" not in state and "tok_embed.weight" in state:
                state["lm_head.weight"] = state["tok_embed.weight"]
            model.load_state_dict(state, strict=False)
            return model.to(device=dev, dtype=target_param_dtype).eval()

        # Load plain FP16/FP32 tensors first
        plain_state = {
            k: v.to(dtype=torch.float32)
            for k, v in raw_tensors.items()
            if not k.endswith(".e8_packed") and not k.endswith(".e8_scales")
        }
        model.load_state_dict(plain_state, strict=False)

        def _infer_bs(packed_len: int, n_scales: int) -> int:
            return max(4, (packed_len * 4) // max(1, n_scales))

        for base in sorted(e8_bases):
            packed = raw_tensors[f"{base}.e8_packed"]
            scales = raw_tensors[f"{base}.e8_scales"]
            bs = _infer_bs(packed.numel(), scales.numel())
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
                    )
                    setattr(parent, leaf_name, e8_mod)
                    if parent is getattr(model, "clutch_codec", None) and leaf_name == "spectral_proj":
                        parent.encoder = e8_mod
                    continue

            # Non-Linear 2D parameter (e.g., symplectic_clutch.a_high / a_low / c_coupling)
            parent = model
            parts = base.split(".")
            for part in parts[:-1]:
                parent = getattr(parent, part)
            param_obj = getattr(parent, parts[-1])
            out_f, in_f = int(param_obj.shape[0]), int(param_obj.shape[1])
            param_obj.data.copy_(
                dequantize_e8_2bit_reference(packed, scales, out_f, in_f, block_size=bs, dtype=param_obj.dtype)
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

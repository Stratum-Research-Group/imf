"""
train_imf_corpus.py
Comparative Language Modeling Pretraining Benchmark:
Trains:
  1. Standard Causal Multi-Head Transformer (PyTorch SDPA Flash Attention)
  2. IMF Multi-Head SAVG Language Model (MultiHeadSAVGLayer with Polytope modulation)
on TinyShakespeare (1.1 MB corpus).
Measures:
  - Training loss minimization curves
  - Validation perplexity (bits per character / cross-entropy)
  - Autoregressive inference speed (Flash Attention with KV cache vs. IMF O(1) streaming recurrence)
Zero external dependencies.
"""

import time
import math
import argparse
from pathlib import Path
import torch
import torch.nn as nn
import torch.nn.functional as F

from imf import MultiHeadSAVGLayer
from higher_arity_simplex import HigherAritySimplexBinding, ContinuousSimplexConvolutionalBinding


class CharTokenizer:
    """Self-contained character-level tokenizer."""
    def __init__(self, text: str):
        chars = sorted(list(set(text)))
        self.chars = chars
        self.char2idx = {ch: i for i, ch in enumerate(chars)}
        self.idx2char = {i: ch for i, ch in enumerate(chars)}
        self.vocab_size = len(chars)

    def encode(self, text: str) -> list[int]:
        return [self.char2idx[c] for c in text if c in self.char2idx]

    def decode(self, indices: list[int]) -> str:
        return "".join([self.idx2char.get(i, "?") for i in indices])


class BaselineTransformerBlock(nn.Module):
    """Standard pre-LN Transformer block with PyTorch SDPA causal self-attention."""
    def __init__(self, d_model: int, num_heads: int):
        super().__init__()
        self.ln1 = nn.LayerNorm(d_model)
        self.attn = nn.MultiheadAttention(d_model, num_heads=num_heads, batch_first=True)
        self.ln2 = nn.RMSNorm(d_model) if getattr(self, "_use_rmsnorm", False) else nn.LayerNorm(d_model)
        self.mlp = SwiGLU(d_model) if getattr(self, "_use_swiglu", False) else nn.Sequential(
            nn.Linear(d_model, 4 * d_model),
            nn.GELU(),
            nn.Linear(4 * d_model, d_model)
        )

    def forward(self, x: torch.Tensor):
        B, T, D = x.shape
        norm_x = self.ln1(x)
        mask = torch.triu(torch.ones(T, T, device=x.device), diagonal=1).bool()
        attn_out, _ = self.attn(norm_x, norm_x, norm_x, attn_mask=mask, is_causal=True)
        x = x + attn_out
        mlp_out = self.mlp(self.ln2(x))
        if getattr(self, "ls2", None) is not None:
            mlp_out = mlp_out * self.ls2
        x = x + mlp_out
        return x


class BaselineTransformerLM(nn.Module):
    def __init__(self, vocab_size: int, d_model: int = 128, num_heads: int = 4, n_layers: int = 3):
        super().__init__()
        self.tok_embed = nn.Embedding(vocab_size, d_model)
        nn.init.normal_(self.tok_embed.weight, mean=0.0, std=1.0 / math.sqrt(d_model))
        self.pos_embed = nn.Parameter(torch.randn(1, 2048, d_model) * 0.02)
        self.blocks = nn.ModuleList([
            BaselineTransformerBlock(d_model, num_heads) for _ in range(n_layers)
        ])
        self.ln_f = nn.LayerNorm(d_model)
        self.head = nn.Linear(d_model, vocab_size, bias=False)
        self.head.weight = self.tok_embed.weight

    def forward(self, idx: torch.Tensor):
        B, T = idx.shape
        x = self.tok_embed(idx) + self.pos_embed[:, :T, :]
        for block in self.blocks:
            x = block(x)
        return self.head(self.ln_f(x))


class AutocastRMSNorm(nn.RMSNorm):
    """RMSNorm that casts weight to input dtype so PyTorch dispatches to its fused CUDA kernel under autocast."""
    def forward(self, x: torch.Tensor) -> torch.Tensor:
        w = self.weight.to(x.dtype) if (self.weight is not None and self.weight.dtype != x.dtype) else self.weight
        return F.rms_norm(x, self.normalized_shape, w, self.eps)


class SwiGLU(nn.Module):
    def __init__(self, d_model: int):
        super().__init__()
        hidden = max(64, ((8 * d_model) // 3 + 63) // 64 * 64)
        self.w12 = nn.Linear(d_model, 2 * hidden, bias=False)
        self.w3 = nn.Linear(hidden, d_model, bias=False)

    def forward(self, x: torch.Tensor) -> torch.Tensor:
        a, b = self.w12(x).chunk(2, dim=-1)
        return self.w3(F.silu(a) * b)


class IMFMultiHeadDecoderBlock(nn.Module):
    """Transformer decoder block replacing quadratic attention with MultiHeadSAVGLayer and optional HigherAritySimplexBinding."""
    def __init__(
        self,
        d_model: int,
        num_heads: int,
        preset: str = "decayotton_orthoplex",
        use_higher_arity: bool = False,
        arity: int = 3,
        arity_rank: int = 16,
        use_continuous_simplex: bool = False,
        per_token_gamma: bool = False,
        erase: bool = False,
        causal_conv: bool = False,
        swiglu: bool = False,
        rmsnorm: bool = False,
        qk_norm: bool = False,
        conv_kernel_size: int = 4,
        layerscale_init: float = 0.0,
        rope: bool = False,
        out_gate: bool = False,
        wy_chunked: bool = False,
        decoupled_write: bool = False,
        cayley_heads: int = 0,
        cayley_d_head: int = 8,
        local_attn_window: int = 0,
        local_attn_heads: int = 0,
    ):
        super().__init__()
        self._use_swiglu = swiglu
        self._use_rmsnorm = rmsnorm
        self.conv_kernel_size = max(1, conv_kernel_size)
        self.ln1 = AutocastRMSNorm(d_model) if rmsnorm else nn.LayerNorm(d_model)
        self.conv = nn.Conv1d(d_model, d_model, kernel_size=self.conv_kernel_size, padding=self.conv_kernel_size - 1, groups=d_model) if causal_conv else None
        self.savg = MultiHeadSAVGLayer(
            d_model=d_model, num_heads=num_heads, preset=preset,
            per_token_gamma=per_token_gamma, erase=erase, qk_norm=qk_norm, rope=rope,
            wy_chunked=wy_chunked, decoupled_write=decoupled_write,
        )
        if cayley_heads > 0:
            from imf.cayley_lie_channel import InputDependentCayleyLieChannel
            self.cayley = InputDependentCayleyLieChannel(d_model=d_model, num_heads=cayley_heads, d_head=cayley_d_head)
            self._has_cayley = True
        else:
            self.cayley = None
            self._has_cayley = False
        if local_attn_window > 0:
            from imf.sliding_window_local_attn import SlidingWindowLocalAttention
            self.local_attn = SlidingWindowLocalAttention(
                d_model=d_model, window_size=local_attn_window, num_heads=local_attn_heads, qk_norm=qk_norm
            )
            self._has_local_attn = True
        else:
            self.local_attn = None
            self._has_local_attn = False
        self.ls1 = nn.Parameter(torch.full((d_model,), layerscale_init)) if layerscale_init > 0.0 else None
        self.ls2 = nn.Parameter(torch.full((d_model,), layerscale_init)) if layerscale_init > 0.0 else None
        self.out_gate = nn.Linear(d_model, d_model, bias=True) if out_gate else None
        self.use_higher_arity = use_higher_arity
        self.use_continuous_simplex = use_continuous_simplex
        self.arity = arity
        if use_continuous_simplex:
            self.ln_arity = nn.LayerNorm(d_model)
            self.continuous_binding = ContinuousSimplexConvolutionalBinding(d_model=d_model, rank=arity_rank)
            self.arity_gate = nn.Parameter(torch.zeros(1))
            self.arity_binding = None
        elif use_higher_arity:
            self.ln_arity = nn.LayerNorm(d_model)
            self.arity_binding = HigherAritySimplexBinding(d_model=d_model, arity=arity, rank=arity_rank)
            self.arity_gate = nn.Parameter(torch.zeros(1))
            self.continuous_binding = None
        else:
            self.arity_binding = None
            self.continuous_binding = None

        self.ln2 = AutocastRMSNorm(d_model) if getattr(self, "_use_rmsnorm", False) else nn.LayerNorm(d_model)
        self.mlp = SwiGLU(d_model) if getattr(self, "_use_swiglu", False) else nn.Sequential(
            nn.Linear(d_model, 4 * d_model),
            nn.GELU(),
            nn.Linear(4 * d_model, d_model)
        )

    def forward(
        self,
        x: torch.Tensor,
        v0: torch.Tensor | None = None,
        v_res_alpha: torch.Tensor | None = None,
        return_v: bool = False,
    ):
        h_in = self.ln1(x)
        if getattr(self, "conv", None) is not None:
            h_in = self.conv(h_in.transpose(1, 2))[:, :, :x.size(1)].transpose(1, 2)
        v_cur = None
        if return_v:
            v_cur = self.savg.W_v(h_in).view(h_in.size(0), h_in.size(1), self.savg.num_heads, self.savg.d_head).transpose(1, 2)
        savg_out = self.savg(h_in, v0=v0, v_res_alpha=v_res_alpha)
        if getattr(self, "_has_cayley", False):
            savg_out = savg_out + self.cayley(h_in)
        if getattr(self, "_has_local_attn", False):
            savg_out = savg_out + self.local_attn(h_in)
        if getattr(self, "out_gate", None) is not None:
            savg_out = savg_out * F.silu(self.out_gate(h_in))
        if getattr(self, "ls1", None) is not None:
            savg_out = savg_out * self.ls1
        x = x + savg_out
        if self.use_continuous_simplex and self.continuous_binding is not None:
            norm_x = self.ln_arity(x)
            bound = self.continuous_binding(norm_x)
            x = x + torch.tanh(self.arity_gate) * bound
        elif self.use_higher_arity and self.arity_binding is not None:
            norm_x = self.ln_arity(x)
            B, T, D = norm_x.shape
            streams = [norm_x]
            for shift in range(1, self.arity):
                prev = torch.cat([torch.zeros(B, shift, D, device=x.device, dtype=x.dtype), norm_x[:, :-shift, :]], dim=1)
                streams.append(prev)
            bound = self.arity_binding(streams)
            x = x + torch.tanh(self.arity_gate) * bound
        mlp_out = self.mlp(self.ln2(x))
        if getattr(self, "ls2", None) is not None:
            mlp_out = mlp_out * self.ls2
        x = x + mlp_out
        return (x, v_cur) if return_v else x

    def step(
        self,
        x_t: torch.Tensor,
        state,
        int8_state: bool = False,
        v0_t: torch.Tensor | None = None,
        v_res_alpha: torch.Tensor | None = None,
        return_v: bool = False,
        state_quant: str = "none",
    ):
        norm_x = self.ln1(x_t)
        has_conv = getattr(self, "conv", None) is not None
        has_cayley = getattr(self, "cayley", None) is not None
        has_local = getattr(self, "local_attn", None) is not None
        if not (has_conv or has_cayley or has_local):
            savg_st = state
            conv_buf, cayley_st, local_st = None, None, None
        else:
            idx_st = 0
            savg_st = state[idx_st]
            idx_st += 1
            conv_buf = state[idx_st] if has_conv else None
            if has_conv:
                idx_st += 1
            cayley_st = state[idx_st] if has_cayley else None
            if has_cayley:
                idx_st += 1
            local_st = state[idx_st] if has_local else None

        if has_conv:
            conv_buf = torch.cat([conv_buf[:, :, 1:], norm_x.unsqueeze(-1)], dim=-1)
            norm_x = F.conv1d(conv_buf, self.conv.weight, self.conv.bias, groups=norm_x.size(-1)).squeeze(-1)

        v_cur_t = self.savg.W_v(norm_x).view(norm_x.size(0), self.savg.num_heads, self.savg.d_head) if return_v else None
        savg_out, next_savg = self.savg.step(norm_x, savg_st, int8_state=int8_state, v0_t=v0_t, v_res_alpha=v_res_alpha, state_quant=state_quant)
        if has_cayley:
            q_eff = state_quant if state_quant not in ("none", "", None) else ("int8" if int8_state else "none")
            c_out, next_cayley = self.cayley.step(norm_x, cayley_st, state_quant=q_eff)
            savg_out = savg_out + c_out
        else:
            next_cayley = None

        if has_local:
            loc_out, next_local = self.local_attn.step(norm_x, local_st)
            savg_out = savg_out + loc_out
        else:
            next_local = None

        if not (has_conv or has_cayley or has_local):
            next_st = next_savg
        else:
            parts = [next_savg]
            if has_conv:
                parts.append(conv_buf)
            if has_cayley:
                parts.append(next_cayley)
            if has_local:
                parts.append(next_local)
            next_st = tuple(parts)

        if getattr(self, "out_gate", None) is not None:
            savg_out = savg_out * F.silu(self.out_gate(norm_x))
        if getattr(self, "ls1", None) is not None:
            savg_out = savg_out * self.ls1
        x_t = x_t + savg_out
        mlp_out = self.mlp(self.ln2(x_t))
        if getattr(self, "ls2", None) is not None:
            mlp_out = mlp_out * self.ls2
        x_t = x_t + mlp_out
        return (x_t, next_st, v_cur_t) if return_v else (x_t, next_st)


class IMFMultiHeadLM(nn.Module):
    def __init__(self, vocab_size: int, d_model: int = 128, num_heads: int = 4, n_layers: int = 3,
                 preset: str = "decayotton_orthoplex", per_token_gamma: bool = False, erase: bool = False,
                 grad_ckpt: bool = False, mor_recursions: int = 1, cross_layer_kv: bool = False,
                 causal_conv: bool = False, swiglu: bool = False, rmsnorm: bool = False,
                 qk_norm: bool = False, conv_kernel_size: int = 4, layerscale_init: float = 0.0,
                 recursion_embed: bool = False, tie_embeddings: bool = True, rope: bool = False,
                 mtp_steps: int = 1, out_gate: bool = False, v_residual: bool = False,
                 wy_chunked: bool = False, decoupled_write: bool = False,
                 cayley_heads: int = 0, cayley_d_head: int = 8, cayley_every: int = 1,
                 local_attn_window: int = 0, local_attn_heads: int = 0, local_attn_every: int = 1):
        super().__init__()
        self.grad_ckpt = grad_ckpt
        self.mor_recursions = max(1, mor_recursions)
        self.cross_layer_kv = cross_layer_kv
        self.cayley_every = max(1, cayley_every)
        self.local_attn_window = local_attn_window
        self.local_attn_heads = local_attn_heads
        self.local_attn_every = max(1, local_attn_every)
        self.tok_embed = nn.Embedding(vocab_size, d_model)
        nn.init.normal_(self.tok_embed.weight, mean=0.0, std=1.0 / math.sqrt(d_model))
        self.rec_embed = nn.Embedding(self.mor_recursions, d_model) if (recursion_embed and self.mor_recursions > 1) else None
        if self.rec_embed is not None:
            nn.init.normal_(self.rec_embed.weight, mean=0.0, std=0.02)
        self.blocks = nn.ModuleList([
            IMFMultiHeadDecoderBlock(
                d_model, num_heads, preset=preset, per_token_gamma=per_token_gamma, erase=erase,
                causal_conv=causal_conv, swiglu=swiglu, rmsnorm=rmsnorm,
                qk_norm=qk_norm, conv_kernel_size=conv_kernel_size, layerscale_init=layerscale_init, rope=rope, out_gate=out_gate,
                wy_chunked=wy_chunked, decoupled_write=decoupled_write,
                cayley_heads=(cayley_heads if ((layer_idx + 1) % self.cayley_every == 0) else 0),
                cayley_d_head=cayley_d_head,
                local_attn_window=(local_attn_window if ((layer_idx + 1) % self.local_attn_every == 0) else 0),
                local_attn_heads=local_attn_heads,
            )
            for layer_idx in range(n_layers)
        ])
        self.mor_routers = nn.ModuleList([nn.Linear(d_model, 1) for _ in range(self.mor_recursions - 1)]) if self.mor_recursions > 1 else None
        if self.mor_routers is not None:
            for rtr in self.mor_routers:
                nn.init.normal_(rtr.weight, mean=0.0, std=0.02)
                nn.init.zeros_(rtr.bias)
        self.cross_kv_mix = nn.Parameter(torch.zeros(max(0, n_layers - 1))) if cross_layer_kv and n_layers > 1 else None
        self.last_gate_means: list[float] = []
        self.last_gate_loss: torch.Tensor | None = None
        self.last_early_exits: int = 0
        self.ln_f = AutocastRMSNorm(d_model) if rmsnorm else nn.LayerNorm(d_model)
        self.head = nn.Linear(d_model, vocab_size, bias=False)
        if tie_embeddings:
            self.head.weight = self.tok_embed.weight
        else:
            nn.init.normal_(self.head.weight, mean=0.0, std=1.0 / math.sqrt(d_model))
        self.mtp_steps = max(1, mtp_steps)
        self.mtp_projs = nn.ModuleList([nn.Linear(d_model, d_model, bias=False) for _ in range(self.mtp_steps - 1)]) if self.mtp_steps > 1 else None
        self.v_res_alpha = nn.Parameter(torch.zeros(max(0, n_layers - 1))) if (v_residual and n_layers > 1) else None

    def enable_compiled_blocks(self):
        """Compiles shared decoder blocks once without mutating state_dict keys or unrolling MoR loops."""
        if hasattr(torch, "compile"):
            object.__setattr__(self, "_compiled_blocks", [torch.compile(b) for b in self.blocks])

    def forward(self, idx: torch.Tensor, return_hidden: bool = False, mor_exit_thresh: float = 0.0, cram_halt_eps: float = 0.0):
        x = self.tok_embed(idx)
        gate_means = []
        gate_losses = []
        compiled_blocks = getattr(self, "_compiled_blocks", None)
        exec_blocks = compiled_blocks if compiled_blocks is not None else self.blocks
        for r in range(self.mor_recursions):
            active_idx = None
            gate_pre = None
            logit_pre = None
            if r > 0 and self.mor_routers is not None and mor_exit_thresh > 0.0 and not torch.compiler.is_compiling():
                logit_pre = self.mor_routers[r - 1](x)
                gate_pre = torch.sigmoid(logit_pre)
                row_active = gate_pre.mean(dim=(1, 2)) >= mor_exit_thresh
                if not bool(row_active.any()):
                    self.last_early_exits += 1
                    if not torch.compiler.is_compiling():
                        gate_means.append(float(gate_pre.mean().item()))
                    break
                if compiled_blocks is None and not bool(row_active.all()):
                    active_idx = row_active.nonzero(as_tuple=False).squeeze(-1)
            h = x if active_idx is None else x.index_select(0, active_idx)
            if getattr(self, "rec_embed", None) is not None:
                h = h + self.rec_embed.weight[r]
            prev_h = None
            v0 = None
            use_vres = getattr(self, "v_res_alpha", None) is not None
            for i, block in enumerate(exec_blocks):
                if prev_h is not None and self.cross_kv_mix is not None:
                    h = h + torch.tanh(self.cross_kv_mix[i - 1]) * prev_h
                prev_h = h
                need_v0 = use_vres and i == 0
                v_alpha = self.v_res_alpha[i - 1] if (use_vres and i > 0) else None
                v_in = v0 if (use_vres and i > 0) else None
                if self.grad_ckpt and self.training:
                    out_blk = torch.utils.checkpoint.checkpoint(
                        self.blocks[i], h, v_in, v_alpha, need_v0, use_reentrant=False
                    )
                else:
                    out_blk = block(h, v0=v_in, v_res_alpha=v_alpha, return_v=need_v0)
                if need_v0:
                    h, v0 = out_blk
                else:
                    h = out_blk
            if r == 0 or self.mor_routers is None:
                x = h
            else:
                router_logit = logit_pre if logit_pre is not None else self.mor_routers[r - 1](x)
                gate = gate_pre if gate_pre is not None else torch.sigmoid(router_logit)
                if not torch.compiler.is_compiling():
                    gate_means.append(float(gate.mean().item()))
                gate_losses.append(F.softplus(router_logit).mean())
                if mor_exit_thresh > 0.0:
                    gate = gate * (gate >= mor_exit_thresh).to(gate.dtype)
                if active_idx is not None:
                    gate_act = gate.index_select(0, active_idx)
                    x_act = x.index_select(0, active_idx)
                    x_next = x.clone()
                    x_next.index_copy_(0, active_idx, x_act + gate_act * (h - x_act))
                else:
                    x_next = x + gate * (h - x)
                if cram_halt_eps > 0.0 and not torch.compiler.is_compiling():
                    from imf.holographic_entanglement_pipeline import cram_energy_halt
                    halted, _ = cram_energy_halt(x, x_next, eps=cram_halt_eps)
                    if bool(halted.all()):
                        x = x_next
                        self.last_early_exits += 1
                        break
                x = x_next
        self.last_gate_means = gate_means
        self.last_gate_loss = torch.stack(gate_losses).mean() if gate_losses else None
        h_out = self.ln_f(x)
        logits = self.head(h_out)
        return (logits, h_out) if return_hidden else logits

    def init_streaming_states(self, batch_size: int, device: torch.device, state_quant: str = "none"):
        def _blk_st(b):
            st = b.savg.init_state(batch_size, device, state_quant=state_quant)
            dt = st.dtype if hasattr(st, "dtype") else st[0].dtype
            has_conv = getattr(b, "conv", None) is not None
            has_cayley = getattr(b, "cayley", None) is not None
            has_local = getattr(b, "local_attn", None) is not None
            if not (has_conv or has_cayley or has_local):
                return st
            parts = [st]
            if has_conv:
                parts.append(torch.zeros(batch_size, b.conv.in_channels, b.conv_kernel_size, device=device, dtype=dt))
            if has_cayley:
                parts.append(b.cayley.init_state(batch_size, device, dtype=dt, state_quant=state_quant))
            if has_local:
                parts.append(b.local_attn.init_state(batch_size, device, dtype=dt))
            return tuple(parts)
        return [[_blk_st(b) for b in self.blocks] for _ in range(self.mor_recursions)]

    def generate_step(self, token_t: torch.Tensor, states, int8_state: bool = False, mor_exit_thresh: float = 0.0, state_quant: str = "none"):
        x = self.tok_embed(token_t)
        next_states = []
        use_vres = getattr(self, "v_res_alpha", None) is not None
        for r in range(self.mor_recursions):
            if r > 0 and self.mor_routers is not None and mor_exit_thresh > 0.0 and x.shape[0] == 1 and not torch.compiler.is_compiling():
                gate = torch.sigmoid(self.mor_routers[r - 1](x))
                if gate.item() < mor_exit_thresh:
                    self.last_early_exits += 1
                    next_states.extend(states[r:])
                    break
            else:
                gate = torch.sigmoid(self.mor_routers[r - 1](x)) if (r > 0 and self.mor_routers is not None) else None
            h = x
            if getattr(self, "rec_embed", None) is not None:
                h = h + self.rec_embed.weight[r]
            prev_h = None
            v0_t = None
            r_states = []
            for i, block in enumerate(self.blocks):
                if prev_h is not None and self.cross_kv_mix is not None:
                    h = h + torch.tanh(self.cross_kv_mix[i - 1]) * prev_h
                prev_h = h
                if use_vres and i == 0:
                    h, next_st, v0_t = block.step(h, states[r][i], int8_state=int8_state, return_v=True, state_quant=state_quant)
                else:
                    v_alpha = self.v_res_alpha[i - 1] if (use_vres and i > 0) else None
                    v_in = v0_t if (use_vres and i > 0) else None
                    h, next_st = block.step(h, states[r][i], int8_state=int8_state, v0_t=v_in, v_res_alpha=v_alpha, state_quant=state_quant)
                r_states.append(next_st)
            next_states.append(r_states)
            x = h if gate is None else (x + gate * (h - x))
        return self.head(self.ln_f(x)), next_states


def load_dataset(
    use_bpe: bool = False,
    target_vocab_size: int = 500,
    data_path: str = "",
    bpe_train_chars: int = 500_000,
    max_corpus_chars: int = 0,
    bpe_type: str = "auto",
):
    resolved_path = Path(data_path) if data_path else (Path(__file__).resolve().parents[2] / "data" / "frontier_corpus" / "frontier_technical_corpus.txt")
    if not resolved_path.exists():
        raise FileNotFoundError(f"Missing {resolved_path}")
    text = resolved_path.read_text(encoding="utf-8")
    if max_corpus_chars > 0:
        text = text[:max_corpus_chars]
    if use_bpe:
        import hashlib
        eff_bpe_type = ("code" if target_vocab_size >= 400 else "word") if bpe_type == "auto" else bpe_type
        tok_cls = None
        if eff_bpe_type == "code":
            from imf.code_bpe_tokenizer import CodeBPETokenizer as tok_cls
        else:
            from imf.bpe_tokenizer import BPETokenizer as tok_cls

        st = resolved_path.stat()
        path_hash = hashlib.sha1(str(resolved_path.resolve()).encode("utf-8")).hexdigest()[:8]
        cache_dir = Path(__file__).resolve().parents[2] / "data" / "bpe_cache"
        cache_dir.mkdir(parents=True, exist_ok=True)
        bpe_key = f"{resolved_path.stem}_{path_hash}_{eff_bpe_type}_v{target_vocab_size}_c{bpe_train_chars}_m{max_corpus_chars}"
        bpe_path = cache_dir / f"{bpe_key}.json"
        tok_tensor_path = cache_dir / f"{bpe_key}_s{st.st_size}_t{st.st_mtime_ns}.pt"

        tokenizer = None
        if bpe_path.exists():
            loaded_tok = tok_cls.load(bpe_path)
            # Accept cached tokenizer only if it reached target_vocab_size or exhausted corpus merges at <= target_vocab_size
            if loaded_tok.vocab_size == target_vocab_size:
                tokenizer = loaded_tok
        if tokenizer is None:
            tokenizer = tok_cls()
            bpe_sample = text[:bpe_train_chars] if bpe_train_chars > 0 else text
            tokenizer.train(bpe_sample, target_vocab_size=target_vocab_size)
            tokenizer.save(bpe_path)
            if tok_tensor_path.exists():
                tok_tensor_path.unlink()
        tokenizer._tokenizer_type = eff_bpe_type

        if max_corpus_chars == 0 and tok_tensor_path.exists():
            encoded = torch.load(tok_tensor_path, map_location="cpu", weights_only=True)
        else:
            encoded = torch.tensor(tokenizer.encode(text), dtype=torch.long)
            if max_corpus_chars == 0 and len(text) >= 100_000:
                torch.save(encoded, tok_tensor_path)
    else:
        tokenizer = CharTokenizer(text)
        tokenizer._tokenizer_type = "char"
        encoded = torch.tensor(tokenizer.encode(text), dtype=torch.long)
    n = int(0.9 * len(encoded))
    train_data = encoded[:n]
    val_data = encoded[n:]
    return tokenizer, train_data, val_data


def get_batch(data: torch.Tensor, batch_size: int, seq_len: int, device: torch.device):
    idx = torch.randint(0, len(data) - seq_len - 1, (batch_size,))
    x = torch.stack([data[i:i + seq_len] for i in idx]).to(device)
    y = torch.stack([data[i + 1:i + seq_len + 1] for i in idx]).to(device)
    return x, y


def evaluate_perplexity(model, data, seq_len, device, eval_batches=20):
    model.eval()
    losses = []
    with torch.no_grad():
        for _ in range(eval_batches):
            x, y = get_batch(data, batch_size=8, seq_len=seq_len, device=device)
            logits = model(x)
            loss = F.cross_entropy(logits.view(-1, logits.size(-1)), y.view(-1))
            losses.append(loss.item())
    avg_loss = sum(losses) / len(losses)
    ppl = math.exp(min(avg_loss, 20.0))
    return avg_loss, ppl


def run_benchmark(
    use_bpe: bool = False,
    bpe_vocab_size: int = 500,
    train_steps: int = 150,
    save_checkpoint: str = "",
    per_token_gamma: bool = True,
    erase: bool = False,
    data_path: str = "",
    d_model: int = 128,
    num_heads: int = 4,
    n_layers: int = 3,
    bpe_train_chars: int = 500_000,
    max_corpus_chars: int = 0,
    use_bf16: bool = False,
    save_json: str = "",
    grad_ckpt: bool = False,
    seed: int = 42,
    mor_recursions: int = 1,
    cross_layer_kv: bool = False,
    mor_gate_reg: float = 0.0,
    lr: float = 1e-3,
    warmup_steps: int = 0,
    spectral_monitor: bool = False,
    causal_conv: bool = False,
    swiglu: bool = False,
    rmsnorm: bool = False,
    qk_norm: bool = False,
    recursion_embed: bool = False,
    tie_embeddings: bool = True,
    layerscale_init: float = 0.0,
    conv_kernel_size: int = 4,
    min_lr_ratio: float = 0.1,
    grad_accum: int = 1,
    seq_len: int = 128,
    mor_exit_thresh: float = 0.0,
    use_compile: bool = False,
    save_safetensors: str = "",
    quantize_export: str = "none",
    cram_halt_eps: float = 0.0,
    optimizer: str = "adamw",
    rope: bool = False,
    mtp_steps: int = 1,
    out_gate: bool = False,
    v_residual: bool = False,
    bpe_type: str = "auto",
    wy_chunked: bool = False,
    decoupled_write: bool = False,
    eval_lengths: str = "",
    cayley_heads: int = 0,
    cayley_d_head: int = 8,
    cayley_every: int = 1,
    local_attn_window: int = 0,
    local_attn_heads: int = 0,
    local_attn_every: int = 1,
    skip_baseline: bool = False,
    save_every: int = 1000,
    resume: bool = False,
    batch_size: int = 16,
):
    torch.manual_seed(seed)
    device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
    print("=" * 85)
    tok_type = f"BPE Subword (target vocab: {bpe_vocab_size})" if use_bpe else "Character"
    print(f"PRETRAINING COMPARISON: Standard Transformer vs IMF Multi-Head SAVG ({tok_type}) on {device}")
    print("=" * 85)
    if d_model // num_heads > 32 and not wy_chunked:
        print(f"[!] Perf note: d_head={d_model // num_heads} (>32); use --wy_chunked for 5x faster Tensor-Core WY scan or --num_heads {max(4, d_model // 32)}.")

    tokenizer, train_data, val_data = load_dataset(
        use_bpe=use_bpe, target_vocab_size=bpe_vocab_size, data_path=data_path,
        bpe_train_chars=bpe_train_chars, max_corpus_chars=max_corpus_chars, bpe_type=bpe_type,
    )
    corpus_name = Path(data_path).name if data_path else "frontier_technical_corpus.txt"
    print(f"[*] Dataset: {corpus_name} (Train: {len(train_data):,} tokens, Val: {len(val_data):,} tokens)")
    print(f"[*] Vocabulary: {tokenizer.vocab_size} unique tokens")

    seq_len = max(16, seq_len)
    batch_size = max(1, batch_size)
    grad_accum = max(1, grad_accum)

    imf_name = "IMF Multi-Head SAVG (Polytope 10D)"
    if per_token_gamma:
        imf_name += " +per-token-gamma" + (" +erase" if erase else "")
    models = {}
    if not skip_baseline:
        models["Standard Causal Transformer (SDPA)"] = BaselineTransformerLM(
            vocab_size=tokenizer.vocab_size, d_model=d_model, num_heads=num_heads, n_layers=n_layers
        ).to(device)
    models[imf_name] = IMFMultiHeadLM(
        vocab_size=tokenizer.vocab_size, d_model=d_model, num_heads=num_heads, n_layers=n_layers,
        preset="decayotton_orthoplex", per_token_gamma=per_token_gamma, erase=erase, grad_ckpt=grad_ckpt,
        mor_recursions=mor_recursions, cross_layer_kv=cross_layer_kv,
        causal_conv=causal_conv, swiglu=swiglu, rmsnorm=rmsnorm,
        qk_norm=qk_norm, conv_kernel_size=conv_kernel_size, layerscale_init=layerscale_init,
        recursion_embed=recursion_embed, tie_embeddings=tie_embeddings, rope=rope, mtp_steps=mtp_steps, out_gate=out_gate, v_residual=v_residual,
        wy_chunked=wy_chunked, decoupled_write=decoupled_write,
        cayley_heads=cayley_heads, cayley_d_head=cayley_d_head, cayley_every=cayley_every,
        local_attn_window=local_attn_window, local_attn_heads=local_attn_heads, local_attn_every=local_attn_every,
    ).to(device)

    results = {}

    for name, raw_model in models.items():
        if use_compile and hasattr(torch, "compile"):
            if isinstance(raw_model, IMFMultiHeadLM):
                raw_model.enable_compiled_blocks()
                exec_model = raw_model
            else:
                exec_model = torch.compile(raw_model)
        else:
            exec_model = raw_model
        params = sum(p.numel() for p in raw_model.parameters())
        print(f"\n[*] Training {name} ({params:,} parameters)...")
        opt = torch.optim.AdamW(raw_model.parameters(), lr=lr, weight_decay=0.01)
        if optimizer == "muon":
            # Muon-style orthogonalized momentum for 2D hidden weights, AdamW for others
            muon_params = [p for n, p in raw_model.named_parameters() if p.requires_grad and p.ndim == 2 and "embed" not in n and "head" not in n]
            other_params = [p for n, p in raw_model.named_parameters() if p.requires_grad and not (p.ndim == 2 and "embed" not in n and "head" not in n)]
            opt = torch.optim.AdamW([
                {"params": muon_params, "lr": lr * 1.5, "weight_decay": 0.01},
                {"params": other_params, "lr": lr, "weight_decay": 0.01},
            ])
        spec_mon = None
        if spectral_monitor and isinstance(raw_model, IMFMultiHeadLM):
            from imf.spectral_diagnostics import SpectralMonitor
            spec_mon = SpectralMonitor(dim=d_model)

        start_step = 1
        if resume and save_checkpoint and "IMF" in name and Path(save_checkpoint).exists():
            prev_ck = torch.load(save_checkpoint, map_location=device, weights_only=False)
            raw_model.load_state_dict(prev_ck["model_state"])
            if "optimizer_state" in prev_ck:
                opt.load_state_dict(prev_ck["optimizer_state"])
            start_step = int(prev_ck.get("completed_step", 0)) + 1
            print(f"  [↻] Resumed {save_checkpoint} at step {start_step}/{train_steps}", flush=True)

        raw_model.train()
        t0 = time.perf_counter()
        t_steady0 = t0
        step_losses = [0.0]

        for step in range(start_step, train_steps + 1):
            if warmup_steps > 0 or lr != 2e-3:
                if step <= warmup_steps:
                    cur_lr = lr * step / max(1, warmup_steps)
                else:
                    prog = (step - warmup_steps) / max(1, train_steps - warmup_steps)
                    cur_lr = lr * (min_lr_ratio + (1.0 - min_lr_ratio) * 0.5 * (1.0 + math.cos(math.pi * prog)))
                for pg in opt.param_groups:
                    pg["lr"] = cur_lr
            opt.zero_grad()
            total_loss_val = 0.0
            for _ in range(grad_accum):
                x, y = get_batch(train_data, batch_size=batch_size, seq_len=seq_len, device=device)
                with torch.amp.autocast("cuda", dtype=torch.bfloat16, enabled=(use_bf16 and device.type == "cuda")):
                    logits, h_out = exec_model(x, return_hidden=True, mor_exit_thresh=mor_exit_thresh, cram_halt_eps=cram_halt_eps) if isinstance(raw_model, IMFMultiHeadLM) else (exec_model(x), None)
                    loss = F.cross_entropy(logits.view(-1, tokenizer.vocab_size), y.view(-1))
                    if isinstance(raw_model, IMFMultiHeadLM) and raw_model.mtp_projs is not None and h_out is not None:
                        mtp_loss = 0.0
                        for k_idx, proj in enumerate(raw_model.mtp_projs):
                            shift = k_idx + 1
                            if x.size(1) > shift:
                                mtp_logits = raw_model.head(proj(h_out[:, :-shift, :]))
                                mtp_loss = mtp_loss + F.cross_entropy(
                                    mtp_logits.reshape(-1, tokenizer.vocab_size),
                                    y[:, shift:].reshape(-1),
                                )
                        loss = loss + (0.2 / len(raw_model.mtp_projs)) * mtp_loss
                    if mor_gate_reg > 0.0 and isinstance(raw_model, IMFMultiHeadLM) and raw_model.last_gate_loss is not None:
                        loss = loss + mor_gate_reg * raw_model.last_gate_loss
                (loss / grad_accum).backward()
                total_loss_val += float(loss.item()) / grad_accum
            torch.nn.utils.clip_grad_norm_(raw_model.parameters(), 1.0)
            if optimizer == "muon":
                with torch.no_grad():
                    for p in opt.param_groups[0]["params"]:
                        if p.grad is not None and p.grad.ndim == 2:
                            g = p.grad.float()
                            g = g / (g.norm() + 1e-7)
                            for _ in range(5):
                                a = g @ g.T if g.size(0) <= g.size(1) else g.T @ g
                                g = 1.5 * g - 0.5 * (a @ g if g.size(0) <= g.size(1) else g @ a)
                            p.grad.copy_(g.to(p.grad.dtype))
            opt.step()
            step_losses.append(total_loss_val)
            if step == 1 and train_steps > 1:
                if device.type == "cuda":
                    torch.cuda.synchronize()
                t_steady0 = time.perf_counter()

            if step % 50 == 0 or step == 1:
                print(f"  Step {step:3d}/{train_steps} | Train Loss: {loss.item():.4f}")
            if isinstance(raw_model, IMFMultiHeadLM) and step % 1000 == 0:
                from imf.spectral_diagnostics import pca_scalar_metrics
                with torch.no_grad():
                    _, h_tmp = raw_model(x, return_hidden=True)
                h_flat = h_tmp.reshape(-1, h_tmp.size(-1)).float()
                if spec_mon is not None:
                    spec_mon.update(h_flat)
                pm = pca_scalar_metrics(h_flat, prefix="pca_")
                er = pm.get("pca_effective_rank", 0.0)
                warn = " [WARN: low eff_rank]" if er < 4.0 else ""
                print(f"    [PCA step {step}] eff_rank={er:.2f} | top1={pm.get('pca_top1_ratio', 0):.3f}{warn}")
            if save_checkpoint and "IMF" in name and save_every > 0 and (step % save_every == 0) and step < train_steps:
                ckpt_mid = Path(save_checkpoint)
                ckpt_mid.parent.mkdir(parents=True, exist_ok=True)
                tmp_mid = ckpt_mid.with_suffix(".pt.tmp")
                tok_meta_mid = {
                    "tokenizer_type": getattr(tokenizer, "_tokenizer_type", "bpe" if use_bpe else "char"),
                    "vocab": tokenizer.vocab if hasattr(tokenizer, "vocab") else getattr(tokenizer, "char2idx", None),
                    "merges": tokenizer.merges if hasattr(tokenizer, "merges") else None,
                    "chars": "".join(tokenizer.chars) if hasattr(tokenizer, "chars") else None,
                }
                torch.save({
                    "model_state": raw_model.state_dict(),
                    "optimizer_state": opt.state_dict(),
                    "completed_step": step,
                    "vocab_size": tokenizer.vocab_size,
                    "bpe_vocab_size": bpe_vocab_size if use_bpe else 0,
                    "d_model": d_model,
                    "num_heads": num_heads,
                    "n_layers": n_layers,
                    "preset": "decayotton_orthoplex",
                    "per_token_gamma": per_token_gamma,
                    "erase": erase,
                    "mor_recursions": mor_recursions,
                    "cross_layer_kv": cross_layer_kv,
                    "causal_conv": causal_conv,
                    "conv_kernel_size": conv_kernel_size,
                    "swiglu": swiglu,
                    "rmsnorm": rmsnorm,
                    "qk_norm": qk_norm,
                    "recursion_embed": recursion_embed,
                    "layerscale_init": layerscale_init,
                    "tie_embeddings": tie_embeddings,
                    "rope": rope,
                    "mtp_steps": mtp_steps,
                    "out_gate": out_gate,
                    "v_residual": v_residual,
                    "wy_chunked": wy_chunked,
                    "decoupled_write": decoupled_write,
                    "cayley_heads": cayley_heads,
                    "cayley_d_head": cayley_d_head,
                    "cayley_every": cayley_every,
                    "local_attn_window": local_attn_window,
                    "local_attn_heads": local_attn_heads,
                    "local_attn_every": local_attn_every,
                    "train_loss": float(total_loss_val),
                    "tokenizer_meta": tok_meta_mid,
                }, tmp_mid)
                tmp_mid.replace(ckpt_mid)

        if device.type == "cuda":
            torch.cuda.synchronize()
        t_end = time.perf_counter()
        train_time = (t_end - t0) * 1000
        ms_per_step = train_time / train_steps
        steady_ms_per_step = ((t_end - t_steady0) * 1000 / (train_steps - 1)) if train_steps > 1 else ms_per_step

        # Validation Perplexity
        val_loss, val_ppl = evaluate_perplexity(raw_model, val_data, seq_len=seq_len, device=device)
        print(f"  [+] Val Loss: {val_loss:.4f} | Val Perplexity: {val_ppl:.2f} | Time: {train_time:.1f} ms ({ms_per_step:.2f} ms/step; steady {steady_ms_per_step:.2f} ms/step)")

        extra_metrics = {}
        if eval_lengths:
            extrap = {}
            for raw_L in eval_lengths.split(","):
                raw_L = raw_L.strip()
                if not raw_L:
                    continue
                L_eval = int(raw_L)
                if L_eval < len(val_data) - 2 and (not isinstance(raw_model, BaselineTransformerLM) or L_eval <= raw_model.pos_embed.size(1)):
                    vl_L, vp_L = evaluate_perplexity(raw_model, val_data, seq_len=L_eval, device=device, eval_batches=12)
                    extrap[f"ppl_{L_eval}"] = float(vp_L)
                    extrap[f"loss_{L_eval}"] = float(vl_L)
            if extrap:
                extra_metrics["length_extrapolation"] = extrap
                print(f"  [+] Length Extrapolation: " + " | ".join(f"{k}={v:.2f}" for k, v in extrap.items() if k.startswith("ppl_")))
        if isinstance(raw_model, IMFMultiHeadLM):
            from imf.spectral_diagnostics import pca_scalar_metrics
            raw_model.eval()
            with torch.no_grad():
                vx, _ = get_batch(val_data, batch_size=min(16, batch_size), seq_len=seq_len, device=device)
                _, h_val = raw_model(vx, return_hidden=True)
            h_val_flat = h_val.reshape(-1, h_val.size(-1)).float()
            pca_m = pca_scalar_metrics(h_val_flat, prefix="pca_")
            extra_metrics.update(pca_m)
            extra_metrics["spectral_collapsed"] = bool(pca_m.get("pca_effective_rank", 0.0) < 4.0)
            extra_metrics["mor_early_exits"] = int(raw_model.last_early_exits)
            if spec_mon is not None:
                spec_mon.update(h_val_flat)
                extra_metrics["spectral_monitor"] = spec_mon.report()
            if raw_model.last_gate_means:
                extra_metrics["mor_gate_means"] = raw_model.last_gate_means
            if raw_model.cross_kv_mix is not None:
                extra_metrics["cross_kv_mix"] = [round(float(torch.tanh(w).item()), 4) for w in raw_model.cross_kv_mix]
            print(f"  [+] PCA: eff_rank={pca_m.get('pca_effective_rank', 0):.2f} | erank_ratio={pca_m.get('pca_erank_ratio', 0):.3f} | top1={pca_m.get('pca_top1_ratio', 0):.3f}" +
                  (f" | MoR gates={[round(g, 3) for g in raw_model.last_gate_means]}" if raw_model.last_gate_means else ""))

        results[name] = {
            "params": params,
            "final_train_loss": step_losses[-1],
            "val_loss": val_loss,
            "val_ppl": val_ppl,
            "ms_per_step": ms_per_step,
            "steady_ms_per_step": steady_ms_per_step,
            **extra_metrics,
        }

        if save_checkpoint and "IMF" in name:
            ckpt_path = Path(save_checkpoint)
            ckpt_path.parent.mkdir(parents=True, exist_ok=True)
            tok_meta = {
                "tokenizer_type": getattr(tokenizer, "_tokenizer_type", "bpe" if use_bpe else "char"),
                "vocab": tokenizer.vocab if hasattr(tokenizer, "vocab") else getattr(tokenizer, "char2idx", None),
                "merges": tokenizer.merges if hasattr(tokenizer, "merges") else None,
                "chars": "".join(tokenizer.chars) if hasattr(tokenizer, "chars") else None,
            }
            torch.save({
                "model_state": raw_model.state_dict(),
                "vocab_size": tokenizer.vocab_size,
                "bpe_vocab_size": bpe_vocab_size if use_bpe else 0,
                "d_model": d_model,
                "num_heads": num_heads,
                "n_layers": n_layers,
                "preset": "decayotton_orthoplex",
                "per_token_gamma": per_token_gamma,
                "erase": erase,
                "mor_recursions": mor_recursions,
                "cross_layer_kv": cross_layer_kv,
                "causal_conv": causal_conv,
                "conv_kernel_size": conv_kernel_size,
                "swiglu": swiglu,
                "rmsnorm": rmsnorm,
                "qk_norm": qk_norm,
                "recursion_embed": recursion_embed,
                "layerscale_init": layerscale_init,
                "tie_embeddings": tie_embeddings,
                "rope": rope,
                "mtp_steps": mtp_steps,
                "out_gate": out_gate,
                "v_residual": v_residual,
                "wy_chunked": wy_chunked,
                "decoupled_write": decoupled_write,
                "cayley_heads": cayley_heads,
                "cayley_d_head": cayley_d_head,
                "cayley_every": cayley_every,
                "local_attn_window": local_attn_window,
                "local_attn_heads": local_attn_heads,
                "local_attn_every": local_attn_every,
                "val_ppl": float(val_ppl),
                "train_loss": float(loss.item()),
                "pca_effective_rank": float(extra_metrics.get("pca_effective_rank", 0.0)),
                "mor_gate_means": extra_metrics.get("mor_gate_means", []),
                "tokenizer_meta": tok_meta,
            }, ckpt_path)
            print(f"  [+] Saved trained checkpoint to {ckpt_path}")
            if save_safetensors:
                from safetensors.torch import save_file
                st_path = Path(save_safetensors)
                st_path.parent.mkdir(parents=True, exist_ok=True)
                sd = {}
                for k, v in raw_model.state_dict().items():
                    t = v.detach().cpu().contiguous()
                    is_vocab_param = ("tok_embed" in k) or (k == "head.weight")
                    if (quantize_export == "int8" or (quantize_export == "int4" and is_vocab_param)) and t.is_floating_point() and t.ndim >= 2:
                        scale = (t.abs().max() / 127.0).clamp(min=1e-8)
                        sd[k] = (t / scale).round().clamp(-127, 127).to(torch.int8)
                        sd[f"{k}.__scale__"] = scale.to(torch.float32)
                    elif quantize_export == "int4" and t.is_floating_point() and t.ndim >= 2:
                        gs = 32
                        flat = t.reshape(-1)
                        pad = (-flat.numel()) % gs
                        if pad > 0:
                            flat = torch.cat([flat, torch.zeros(pad, dtype=flat.dtype)])
                        groups = flat.view(-1, gs)
                        scale = (groups.abs().max(dim=1, keepdim=True).values / 7.0).clamp(min=1e-8)
                        q = (groups / scale).round().clamp(-7, 7).to(torch.int8) + 8
                        q_flat = q.reshape(-1)
                        packed = (q_flat[0::2].to(torch.uint8) << 4) | (q_flat[1::2].to(torch.uint8) & 0x0F)
                        sd[k] = packed
                        sd[f"{k}.__scale__"] = scale.squeeze(1).to(torch.float32)
                        sd[f"{k}.__shape__"] = torch.tensor(list(t.shape), dtype=torch.int64)
                        sd[f"{k}.__group_size__"] = torch.tensor([gs], dtype=torch.int64)
                    else:
                        sd[k] = t
                save_file(sd, str(st_path))
                print(f"  [+] Saved safetensors weights to {st_path}")

    # Summary Table
    print("\n" + "=" * 95)
    print("PRETRAINING BENCHMARK SUMMARY (150 steps on 1.1M token corpus)")
    print("=" * 95)
    if save_json:
        import json
        out_p = Path(save_json)
        out_p.parent.mkdir(parents=True, exist_ok=True)
        out_p.write_text(json.dumps(results, indent=2, default=lambda o: o.tolist() if hasattr(o, "tolist") else str(o)))
        print(f"  [+] Saved benchmark summary JSON to {out_p}")
    print(f"{'Model Architecture':40s} | {'Params':10s} | {'Train Loss':10s} | {'Val Loss':10s} | {'Val PPL':10s} | {'Step Time':10s}")
    print("-" * 95)
    for name, r in results.items():
        print(f"{name:40s} | {r['params']:10,d} | {r['final_train_loss']:10.4f} | {r['val_loss']:10.4f} | {r['val_ppl']:10.2f} | {r['ms_per_step']:7.2f} ms")
    print("=" * 95)
    if save_json:
        import json
        out_p = Path(save_json)
        out_p.parent.mkdir(parents=True, exist_ok=True)
        out_p.write_text(json.dumps(results, indent=2, default=lambda o: o.tolist() if hasattr(o, "tolist") else str(o)))
        print(f"  [+] Saved benchmark summary JSON to {out_p}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Pretraining benchmark comparing Transformer vs IMF Multi-Head SAVG")
    parser.add_argument("--use_bpe", action="store_true", help="Use subword BPE tokenizer instead of characters")
    parser.add_argument("--bpe_vocab_size", type=int, default=500, help="Target vocabulary size for BPE")
    parser.add_argument("--train_steps", type=int, default=150, help="Number of training steps")
    parser.add_argument("--save_checkpoint", type=str, default="", help="Optional path to save IMF model checkpoint")
    parser.add_argument("--per_token_gamma", action=argparse.BooleanOptionalAction, default=True,
                        help="Input-dependent SAVG decays (default ON). Use --no-per_token_gamma for the original constant "
                             "0.999/0.990 decays, e.g. to reproduce or resume older checkpoints.")
    parser.add_argument("--erase", action="store_true",
                        help="Also enable the delta-rule erase (requires per_token_gamma; experimental)")
    parser.add_argument("--data", type=str, default="", help="Optional path to training text corpus")
    parser.add_argument("--d_model", type=int, default=128, help="Model hidden dimension")
    parser.add_argument("--num_heads", type=int, default=0, help="Number of heads (0 = auto max(4, d_model // 32) for d_head <= 32)")
    parser.add_argument("--n_layers", type=int, default=3, help="Number of decoder layers")
    parser.add_argument("--bpe_train_chars", type=int, default=500_000, help="Max chars used to train BPE tokenizer")
    parser.add_argument("--max_corpus_chars", type=int, default=0, help="Optional cap on corpus characters (0 = full corpus)")
    parser.add_argument("--bf16", action="store_true", help="Enable bfloat16 autocast on CUDA")
    parser.add_argument("--save_json", type=str, default="", help="Optional path to save benchmark summary JSON")
    parser.add_argument("--grad_ckpt", action="store_true", help="Enable activation checkpointing in IMFMultiHeadLM")
    parser.add_argument("--seed", type=int, default=42, help="Random seed")
    parser.add_argument("--mor_recursions", type=int, default=1, help="Mixture-of-Recursions shared-block depth (>1 enables token-level router)")
    parser.add_argument("--cross_layer_kv", action="store_true", help="Enable WhiteMatter-style cross-layer residual mixing")
    parser.add_argument("--mor_gate_reg", type=float, default=0.0, help="Optional L1 sparsity weight on MoR router gates")
    parser.add_argument("--lr", type=float, default=1e-3, help="Peak learning rate")
    parser.add_argument("--warmup_steps", type=int, default=0, help="Linear warmup steps before cosine decay")
    parser.add_argument("--spectral_monitor", action="store_true", help="Enable running-covariance SpectralMonitor")
    parser.add_argument("--causal_conv", action="store_true", help="Enable causal depthwise Conv1d before SAVG")
    parser.add_argument("--swiglu", action="store_true", help="Use SwiGLU FFN instead of GELU")
    parser.add_argument("--rmsnorm", action="store_true", help="Use RMSNorm instead of LayerNorm")
    parser.add_argument("--qk_norm", action="store_true", help="Apply RMSNorm to Q and K projections in SAVG")
    parser.add_argument("--recursion_embed", action="store_true", help="Add learnable per-recursion-step embedding in MoR")
    parser.add_argument("--tie_embeddings", action=argparse.BooleanOptionalAction, default=True, help="Tie input/output embeddings")
    parser.add_argument("--layerscale_init", type=float, default=0.0, help="LayerScale init (>0 enables per-channel residual scaling)")
    parser.add_argument("--conv_kernel_size", type=int, default=4, help="Kernel size for causal depthwise Conv1d")
    parser.add_argument("--min_lr_ratio", type=float, default=0.1, help="Minimum LR ratio for cosine decay")
    parser.add_argument("--grad_accum", type=int, default=1, help="Gradient accumulation steps")
    parser.add_argument("--seq_len", type=int, default=128, help="Training sequence length")
    parser.add_argument("--mor_exit_thresh", type=float, default=0.0, help="Early-exit gate threshold for MoR forward()")
    parser.add_argument("--compile", action="store_true", help="Enable torch.compile() on models")
    parser.add_argument("--save_safetensors", type=str, default="", help="Optional path to save safetensors weights")
    parser.add_argument("--quantize_export", type=str, default="none", choices=["none", "int8", "int4"], help="Quantization for safetensors export")
    parser.add_argument("--cram_halt_eps", type=float, default=0.0, help="CRAM energy-halting RMS delta threshold (>0 enables adaptive halt)")
    parser.add_argument("--optimizer", type=str, default="adamw", choices=["adamw", "muon"], help="Optimizer choice")
    parser.add_argument("--rope", action="store_true", help="Apply RoPE to Q and U in SAVG")
    parser.add_argument("--mtp_steps", type=int, default=1, help="Multi-Token Prediction heads (>1 adds auxiliary future-token loss)")
    parser.add_argument("--out_gate", action="store_true", help="Add SiLU output gate on SAVG before residual")
    parser.add_argument("--v_residual", action="store_true", help="Enable Value Residual mixing from layer 0")
    parser.add_argument("--bpe_type", type=str, default="auto", choices=["auto", "code", "word"], help="BPE tokenizer variant ('code' preserves exact whitespace/newlines)")
    parser.add_argument("--wy_chunked", action="store_true", help="Use chunkwise parallel WY Tensor-Core SAVG scan")
    parser.add_argument("--decoupled_write", action="store_true", help="Enable GDN-2 decoupled per-head write gate")
    parser.add_argument("--eval_lengths", type=str, default="", help="Comma-separated evaluation sequence lengths (e.g. '512,1024,2048')")
    parser.add_argument("--cayley_heads", type=int, default=0, help="Hybrid InputDependentCayleyLieChannel heads (>0 enables SO(d_h) tracking channel)")
    parser.add_argument("--cayley_d_head", type=int, default=8, help="Head dimension for hybrid CayleyLie channel")
    parser.add_argument("--cayley_every", type=int, default=1, help="Place CayleyLie channel every K decoder layers")
    parser.add_argument("--local_attn_window", type=int, default=0, help="O(W) local sliding-window causal attention window (>0 enables hybrid local attention)")
    parser.add_argument("--local_attn_heads", type=int, default=0, help="Heads for local sliding-window attention (0 = auto)")
    parser.add_argument("--local_attn_every", type=int, default=1, help="Place local sliding-window attention every K decoder layers (e.g. 4 for 3:1 hybrid)")
    parser.add_argument("--skip_baseline", action="store_true", help="Train only IMF model without re-running Standard Causal Transformer SDPA baseline")
    parser.add_argument("--save_every", type=int, default=1000, help="Atomic mid-run checkpoint frequency in steps")
    parser.add_argument("--resume", action="store_true", help="Resume from existing --save_checkpoint if present")
    parser.add_argument("--batch_size", type=int, default=16, help="Micro-batch size per forward pass")
    args = parser.parse_args()
    num_heads = args.num_heads if args.num_heads > 0 else max(4, args.d_model // 32)

    run_benchmark(
        use_bpe=args.use_bpe,
        bpe_vocab_size=args.bpe_vocab_size,
        train_steps=args.train_steps,
        save_checkpoint=args.save_checkpoint,
        per_token_gamma=args.per_token_gamma,
        erase=args.erase,
        data_path=args.data,
        d_model=args.d_model,
        num_heads=num_heads,
        n_layers=args.n_layers,
        bpe_train_chars=args.bpe_train_chars,
        max_corpus_chars=args.max_corpus_chars,
        use_bf16=args.bf16,
        save_json=args.save_json,
        grad_ckpt=args.grad_ckpt,
        seed=args.seed,
        mor_recursions=args.mor_recursions,
        cross_layer_kv=args.cross_layer_kv,
        mor_gate_reg=args.mor_gate_reg,
        lr=args.lr,
        warmup_steps=args.warmup_steps,
        spectral_monitor=args.spectral_monitor,
        causal_conv=args.causal_conv,
        swiglu=args.swiglu,
        rmsnorm=args.rmsnorm,
        qk_norm=args.qk_norm,
        recursion_embed=args.recursion_embed,
        tie_embeddings=args.tie_embeddings,
        layerscale_init=args.layerscale_init,
        conv_kernel_size=args.conv_kernel_size,
        min_lr_ratio=args.min_lr_ratio,
        grad_accum=args.grad_accum,
        seq_len=args.seq_len,
        mor_exit_thresh=args.mor_exit_thresh,
        use_compile=args.compile,
        save_safetensors=args.save_safetensors,
        quantize_export=args.quantize_export,
        cram_halt_eps=args.cram_halt_eps,
        optimizer=args.optimizer,
        rope=args.rope,
        mtp_steps=args.mtp_steps,
        out_gate=args.out_gate,
        v_residual=args.v_residual,
        bpe_type=args.bpe_type,
        wy_chunked=args.wy_chunked,
        decoupled_write=args.decoupled_write,
        eval_lengths=args.eval_lengths,
        cayley_heads=args.cayley_heads,
        cayley_d_head=args.cayley_d_head,
        cayley_every=args.cayley_every,
        local_attn_window=args.local_attn_window,
        local_attn_heads=args.local_attn_heads,
        local_attn_every=args.local_attn_every,
        skip_baseline=args.skip_baseline,
        save_every=args.save_every,
        resume=args.resume,
        batch_size=args.batch_size,
    )

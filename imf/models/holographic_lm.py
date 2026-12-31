"""
End-to-End Holographic Language Model (HolographicLM).

Composes all four phases of the IMF Holographic LLM architecture:
  - Phase 1 + 4: HolographicSequenceBlock (HRR superposition + Triton-fused Cayley SO(D) scan)
  - Phase 2: HolographicMERABulk (multi-scale RG tower on the Poincare ball)
  - Phase 3: HolographicGolayECC (G_24 [24, 12, 8] error-correcting projection)
"""

import torch
import torch.nn as nn
import torch.nn.functional as F

from imf.holographic_hrr_layer import HolographicSequenceBlock
from imf.holographic_hybrid_router import HybridHolographicLiteralLayer
from imf.holographic_leech_ecc import HolographicGolayECC
from imf.holographic_mera_bulk import CausalHolographicMERABulk, HolographicMERABulk
from imf.leech_lattice import generate_extended_golay_codewords


class HolographicTransformerLayer(nn.Module):
    def __init__(self, dim: int, num_scales: int = 2, init_decay: float = 0.95):
        super().__init__()
        self.hrr_block = HolographicSequenceBlock(dim=dim, init_decay=init_decay)
        self.mera_bulk = HolographicMERABulk(dim=dim, num_scales=num_scales)
        self.golay_ecc = HolographicGolayECC(dim=dim)

    def forward(self, x: torch.Tensor) -> torch.Tensor:
        x = self.hrr_block(x)
        x = self.mera_bulk(x)
        x = self.golay_ecc(x, hard=not self.training)
        return x


class HolographicLM(nn.Module):
    """
    Lightweight end-to-end Holographic Language Model.
    `dim` must be a multiple of 24 for G_24 Golay ECC blocks.
    """

    def __init__(
        self,
        vocab_size: int = 256,
        dim: int = 96,
        num_layers: int = 2,
        num_scales: int = 2,
        init_decay: float = 0.95,
    ):
        super().__init__()
        if dim % 24 != 0:
            raise ValueError(f"dim must be divisible by 24 for Golay ECC, got {dim}")
        self.vocab_size = vocab_size
        self.dim = dim

        self.tok_emb = nn.Embedding(vocab_size, dim)
        self.layers = nn.ModuleList(
            [
                HolographicTransformerLayer(dim=dim, num_scales=num_scales, init_decay=init_decay)
                for _ in range(num_layers)
            ]
        )
        self.norm_f = nn.LayerNorm(dim)
        self.lm_head = nn.Linear(dim, vocab_size, bias=False)
        self.lm_head.weight = self.tok_emb.weight  # weight tying

    def forward(self, input_ids: torch.Tensor, prompt_mask: torch.Tensor | None = None) -> torch.Tensor:
        """
        Args:
            input_ids: [B, L] token IDs
            prompt_mask: optional [B, L] float mask in {0, 1} to simulate token erasure/dropouts
        Returns:
            logits: [B, L, vocab_size]
        """
        h = self.tok_emb(input_ids)
        if prompt_mask is not None:
            h = h * prompt_mask.unsqueeze(-1)
        for layer in self.layers:
            if getattr(self, "gradient_checkpointing", False) and self.training:
                h = torch.utils.checkpoint.checkpoint(layer, h, use_reentrant=False)
            else:
                h = layer(h)
        h = self.norm_f(h)
        return self.lm_head(h)

    @torch.no_grad()
    def generate(self, prompt_ids: torch.Tensor, max_new_tokens: int = 16) -> torch.Tensor:
        self.eval()
        ids = prompt_ids
        for _ in range(max_new_tokens):
            logits = self(ids)
            next_tok = logits[:, -1, :].argmax(dim=-1, keepdim=True)
            ids = torch.cat([ids, next_tok], dim=1)
        return ids


class SparseSwiGLUMoE(nn.Module):
    """
    16-expert Top-2 Sparse SwiGLU Mixture-of-Experts FFN with:
      1. 24D Golay/Leech geometric router centroids (preventing routing collapse).
      2. Zero-sync torch._grouped_mm CUDA dispatch (with PyTorch split fallback).
    """

    def __init__(self, dim: int, hidden_dim: int = 1248, num_experts: int = 16, top_k: int = 2):
        super().__init__()
        self.dim = dim
        self.num_experts = num_experts
        self.top_k = top_k

        # Anchor expert centroids to maximally separated G_24 codewords in R^24
        cw = generate_extended_golay_codewords()  # (4096, 24)
        step = max(1, len(cw) // num_experts)
        bipolar = torch.from_numpy(1.0 - 2.0 * cw[::step][:num_experts]).float()
        bipolar = F.normalize(bipolar, dim=-1)
        self.register_buffer("leech_centroids", bipolar)  # [E, 24]
        self.router_proj = nn.Linear(dim, 24, bias=False)
        self.router_scale = nn.Parameter(torch.tensor(8.0))

        self.w1 = nn.Parameter(torch.randn(num_experts, dim, hidden_dim) * 0.02)
        self.w3 = nn.Parameter(torch.randn(num_experts, dim, hidden_dim) * 0.02)
        self.w2 = nn.Parameter(torch.randn(num_experts, hidden_dim, dim) * 0.02)
        self.last_aux_loss: torch.Tensor | None = None

    def forward(self, x: torch.Tensor) -> torch.Tensor:
        bsz, seq_len, dim = x.shape
        flat = x.reshape(-1, dim)  # [N, D]
        n_tok = flat.shape[0]

        z24 = F.normalize(self.router_proj(flat).float(), dim=-1)
        logits = torch.matmul(z24, self.leech_centroids.float().T) * self.router_scale.float()
        router_probs = F.softmax(logits, dim=-1)  # [N, E]
        top_vals, top_idx = torch.topk(logits, k=self.top_k, dim=-1)  # [N, K]
        weights = F.softmax(top_vals, dim=-1).to(flat.dtype)  # [N, K]

        flat_experts = top_idx.reshape(-1)  # [N * K]
        flat_weights = weights.reshape(-1, 1)  # [N * K, 1]
        tok_ids = torch.arange(n_tok, device=x.device).unsqueeze(1).expand(-1, self.top_k).reshape(-1)

        order = torch.argsort(flat_experts, stable=False)
        sorted_experts = flat_experts[order]
        sorted_tok_ids = tok_ids[order]
        sorted_inp = flat[sorted_tok_ids]  # [N * K, D]
        sorted_w = flat_weights[order]     # [N * K, 1]

        counts = torch.bincount(sorted_experts, minlength=self.num_experts)
        # Switch-style load-balancing auxiliary loss
        frac_routed = counts.float() / max(1, n_tok * self.top_k)
        mean_prob = router_probs.mean(dim=0)
        self.last_aux_loss = self.num_experts * torch.sum(frac_routed * mean_prob)

        if sorted_inp.is_cuda and sorted_inp.dtype in (torch.bfloat16, torch.float16) and hasattr(torch, "_grouped_mm"):
            offs = torch.cumsum(counts, dim=0, dtype=torch.int32)
            h = F.silu(torch._grouped_mm(sorted_inp, self.w1, offs=offs)) * torch._grouped_mm(sorted_inp, self.w3, offs=offs)
            gathered_out = torch._grouped_mm(h, self.w2, offs=offs) * sorted_w
        else:
            chunks = torch.split(sorted_inp, counts.tolist(), dim=0)
            expert_outs = []
            for e, inp in enumerate(chunks):
                if inp.shape[0] == 0:
                    expert_outs.append(inp)
                else:
                    h = F.silu(inp @ self.w1[e]) * (inp @ self.w3[e])
                    expert_outs.append(h @ self.w2[e])
            gathered_out = torch.cat(expert_outs, dim=0) * sorted_w

        out = torch.zeros_like(flat)
        out.index_add_(0, sorted_tok_ids, gathered_out)
        return out.reshape(bsz, seq_len, dim)


class HolographicMoELayer(nn.Module):
    def __init__(self, dim: int = 1024, hidden_dim: int = 1248, num_experts: int = 16, top_k_experts: int = 2, top_k_lit: int = 32):
        super().__init__()
        self.hybrid = HybridHolographicLiteralLayer(dim=dim, top_k=top_k_lit)
        self.moe_norm = nn.RMSNorm(dim)
        self.moe = SparseSwiGLUMoE(dim=dim, hidden_dim=hidden_dim, num_experts=num_experts, top_k=top_k_experts)

    def forward(self, x: torch.Tensor) -> torch.Tensor:
        x = self.hybrid(x)
        x = x + self.moe(self.moe_norm(x))
        return x


class HolographicMoELM(nn.Module):
    """
    1.14B-Parameter Holographic Sparse-MoE Language Model:
      - 16 layers, dim=1024, 16 SwiGLU experts (top-2 routing)
      - Triton tl.associative_scan O(log L) parallel complex HRR + top-32 literal cache
      - Supports gradient checkpointing + bf16 weights for 16 GB GPU training
    """

    def __init__(
        self,
        vocab_size: int = 2048,
        dim: int = 1024,
        num_layers: int = 16,
        hidden_dim: int = 1248,
        num_experts: int = 16,
        top_k_experts: int = 2,
        top_k_lit: int = 32,
        gradient_checkpointing: bool = True,
    ):
        super().__init__()
        self.vocab_size = vocab_size
        self.dim = dim
        self.gradient_checkpointing = gradient_checkpointing

        self.tok_emb = nn.Embedding(vocab_size, dim)
        nn.init.normal_(self.tok_emb.weight, std=0.02)
        self.layers = nn.ModuleList(
            [
                HolographicMoELayer(
                    dim=dim,
                    hidden_dim=hidden_dim,
                    num_experts=num_experts,
                    top_k_experts=top_k_experts,
                    top_k_lit=top_k_lit,
                )
                for _ in range(num_layers)
            ]
        )
        self.norm_f = nn.RMSNorm(dim)
        self.lm_head = nn.Linear(dim, vocab_size, bias=False)
        self.lm_head.weight = self.tok_emb.weight

    def forward(self, input_ids: torch.Tensor) -> torch.Tensor:
        h = self.tok_emb(input_ids)
        for layer in self.layers:
            if self.gradient_checkpointing and self.training:
                h = torch.utils.checkpoint.checkpoint(layer, h, use_reentrant=False)
            else:
                h = layer(h)
        return self.lm_head(self.norm_f(h))

    def aux_loss(self) -> torch.Tensor:
        losses = [
            layer.moe.last_aux_loss
            for layer in self.layers
            if getattr(layer.moe, "last_aux_loss", None) is not None
        ]
        if not losses:
            return torch.tensor(0.0, device=self.tok_emb.weight.device)
        return torch.stack(losses).mean()

    @torch.no_grad()
    def generate(
        self,
        prompt_ids: torch.Tensor,
        max_new_tokens: int = 96,
        temperature: float = 0.6,
        top_k: int = 20,
    ) -> torch.Tensor:
        self.eval()
        ids = prompt_ids
        for _ in range(max_new_tokens):
            logits = self(ids)[:, -1, :]
            if temperature <= 0.0:
                next_tok = logits.argmax(dim=-1, keepdim=True)
            else:
                logits = logits / temperature
                if top_k > 0:
                    v, _ = torch.topk(logits, min(top_k, logits.size(-1)))
                    logits[logits < v[:, [-1]]] = float("-inf")
                probs = F.softmax(logits, dim=-1)
                next_tok = torch.multinomial(probs, num_samples=1)
            ids = torch.cat([ids, next_tok], dim=1)
        return ids


class HolographicFastLayer(nn.Module):
    """
    High-throughput Holographic layer:
      - HybridHolographicLiteralLayer (O(log L) parallel complex HRR + top-K literal cache)
      - SwiGLU FFN + RMSNorm
    Omits per-layer MERA/Golay overhead for 10x+ faster pretraining throughput.
    """

    def __init__(self, dim: int, top_k: int = 32, init_decay: float = 0.95, dropout: float = 0.0):
        super().__init__()
        self.hybrid = HybridHolographicLiteralLayer(dim=dim, top_k=top_k, init_decay=init_decay)
        self.drop = nn.Dropout(dropout) if dropout > 0.0 else nn.Identity()
        self.ffn_norm = nn.RMSNorm(dim)
        self.ffn = SwiGLU(dim)

    def forward(self, x: torch.Tensor) -> torch.Tensor:
        x = self.hybrid(x)
        x = x + self.drop(self.ffn(self.ffn_norm(x)))
        return x


class HolographicLMFast(nn.Module):
    """
    Streamlined high-throughput Holographic Language Model (10x+ faster training).
    """

    def __init__(
        self,
        vocab_size: int = 2048,
        dim: int = 512,
        num_layers: int = 6,
        top_k: int = 32,
        init_decay: float = 0.95,
        dropout: float = 0.0,
    ):
        super().__init__()
        self.vocab_size = vocab_size
        self.dim = dim
        self.tok_emb = nn.Embedding(vocab_size, dim)
        nn.init.normal_(self.tok_emb.weight, std=0.02)
        self.drop = nn.Dropout(dropout) if dropout > 0.0 else nn.Identity()
        self.layers = nn.ModuleList(
            [
                HolographicFastLayer(dim=dim, top_k=top_k, init_decay=init_decay, dropout=dropout)
                for _ in range(num_layers)
            ]
        )
        self.norm_f = nn.RMSNorm(dim)
        self.lm_head = nn.Linear(dim, vocab_size, bias=False)
        self.lm_head.weight = self.tok_emb.weight

    def forward(self, input_ids: torch.Tensor, prompt_mask: torch.Tensor | None = None) -> torch.Tensor:
        h = self.drop(self.tok_emb(input_ids))
        if prompt_mask is not None:
            h = h * prompt_mask.unsqueeze(-1)
        for layer in self.layers:
            h = layer(h)
        return self.lm_head(self.norm_f(h))

    def aux_loss(self) -> torch.Tensor:
        losses = [
            layer.moe.last_aux_loss
            for layer in self.layers
            if getattr(layer.moe, "last_aux_loss", None) is not None
        ]
        if not losses:
            return torch.tensor(0.0, device=self.tok_emb.weight.device)
        return torch.stack(losses).mean()

    @torch.no_grad()
    def generate(
        self,
        prompt_ids: torch.Tensor,
        max_new_tokens: int = 96,
        temperature: float = 0.6,
        top_k: int = 20,
    ) -> torch.Tensor:
        self.eval()
        ids = prompt_ids
        for _ in range(max_new_tokens):
            logits = self(ids)[:, -1, :]
            if temperature <= 0.0:
                next_tok = logits.argmax(dim=-1, keepdim=True)
            else:
                logits = logits / temperature
                if top_k > 0:
                    v, _ = torch.topk(logits, min(top_k, logits.size(-1)))
                    logits[logits < v[:, [-1]]] = float("-inf")
                probs = F.softmax(logits, dim=-1)
                next_tok = torch.multinomial(probs, num_samples=1)
            ids = torch.cat([ids, next_tok], dim=1)
        return ids


class SparseSwiGLUMoE(nn.Module):
    """
    16-expert Top-2 Sparse SwiGLU Mixture-of-Experts FFN with:
      1. 24D Golay/Leech geometric router centroids (preventing routing collapse).
      2. Zero-sync torch._grouped_mm CUDA dispatch (with PyTorch split fallback).
    """

    def __init__(self, dim: int, hidden_dim: int = 1248, num_experts: int = 16, top_k: int = 2):
        super().__init__()
        self.dim = dim
        self.num_experts = num_experts
        self.top_k = top_k

        # Anchor expert centroids to maximally separated G_24 codewords in R^24
        cw = generate_extended_golay_codewords()  # (4096, 24)
        step = max(1, len(cw) // num_experts)
        bipolar = torch.from_numpy(1.0 - 2.0 * cw[::step][:num_experts]).float()
        bipolar = F.normalize(bipolar, dim=-1)
        self.register_buffer("leech_centroids", bipolar)  # [E, 24]
        self.router_proj = nn.Linear(dim, 24, bias=False)
        self.router_scale = nn.Parameter(torch.tensor(8.0))

        self.w1 = nn.Parameter(torch.randn(num_experts, dim, hidden_dim) * 0.02)
        self.w3 = nn.Parameter(torch.randn(num_experts, dim, hidden_dim) * 0.02)
        self.w2 = nn.Parameter(torch.randn(num_experts, hidden_dim, dim) * 0.02)
        self.last_aux_loss: torch.Tensor | None = None

    def forward(self, x: torch.Tensor) -> torch.Tensor:
        bsz, seq_len, dim = x.shape
        flat = x.reshape(-1, dim)  # [N, D]
        n_tok = flat.shape[0]

        z24 = F.normalize(self.router_proj(flat).float(), dim=-1)
        logits = torch.matmul(z24, self.leech_centroids.float().T) * self.router_scale.float()
        router_probs = F.softmax(logits, dim=-1)  # [N, E]
        top_vals, top_idx = torch.topk(logits, k=self.top_k, dim=-1)  # [N, K]
        weights = F.softmax(top_vals, dim=-1).to(flat.dtype)  # [N, K]

        flat_experts = top_idx.reshape(-1)  # [N * K]
        flat_weights = weights.reshape(-1, 1)  # [N * K, 1]
        tok_ids = torch.arange(n_tok, device=x.device).unsqueeze(1).expand(-1, self.top_k).reshape(-1)

        order = torch.argsort(flat_experts, stable=False)
        sorted_experts = flat_experts[order]
        sorted_tok_ids = tok_ids[order]
        sorted_inp = flat[sorted_tok_ids]  # [N * K, D]
        sorted_w = flat_weights[order]     # [N * K, 1]

        counts = torch.bincount(sorted_experts, minlength=self.num_experts)
        # Switch-style load-balancing auxiliary loss
        frac_routed = counts.float() / max(1, n_tok * self.top_k)
        mean_prob = router_probs.mean(dim=0)
        self.last_aux_loss = self.num_experts * torch.sum(frac_routed * mean_prob)

        if sorted_inp.is_cuda and sorted_inp.dtype in (torch.bfloat16, torch.float16) and hasattr(torch, "_grouped_mm"):
            offs = torch.cumsum(counts, dim=0, dtype=torch.int32)
            h = F.silu(torch._grouped_mm(sorted_inp, self.w1, offs=offs)) * torch._grouped_mm(sorted_inp, self.w3, offs=offs)
            gathered_out = torch._grouped_mm(h, self.w2, offs=offs) * sorted_w
        else:
            chunks = torch.split(sorted_inp, counts.tolist(), dim=0)
            expert_outs = []
            for e, inp in enumerate(chunks):
                if inp.shape[0] == 0:
                    expert_outs.append(inp)
                else:
                    h = F.silu(inp @ self.w1[e]) * (inp @ self.w3[e])
                    expert_outs.append(h @ self.w2[e])
            gathered_out = torch.cat(expert_outs, dim=0) * sorted_w

        out = torch.zeros_like(flat)
        out.index_add_(0, sorted_tok_ids, gathered_out)
        return out.reshape(bsz, seq_len, dim)


class HolographicMoELayer(nn.Module):
    def __init__(self, dim: int = 1024, hidden_dim: int = 1248, num_experts: int = 16, top_k_experts: int = 2, top_k_lit: int = 32):
        super().__init__()
        self.hybrid = HybridHolographicLiteralLayer(dim=dim, top_k=top_k_lit)
        self.moe_norm = nn.RMSNorm(dim)
        self.moe = SparseSwiGLUMoE(dim=dim, hidden_dim=hidden_dim, num_experts=num_experts, top_k=top_k_experts)

    def forward(self, x: torch.Tensor) -> torch.Tensor:
        x = self.hybrid(x)
        x = x + self.moe(self.moe_norm(x))
        return x


class HolographicMoELM(nn.Module):
    """
    1.14B-Parameter Holographic Sparse-MoE Language Model:
      - 16 layers, dim=1024, 16 SwiGLU experts (top-2 routing)
      - Triton tl.associative_scan O(log L) parallel complex HRR + top-32 literal cache
      - Supports gradient checkpointing + bf16 weights for 16 GB GPU training
    """

    def __init__(
        self,
        vocab_size: int = 2048,
        dim: int = 1024,
        num_layers: int = 16,
        hidden_dim: int = 1248,
        num_experts: int = 16,
        top_k_experts: int = 2,
        top_k_lit: int = 32,
        gradient_checkpointing: bool = True,
    ):
        super().__init__()
        self.vocab_size = vocab_size
        self.dim = dim
        self.gradient_checkpointing = gradient_checkpointing

        self.tok_emb = nn.Embedding(vocab_size, dim)
        nn.init.normal_(self.tok_emb.weight, std=0.02)
        self.layers = nn.ModuleList(
            [
                HolographicMoELayer(
                    dim=dim,
                    hidden_dim=hidden_dim,
                    num_experts=num_experts,
                    top_k_experts=top_k_experts,
                    top_k_lit=top_k_lit,
                )
                for _ in range(num_layers)
            ]
        )
        self.norm_f = nn.RMSNorm(dim)
        self.lm_head = nn.Linear(dim, vocab_size, bias=False)
        self.lm_head.weight = self.tok_emb.weight

    def forward(self, input_ids: torch.Tensor) -> torch.Tensor:
        h = self.tok_emb(input_ids)
        for layer in self.layers:
            if self.gradient_checkpointing and self.training:
                h = torch.utils.checkpoint.checkpoint(layer, h, use_reentrant=False)
            else:
                h = layer(h)
        return self.lm_head(self.norm_f(h))

    def aux_loss(self) -> torch.Tensor:
        losses = [
            layer.moe.last_aux_loss
            for layer in self.layers
            if getattr(layer.moe, "last_aux_loss", None) is not None
        ]
        if not losses:
            return torch.tensor(0.0, device=self.tok_emb.weight.device)
        return torch.stack(losses).mean()

    @torch.no_grad()
    def generate(
        self,
        prompt_ids: torch.Tensor,
        max_new_tokens: int = 96,
        temperature: float = 0.6,
        top_k: int = 20,
    ) -> torch.Tensor:
        self.eval()
        ids = prompt_ids
        for _ in range(max_new_tokens):
            logits = self(ids)[:, -1, :]
            if temperature <= 0.0:
                next_tok = logits.argmax(dim=-1, keepdim=True)
            else:
                logits = logits / temperature
                if top_k > 0:
                    v, _ = torch.topk(logits, min(top_k, logits.size(-1)))
                    logits[logits < v[:, [-1]]] = float("-inf")
                probs = F.softmax(logits, dim=-1)
                next_tok = torch.multinomial(probs, num_samples=1)
            ids = torch.cat([ids, next_tok], dim=1)
        return ids


class SwiGLU(nn.Module):
    def __init__(self, dim: int, hidden_dim: int | None = None):
        super().__init__()
        h_dim = hidden_dim or ((dim * 8) // 3 + 23) // 24 * 24
        self.w1 = nn.Linear(dim, h_dim, bias=False)
        self.w3 = nn.Linear(dim, h_dim, bias=False)
        self.w2 = nn.Linear(h_dim, dim, bias=False)

    def forward(self, x: torch.Tensor) -> torch.Tensor:
        return self.w2(F.silu(self.w1(x)) * self.w3(x))


class HolographicTransformerLayerV3(nn.Module):
    """
    High-capacity v3 layer designed for intelligence emergence:
      - RMSNorm pre-norm residual blocks
      - HybridHolographicLiteralLayer (O(log L) parallel complex HRR + top-K exact literal cache)
      - CausalHolographicMERABulk (strictly causal Poincare ball RG hierarchy)
      - SwiGLU FFN
    """

    def __init__(self, dim: int, num_scales: int = 2, top_k: int = 32, init_decay: float = 0.95):
        super().__init__()
        self.hybrid = HybridHolographicLiteralLayer(dim=dim, top_k=top_k, init_decay=init_decay)
        self.causal_mera = CausalHolographicMERABulk(dim=dim, num_scales=num_scales)
        self.ffn_norm = nn.RMSNorm(dim)
        self.ffn = SwiGLU(dim)

    def forward(self, x: torch.Tensor) -> torch.Tensor:
        x = self.hybrid(x)
        x = self.causal_mera(x)
        x = x + self.ffn(self.ffn_norm(x))
        return x


class HolographicLMv3(nn.Module):
    """
    Scaled Holographic Language Model (v3) with SwiGLU, RMSNorm,
    Hybrid O(log L) HRR + top-K literal cache, Causal MERA, and a gated
    Golay G_24 ECC boundary denoiser.
    """

    def __init__(
        self,
        vocab_size: int = 4096,
        dim: int = 384,
        num_layers: int = 6,
        num_scales: int = 2,
        top_k: int = 32,
        init_decay: float = 0.95,
        gradient_checkpointing: bool = False,
    ):
        super().__init__()
        if dim % 24 != 0:
            raise ValueError(f"dim must be divisible by 24 for Golay ECC, got {dim}")
        self.vocab_size = vocab_size
        self.dim = dim
        self.gradient_checkpointing = gradient_checkpointing

        self.tok_emb = nn.Embedding(vocab_size, dim)
        nn.init.normal_(self.tok_emb.weight, std=0.02)
        self.layers = nn.ModuleList(
            [
                HolographicTransformerLayerV3(
                    dim=dim, num_scales=num_scales, top_k=top_k, init_decay=init_decay
                )
                for _ in range(num_layers)
            ]
        )
        self.boundary_ecc = HolographicGolayECC(dim=dim)
        self.ecc_gate = nn.Parameter(torch.tensor(-2.0))  # starts gentle, learns optimal ECC blend
        self.norm_f = nn.RMSNorm(dim)
        self.lm_head = nn.Linear(dim, vocab_size, bias=False)
        self.lm_head.weight = self.tok_emb.weight

    def forward(self, input_ids: torch.Tensor, prompt_mask: torch.Tensor | None = None) -> torch.Tensor:
        h = self.tok_emb(input_ids)
        if prompt_mask is not None:
            h = h * prompt_mask.unsqueeze(-1)
        for layer in self.layers:
            if getattr(self, "gradient_checkpointing", False) and self.training:
                h = torch.utils.checkpoint.checkpoint(layer, h, use_reentrant=False)
            else:
                h = layer(h)
        ecc_out = self.boundary_ecc(h, hard=False)
        h = h + torch.sigmoid(self.ecc_gate) * (ecc_out - h)
        return self.lm_head(self.norm_f(h))

    def aux_loss(self) -> torch.Tensor:
        losses = [
            layer.moe.last_aux_loss
            for layer in self.layers
            if getattr(layer.moe, "last_aux_loss", None) is not None
        ]
        if not losses:
            return torch.tensor(0.0, device=self.tok_emb.weight.device)
        return torch.stack(losses).mean()

    @torch.no_grad()
    def generate(
        self,
        prompt_ids: torch.Tensor,
        max_new_tokens: int = 96,
        temperature: float = 0.6,
        top_k: int = 20,
    ) -> torch.Tensor:
        self.eval()
        ids = prompt_ids
        for _ in range(max_new_tokens):
            logits = self(ids)[:, -1, :]
            if temperature <= 0.0:
                next_tok = logits.argmax(dim=-1, keepdim=True)
            else:
                logits = logits / temperature
                if top_k > 0:
                    v, _ = torch.topk(logits, min(top_k, logits.size(-1)))
                    logits[logits < v[:, [-1]]] = float("-inf")
                probs = F.softmax(logits, dim=-1)
                next_tok = torch.multinomial(probs, num_samples=1)
            ids = torch.cat([ids, next_tok], dim=1)
        return ids


class SparseSwiGLUMoE(nn.Module):
    """
    16-expert Top-2 Sparse SwiGLU Mixture-of-Experts FFN with:
      1. 24D Golay/Leech geometric router centroids (preventing routing collapse).
      2. Zero-sync torch._grouped_mm CUDA dispatch (with PyTorch split fallback).
    """

    def __init__(self, dim: int, hidden_dim: int = 1248, num_experts: int = 16, top_k: int = 2):
        super().__init__()
        self.dim = dim
        self.num_experts = num_experts
        self.top_k = top_k

        # Anchor expert centroids to maximally separated G_24 codewords in R^24
        cw = generate_extended_golay_codewords()  # (4096, 24)
        step = max(1, len(cw) // num_experts)
        bipolar = torch.from_numpy(1.0 - 2.0 * cw[::step][:num_experts]).float()
        bipolar = F.normalize(bipolar, dim=-1)
        self.register_buffer("leech_centroids", bipolar)  # [E, 24]
        self.router_proj = nn.Linear(dim, 24, bias=False)
        self.router_scale = nn.Parameter(torch.tensor(8.0))

        self.w1 = nn.Parameter(torch.randn(num_experts, dim, hidden_dim) * 0.02)
        self.w3 = nn.Parameter(torch.randn(num_experts, dim, hidden_dim) * 0.02)
        self.w2 = nn.Parameter(torch.randn(num_experts, hidden_dim, dim) * 0.02)
        self.last_aux_loss: torch.Tensor | None = None

    def forward(self, x: torch.Tensor) -> torch.Tensor:
        bsz, seq_len, dim = x.shape
        flat = x.reshape(-1, dim)  # [N, D]
        n_tok = flat.shape[0]

        z24 = F.normalize(self.router_proj(flat).float(), dim=-1)
        logits = torch.matmul(z24, self.leech_centroids.float().T) * self.router_scale.float()
        router_probs = F.softmax(logits, dim=-1)  # [N, E]
        top_vals, top_idx = torch.topk(logits, k=self.top_k, dim=-1)  # [N, K]
        weights = F.softmax(top_vals, dim=-1).to(flat.dtype)  # [N, K]

        flat_experts = top_idx.reshape(-1)  # [N * K]
        flat_weights = weights.reshape(-1, 1)  # [N * K, 1]
        tok_ids = torch.arange(n_tok, device=x.device).unsqueeze(1).expand(-1, self.top_k).reshape(-1)

        order = torch.argsort(flat_experts, stable=False)
        sorted_experts = flat_experts[order]
        sorted_tok_ids = tok_ids[order]
        sorted_inp = flat[sorted_tok_ids]  # [N * K, D]
        sorted_w = flat_weights[order]     # [N * K, 1]

        counts = torch.bincount(sorted_experts, minlength=self.num_experts)
        # Switch-style load-balancing auxiliary loss
        frac_routed = counts.float() / max(1, n_tok * self.top_k)
        mean_prob = router_probs.mean(dim=0)
        self.last_aux_loss = self.num_experts * torch.sum(frac_routed * mean_prob)

        if sorted_inp.is_cuda and sorted_inp.dtype in (torch.bfloat16, torch.float16) and hasattr(torch, "_grouped_mm"):
            offs = torch.cumsum(counts, dim=0, dtype=torch.int32)
            h = F.silu(torch._grouped_mm(sorted_inp, self.w1, offs=offs)) * torch._grouped_mm(sorted_inp, self.w3, offs=offs)
            gathered_out = torch._grouped_mm(h, self.w2, offs=offs) * sorted_w
        else:
            chunks = torch.split(sorted_inp, counts.tolist(), dim=0)
            expert_outs = []
            for e, inp in enumerate(chunks):
                if inp.shape[0] == 0:
                    expert_outs.append(inp)
                else:
                    h = F.silu(inp @ self.w1[e]) * (inp @ self.w3[e])
                    expert_outs.append(h @ self.w2[e])
            gathered_out = torch.cat(expert_outs, dim=0) * sorted_w

        out = torch.zeros_like(flat)
        out.index_add_(0, sorted_tok_ids, gathered_out)
        return out.reshape(bsz, seq_len, dim)


class HolographicMoELayer(nn.Module):
    def __init__(self, dim: int = 1024, hidden_dim: int = 1248, num_experts: int = 16, top_k_experts: int = 2, top_k_lit: int = 32):
        super().__init__()
        self.hybrid = HybridHolographicLiteralLayer(dim=dim, top_k=top_k_lit)
        self.moe_norm = nn.RMSNorm(dim)
        self.moe = SparseSwiGLUMoE(dim=dim, hidden_dim=hidden_dim, num_experts=num_experts, top_k=top_k_experts)

    def forward(self, x: torch.Tensor) -> torch.Tensor:
        x = self.hybrid(x)
        x = x + self.moe(self.moe_norm(x))
        return x


class HolographicMoELM(nn.Module):
    """
    1.14B-Parameter Holographic Sparse-MoE Language Model:
      - 16 layers, dim=1024, 16 SwiGLU experts (top-2 routing)
      - Triton tl.associative_scan O(log L) parallel complex HRR + top-32 literal cache
      - Supports gradient checkpointing + bf16 weights for 16 GB GPU training
    """

    def __init__(
        self,
        vocab_size: int = 2048,
        dim: int = 1024,
        num_layers: int = 16,
        hidden_dim: int = 1248,
        num_experts: int = 16,
        top_k_experts: int = 2,
        top_k_lit: int = 32,
        gradient_checkpointing: bool = True,
    ):
        super().__init__()
        self.vocab_size = vocab_size
        self.dim = dim
        self.gradient_checkpointing = gradient_checkpointing

        self.tok_emb = nn.Embedding(vocab_size, dim)
        nn.init.normal_(self.tok_emb.weight, std=0.02)
        self.layers = nn.ModuleList(
            [
                HolographicMoELayer(
                    dim=dim,
                    hidden_dim=hidden_dim,
                    num_experts=num_experts,
                    top_k_experts=top_k_experts,
                    top_k_lit=top_k_lit,
                )
                for _ in range(num_layers)
            ]
        )
        self.norm_f = nn.RMSNorm(dim)
        self.lm_head = nn.Linear(dim, vocab_size, bias=False)
        self.lm_head.weight = self.tok_emb.weight

    def forward(self, input_ids: torch.Tensor) -> torch.Tensor:
        h = self.tok_emb(input_ids)
        for layer in self.layers:
            if self.gradient_checkpointing and self.training:
                h = torch.utils.checkpoint.checkpoint(layer, h, use_reentrant=False)
            else:
                h = layer(h)
        return self.lm_head(self.norm_f(h))

    def aux_loss(self) -> torch.Tensor:
        losses = [
            layer.moe.last_aux_loss
            for layer in self.layers
            if getattr(layer.moe, "last_aux_loss", None) is not None
        ]
        if not losses:
            return torch.tensor(0.0, device=self.tok_emb.weight.device)
        return torch.stack(losses).mean()

    @torch.no_grad()
    def generate(
        self,
        prompt_ids: torch.Tensor,
        max_new_tokens: int = 96,
        temperature: float = 0.6,
        top_k: int = 20,
    ) -> torch.Tensor:
        self.eval()
        ids = prompt_ids
        for _ in range(max_new_tokens):
            logits = self(ids)[:, -1, :]
            if temperature <= 0.0:
                next_tok = logits.argmax(dim=-1, keepdim=True)
            else:
                logits = logits / temperature
                if top_k > 0:
                    v, _ = torch.topk(logits, min(top_k, logits.size(-1)))
                    logits[logits < v[:, [-1]]] = float("-inf")
                probs = F.softmax(logits, dim=-1)
                next_tok = torch.multinomial(probs, num_samples=1)
            ids = torch.cat([ids, next_tok], dim=1)
        return ids


class HolographicFastLayer(nn.Module):
    """
    High-throughput Holographic layer:
      - HybridHolographicLiteralLayer (O(log L) parallel complex HRR + top-K literal cache)
      - SwiGLU FFN + RMSNorm
    Omits per-layer MERA/Golay overhead for 10x+ faster pretraining throughput.
    """

    def __init__(self, dim: int, top_k: int = 32, init_decay: float = 0.95, dropout: float = 0.0):
        super().__init__()
        self.hybrid = HybridHolographicLiteralLayer(dim=dim, top_k=top_k, init_decay=init_decay)
        self.drop = nn.Dropout(dropout) if dropout > 0.0 else nn.Identity()
        self.ffn_norm = nn.RMSNorm(dim)
        self.ffn = SwiGLU(dim)

    def forward(self, x: torch.Tensor) -> torch.Tensor:
        x = self.hybrid(x)
        x = x + self.drop(self.ffn(self.ffn_norm(x)))
        return x


class HolographicLMFast(nn.Module):
    """
    Streamlined high-throughput Holographic Language Model (10x+ faster training).
    """

    def __init__(
        self,
        vocab_size: int = 2048,
        dim: int = 512,
        num_layers: int = 6,
        top_k: int = 32,
        init_decay: float = 0.95,
        dropout: float = 0.0,
    ):
        super().__init__()
        self.vocab_size = vocab_size
        self.dim = dim
        self.tok_emb = nn.Embedding(vocab_size, dim)
        nn.init.normal_(self.tok_emb.weight, std=0.02)
        self.drop = nn.Dropout(dropout) if dropout > 0.0 else nn.Identity()
        self.layers = nn.ModuleList(
            [
                HolographicFastLayer(dim=dim, top_k=top_k, init_decay=init_decay, dropout=dropout)
                for _ in range(num_layers)
            ]
        )
        self.norm_f = nn.RMSNorm(dim)
        self.lm_head = nn.Linear(dim, vocab_size, bias=False)
        self.lm_head.weight = self.tok_emb.weight

    def forward(self, input_ids: torch.Tensor, prompt_mask: torch.Tensor | None = None) -> torch.Tensor:
        h = self.drop(self.tok_emb(input_ids))
        if prompt_mask is not None:
            h = h * prompt_mask.unsqueeze(-1)
        for layer in self.layers:
            h = layer(h)
        return self.lm_head(self.norm_f(h))

    def aux_loss(self) -> torch.Tensor:
        losses = [
            layer.moe.last_aux_loss
            for layer in self.layers
            if getattr(layer.moe, "last_aux_loss", None) is not None
        ]
        if not losses:
            return torch.tensor(0.0, device=self.tok_emb.weight.device)
        return torch.stack(losses).mean()

    @torch.no_grad()
    def generate(
        self,
        prompt_ids: torch.Tensor,
        max_new_tokens: int = 96,
        temperature: float = 0.6,
        top_k: int = 20,
    ) -> torch.Tensor:
        self.eval()
        ids = prompt_ids
        for _ in range(max_new_tokens):
            logits = self(ids)[:, -1, :]
            if temperature <= 0.0:
                next_tok = logits.argmax(dim=-1, keepdim=True)
            else:
                logits = logits / temperature
                if top_k > 0:
                    v, _ = torch.topk(logits, min(top_k, logits.size(-1)))
                    logits[logits < v[:, [-1]]] = float("-inf")
                probs = F.softmax(logits, dim=-1)
                next_tok = torch.multinomial(probs, num_samples=1)
            ids = torch.cat([ids, next_tok], dim=1)
        return ids


class SparseSwiGLUMoE(nn.Module):
    """
    16-expert Top-2 Sparse SwiGLU Mixture-of-Experts FFN with:
      1. 24D Golay/Leech geometric router centroids (preventing routing collapse).
      2. Zero-sync torch._grouped_mm CUDA dispatch (with PyTorch split fallback).
    """

    def __init__(self, dim: int, hidden_dim: int = 1248, num_experts: int = 16, top_k: int = 2):
        super().__init__()
        self.dim = dim
        self.num_experts = num_experts
        self.top_k = top_k

        # Anchor expert centroids to maximally separated G_24 codewords in R^24
        cw = generate_extended_golay_codewords()  # (4096, 24)
        step = max(1, len(cw) // num_experts)
        bipolar = torch.from_numpy(1.0 - 2.0 * cw[::step][:num_experts]).float()
        bipolar = F.normalize(bipolar, dim=-1)
        self.register_buffer("leech_centroids", bipolar)  # [E, 24]
        self.router_proj = nn.Linear(dim, 24, bias=False)
        self.router_scale = nn.Parameter(torch.tensor(8.0))

        self.w1 = nn.Parameter(torch.randn(num_experts, dim, hidden_dim) * 0.02)
        self.w3 = nn.Parameter(torch.randn(num_experts, dim, hidden_dim) * 0.02)
        self.w2 = nn.Parameter(torch.randn(num_experts, hidden_dim, dim) * 0.02)
        self.last_aux_loss: torch.Tensor | None = None

    def forward(self, x: torch.Tensor) -> torch.Tensor:
        bsz, seq_len, dim = x.shape
        flat = x.reshape(-1, dim)  # [N, D]
        n_tok = flat.shape[0]

        z24 = F.normalize(self.router_proj(flat).float(), dim=-1)
        logits = torch.matmul(z24, self.leech_centroids.float().T) * self.router_scale.float()
        router_probs = F.softmax(logits, dim=-1)  # [N, E]
        top_vals, top_idx = torch.topk(logits, k=self.top_k, dim=-1)  # [N, K]
        weights = F.softmax(top_vals, dim=-1).to(flat.dtype)  # [N, K]

        flat_experts = top_idx.reshape(-1)  # [N * K]
        flat_weights = weights.reshape(-1, 1)  # [N * K, 1]
        tok_ids = torch.arange(n_tok, device=x.device).unsqueeze(1).expand(-1, self.top_k).reshape(-1)

        order = torch.argsort(flat_experts, stable=False)
        sorted_experts = flat_experts[order]
        sorted_tok_ids = tok_ids[order]
        sorted_inp = flat[sorted_tok_ids]  # [N * K, D]
        sorted_w = flat_weights[order]     # [N * K, 1]

        counts = torch.bincount(sorted_experts, minlength=self.num_experts)
        # Switch-style load-balancing auxiliary loss
        frac_routed = counts.float() / max(1, n_tok * self.top_k)
        mean_prob = router_probs.mean(dim=0)
        self.last_aux_loss = self.num_experts * torch.sum(frac_routed * mean_prob)

        if sorted_inp.is_cuda and sorted_inp.dtype in (torch.bfloat16, torch.float16) and hasattr(torch, "_grouped_mm"):
            offs = torch.cumsum(counts, dim=0, dtype=torch.int32)
            h = F.silu(torch._grouped_mm(sorted_inp, self.w1, offs=offs)) * torch._grouped_mm(sorted_inp, self.w3, offs=offs)
            gathered_out = torch._grouped_mm(h, self.w2, offs=offs) * sorted_w
        else:
            chunks = torch.split(sorted_inp, counts.tolist(), dim=0)
            expert_outs = []
            for e, inp in enumerate(chunks):
                if inp.shape[0] == 0:
                    expert_outs.append(inp)
                else:
                    h = F.silu(inp @ self.w1[e]) * (inp @ self.w3[e])
                    expert_outs.append(h @ self.w2[e])
            gathered_out = torch.cat(expert_outs, dim=0) * sorted_w

        out = torch.zeros_like(flat)
        out.index_add_(0, sorted_tok_ids, gathered_out)
        return out.reshape(bsz, seq_len, dim)


class HolographicMoELayer(nn.Module):
    def __init__(self, dim: int = 1024, hidden_dim: int = 1248, num_experts: int = 16, top_k_experts: int = 2, top_k_lit: int = 32):
        super().__init__()
        self.hybrid = HybridHolographicLiteralLayer(dim=dim, top_k=top_k_lit)
        self.moe_norm = nn.RMSNorm(dim)
        self.moe = SparseSwiGLUMoE(dim=dim, hidden_dim=hidden_dim, num_experts=num_experts, top_k=top_k_experts)

    def forward(self, x: torch.Tensor) -> torch.Tensor:
        x = self.hybrid(x)
        x = x + self.moe(self.moe_norm(x))
        return x


class HolographicMoELM(nn.Module):
    """
    1.14B-Parameter Holographic Sparse-MoE Language Model:
      - 16 layers, dim=1024, 16 SwiGLU experts (top-2 routing)
      - Triton tl.associative_scan O(log L) parallel complex HRR + top-32 literal cache
      - Supports gradient checkpointing + bf16 weights for 16 GB GPU training
    """

    def __init__(
        self,
        vocab_size: int = 2048,
        dim: int = 1024,
        num_layers: int = 16,
        hidden_dim: int = 1248,
        num_experts: int = 16,
        top_k_experts: int = 2,
        top_k_lit: int = 32,
        gradient_checkpointing: bool = True,
    ):
        super().__init__()
        self.vocab_size = vocab_size
        self.dim = dim
        self.gradient_checkpointing = gradient_checkpointing

        self.tok_emb = nn.Embedding(vocab_size, dim)
        nn.init.normal_(self.tok_emb.weight, std=0.02)
        self.layers = nn.ModuleList(
            [
                HolographicMoELayer(
                    dim=dim,
                    hidden_dim=hidden_dim,
                    num_experts=num_experts,
                    top_k_experts=top_k_experts,
                    top_k_lit=top_k_lit,
                )
                for _ in range(num_layers)
            ]
        )
        self.norm_f = nn.RMSNorm(dim)
        self.lm_head = nn.Linear(dim, vocab_size, bias=False)
        self.lm_head.weight = self.tok_emb.weight

    def forward(self, input_ids: torch.Tensor) -> torch.Tensor:
        h = self.tok_emb(input_ids)
        for layer in self.layers:
            if self.gradient_checkpointing and self.training:
                h = torch.utils.checkpoint.checkpoint(layer, h, use_reentrant=False)
            else:
                h = layer(h)
        return self.lm_head(self.norm_f(h))

    def aux_loss(self) -> torch.Tensor:
        losses = [
            layer.moe.last_aux_loss
            for layer in self.layers
            if getattr(layer.moe, "last_aux_loss", None) is not None
        ]
        if not losses:
            return torch.tensor(0.0, device=self.tok_emb.weight.device)
        return torch.stack(losses).mean()

    @torch.no_grad()
    def generate(
        self,
        prompt_ids: torch.Tensor,
        max_new_tokens: int = 96,
        temperature: float = 0.6,
        top_k: int = 20,
    ) -> torch.Tensor:
        self.eval()
        ids = prompt_ids
        for _ in range(max_new_tokens):
            logits = self(ids)[:, -1, :]
            if temperature <= 0.0:
                next_tok = logits.argmax(dim=-1, keepdim=True)
            else:
                logits = logits / temperature
                if top_k > 0:
                    v, _ = torch.topk(logits, min(top_k, logits.size(-1)))
                    logits[logits < v[:, [-1]]] = float("-inf")
                probs = F.softmax(logits, dim=-1)
                next_tok = torch.multinomial(probs, num_samples=1)
            ids = torch.cat([ids, next_tok], dim=1)
        return ids


class HolographicTransformerLayerV2(nn.Module):
    """
    Unified v2 layer combining all 5 research frontiers:
      1. O(log L) ParallelComplexHRRState + sparse top-K literal cache (HybridHolographicLiteralLayer)
      2. Strictly Causal MERA Bulk on D_kappa^n (CausalHolographicMERABulk)
      3. G_24 Golay ECC projection (HolographicGolayECC, soft in train, hard in eval)
      4. Pre-norm GELU FFN
    """

    def __init__(self, dim: int, num_scales: int = 2, top_k: int = 8, init_decay: float = 0.95):
        super().__init__()
        self.hybrid = HybridHolographicLiteralLayer(dim=dim, top_k=top_k, init_decay=init_decay)
        self.causal_mera = CausalHolographicMERABulk(dim=dim, num_scales=num_scales)
        self.golay_ecc = HolographicGolayECC(dim=dim)
        self.ffn_norm = nn.LayerNorm(dim)
        self.ffn = nn.Sequential(
            nn.Linear(dim, dim * 2),
            nn.GELU(),
            nn.Linear(dim * 2, dim),
        )

    def forward(self, x: torch.Tensor) -> torch.Tensor:
        x = self.hybrid(x)
        x = self.causal_mera(x)
        x = self.golay_ecc(x, hard=not self.training)
        x = x + self.ffn(self.ffn_norm(x))
        return x


class HolographicLMv2(nn.Module):
    """
    Upgraded Holographic Language Model (v2) with O(log L) parallel complex scan,
    strictly causal MERA bulk, sparse literal router, and G_24 Golay ECC.
    """

    def __init__(
        self,
        vocab_size: int = 256,
        dim: int = 384,
        num_layers: int = 3,
        num_scales: int = 2,
        top_k: int = 8,
        init_decay: float = 0.95,
    ):
        super().__init__()
        if dim % 24 != 0:
            raise ValueError(f"dim must be divisible by 24 for Golay ECC, got {dim}")
        self.vocab_size = vocab_size
        self.dim = dim

        self.tok_emb = nn.Embedding(vocab_size, dim)
        nn.init.normal_(self.tok_emb.weight, std=0.02)
        self.layers = nn.ModuleList(
            [
                HolographicTransformerLayerV2(
                    dim=dim, num_scales=num_scales, top_k=top_k, init_decay=init_decay
                )
                for _ in range(num_layers)
            ]
        )
        self.norm_f = nn.LayerNorm(dim)
        self.lm_head = nn.Linear(dim, vocab_size, bias=False)
        self.lm_head.weight = self.tok_emb.weight

    def forward(self, input_ids: torch.Tensor, prompt_mask: torch.Tensor | None = None) -> torch.Tensor:
        h = self.tok_emb(input_ids)
        if prompt_mask is not None:
            h = h * prompt_mask.unsqueeze(-1)
        for layer in self.layers:
            if getattr(self, "gradient_checkpointing", False) and self.training:
                h = torch.utils.checkpoint.checkpoint(layer, h, use_reentrant=False)
            else:
                h = layer(h)
        return self.lm_head(self.norm_f(h))

    def aux_loss(self) -> torch.Tensor:
        losses = [
            layer.moe.last_aux_loss
            for layer in self.layers
            if getattr(layer.moe, "last_aux_loss", None) is not None
        ]
        if not losses:
            return torch.tensor(0.0, device=self.tok_emb.weight.device)
        return torch.stack(losses).mean()

    @torch.no_grad()
    def generate(
        self,
        prompt_ids: torch.Tensor,
        max_new_tokens: int = 64,
        temperature: float = 0.8,
        top_k: int = 20,
    ) -> torch.Tensor:
        self.eval()
        ids = prompt_ids
        for _ in range(max_new_tokens):
            logits = self(ids)[:, -1, :]
            if temperature <= 0.0:
                next_tok = logits.argmax(dim=-1, keepdim=True)
            else:
                logits = logits / temperature
                if top_k > 0:
                    v, _ = torch.topk(logits, min(top_k, logits.size(-1)))
                    logits[logits < v[:, [-1]]] = float("-inf")
                probs = F.softmax(logits, dim=-1)
                next_tok = torch.multinomial(probs, num_samples=1)
            ids = torch.cat([ids, next_tok], dim=1)
        return ids


class SparseSwiGLUMoE(nn.Module):
    """
    16-expert Top-2 Sparse SwiGLU Mixture-of-Experts FFN with:
      1. 24D Golay/Leech geometric router centroids (preventing routing collapse).
      2. Zero-sync torch._grouped_mm CUDA dispatch (with PyTorch split fallback).
    """

    def __init__(self, dim: int, hidden_dim: int = 1248, num_experts: int = 16, top_k: int = 2):
        super().__init__()
        self.dim = dim
        self.num_experts = num_experts
        self.top_k = top_k

        # Anchor expert centroids to maximally separated G_24 codewords in R^24
        cw = generate_extended_golay_codewords()  # (4096, 24)
        step = max(1, len(cw) // num_experts)
        bipolar = torch.from_numpy(1.0 - 2.0 * cw[::step][:num_experts]).float()
        bipolar = F.normalize(bipolar, dim=-1)
        self.register_buffer("leech_centroids", bipolar)  # [E, 24]
        self.router_proj = nn.Linear(dim, 24, bias=False)
        self.router_scale = nn.Parameter(torch.tensor(8.0))

        self.w1 = nn.Parameter(torch.randn(num_experts, dim, hidden_dim) * 0.02)
        self.w3 = nn.Parameter(torch.randn(num_experts, dim, hidden_dim) * 0.02)
        self.w2 = nn.Parameter(torch.randn(num_experts, hidden_dim, dim) * 0.02)
        self.last_aux_loss: torch.Tensor | None = None

    def forward(self, x: torch.Tensor) -> torch.Tensor:
        bsz, seq_len, dim = x.shape
        flat = x.reshape(-1, dim)  # [N, D]
        n_tok = flat.shape[0]

        z24 = F.normalize(self.router_proj(flat).float(), dim=-1)
        logits = torch.matmul(z24, self.leech_centroids.float().T) * self.router_scale.float()
        router_probs = F.softmax(logits, dim=-1)  # [N, E]
        top_vals, top_idx = torch.topk(logits, k=self.top_k, dim=-1)  # [N, K]
        weights = F.softmax(top_vals, dim=-1).to(flat.dtype)  # [N, K]

        flat_experts = top_idx.reshape(-1)  # [N * K]
        flat_weights = weights.reshape(-1, 1)  # [N * K, 1]
        tok_ids = torch.arange(n_tok, device=x.device).unsqueeze(1).expand(-1, self.top_k).reshape(-1)

        order = torch.argsort(flat_experts, stable=False)
        sorted_experts = flat_experts[order]
        sorted_tok_ids = tok_ids[order]
        sorted_inp = flat[sorted_tok_ids]  # [N * K, D]
        sorted_w = flat_weights[order]     # [N * K, 1]

        counts = torch.bincount(sorted_experts, minlength=self.num_experts)
        # Switch-style load-balancing auxiliary loss
        frac_routed = counts.float() / max(1, n_tok * self.top_k)
        mean_prob = router_probs.mean(dim=0)
        self.last_aux_loss = self.num_experts * torch.sum(frac_routed * mean_prob)

        if sorted_inp.is_cuda and sorted_inp.dtype in (torch.bfloat16, torch.float16) and hasattr(torch, "_grouped_mm"):
            offs = torch.cumsum(counts, dim=0, dtype=torch.int32)
            h = F.silu(torch._grouped_mm(sorted_inp, self.w1, offs=offs)) * torch._grouped_mm(sorted_inp, self.w3, offs=offs)
            gathered_out = torch._grouped_mm(h, self.w2, offs=offs) * sorted_w
        else:
            chunks = torch.split(sorted_inp, counts.tolist(), dim=0)
            expert_outs = []
            for e, inp in enumerate(chunks):
                if inp.shape[0] == 0:
                    expert_outs.append(inp)
                else:
                    h = F.silu(inp @ self.w1[e]) * (inp @ self.w3[e])
                    expert_outs.append(h @ self.w2[e])
            gathered_out = torch.cat(expert_outs, dim=0) * sorted_w

        out = torch.zeros_like(flat)
        out.index_add_(0, sorted_tok_ids, gathered_out)
        return out.reshape(bsz, seq_len, dim)


class HolographicMoELayer(nn.Module):
    def __init__(self, dim: int = 1024, hidden_dim: int = 1248, num_experts: int = 16, top_k_experts: int = 2, top_k_lit: int = 32):
        super().__init__()
        self.hybrid = HybridHolographicLiteralLayer(dim=dim, top_k=top_k_lit)
        self.moe_norm = nn.RMSNorm(dim)
        self.moe = SparseSwiGLUMoE(dim=dim, hidden_dim=hidden_dim, num_experts=num_experts, top_k=top_k_experts)

    def forward(self, x: torch.Tensor) -> torch.Tensor:
        x = self.hybrid(x)
        x = x + self.moe(self.moe_norm(x))
        return x


class HolographicMoELM(nn.Module):
    """
    1.14B-Parameter Holographic Sparse-MoE Language Model:
      - 16 layers, dim=1024, 16 SwiGLU experts (top-2 routing)
      - Triton tl.associative_scan O(log L) parallel complex HRR + top-32 literal cache
      - Supports gradient checkpointing + bf16 weights for 16 GB GPU training
    """

    def __init__(
        self,
        vocab_size: int = 2048,
        dim: int = 1024,
        num_layers: int = 16,
        hidden_dim: int = 1248,
        num_experts: int = 16,
        top_k_experts: int = 2,
        top_k_lit: int = 32,
        gradient_checkpointing: bool = True,
    ):
        super().__init__()
        self.vocab_size = vocab_size
        self.dim = dim
        self.gradient_checkpointing = gradient_checkpointing

        self.tok_emb = nn.Embedding(vocab_size, dim)
        nn.init.normal_(self.tok_emb.weight, std=0.02)
        self.layers = nn.ModuleList(
            [
                HolographicMoELayer(
                    dim=dim,
                    hidden_dim=hidden_dim,
                    num_experts=num_experts,
                    top_k_experts=top_k_experts,
                    top_k_lit=top_k_lit,
                )
                for _ in range(num_layers)
            ]
        )
        self.norm_f = nn.RMSNorm(dim)
        self.lm_head = nn.Linear(dim, vocab_size, bias=False)
        self.lm_head.weight = self.tok_emb.weight

    def forward(self, input_ids: torch.Tensor) -> torch.Tensor:
        h = self.tok_emb(input_ids)
        for layer in self.layers:
            if self.gradient_checkpointing and self.training:
                h = torch.utils.checkpoint.checkpoint(layer, h, use_reentrant=False)
            else:
                h = layer(h)
        return self.lm_head(self.norm_f(h))

    def aux_loss(self) -> torch.Tensor:
        losses = [
            layer.moe.last_aux_loss
            for layer in self.layers
            if getattr(layer.moe, "last_aux_loss", None) is not None
        ]
        if not losses:
            return torch.tensor(0.0, device=self.tok_emb.weight.device)
        return torch.stack(losses).mean()

    @torch.no_grad()
    def generate(
        self,
        prompt_ids: torch.Tensor,
        max_new_tokens: int = 96,
        temperature: float = 0.6,
        top_k: int = 20,
    ) -> torch.Tensor:
        self.eval()
        ids = prompt_ids
        for _ in range(max_new_tokens):
            logits = self(ids)[:, -1, :]
            if temperature <= 0.0:
                next_tok = logits.argmax(dim=-1, keepdim=True)
            else:
                logits = logits / temperature
                if top_k > 0:
                    v, _ = torch.topk(logits, min(top_k, logits.size(-1)))
                    logits[logits < v[:, [-1]]] = float("-inf")
                probs = F.softmax(logits, dim=-1)
                next_tok = torch.multinomial(probs, num_samples=1)
            ids = torch.cat([ids, next_tok], dim=1)
        return ids


class HolographicFastLayer(nn.Module):
    """
    High-throughput Holographic layer:
      - HybridHolographicLiteralLayer (O(log L) parallel complex HRR + top-K literal cache)
      - SwiGLU FFN + RMSNorm
    Omits per-layer MERA/Golay overhead for 10x+ faster pretraining throughput.
    """

    def __init__(self, dim: int, top_k: int = 32, init_decay: float = 0.95, dropout: float = 0.0):
        super().__init__()
        self.hybrid = HybridHolographicLiteralLayer(dim=dim, top_k=top_k, init_decay=init_decay)
        self.drop = nn.Dropout(dropout) if dropout > 0.0 else nn.Identity()
        self.ffn_norm = nn.RMSNorm(dim)
        self.ffn = SwiGLU(dim)

    def forward(self, x: torch.Tensor) -> torch.Tensor:
        x = self.hybrid(x)
        x = x + self.drop(self.ffn(self.ffn_norm(x)))
        return x


class HolographicLMFast(nn.Module):
    """
    Streamlined high-throughput Holographic Language Model (10x+ faster training).
    """

    def __init__(
        self,
        vocab_size: int = 2048,
        dim: int = 512,
        num_layers: int = 6,
        top_k: int = 32,
        init_decay: float = 0.95,
        dropout: float = 0.0,
    ):
        super().__init__()
        self.vocab_size = vocab_size
        self.dim = dim
        self.tok_emb = nn.Embedding(vocab_size, dim)
        nn.init.normal_(self.tok_emb.weight, std=0.02)
        self.drop = nn.Dropout(dropout) if dropout > 0.0 else nn.Identity()
        self.layers = nn.ModuleList(
            [
                HolographicFastLayer(dim=dim, top_k=top_k, init_decay=init_decay, dropout=dropout)
                for _ in range(num_layers)
            ]
        )
        self.norm_f = nn.RMSNorm(dim)
        self.lm_head = nn.Linear(dim, vocab_size, bias=False)
        self.lm_head.weight = self.tok_emb.weight

    def forward(self, input_ids: torch.Tensor, prompt_mask: torch.Tensor | None = None) -> torch.Tensor:
        h = self.drop(self.tok_emb(input_ids))
        if prompt_mask is not None:
            h = h * prompt_mask.unsqueeze(-1)
        for layer in self.layers:
            h = layer(h)
        return self.lm_head(self.norm_f(h))

    def aux_loss(self) -> torch.Tensor:
        losses = [
            layer.moe.last_aux_loss
            for layer in self.layers
            if getattr(layer.moe, "last_aux_loss", None) is not None
        ]
        if not losses:
            return torch.tensor(0.0, device=self.tok_emb.weight.device)
        return torch.stack(losses).mean()

    @torch.no_grad()
    def generate(
        self,
        prompt_ids: torch.Tensor,
        max_new_tokens: int = 96,
        temperature: float = 0.6,
        top_k: int = 20,
    ) -> torch.Tensor:
        self.eval()
        ids = prompt_ids
        for _ in range(max_new_tokens):
            logits = self(ids)[:, -1, :]
            if temperature <= 0.0:
                next_tok = logits.argmax(dim=-1, keepdim=True)
            else:
                logits = logits / temperature
                if top_k > 0:
                    v, _ = torch.topk(logits, min(top_k, logits.size(-1)))
                    logits[logits < v[:, [-1]]] = float("-inf")
                probs = F.softmax(logits, dim=-1)
                next_tok = torch.multinomial(probs, num_samples=1)
            ids = torch.cat([ids, next_tok], dim=1)
        return ids


class SparseSwiGLUMoE(nn.Module):
    """
    16-expert Top-2 Sparse SwiGLU Mixture-of-Experts FFN with:
      1. 24D Golay/Leech geometric router centroids (preventing routing collapse).
      2. Zero-sync torch._grouped_mm CUDA dispatch (with PyTorch split fallback).
    """

    def __init__(self, dim: int, hidden_dim: int = 1248, num_experts: int = 16, top_k: int = 2):
        super().__init__()
        self.dim = dim
        self.num_experts = num_experts
        self.top_k = top_k

        # Anchor expert centroids to maximally separated G_24 codewords in R^24
        cw = generate_extended_golay_codewords()  # (4096, 24)
        step = max(1, len(cw) // num_experts)
        bipolar = torch.from_numpy(1.0 - 2.0 * cw[::step][:num_experts]).float()
        bipolar = F.normalize(bipolar, dim=-1)
        self.register_buffer("leech_centroids", bipolar)  # [E, 24]
        self.router_proj = nn.Linear(dim, 24, bias=False)
        self.router_scale = nn.Parameter(torch.tensor(8.0))

        self.w1 = nn.Parameter(torch.randn(num_experts, dim, hidden_dim) * 0.02)
        self.w3 = nn.Parameter(torch.randn(num_experts, dim, hidden_dim) * 0.02)
        self.w2 = nn.Parameter(torch.randn(num_experts, hidden_dim, dim) * 0.02)
        self.last_aux_loss: torch.Tensor | None = None

    def forward(self, x: torch.Tensor) -> torch.Tensor:
        bsz, seq_len, dim = x.shape
        flat = x.reshape(-1, dim)  # [N, D]
        n_tok = flat.shape[0]

        z24 = F.normalize(self.router_proj(flat).float(), dim=-1)
        logits = torch.matmul(z24, self.leech_centroids.float().T) * self.router_scale.float()
        router_probs = F.softmax(logits, dim=-1)  # [N, E]
        top_vals, top_idx = torch.topk(logits, k=self.top_k, dim=-1)  # [N, K]
        weights = F.softmax(top_vals, dim=-1).to(flat.dtype)  # [N, K]

        flat_experts = top_idx.reshape(-1)  # [N * K]
        flat_weights = weights.reshape(-1, 1)  # [N * K, 1]
        tok_ids = torch.arange(n_tok, device=x.device).unsqueeze(1).expand(-1, self.top_k).reshape(-1)

        order = torch.argsort(flat_experts, stable=False)
        sorted_experts = flat_experts[order]
        sorted_tok_ids = tok_ids[order]
        sorted_inp = flat[sorted_tok_ids]  # [N * K, D]
        sorted_w = flat_weights[order]     # [N * K, 1]

        counts = torch.bincount(sorted_experts, minlength=self.num_experts)
        # Switch-style load-balancing auxiliary loss
        frac_routed = counts.float() / max(1, n_tok * self.top_k)
        mean_prob = router_probs.mean(dim=0)
        self.last_aux_loss = self.num_experts * torch.sum(frac_routed * mean_prob)

        if sorted_inp.is_cuda and sorted_inp.dtype in (torch.bfloat16, torch.float16) and hasattr(torch, "_grouped_mm"):
            offs = torch.cumsum(counts, dim=0, dtype=torch.int32)
            h = F.silu(torch._grouped_mm(sorted_inp, self.w1, offs=offs)) * torch._grouped_mm(sorted_inp, self.w3, offs=offs)
            gathered_out = torch._grouped_mm(h, self.w2, offs=offs) * sorted_w
        else:
            chunks = torch.split(sorted_inp, counts.tolist(), dim=0)
            expert_outs = []
            for e, inp in enumerate(chunks):
                if inp.shape[0] == 0:
                    expert_outs.append(inp)
                else:
                    h = F.silu(inp @ self.w1[e]) * (inp @ self.w3[e])
                    expert_outs.append(h @ self.w2[e])
            gathered_out = torch.cat(expert_outs, dim=0) * sorted_w

        out = torch.zeros_like(flat)
        out.index_add_(0, sorted_tok_ids, gathered_out)
        return out.reshape(bsz, seq_len, dim)


class HolographicMoELayer(nn.Module):
    def __init__(self, dim: int = 1024, hidden_dim: int = 1248, num_experts: int = 16, top_k_experts: int = 2, top_k_lit: int = 32):
        super().__init__()
        self.hybrid = HybridHolographicLiteralLayer(dim=dim, top_k=top_k_lit)
        self.moe_norm = nn.RMSNorm(dim)
        self.moe = SparseSwiGLUMoE(dim=dim, hidden_dim=hidden_dim, num_experts=num_experts, top_k=top_k_experts)

    def forward(self, x: torch.Tensor) -> torch.Tensor:
        x = self.hybrid(x)
        x = x + self.moe(self.moe_norm(x))
        return x


class HolographicMoELM(nn.Module):
    """
    1.14B-Parameter Holographic Sparse-MoE Language Model:
      - 16 layers, dim=1024, 16 SwiGLU experts (top-2 routing)
      - Triton tl.associative_scan O(log L) parallel complex HRR + top-32 literal cache
      - Supports gradient checkpointing + bf16 weights for 16 GB GPU training
    """

    def __init__(
        self,
        vocab_size: int = 2048,
        dim: int = 1024,
        num_layers: int = 16,
        hidden_dim: int = 1248,
        num_experts: int = 16,
        top_k_experts: int = 2,
        top_k_lit: int = 32,
        gradient_checkpointing: bool = True,
    ):
        super().__init__()
        self.vocab_size = vocab_size
        self.dim = dim
        self.gradient_checkpointing = gradient_checkpointing

        self.tok_emb = nn.Embedding(vocab_size, dim)
        nn.init.normal_(self.tok_emb.weight, std=0.02)
        self.layers = nn.ModuleList(
            [
                HolographicMoELayer(
                    dim=dim,
                    hidden_dim=hidden_dim,
                    num_experts=num_experts,
                    top_k_experts=top_k_experts,
                    top_k_lit=top_k_lit,
                )
                for _ in range(num_layers)
            ]
        )
        self.norm_f = nn.RMSNorm(dim)
        self.lm_head = nn.Linear(dim, vocab_size, bias=False)
        self.lm_head.weight = self.tok_emb.weight

    def forward(self, input_ids: torch.Tensor) -> torch.Tensor:
        h = self.tok_emb(input_ids)
        for layer in self.layers:
            if self.gradient_checkpointing and self.training:
                h = torch.utils.checkpoint.checkpoint(layer, h, use_reentrant=False)
            else:
                h = layer(h)
        return self.lm_head(self.norm_f(h))

    def aux_loss(self) -> torch.Tensor:
        losses = [
            layer.moe.last_aux_loss
            for layer in self.layers
            if getattr(layer.moe, "last_aux_loss", None) is not None
        ]
        if not losses:
            return torch.tensor(0.0, device=self.tok_emb.weight.device)
        return torch.stack(losses).mean()

    @torch.no_grad()
    def generate(
        self,
        prompt_ids: torch.Tensor,
        max_new_tokens: int = 96,
        temperature: float = 0.6,
        top_k: int = 20,
    ) -> torch.Tensor:
        self.eval()
        ids = prompt_ids
        for _ in range(max_new_tokens):
            logits = self(ids)[:, -1, :]
            if temperature <= 0.0:
                next_tok = logits.argmax(dim=-1, keepdim=True)
            else:
                logits = logits / temperature
                if top_k > 0:
                    v, _ = torch.topk(logits, min(top_k, logits.size(-1)))
                    logits[logits < v[:, [-1]]] = float("-inf")
                probs = F.softmax(logits, dim=-1)
                next_tok = torch.multinomial(probs, num_samples=1)
            ids = torch.cat([ids, next_tok], dim=1)
        return ids


class SwiGLU(nn.Module):
    def __init__(self, dim: int, hidden_dim: int | None = None):
        super().__init__()
        h_dim = hidden_dim or ((dim * 8) // 3 + 23) // 24 * 24
        self.w1 = nn.Linear(dim, h_dim, bias=False)
        self.w3 = nn.Linear(dim, h_dim, bias=False)
        self.w2 = nn.Linear(h_dim, dim, bias=False)

    def forward(self, x: torch.Tensor) -> torch.Tensor:
        return self.w2(F.silu(self.w1(x)) * self.w3(x))


class HolographicTransformerLayerV3(nn.Module):
    """
    High-capacity v3 layer designed for intelligence emergence:
      - RMSNorm pre-norm residual blocks
      - HybridHolographicLiteralLayer (O(log L) parallel complex HRR + top-K exact literal cache)
      - CausalHolographicMERABulk (strictly causal Poincare ball RG hierarchy)
      - SwiGLU FFN
    """

    def __init__(self, dim: int, num_scales: int = 2, top_k: int = 32, init_decay: float = 0.95):
        super().__init__()
        self.hybrid = HybridHolographicLiteralLayer(dim=dim, top_k=top_k, init_decay=init_decay)
        self.causal_mera = CausalHolographicMERABulk(dim=dim, num_scales=num_scales)
        self.ffn_norm = nn.RMSNorm(dim)
        self.ffn = SwiGLU(dim)

    def forward(self, x: torch.Tensor) -> torch.Tensor:
        x = self.hybrid(x)
        x = self.causal_mera(x)
        x = x + self.ffn(self.ffn_norm(x))
        return x


class HolographicLMv3(nn.Module):
    """
    Scaled Holographic Language Model (v3) with SwiGLU, RMSNorm,
    Hybrid O(log L) HRR + top-K literal cache, Causal MERA, and a gated
    Golay G_24 ECC boundary denoiser.
    """

    def __init__(
        self,
        vocab_size: int = 4096,
        dim: int = 384,
        num_layers: int = 6,
        num_scales: int = 2,
        top_k: int = 32,
        init_decay: float = 0.95,
        gradient_checkpointing: bool = False,
    ):
        super().__init__()
        if dim % 24 != 0:
            raise ValueError(f"dim must be divisible by 24 for Golay ECC, got {dim}")
        self.vocab_size = vocab_size
        self.dim = dim
        self.gradient_checkpointing = gradient_checkpointing

        self.tok_emb = nn.Embedding(vocab_size, dim)
        nn.init.normal_(self.tok_emb.weight, std=0.02)
        self.layers = nn.ModuleList(
            [
                HolographicTransformerLayerV3(
                    dim=dim, num_scales=num_scales, top_k=top_k, init_decay=init_decay
                )
                for _ in range(num_layers)
            ]
        )
        self.boundary_ecc = HolographicGolayECC(dim=dim)
        self.ecc_gate = nn.Parameter(torch.tensor(-2.0))  # starts gentle, learns optimal ECC blend
        self.norm_f = nn.RMSNorm(dim)
        self.lm_head = nn.Linear(dim, vocab_size, bias=False)
        self.lm_head.weight = self.tok_emb.weight

    def forward(self, input_ids: torch.Tensor, prompt_mask: torch.Tensor | None = None) -> torch.Tensor:
        h = self.tok_emb(input_ids)
        if prompt_mask is not None:
            h = h * prompt_mask.unsqueeze(-1)
        for layer in self.layers:
            if getattr(self, "gradient_checkpointing", False) and self.training:
                h = torch.utils.checkpoint.checkpoint(layer, h, use_reentrant=False)
            else:
                h = layer(h)
        ecc_out = self.boundary_ecc(h, hard=False)
        h = h + torch.sigmoid(self.ecc_gate) * (ecc_out - h)
        return self.lm_head(self.norm_f(h))

    def aux_loss(self) -> torch.Tensor:
        losses = [
            layer.moe.last_aux_loss
            for layer in self.layers
            if getattr(layer.moe, "last_aux_loss", None) is not None
        ]
        if not losses:
            return torch.tensor(0.0, device=self.tok_emb.weight.device)
        return torch.stack(losses).mean()

    @torch.no_grad()
    def generate(
        self,
        prompt_ids: torch.Tensor,
        max_new_tokens: int = 96,
        temperature: float = 0.6,
        top_k: int = 20,
    ) -> torch.Tensor:
        self.eval()
        ids = prompt_ids
        for _ in range(max_new_tokens):
            logits = self(ids)[:, -1, :]
            if temperature <= 0.0:
                next_tok = logits.argmax(dim=-1, keepdim=True)
            else:
                logits = logits / temperature
                if top_k > 0:
                    v, _ = torch.topk(logits, min(top_k, logits.size(-1)))
                    logits[logits < v[:, [-1]]] = float("-inf")
                probs = F.softmax(logits, dim=-1)
                next_tok = torch.multinomial(probs, num_samples=1)
            ids = torch.cat([ids, next_tok], dim=1)
        return ids


class SparseSwiGLUMoE(nn.Module):
    """
    16-expert Top-2 Sparse SwiGLU Mixture-of-Experts FFN with:
      1. 24D Golay/Leech geometric router centroids (preventing routing collapse).
      2. Zero-sync torch._grouped_mm CUDA dispatch (with PyTorch split fallback).
    """

    def __init__(self, dim: int, hidden_dim: int = 1248, num_experts: int = 16, top_k: int = 2):
        super().__init__()
        self.dim = dim
        self.num_experts = num_experts
        self.top_k = top_k

        # Anchor expert centroids to maximally separated G_24 codewords in R^24
        cw = generate_extended_golay_codewords()  # (4096, 24)
        step = max(1, len(cw) // num_experts)
        bipolar = torch.from_numpy(1.0 - 2.0 * cw[::step][:num_experts]).float()
        bipolar = F.normalize(bipolar, dim=-1)
        self.register_buffer("leech_centroids", bipolar)  # [E, 24]
        self.router_proj = nn.Linear(dim, 24, bias=False)
        self.router_scale = nn.Parameter(torch.tensor(8.0))

        self.w1 = nn.Parameter(torch.randn(num_experts, dim, hidden_dim) * 0.02)
        self.w3 = nn.Parameter(torch.randn(num_experts, dim, hidden_dim) * 0.02)
        self.w2 = nn.Parameter(torch.randn(num_experts, hidden_dim, dim) * 0.02)
        self.last_aux_loss: torch.Tensor | None = None

    def forward(self, x: torch.Tensor) -> torch.Tensor:
        bsz, seq_len, dim = x.shape
        flat = x.reshape(-1, dim)  # [N, D]
        n_tok = flat.shape[0]

        z24 = F.normalize(self.router_proj(flat).float(), dim=-1)
        logits = torch.matmul(z24, self.leech_centroids.float().T) * self.router_scale.float()
        router_probs = F.softmax(logits, dim=-1)  # [N, E]
        top_vals, top_idx = torch.topk(logits, k=self.top_k, dim=-1)  # [N, K]
        weights = F.softmax(top_vals, dim=-1).to(flat.dtype)  # [N, K]

        flat_experts = top_idx.reshape(-1)  # [N * K]
        flat_weights = weights.reshape(-1, 1)  # [N * K, 1]
        tok_ids = torch.arange(n_tok, device=x.device).unsqueeze(1).expand(-1, self.top_k).reshape(-1)

        order = torch.argsort(flat_experts, stable=False)
        sorted_experts = flat_experts[order]
        sorted_tok_ids = tok_ids[order]
        sorted_inp = flat[sorted_tok_ids]  # [N * K, D]
        sorted_w = flat_weights[order]     # [N * K, 1]

        counts = torch.bincount(sorted_experts, minlength=self.num_experts)
        # Switch-style load-balancing auxiliary loss
        frac_routed = counts.float() / max(1, n_tok * self.top_k)
        mean_prob = router_probs.mean(dim=0)
        self.last_aux_loss = self.num_experts * torch.sum(frac_routed * mean_prob)

        if sorted_inp.is_cuda and sorted_inp.dtype in (torch.bfloat16, torch.float16) and hasattr(torch, "_grouped_mm"):
            offs = torch.cumsum(counts, dim=0, dtype=torch.int32)
            h = F.silu(torch._grouped_mm(sorted_inp, self.w1, offs=offs)) * torch._grouped_mm(sorted_inp, self.w3, offs=offs)
            gathered_out = torch._grouped_mm(h, self.w2, offs=offs) * sorted_w
        else:
            chunks = torch.split(sorted_inp, counts.tolist(), dim=0)
            expert_outs = []
            for e, inp in enumerate(chunks):
                if inp.shape[0] == 0:
                    expert_outs.append(inp)
                else:
                    h = F.silu(inp @ self.w1[e]) * (inp @ self.w3[e])
                    expert_outs.append(h @ self.w2[e])
            gathered_out = torch.cat(expert_outs, dim=0) * sorted_w

        out = torch.zeros_like(flat)
        out.index_add_(0, sorted_tok_ids, gathered_out)
        return out.reshape(bsz, seq_len, dim)


class HolographicMoELayer(nn.Module):
    def __init__(self, dim: int = 1024, hidden_dim: int = 1248, num_experts: int = 16, top_k_experts: int = 2, top_k_lit: int = 32):
        super().__init__()
        self.hybrid = HybridHolographicLiteralLayer(dim=dim, top_k=top_k_lit)
        self.moe_norm = nn.RMSNorm(dim)
        self.moe = SparseSwiGLUMoE(dim=dim, hidden_dim=hidden_dim, num_experts=num_experts, top_k=top_k_experts)

    def forward(self, x: torch.Tensor) -> torch.Tensor:
        x = self.hybrid(x)
        x = x + self.moe(self.moe_norm(x))
        return x


class HolographicMoELM(nn.Module):
    """
    1.14B-Parameter Holographic Sparse-MoE Language Model:
      - 16 layers, dim=1024, 16 SwiGLU experts (top-2 routing)
      - Triton tl.associative_scan O(log L) parallel complex HRR + top-32 literal cache
      - Supports gradient checkpointing + bf16 weights for 16 GB GPU training
    """

    def __init__(
        self,
        vocab_size: int = 2048,
        dim: int = 1024,
        num_layers: int = 16,
        hidden_dim: int = 1248,
        num_experts: int = 16,
        top_k_experts: int = 2,
        top_k_lit: int = 32,
        gradient_checkpointing: bool = True,
    ):
        super().__init__()
        self.vocab_size = vocab_size
        self.dim = dim
        self.gradient_checkpointing = gradient_checkpointing

        self.tok_emb = nn.Embedding(vocab_size, dim)
        nn.init.normal_(self.tok_emb.weight, std=0.02)
        self.layers = nn.ModuleList(
            [
                HolographicMoELayer(
                    dim=dim,
                    hidden_dim=hidden_dim,
                    num_experts=num_experts,
                    top_k_experts=top_k_experts,
                    top_k_lit=top_k_lit,
                )
                for _ in range(num_layers)
            ]
        )
        self.norm_f = nn.RMSNorm(dim)
        self.lm_head = nn.Linear(dim, vocab_size, bias=False)
        self.lm_head.weight = self.tok_emb.weight

    def forward(self, input_ids: torch.Tensor) -> torch.Tensor:
        h = self.tok_emb(input_ids)
        for layer in self.layers:
            if self.gradient_checkpointing and self.training:
                h = torch.utils.checkpoint.checkpoint(layer, h, use_reentrant=False)
            else:
                h = layer(h)
        return self.lm_head(self.norm_f(h))

    def aux_loss(self) -> torch.Tensor:
        losses = [
            layer.moe.last_aux_loss
            for layer in self.layers
            if getattr(layer.moe, "last_aux_loss", None) is not None
        ]
        if not losses:
            return torch.tensor(0.0, device=self.tok_emb.weight.device)
        return torch.stack(losses).mean()

    @torch.no_grad()
    def generate(
        self,
        prompt_ids: torch.Tensor,
        max_new_tokens: int = 96,
        temperature: float = 0.6,
        top_k: int = 20,
    ) -> torch.Tensor:
        self.eval()
        ids = prompt_ids
        for _ in range(max_new_tokens):
            logits = self(ids)[:, -1, :]
            if temperature <= 0.0:
                next_tok = logits.argmax(dim=-1, keepdim=True)
            else:
                logits = logits / temperature
                if top_k > 0:
                    v, _ = torch.topk(logits, min(top_k, logits.size(-1)))
                    logits[logits < v[:, [-1]]] = float("-inf")
                probs = F.softmax(logits, dim=-1)
                next_tok = torch.multinomial(probs, num_samples=1)
            ids = torch.cat([ids, next_tok], dim=1)
        return ids


class HolographicFastLayer(nn.Module):
    """
    High-throughput Holographic layer:
      - HybridHolographicLiteralLayer (O(log L) parallel complex HRR + top-K literal cache)
      - SwiGLU FFN + RMSNorm
    Omits per-layer MERA/Golay overhead for 10x+ faster pretraining throughput.
    """

    def __init__(self, dim: int, top_k: int = 32, init_decay: float = 0.95, dropout: float = 0.0):
        super().__init__()
        self.hybrid = HybridHolographicLiteralLayer(dim=dim, top_k=top_k, init_decay=init_decay)
        self.drop = nn.Dropout(dropout) if dropout > 0.0 else nn.Identity()
        self.ffn_norm = nn.RMSNorm(dim)
        self.ffn = SwiGLU(dim)

    def forward(self, x: torch.Tensor) -> torch.Tensor:
        x = self.hybrid(x)
        x = x + self.drop(self.ffn(self.ffn_norm(x)))
        return x


class HolographicLMFast(nn.Module):
    """
    Streamlined high-throughput Holographic Language Model (10x+ faster training).
    """

    def __init__(
        self,
        vocab_size: int = 2048,
        dim: int = 512,
        num_layers: int = 6,
        top_k: int = 32,
        init_decay: float = 0.95,
        dropout: float = 0.0,
    ):
        super().__init__()
        self.vocab_size = vocab_size
        self.dim = dim
        self.tok_emb = nn.Embedding(vocab_size, dim)
        nn.init.normal_(self.tok_emb.weight, std=0.02)
        self.drop = nn.Dropout(dropout) if dropout > 0.0 else nn.Identity()
        self.layers = nn.ModuleList(
            [
                HolographicFastLayer(dim=dim, top_k=top_k, init_decay=init_decay, dropout=dropout)
                for _ in range(num_layers)
            ]
        )
        self.norm_f = nn.RMSNorm(dim)
        self.lm_head = nn.Linear(dim, vocab_size, bias=False)
        self.lm_head.weight = self.tok_emb.weight

    def forward(self, input_ids: torch.Tensor, prompt_mask: torch.Tensor | None = None) -> torch.Tensor:
        h = self.drop(self.tok_emb(input_ids))
        if prompt_mask is not None:
            h = h * prompt_mask.unsqueeze(-1)
        for layer in self.layers:
            h = layer(h)
        return self.lm_head(self.norm_f(h))

    def aux_loss(self) -> torch.Tensor:
        losses = [
            layer.moe.last_aux_loss
            for layer in self.layers
            if getattr(layer.moe, "last_aux_loss", None) is not None
        ]
        if not losses:
            return torch.tensor(0.0, device=self.tok_emb.weight.device)
        return torch.stack(losses).mean()

    @torch.no_grad()
    def generate(
        self,
        prompt_ids: torch.Tensor,
        max_new_tokens: int = 96,
        temperature: float = 0.6,
        top_k: int = 20,
    ) -> torch.Tensor:
        self.eval()
        ids = prompt_ids
        for _ in range(max_new_tokens):
            logits = self(ids)[:, -1, :]
            if temperature <= 0.0:
                next_tok = logits.argmax(dim=-1, keepdim=True)
            else:
                logits = logits / temperature
                if top_k > 0:
                    v, _ = torch.topk(logits, min(top_k, logits.size(-1)))
                    logits[logits < v[:, [-1]]] = float("-inf")
                probs = F.softmax(logits, dim=-1)
                next_tok = torch.multinomial(probs, num_samples=1)
            ids = torch.cat([ids, next_tok], dim=1)
        return ids


class SparseSwiGLUMoE(nn.Module):
    """
    16-expert Top-2 Sparse SwiGLU Mixture-of-Experts FFN with:
      1. 24D Golay/Leech geometric router centroids (preventing routing collapse).
      2. Zero-sync torch._grouped_mm CUDA dispatch (with PyTorch split fallback).
    """

    def __init__(self, dim: int, hidden_dim: int = 1248, num_experts: int = 16, top_k: int = 2):
        super().__init__()
        self.dim = dim
        self.num_experts = num_experts
        self.top_k = top_k

        # Anchor expert centroids to maximally separated G_24 codewords in R^24
        cw = generate_extended_golay_codewords()  # (4096, 24)
        step = max(1, len(cw) // num_experts)
        bipolar = torch.from_numpy(1.0 - 2.0 * cw[::step][:num_experts]).float()
        bipolar = F.normalize(bipolar, dim=-1)
        self.register_buffer("leech_centroids", bipolar)  # [E, 24]
        self.router_proj = nn.Linear(dim, 24, bias=False)
        self.router_scale = nn.Parameter(torch.tensor(8.0))

        self.w1 = nn.Parameter(torch.randn(num_experts, dim, hidden_dim) * 0.02)
        self.w3 = nn.Parameter(torch.randn(num_experts, dim, hidden_dim) * 0.02)
        self.w2 = nn.Parameter(torch.randn(num_experts, hidden_dim, dim) * 0.02)
        self.last_aux_loss: torch.Tensor | None = None

    def forward(self, x: torch.Tensor) -> torch.Tensor:
        bsz, seq_len, dim = x.shape
        flat = x.reshape(-1, dim)  # [N, D]
        n_tok = flat.shape[0]

        z24 = F.normalize(self.router_proj(flat).float(), dim=-1)
        logits = torch.matmul(z24, self.leech_centroids.float().T) * self.router_scale.float()
        router_probs = F.softmax(logits, dim=-1)  # [N, E]
        top_vals, top_idx = torch.topk(logits, k=self.top_k, dim=-1)  # [N, K]
        weights = F.softmax(top_vals, dim=-1).to(flat.dtype)  # [N, K]

        flat_experts = top_idx.reshape(-1)  # [N * K]
        flat_weights = weights.reshape(-1, 1)  # [N * K, 1]
        tok_ids = torch.arange(n_tok, device=x.device).unsqueeze(1).expand(-1, self.top_k).reshape(-1)

        order = torch.argsort(flat_experts, stable=False)
        sorted_experts = flat_experts[order]
        sorted_tok_ids = tok_ids[order]
        sorted_inp = flat[sorted_tok_ids]  # [N * K, D]
        sorted_w = flat_weights[order]     # [N * K, 1]

        counts = torch.bincount(sorted_experts, minlength=self.num_experts)
        # Switch-style load-balancing auxiliary loss
        frac_routed = counts.float() / max(1, n_tok * self.top_k)
        mean_prob = router_probs.mean(dim=0)
        self.last_aux_loss = self.num_experts * torch.sum(frac_routed * mean_prob)

        if sorted_inp.is_cuda and sorted_inp.dtype in (torch.bfloat16, torch.float16) and hasattr(torch, "_grouped_mm"):
            offs = torch.cumsum(counts, dim=0, dtype=torch.int32)
            h = F.silu(torch._grouped_mm(sorted_inp, self.w1, offs=offs)) * torch._grouped_mm(sorted_inp, self.w3, offs=offs)
            gathered_out = torch._grouped_mm(h, self.w2, offs=offs) * sorted_w
        else:
            chunks = torch.split(sorted_inp, counts.tolist(), dim=0)
            expert_outs = []
            for e, inp in enumerate(chunks):
                if inp.shape[0] == 0:
                    expert_outs.append(inp)
                else:
                    h = F.silu(inp @ self.w1[e]) * (inp @ self.w3[e])
                    expert_outs.append(h @ self.w2[e])
            gathered_out = torch.cat(expert_outs, dim=0) * sorted_w

        out = torch.zeros_like(flat)
        out.index_add_(0, sorted_tok_ids, gathered_out)
        return out.reshape(bsz, seq_len, dim)


class HolographicMoELayer(nn.Module):
    def __init__(self, dim: int = 1024, hidden_dim: int = 1248, num_experts: int = 16, top_k_experts: int = 2, top_k_lit: int = 32):
        super().__init__()
        self.hybrid = HybridHolographicLiteralLayer(dim=dim, top_k=top_k_lit)
        self.moe_norm = nn.RMSNorm(dim)
        self.moe = SparseSwiGLUMoE(dim=dim, hidden_dim=hidden_dim, num_experts=num_experts, top_k=top_k_experts)

    def forward(self, x: torch.Tensor) -> torch.Tensor:
        x = self.hybrid(x)
        x = x + self.moe(self.moe_norm(x))
        return x


class HolographicMoELM(nn.Module):
    """
    1.14B-Parameter Holographic Sparse-MoE Language Model:
      - 16 layers, dim=1024, 16 SwiGLU experts (top-2 routing)
      - Triton tl.associative_scan O(log L) parallel complex HRR + top-32 literal cache
      - Supports gradient checkpointing + bf16 weights for 16 GB GPU training
    """

    def __init__(
        self,
        vocab_size: int = 2048,
        dim: int = 1024,
        num_layers: int = 16,
        hidden_dim: int = 1248,
        num_experts: int = 16,
        top_k_experts: int = 2,
        top_k_lit: int = 32,
        gradient_checkpointing: bool = True,
    ):
        super().__init__()
        self.vocab_size = vocab_size
        self.dim = dim
        self.gradient_checkpointing = gradient_checkpointing

        self.tok_emb = nn.Embedding(vocab_size, dim)
        nn.init.normal_(self.tok_emb.weight, std=0.02)
        self.layers = nn.ModuleList(
            [
                HolographicMoELayer(
                    dim=dim,
                    hidden_dim=hidden_dim,
                    num_experts=num_experts,
                    top_k_experts=top_k_experts,
                    top_k_lit=top_k_lit,
                )
                for _ in range(num_layers)
            ]
        )
        self.norm_f = nn.RMSNorm(dim)
        self.lm_head = nn.Linear(dim, vocab_size, bias=False)
        self.lm_head.weight = self.tok_emb.weight

    def forward(self, input_ids: torch.Tensor) -> torch.Tensor:
        h = self.tok_emb(input_ids)
        for layer in self.layers:
            if self.gradient_checkpointing and self.training:
                h = torch.utils.checkpoint.checkpoint(layer, h, use_reentrant=False)
            else:
                h = layer(h)
        return self.lm_head(self.norm_f(h))

    def aux_loss(self) -> torch.Tensor:
        losses = [
            layer.moe.last_aux_loss
            for layer in self.layers
            if getattr(layer.moe, "last_aux_loss", None) is not None
        ]
        if not losses:
            return torch.tensor(0.0, device=self.tok_emb.weight.device)
        return torch.stack(losses).mean()

    @torch.no_grad()
    def generate(
        self,
        prompt_ids: torch.Tensor,
        max_new_tokens: int = 96,
        temperature: float = 0.6,
        top_k: int = 20,
    ) -> torch.Tensor:
        self.eval()
        ids = prompt_ids
        for _ in range(max_new_tokens):
            logits = self(ids)[:, -1, :]
            if temperature <= 0.0:
                next_tok = logits.argmax(dim=-1, keepdim=True)
            else:
                logits = logits / temperature
                if top_k > 0:
                    v, _ = torch.topk(logits, min(top_k, logits.size(-1)))
                    logits[logits < v[:, [-1]]] = float("-inf")
                probs = F.softmax(logits, dim=-1)
                next_tok = torch.multinomial(probs, num_samples=1)
            ids = torch.cat([ids, next_tok], dim=1)
        return ids

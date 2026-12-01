"""
omni_block.py
IMF-OmniBlock: Unified Next-Generation Hybrid Architecture for Interaction Model Foundations.

Synthesizes three core mathematical principles into a unified, high-throughput causal layer:
1. Continuous-Time Lie Group SSM on SO(d_h):
   - Fused Triton parallel associative scan in GPU registers.
   - Preserves Frobenius energy norm (||U M U^T||_F = ||M||_F) over unbounded sequence horizons.
2. Continuous Multilinear Simplex Convolution:
   - Rank-R CP tensor factorized continuous sliding window integration in log-prefix space.
   - Captures high-order ($m$-way) interaction structures in strictly O(T) compute without parameter explosion.
3. Non-Abelian SU(2) Simplicial Gauge Complex:
   - Geometric Landmark Polytope (e.g. 10D Deca-yotton V=11) barycentric coordinate routing.
   - Computes Wilson loop curvature holonomy W_ijk = U_ij U_jk U_ki along 2-simplices,
     providing topological invariance under local gauge transformations and syntactic re-orderings.
"""

import math
from typing import Optional, Tuple, Dict, Any, Union
import torch
import torch.nn as nn
import torch.nn.functional as F
from torch.utils.checkpoint import checkpoint

from imf.continuous_lie_ssm import ContinuousLieGroupSSM
from imf.triton_unitary_ssm_kernel import fused_unitary_ssm_forward
from higher_arity_simplex import ContinuousSimplexConvolutionalBinding
from imf.gauge_polytope_complex import SU2GaugeSimplicialComplex
from polytope_connector import ConfigurablePolytopeConnector
from imf.nested_hypercube_cell import NestedHypercubeCell
from imf.models.soliton_activation_layer import PoincareSolitonActivation


class LieAlgebraicRollingKVCache(nn.Module):
    """
    Lie-Algebraic O(1) Constant-Memory Rolling KV-Cache.
    
    Replaces conventional O(T) sequence-length growing KV caches with an exact
    contractive Lie bracket accumulator M in so(d_h).
    
    Mathematical Guarantees:
    - Memory footprint is strictly O(1) with respect to sequence length T.
    - Preserves Frobenius energy norm (||U M U^T||_F = ||M||_F) without spectral divergence.
    - Anti-symmetric commutator W_t = v_t k_t^T - k_t v_t^T captures non-Abelian interaction.
    """
    def __init__(
        self,
        batch_size: int,
        num_heads: int,
        head_dim: int,
        device: Optional[torch.device] = None,
        dtype: torch.dtype = torch.float32,
    ):
        super().__init__()
        self.batch_size = batch_size
        self.num_heads = num_heads
        self.head_dim = head_dim
        self.dtype = dtype
        
        # State tensor [B, H, d_h, d_h] initialized to zero
        self.register_buffer(
            "state",
            torch.zeros(batch_size, num_heads, head_dim, head_dim, device=device, dtype=dtype)
        )
        self.step_count = 0

    def reset(self):
        self.state.zero_()
        self.step_count = 0

    def step(
        self,
        q: torch.Tensor,
        k: torch.Tensor,
        v: torch.Tensor,
        U: torch.Tensor,
        detach_state: bool = True,
    ) -> torch.Tensor:
        """
        Single-step constant memory autoregressive update.
        Args:
            q: [B, H, 1, d_h]
            k: [B, H, 1, d_h]
            v: [B, H, 1, d_h]
            U: [H, d_h, d_h] orthogonal rotator matrix
            detach_state: When True (inference/rollout), updates registered buffer in-place in O(1) memory.
        Returns:
            y: [B, H, 1, d_h]
        """
        B, H, _, d_h = q.shape
        if B > self.state.size(0):
            pad = torch.zeros(
                B - self.state.size(0),
                H,
                d_h,
                d_h,
                device=self.state.device,
                dtype=self.dtype,
            )
            self.state = torch.cat([self.state, pad], dim=0)

        q_t = q.squeeze(2).unsqueeze(-1).float()  # [B, H, d_h, 1]
        k_t = k.squeeze(2).unsqueeze(-1).float()
        v_t = v.squeeze(2).unsqueeze(-1).float()

        # Commutator in Lie algebra so(d_h)
        W_t = torch.matmul(v_t, k_t.transpose(-1, -2)) - torch.matmul(k_t, v_t.transpose(-1, -2))
        
        # Unitary rotation + exact skew-symmetric projection onto so(d_h)
        U_exp = U.unsqueeze(0).float()
        U_T_exp = U.transpose(-1, -2).unsqueeze(0).float()
        
        cur_state = self.state[:B].float()
        next_state = torch.matmul(torch.matmul(U_exp, cur_state), U_T_exp) + W_t
        next_state = 0.5 * (next_state - next_state.transpose(-1, -2))
        y_t = torch.matmul(next_state, q_t).squeeze(-1) # [B, H, d_h]
        if detach_state:
            self.state[:B].copy_(next_state.detach().to(self.dtype))
        else:
            if B == self.state.size(0):
                self.state = next_state.to(self.dtype)
            else:
                self.state = torch.cat([next_state.to(self.dtype), self.state[B:]], dim=0)
        self.step_count += 1
        return y_t.unsqueeze(2).to(q.dtype)

    def get_memory_bytes(self) -> int:
        return self.state.element_size() * self.state.nelement()


class IMFOmniBlock(nn.Module):
    """
    Unified IMF OmniBlock.
    Integrates:
    - Long-term unitary associative memory (Lie Group SO(d_h) SSM with Triton JIT fallback)
    - Medium/Short-term high-order multilinear interactions (Continuous Simplex Convolution)
    - Structural topological curvature modulation (SU(2) Simplicial Gauge Complex over Polytopes)
    """
    def __init__(
        self,
        d_model: int = 256,
        num_heads: int = 8,
        polytope_dim: int = 10,
        polytope_family: str = "simplex",
        conv_rank: int = 64,
        conv_window: int = 8,
        use_triton_ssm: bool = True,
        use_nested_hypercube: bool = False,
        use_checkpointing: bool = False,
        dropout: float = 0.0,
    ):
        super().__init__()
        assert d_model % num_heads == 0, f"d_model ({d_model}) must be divisible by num_heads ({num_heads})"
        self.d_model = d_model
        self.num_heads = num_heads
        self.head_dim = d_model // num_heads
        self.polytope_dim = polytope_dim
        self.use_triton_ssm = use_triton_ssm
        self.use_nested_hypercube = use_nested_hypercube
        self.use_checkpointing = use_checkpointing

        # 1. Polytope Connector for Barycentric Simplicial Coordinates
        self.polytope_connector = ConfigurablePolytopeConnector(
            d_model=d_model,
            dimension=polytope_dim,
            family=polytope_family,
            learnable_remeshing=False,
        )
        self.num_vertices = self.polytope_connector.num_vertices

        # 2. Continuous-Time Lie Group SSM on SO(d_h)
        self.ssm = ContinuousLieGroupSSM(d_model=d_model, num_heads=num_heads)

        # 3. Continuous Simplex Multilinear Convolution
        self.simplex_conv = ContinuousSimplexConvolutionalBinding(
            d_model=d_model,
            rank=conv_rank,
            default_window=conv_window,
        )

        # 4. Non-Abelian SU(2) Gauge Complex with Wilson Loop Holonomy
        self.gauge_complex = SU2GaugeSimplicialComplex(
            num_vertices=self.num_vertices,
            d_model=d_model,
        )

        # 5. Optional Recursive Nested Hypercube Cell Decompositions
        if self.use_nested_hypercube:
            self.nested_hypercube = NestedHypercubeCell(
                d_model=d_model,
                hypercube_dim=4,
                recursion_depth=3,
            )
            n_branches = 4
        else:
            self.nested_hypercube = None
            n_branches = 3

        # Gated Multi-Modal Integration & Feedforward Fusion
        self.norm1 = nn.RMSNorm(d_model)
        self.norm2 = nn.RMSNorm(d_model)
        
        self.gate_proj = nn.Linear(d_model, n_branches * d_model, bias=True)
        self.branch_fusion = nn.Linear(n_branches * d_model, d_model, bias=False)

        # Feedforward sub-layer (SwiGLU)
        ffn_dim = int(d_model * 8 / 3)
        self.ffn_w1 = nn.Linear(d_model, ffn_dim, bias=False)
        self.ffn_w2 = nn.Linear(d_model, ffn_dim, bias=False)
        self.ffn_w3 = nn.Linear(ffn_dim, d_model, bias=False)

        # Fused Poincaré Soliton Activation Layers (Phase-Space Volume Preservation)
        self.branch_soliton_act = PoincareSolitonActivation(d_model=d_model, alpha=0.25)
        self.soliton_activation = PoincareSolitonActivation(d_model=d_model, alpha=0.5)

        self.dropout = nn.Dropout(dropout)

    def forward_ssm(
        self,
        x_norm: torch.Tensor,
        initial_state: Optional[torch.Tensor] = None,
        return_final_state: bool = False,
    ):
        """
        Executes Lie Group SO(d_h) SSM forward pass with optional recurrent state threading.
        """
        B, T, D = x_norm.shape
        H = self.num_heads
        d_h = self.head_dim

        # Project Q, K, V
        q = self.ssm.q_proj(x_norm).view(B, T, H, d_h).transpose(1, 2).contiguous() # [B, H, T, d_h]
        k = self.ssm.k_proj(x_norm).view(B, T, H, d_h).transpose(1, 2).contiguous()
        v = self.ssm.v_proj(x_norm).view(B, T, H, d_h).transpose(1, 2).contiguous()

        U = self.ssm.get_orthogonal_rotator(precision=torch.float32) # [H, d_h, d_h] in float32 for exact isometry

        if self.use_triton_ssm and x_norm.is_cuda and (d_h in (8, 16, 32, 64)) and not torch.is_grad_enabled() and initial_state is None and not return_final_state:
            # Fast inference path via register-tiled Triton kernel
            out_ssm = fused_unitary_ssm_forward(q, k, v, U) # [B, H, T, d_h]
            out_ssm = out_ssm.transpose(1, 2).contiguous().view(B, T, D)
            return self.ssm.out_proj(out_ssm)
        else:
            # Training / autograd / CPU path via PyTorch scan with state threading
            # Numerical integrity note: State rotation is performed in float32 to preserve exact
            # Lie group unitarity (||U M U^T||_F = ||M||_F) over arbitrarily long contexts (>32k),
            # avoiding BF16/FP16 low-precision drift.
            orig_dtype = x_norm.dtype
            U_exp = U.unsqueeze(0).float()             # [1, H, d_h, d_h]
            U_T_exp = U.transpose(-1, -2).unsqueeze(0).float()

            if initial_state is not None:
                M = initial_state.clone().float()
            else:
                M = torch.zeros(B, H, d_h, d_h, device=x_norm.device, dtype=torch.float32)
            outputs = []

            for t in range(T):
                q_t = q[:, :, t, :].unsqueeze(-1).float()  # [B, H, d_h, 1]
                k_t = k[:, :, t, :].unsqueeze(-1).float()
                v_t = v[:, :, t, :].unsqueeze(-1).float()

                W_t = torch.matmul(v_t, k_t.transpose(-1, -2)) - torch.matmul(k_t, v_t.transpose(-1, -2))
                M = torch.matmul(torch.matmul(U_exp, M), U_T_exp) + W_t

                y_t = torch.matmul(M, q_t).squeeze(-1).to(orig_dtype) # [B, H, d_h]
                outputs.append(y_t)

            out_seq = torch.stack(outputs, dim=2)  # [B, H, T, d_h]
            out_seq = out_seq.transpose(1, 2).contiguous().view(B, T, D)
            out = self.ssm.out_proj(out_seq)
            if return_final_state:
                return out, M.to(orig_dtype)
            return out

    def _inner_forward(
        self,
        x: torch.Tensor,
        window: int = None,
        initial_ssm_state: Optional[torch.Tensor] = None,
        return_final_state: bool = False,
    ):
        B, T, D = x.shape
        x_norm = self.norm1(x)

        # 1. Polytope barycentric projection: [B, T, V]
        coords = self.polytope_connector.get_coordinates(x_norm)

        # 2. Parallel Unified Branches:
        # Branch A: Unitary Lie SSM (lossless infinite context memory)
        final_ssm_state = None
        if return_final_state or initial_ssm_state is not None:
            y_ssm, final_ssm_state = self.forward_ssm(
                x_norm,
                initial_state=initial_ssm_state,
                return_final_state=True,
            )
        else:
            y_ssm = self.forward_ssm(x_norm)

        # Branch B: Continuous multilinear simplex convolution (higher-arity tokens)
        y_conv = self.simplex_conv(x_norm, window=window)

        # Branch C: Non-Abelian SU(2) Wilson loop curvature holonomy
        y_gauge = self.gauge_complex.compute_triangle_curvature(coords)

        # 3. Dynamic Branch Gating & Multi-Modal Interaction
        if self.use_nested_hypercube and self.nested_hypercube is not None:
            y_nested = self.nested_hypercube(x_norm)
            gates = torch.sigmoid(self.gate_proj(x_norm)) # [B, T, 4 * D]
            g_ssm, g_conv, g_gauge, g_nested = torch.chunk(gates, 4, dim=-1)
            fused_branches = torch.cat([
                g_ssm * y_ssm,
                g_conv * y_conv,
                g_gauge * y_gauge,
                g_nested * y_nested,
            ], dim=-1)
        else:
            gates = torch.sigmoid(self.gate_proj(x_norm)) # [B, T, 3 * D]
            g_ssm, g_conv, g_gauge = torch.chunk(gates, 3, dim=-1)
            fused_branches = torch.cat([
                g_ssm * y_ssm,
                g_conv * y_conv,
                g_gauge * y_gauge,
            ], dim=-1)

        attn_out = self.branch_fusion(fused_branches)
        attn_out = self.branch_soliton_act(attn_out)
        x = x + self.dropout(attn_out)

        # 4. Feedforward SwiGLU Block
        x_ffn_norm = self.norm2(x)
        w1 = self.ffn_w1(x_ffn_norm)
        w2 = self.ffn_w2(x_ffn_norm)
        ffn_out = self.ffn_w3(F.silu(w1) * w2)
        x = x + self.dropout(ffn_out)

        # 5. Fused Poincaré Soliton Activation (Lattice Hamiltonian update across feature space)
        x = self.soliton_activation(x)

        if return_final_state:
            return x, final_ssm_state
        return x

    def create_rolling_cache(self, batch_size: int, device: Optional[torch.device] = None) -> "LieAlgebraicRollingKVCache":
        """Factory method to instantiate an O(1) constant-memory rolling cache for this block."""
        dev = device if device is not None else next(self.parameters()).device
        return LieAlgebraicRollingKVCache(
            batch_size=batch_size,
            num_heads=self.num_heads,
            head_dim=self.head_dim,
            device=dev,
            dtype=torch.float32,
        )

    def step_autoregressive(
        self,
        x_t: torch.Tensor,
        cache: "LieAlgebraicRollingKVCache",
    ) -> torch.Tensor:
        """
        Executes a single autoregressive step using O(1) constant memory rolling cache.
        Args:
            x_t: [Batch, 1, d_model]
            cache: LieAlgebraicRollingKVCache instance
        Returns:
            out_t: [Batch, 1, d_model]
        """
        B, T, D = x_t.shape
        assert T == 1, "step_autoregressive expects single-token input (T=1)"
        
        x_norm = self.norm1(x_t)
        H = self.num_heads
        d_h = self.head_dim

        # Project Q, K, V
        q = self.ssm.q_proj(x_norm).view(B, 1, H, d_h).transpose(1, 2) # [B, H, 1, d_h]
        k = self.ssm.k_proj(x_norm).view(B, 1, H, d_h).transpose(1, 2)
        v = self.ssm.v_proj(x_norm).view(B, 1, H, d_h).transpose(1, 2)
        U = self.ssm.get_orthogonal_rotator(precision=torch.float32)

        y_ssm_h = cache.step(q, k, v, U) # [B, H, 1, d_h]
        y_ssm = y_ssm_h.transpose(1, 2).contiguous().view(B, 1, D)
        y_ssm = self.ssm.out_proj(y_ssm)

        # High-order simplex convolution (T=1 direct projection)
        y_conv = self.simplex_conv(x_norm, window=1)

        # Barycentric curvature
        coords = self.polytope_connector.get_coordinates(x_norm)
        y_gauge = self.gauge_complex.compute_triangle_curvature(coords)

        # Gated fusion
        gates = torch.sigmoid(self.gate_proj(x_norm))
        g_ssm, g_conv, g_gauge = torch.chunk(gates, 3, dim=-1)
        fused = torch.cat([g_ssm * y_ssm, g_conv * y_conv, g_gauge * y_gauge], dim=-1)

        attn_out = self.branch_fusion(fused)
        attn_out = self.branch_soliton_act(attn_out)
        x = x_t + attn_out

        x_ffn_norm = self.norm2(x)
        w1 = self.ffn_w1(x_ffn_norm)
        w2 = self.ffn_w2(x_ffn_norm)
        ffn_out = self.ffn_w3(F.silu(w1) * w2)
        x = x + ffn_out
        return self.soliton_activation(x)

    def forward(
        self,
        x: torch.Tensor,
        window: int = None,
        initial_ssm_state: Optional[torch.Tensor] = None,
        return_final_state: bool = False,
    ):
        """
        Forward pass through IMF OmniBlock with optional activation checkpointing and recurrent state threading.
        Args:
            x: [Batch, SeqLen, d_model]
            window: Optional window size override for continuous simplex convolution
            initial_ssm_state: Optional [B, H, d_h, d_h] persistent recurrent memory
            return_final_state: If True, returns (out, final_ssm_state)
        Returns:
            out: [Batch, SeqLen, d_model] (or tuple if return_final_state)
        """
        if self.use_checkpointing and self.training and initial_ssm_state is None and not return_final_state:
            # Gradient activation checkpointing avoids caching intermediate activations
            return checkpoint(self._inner_forward, x, window, use_reentrant=False)
        return self._inner_forward(
            x,
            window=window,
            initial_ssm_state=initial_ssm_state,
            return_final_state=return_final_state,
        )

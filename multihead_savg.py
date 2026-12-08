"""
multihead_savg.py
Multi-Head Symmetric-Antisymmetric Virtual Grid Attention (MH-SAVG).
Batches multiple heads over the fused Triton JIT kernel and allows heads to
specialize in symmetric vs. antisymmetric relational routing.
"""

import math
import torch
import torch.nn as nn
import torch.nn.functional as F

from triton_savg_kernel import SAVGScanFunction, HAS_TRITON
from polytope_connector import ConfigurablePolytopeConnector


def _apply_rope(x: torch.Tensor, offset: int = 0) -> torch.Tensor:
    """Apply rotary position embeddings to [..., T, d] (or [..., d] when T=1)."""
    d = x.shape[-1]
    half = d // 2
    if half == 0:
        return x
    seq_len = x.shape[-2] if x.ndim >= 3 else 1
    pos = torch.arange(offset, offset + seq_len, device=x.device, dtype=torch.float32)
    inv_freq = 1.0 / (10000.0 ** (torch.arange(0, half, device=x.device, dtype=torch.float32) / half))
    freqs = torch.outer(pos, inv_freq)
    cos = freqs.cos().to(x.dtype)
    sin = freqs.sin().to(x.dtype)
    if x.ndim == 4:
        cos = cos.unsqueeze(0).unsqueeze(0)
        sin = sin.unsqueeze(0).unsqueeze(0)
    elif x.ndim == 3:
        cos = cos.squeeze(0).unsqueeze(0) if seq_len == 1 else cos.unsqueeze(0)
        sin = sin.squeeze(0).unsqueeze(0) if seq_len == 1 else sin.unsqueeze(0)
    x1, x2 = x[..., :half], x[..., half:2 * half]
    rot = torch.cat([x1 * cos - x2 * sin, x1 * sin + x2 * cos], dim=-1)
    return torch.cat([rot, x[..., 2 * half:]], dim=-1) if 2 * half < d else rot


class AutocastRMSNorm(nn.RMSNorm):
    """RMSNorm that casts weight to input dtype so PyTorch dispatches to its fused CUDA kernel under autocast."""
    def forward(self, x: torch.Tensor) -> torch.Tensor:
        w = self.weight.to(x.dtype) if (self.weight is not None and self.weight.dtype != x.dtype) else self.weight
        return F.rms_norm(x, self.normalized_shape, w, self.eps).to(x.dtype)


class MultiHeadSAVGLayer(nn.Module):
    """
    Multi-Head SAVG Layer:
    Projects input into H heads of dimension D_head, scans all H heads concurrently
    via the fused Triton kernel, and projects back to d_model.
    """
    def __init__(
        self,
        d_model: int,
        num_heads: int = 4,
        preset: str = "decayotton_orthoplex",
        gamma_s: float = 0.999,
        gamma_a: float = 0.990,
        per_token_gamma: bool = False,
        init_gamma_s: float = 0.95,
        init_gamma_a: float = 0.90,
        erase: bool = False,
        qk_norm: bool = False,
        rope: bool = False,
        wy_chunked: bool = False,
        decoupled_write: bool = False,
        sym_only: bool = False,
    ):
        super().__init__()
        if erase and not per_token_gamma:
            raise ValueError("erase=True requires per_token_gamma=True")
        if wy_chunked and not per_token_gamma:
            raise ValueError("wy_chunked=True requires per_token_gamma=True")
        assert d_model % num_heads == 0, "d_model must be divisible by num_heads"
        self.d_model = d_model
        self.num_heads = num_heads
        self.d_head = d_model // num_heads
        self.gamma_s = gamma_s
        self.gamma_a = gamma_a
        # per_token_gamma=False (default) keeps the constant gamma_s/gamma_a and the original state_dict.
        # True: per-head, per-token decays from `gamma_head` (gamma_s/gamma_a arguments then unused).
        self.per_token_gamma = per_token_gamma
        # erase=True (needs per_token_gamma): per-head, per-token delta-rule erase strength from `beta_head`
        # (imf/savg_erase.py); no new parameters when False.
        self.erase = erase
        self.wy_chunked = wy_chunked
        self.decoupled_write = decoupled_write
        self.sym_only = sym_only

        self.W_u = nn.Linear(d_model, d_model, bias=False)
        self.W_v = nn.Linear(d_model, d_model, bias=False)
        self.W_q = nn.Linear(d_model, d_model, bias=False)
        self.W_gate = nn.Linear(d_model, d_model, bias=True)
        self.out_proj = nn.Linear(d_model, d_model, bias=False)

        self.connector = ConfigurablePolytopeConnector(d_model, preset=preset)
        nn.init.zeros_(self.W_gate.bias)

        if per_token_gamma:
            from imf.savg_pertoken_gamma import make_gamma_head
            self.gamma_head = make_gamma_head(d_model, num_heads, init_gamma_s, init_gamma_a)
        if erase:
            self.beta_head = nn.Linear(d_model, num_heads)
        if decoupled_write:
            self.write_head = nn.Linear(d_model, num_heads)
        self.qk_norm = qk_norm
        self.rope = rope
        if qk_norm:
            self.q_norm = AutocastRMSNorm(self.d_head)
            self.k_norm = AutocastRMSNorm(self.d_head)

    def forward(self, x: torch.Tensor, use_triton: bool = True, v0: torch.Tensor | None = None, v_res_alpha: torch.Tensor | None = None) -> torch.Tensor:
        B, T, D = x.shape
        H = self.num_heads
        d = self.d_head

        # 1. Linear projections
        U = self.W_u(x).view(B, T, H, d).transpose(1, 2)  # [B, H, T, d]
        V = self.W_v(x).view(B, T, H, d).transpose(1, 2)  # [B, H, T, d]
        if v0 is not None and v_res_alpha is not None:
            V = V + torch.sigmoid(v_res_alpha) * v0
        Q = self.W_q(x).view(B, T, H, d).transpose(1, 2)  # [B, H, T, d]
        if getattr(self, "qk_norm", False):
            U = self.k_norm(U)
            Q = self.q_norm(Q)
        if getattr(self, "rope", False):
            U = _apply_rope(U)
            Q = _apply_rope(Q)

        # 2. Reshape for batched Triton execution: (B * H, T, d)
        U_flat = U.reshape(B * H, T, d)
        V_flat = V.reshape(B * H, T, d)
        Q_flat = Q.reshape(B * H, T, d)

        # 3. Polytope modulation (broadcast across heads, optionally scaled by decoupled GDN-2 write gate)
        grid_mod = self.connector.compute_grid_modulation(x).squeeze(-1).squeeze(-1)  # [B, T]
        if getattr(self, "decoupled_write", False):
            w_gate = torch.sigmoid(self.write_head(x)).transpose(1, 2)  # [B, H, T]
            grid_mod_flat = (grid_mod.unsqueeze(1) * w_gate).reshape(B * H, T)
        else:
            grid_mod_flat = grid_mod.unsqueeze(1).expand(B, H, T).reshape(B * H, T)

        # 4. Fused SAVG Scan across all heads
        if self.per_token_gamma:
            from imf.savg_pertoken_gamma import savg_scan_pertoken
            gam = torch.sigmoid(self.gamma_head(x)).view(B, T, H, 2)
            gs = gam[..., 0].transpose(1, 2).reshape(B * H, T)
            ga = gam[..., 1].transpose(1, 2).reshape(B * H, T)
            use_wy = getattr(self, "wy_chunked", False) or getattr(self, "sym_only", False)
            if use_wy:
                from imf.savg_wy_chunked import savg_scan_wy_chunked
                beta = torch.sigmoid(self.beta_head(x)).transpose(1, 2).reshape(B * H, T) if self.erase else torch.zeros_like(gs)
                out_scan = savg_scan_wy_chunked(
                    U_flat, V_flat, Q_flat, grid_mod_flat, gs, ga, beta, sym_only=getattr(self, "sym_only", False)
                ).to(x.dtype)
            elif self.erase:
                from imf.savg_erase import savg_scan_erase
                beta = torch.sigmoid(self.beta_head(x)).transpose(1, 2).reshape(B * H, T)
                out_scan = savg_scan_erase(U_flat, V_flat, Q_flat, grid_mod_flat, gs, ga, beta, use_triton).to(x.dtype)
            else:
                out_scan = savg_scan_pertoken(U_flat, V_flat, Q_flat, grid_mod_flat, gs, ga, use_triton)
        else:
            out_scan = SAVGScanFunction.apply(
                U_flat, V_flat, Q_flat, grid_mod_flat, self.gamma_s, self.gamma_a, use_triton
            )  # [B * H, T, d]

        # 5. Restore multi-head structure: [B, T, H * d] = [B, T, D]
        out_scan = out_scan.view(B, H, T, d).transpose(1, 2).reshape(B, T, D)

        # 6. Gated projection
        gate = torch.sigmoid(self.W_gate(x))
        return self.out_proj(gate * out_scan)

    def init_state(self, batch_size: int, device: torch.device, dtype=torch.float32, state_quant: str = "none"):
        """Initializes constant recurrent state tensors across all heads: [B, H, d, d] (or physical PackedRecurrentState)."""
        H, d = self.num_heads, self.d_head
        if state_quant not in ("none", "", None):
            from imf.packed_recurrent_state import PackedRecurrentState
            return PackedRecurrentState.zeros(batch_size, H, d, device=device, mode=state_quant, logical_dtype=dtype)
        S = torch.zeros(batch_size, H, d, d, device=device, dtype=dtype)
        A = torch.zeros(batch_size, H, d, d, device=device, dtype=dtype)
        return S, A

    @staticmethod
    def _quantize_state_int8(S: torch.Tensor, A: torch.Tensor) -> tuple[torch.Tensor, torch.Tensor]:
        return MultiHeadSAVGLayer._quantize_state(S, A, mode="int8")

    @staticmethod
    def _quantize_state(S: torch.Tensor, A: torch.Tensor, mode: str = "int8") -> tuple[torch.Tensor, torch.Tensor]:
        if mode in ("none", "", None):
            return S, A
        if mode == "int4":
            def _q4(t: torch.Tensor) -> torch.Tensor:
                scale = t.abs().amax(dim=(-2, -1), keepdim=True).clamp(min=1e-8) / 7.0
                return torch.round(t / scale).clamp(-7.0, 7.0) * scale
            return _q4(S), _q4(A)
        if mode == "fp8":
            def _qfp8(t: torch.Tensor) -> torch.Tensor:
                scale = t.abs().amax(dim=(-2, -1), keepdim=True).clamp(min=1e-8) / 448.0
                scaled = (t / scale).clamp(-448.0, 448.0)
                if hasattr(torch, "float8_e4m3fn"):
                    return scaled.to(torch.float8_e4m3fn).to(t.dtype) * scale
                return torch.round(scaled * 8.0) / 8.0 * scale
            return _qfp8(S), _qfp8(A)
        def _q8(t: torch.Tensor) -> torch.Tensor:
            scale = t.abs().amax(dim=(-2, -1), keepdim=True).clamp(min=1e-8) / 127.0
            return torch.round(t / scale).clamp(-127.0, 127.0) * scale
        return _q8(S), _q8(A)

    def step(
        self,
        x_t: torch.Tensor,
        state,
        use_triton: bool = True,
        int8_state: bool = False,
        v0_t: torch.Tensor | None = None,
        v_res_alpha: torch.Tensor | None = None,
        state_quant: str = "none",
        physical_state: bool = False,
    ):
        """
        O(1) Streaming Multi-Head Autoregressive Step.
        Supports both FP32 tuple `(S, A)` and physical `PackedRecurrentState` (`fp8`, `int8`, `int4x2`).
        """
        from imf.packed_recurrent_state import PackedRecurrentState
        from imf.triton_packed_savg_step import can_use_triton_packed_step, triton_packed_savg_step

        B, D = x_t.shape
        H, d = self.num_heads, self.d_head
        u_t = self.W_u(x_t).view(B, H, d)
        v_t = self.W_v(x_t).view(B, H, d)
        if v0_t is not None and v_res_alpha is not None:
            v_t = v_t + torch.sigmoid(v_res_alpha) * v0_t
        q_t = self.W_q(x_t).view(B, H, d)
        if getattr(self, "qk_norm", False):
            u_t = self.k_norm(u_t)
            q_t = self.q_norm(q_t)
        if getattr(self, "rope", False):
            u_t = _apply_rope(u_t)
            q_t = _apply_rope(q_t)
        g_t = self.connector.compute_grid_modulation(x_t.unsqueeze(1)).squeeze(1).squeeze(-1)  # [B, 1]
        if getattr(self, "decoupled_write", False):
            g_bh_mat = g_t * torch.sigmoid(self.write_head(x_t))  # [B, H]
        else:
            g_bh_mat = g_t.reshape(B, 1).expand(B, H)

        if isinstance(state, PackedRecurrentState):
            q_mode = state_quant if state_quant not in ("none", "", None) else state.mode
            if (
                use_triton
                and q_mode == state.mode
                and can_use_triton_packed_step(state, d)
                and not torch.compiler.is_compiling()
            ):
                if self.per_token_gamma:
                    gam = torch.sigmoid(self.gamma_head(x_t)).view(B, H, 2)
                    gs_bh, ga_bh = gam[..., 0], gam[..., 1]
                else:
                    gs_bh = torch.full((B, H), self.gamma_s, device=x_t.device, dtype=torch.float32)
                    ga_bh = torch.full((B, H), self.gamma_a, device=x_t.device, dtype=torch.float32)
                beta_bh = torch.sigmoid(self.beta_head(x_t)) if self.erase else None
                out_bh, next_packed = triton_packed_savg_step(
                    u_t,
                    v_t,
                    q_t,
                    g_bh_mat,
                    gs_bh,
                    ga_bh,
                    beta_bh,
                    state,
                    has_erase=self.erase,
                    sym_only=getattr(self, "sym_only", False),
                )
                gate_t = torch.sigmoid(self.W_gate(x_t))
                return self.out_proj(gate_t * out_bh.reshape(B, D)), next_packed

            S_prev, A_prev = state.unpack(dtype=torch.float32)
            pack_output = q_mode != "none"
        else:
            q_mode = state_quant if state_quant not in ("none", "", None) else ("int8" if int8_state else "none")
            S_prev, A_prev = state  # [B, H, d, d]
            pack_output = physical_state and (q_mode != "none")

        def _finalize_state(nS: torch.Tensor, nA: torch.Tensor):
            if pack_output:
                return PackedRecurrentState.pack(nS, nA, mode=q_mode)
            if q_mode != "none":
                return self._quantize_state(nS, nA, mode=q_mode)
            return (nS, nA)

        use_wy = getattr(self, "wy_chunked", False) or getattr(self, "sym_only", False)
        if self.per_token_gamma and use_wy:
            from imf.savg_wy_chunked import savg_step_wy
            gam = torch.sigmoid(self.gamma_head(x_t)).view(B, H, 2)
            beta_t = torch.sigmoid(self.beta_head(x_t)) if self.erase else torch.zeros(B, H, device=x_t.device, dtype=x_t.dtype)
            out_f, S_f, A_f = savg_step_wy(
                u_t.reshape(B * H, d), v_t.reshape(B * H, d), q_t.reshape(B * H, d), g_bh_mat.reshape(B * H),
                gam[..., 0].reshape(B * H), gam[..., 1].reshape(B * H), beta_t.reshape(B * H),
                S_prev.reshape(B * H, d, d), A_prev.reshape(B * H, d, d),
                sym_only=getattr(self, "sym_only", False),
            )
            gate_t = torch.sigmoid(self.W_gate(x_t))
            next_S, next_A = S_f.view(B, H, d, d), A_f.view(B, H, d, d)
            return (self.out_proj(gate_t * out_f.view(B, D)), _finalize_state(next_S, next_A))

        if self.erase:
            from imf.savg_erase import savg_step_erase
            gam = torch.sigmoid(self.gamma_head(x_t)).view(B, H, 2)
            beta_t = torch.sigmoid(self.beta_head(x_t))  # [B, H]
            out_f, S_f, A_f = savg_step_erase(
                u_t.reshape(B * H, d), v_t.reshape(B * H, d), q_t.reshape(B * H, d), g_bh_mat.reshape(B * H),
                gam[..., 0].reshape(B * H), gam[..., 1].reshape(B * H), beta_t.reshape(B * H),
                S_prev.reshape(B * H, d, d), A_prev.reshape(B * H, d, d),
            )
            gate_t = torch.sigmoid(self.W_gate(x_t))
            next_S, next_A = S_f.view(B, H, d, d), A_f.view(B, H, d, d)
            return (self.out_proj(gate_t * out_f.view(B, D)), _finalize_state(next_S, next_A))

        # PyTorch multi-head recurrence step
        sym_inc = 0.5 * (torch.matmul(u_t.unsqueeze(-1), v_t.unsqueeze(-2)) + torch.matmul(v_t.unsqueeze(-1), u_t.unsqueeze(-2)))
        anti_inc = 0.5 * (torch.matmul(u_t.unsqueeze(-1), v_t.unsqueeze(-2)) - torch.matmul(v_t.unsqueeze(-1), u_t.unsqueeze(-2)))
        g_broadcast = g_bh_mat.view(B, H, 1, 1)

        if self.per_token_gamma:
            gam = torch.sigmoid(self.gamma_head(x_t)).view(B, H, 2)
            gs_b = gam[..., 0].view(B, H, 1, 1)
            ga_b = gam[..., 1].view(B, H, 1, 1)
        else:
            gs_b, ga_b = self.gamma_s, self.gamma_a
        S_next = gs_b * S_prev + g_broadcast * sym_inc
        A_next = ga_b * A_prev + g_broadcast * anti_inc
        net_state = S_next + A_next  # [B, H, d, d]

        out_t = torch.matmul(net_state, q_t.unsqueeze(-1)).squeeze(-1)  # [B, H, d]
        out_t = out_t.view(B, D)

        gate_t = torch.sigmoid(self.W_gate(x_t))
        return self.out_proj(gate_t * out_t), _finalize_state(S_next, A_next)

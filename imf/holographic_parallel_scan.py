"""
Direction 1: Complex-Diagonalized Parallel Associative Scan for Cayley-HRR.

An orthogonal rotor R in SO(D) block-diagonalizes into D/2 complex 2x2 rotations
e^{i * theta_j}. Combining damping gamma in (0, 1) with phase rotation gives
complex eigenvalues lambda_j = gamma * exp(i * theta_j).

In this eigenbasis, the linear recurrence:
    s_t = lambda * s_{t-1} + b_t
is computed in O(log L) parallel depth via recursive doubling (associative scan).
"""

import torch
import torch.nn as nn


def parallel_associative_scan(a: torch.Tensor, b: torch.Tensor) -> torch.Tensor:
    """
    Parallel O(log L) associative scan for the linear recurrence:
        s_0 = b_0
        s_t = a_t * s_{t-1} + b_t

    Uses Hillis-Steele recursive doubling over sequence dimension L.
    Args:
        a: Complex or real tensor of shape [B, L, C] (decay/rotation multipliers)
        b: Complex or real tensor of shape [B, L, C] (inputs)
    Returns:
        s: Tensor of shape [B, L, C]
    """
    _, seq_len, _ = a.shape
    a_cur = a.clone()
    b_cur = b.clone()

    stride = 1
    while stride < seq_len:
        # Combine (a_cur[:, stride:], b_cur[:, stride:]) with (a_cur[:, :-stride], b_cur[:, :-stride])
        a_prev = a_cur[:, :-stride]
        b_prev = b_cur[:, :-stride]
        a_next = a_cur[:, stride:]
        b_next = b_cur[:, stride:]

        new_b = a_next * b_prev + b_next
        new_a = a_next * a_prev

        a_cur = torch.cat([a_cur[:, :stride], new_a], dim=1)
        b_cur = torch.cat([b_cur[:, :stride], new_b], dim=1)
        stride *= 2

    return b_cur


class ParallelComplexHRRState(nn.Module):
    """
    O(log L) Parallel Holographic State in the complex eigenbasis of SO(D).
    Binds keys and values via complex frequency multiplication and evolves state
    with learned damped phase rotations gamma * exp(i * theta).
    """

    def __init__(self, dim: int, init_decay: float = 0.95):
        super().__init__()
        if dim % 2 != 0:
            raise ValueError(f"dim must be even for complex eigenbasis, got {dim}")
        self.dim = dim
        self.c_dim = dim // 2

        self.q_proj = nn.Linear(dim, dim, bias=False)
        self.k_proj = nn.Linear(dim, dim, bias=False)
        self.v_proj = nn.Linear(dim, dim, bias=False)
        self.o_proj = nn.Linear(dim, dim, bias=False)

        self.theta = nn.Parameter(torch.randn(self.c_dim) * 0.1)
        init_decay = min(max(init_decay, 1e-4), 1.0 - 1e-4)
        self.decay_logit = nn.Parameter(torch.full((self.c_dim,), float(torch.logit(torch.tensor(init_decay)))))

    def forward(self, x: torch.Tensor) -> torch.Tensor:
        """
        Args:
            x: [B, L, D]
        Returns:
            out: [B, L, D]
        """
        bsz, seq_len, _ = x.shape
        q = self.q_proj(x).float().reshape(bsz, seq_len, self.c_dim, 2)
        k = self.k_proj(x).float().reshape(bsz, seq_len, self.c_dim, 2)
        v = self.v_proj(x).float().reshape(bsz, seq_len, self.c_dim, 2)

        q_c = torch.view_as_complex(q.contiguous())
        k_c = torch.view_as_complex(k.contiguous())
        v_c = torch.view_as_complex(v.contiguous())

        # Unitary phase key normalization in complex plane
        k_unit = k_c / k_c.abs().clamp_min(1e-8)
        q_unit = q_c / q_c.abs().clamp_min(1e-8)
        bound = k_unit * v_c  # [B, L, D/2] complex

        gamma = torch.sigmoid(self.decay_logit).float()
        theta = self.theta.float()

        if x.is_cuda and seq_len <= 2048:
            from imf.kernels.triton_fused_parallel_complex_scan import triton_parallel_complex_scan

            lam_r = gamma * torch.cos(theta)
            lam_i = gamma * torch.sin(theta)
            sr, si = triton_parallel_complex_scan(lam_r, lam_i, bound.real, bound.imag)
            states = torch.complex(sr, si)
        else:
            lam = gamma * torch.exp(1j * theta)  # [D/2] complex
            a = lam.view(1, 1, self.c_dim).expand(bsz, seq_len, self.c_dim)
            states = parallel_associative_scan(a, bound)  # [B, L, D/2]

        retrieved = torch.conj(q_unit) * states
        out_real = torch.view_as_real(retrieved).reshape(bsz, seq_len, self.dim).to(x.dtype)
        return self.o_proj(out_real)

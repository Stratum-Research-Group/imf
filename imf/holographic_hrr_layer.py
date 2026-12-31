"""
Phase 1 Holographic LLM Prototype: Holographic Reduced Representation (HRR)
with Cayley SO(D) Rolling State.

Replaces localized/sparse KV slots with distributed circular-convolution
superposition in an O(1) rolling state evolved by an orthogonal Cayley rotor.
"""

import torch
import torch.nn as nn
import torch.nn.functional as F


def unitary_fft_normalize(x: torch.Tensor, eps: float = 1e-8) -> torch.Tensor:
    """
    Project a real vector onto the set of unitary-spectrum vectors in Fourier space
    so that circular correlation is the exact algebraic inverse of circular convolution.
    """
    fx = torch.fft.rfft(x, dim=-1)
    mag = fx.abs().clamp_min(eps)
    return fx / mag


def hrr_bind(k: torch.Tensor, v: torch.Tensor, unitary_keys: bool = True, eps: float = 1e-8) -> torch.Tensor:
    """
    Bind key k and value v via circular convolution: F^-1(F(k) * F(v)).
    When unitary_keys=True, F(k) is normalized to unit modulus per frequency bin.
    """
    fk = unitary_fft_normalize(k, eps=eps) if unitary_keys else torch.fft.rfft(k, dim=-1)
    fv = torch.fft.rfft(v, dim=-1)
    return torch.fft.irfft(fk * fv, n=k.shape[-1], dim=-1)


def hrr_unbind(q: torch.Tensor, m: torch.Tensor, unitary_keys: bool = True, eps: float = 1e-8) -> torch.Tensor:
    """
    Retrieve value associated with query q from superposition state m via
    circular correlation: F^-1(conj(F(q)) * F(m)).
    """
    fq = unitary_fft_normalize(q, eps=eps) if unitary_keys else torch.fft.rfft(q, dim=-1)
    fm = torch.fft.rfft(m, dim=-1)
    return torch.fft.irfft(torch.conj(fq) * fm, n=q.shape[-1], dim=-1)


class HolographicHRRState(nn.Module):
    """
    O(1) Holographic Rolling State combining:
      1. Orthogonal Cayley SO(D) state transition R = (I + Omega)^-1 (I - Omega).
      2. Damped Lyapunov-stable retention factor gamma in (0, 1).
      3. Distributed FFT circular-convolution key-value superposition.
    """

    def __init__(self, dim: int, init_decay: float = 0.95, unitary_keys: bool = True, shift_keys: bool = False, matrix_state: bool = False, int8_state: bool = False):
        super().__init__()
        self.dim = dim
        self.unitary_keys = unitary_keys
        self.shift_keys = shift_keys
        self.matrix_state = matrix_state
        self.int8_state = int8_state

        self.q_proj = nn.Linear(dim, dim, bias=False)
        self.k_proj = nn.Linear(dim, dim, bias=False)
        self.v_proj = nn.Linear(dim, dim, bias=False)
        self.o_proj = nn.Linear(dim, dim, bias=False)
        self.beta_proj = nn.Linear(dim, 1) if matrix_state else None

        self.skew_gen = nn.Parameter(torch.randn(dim, dim) * 0.01)
        # Parameterize gamma = sigmoid(decay_logit) in (0, 1) for strict Lyapunov stability.
        init_decay = min(max(init_decay, 1e-4), 1.0 - 1e-4)
        init_logit = torch.logit(torch.tensor(init_decay))
        self.decay_logit = nn.Parameter(init_logit)

    def get_cayley_rotor(self) -> torch.Tensor:
        eye = torch.eye(self.dim, device=self.skew_gen.device, dtype=self.skew_gen.dtype)
        skew = 0.5 * (self.skew_gen - self.skew_gen.T)
        return torch.linalg.solve(eye + skew, eye - skew)

    @property
    def gamma(self) -> torch.Tensor:
        return torch.sigmoid(self.decay_logit)

    def forward(
        self,
        x: torch.Tensor,
        initial_state: torch.Tensor | None = None,
        return_state: bool = False,
    ) -> torch.Tensor | tuple[torch.Tensor, torch.Tensor]:
        """
        Args:
            x: Input sequence of shape [B, L, D].
            initial_state: Optional initial holographic state of shape [B, D].
            return_state: If True, returns (output, final_state).
        """
        bsz, seq_len, dim = x.shape
        if dim != self.dim:
            raise ValueError(f"Expected dim={self.dim}, got {dim}")

        q = self.q_proj(x)
        k = self.k_proj(x)
        v = self.v_proj(x)
        if self.shift_keys:
            k = torch.roll(k, shifts=1, dims=-1)
            q = torch.roll(q, shifts=1, dims=-1)

        rotor = self.get_cayley_rotor()
        gamma = self.gamma

        if self.matrix_state:
            k_n = F.normalize(k, dim=-1)
            q_n = F.normalize(q, dim=-1)
            beta = torch.sigmoid(self.beta_proj(x))
            state = (
                torch.zeros(bsz, dim, dim, device=x.device, dtype=x.dtype)
                if initial_state is None
                else initial_state
            )
            outputs = []
            for t in range(seq_len):
                s_rot = gamma * torch.matmul(state, rotor)
                k_t = k_n[:, t, :]
                v_t = v[:, t, :]
                b_t = beta[:, t, :]
                pred_v = torch.einsum("bij,bj->bi", s_rot, k_t)
                err = v_t - b_t * pred_v
                state = s_rot + torch.einsum("bi,bj->bij", err, k_t)
                if self.int8_state:
                    scale = state.abs().amax(dim=(-2, -1), keepdim=True).clamp(min=1e-8) / 127.0
                    state = torch.round(state / scale).clamp(-127.0, 127.0) * scale
                outputs.append(torch.einsum("bij,bj->bi", state, q_n[:, t, :]))
            out = self.o_proj(torch.stack(outputs, dim=1))
            if return_state:
                return out, state
            return out

        bound = hrr_bind(k, v, unitary_keys=self.unitary_keys)

        state = (
            torch.zeros(bsz, dim, device=x.device, dtype=x.dtype)
            if initial_state is None
            else initial_state
        )

        if x.is_cuda and dim <= 512:
            from imf.kernels.triton_fused_hrr_cayley import fused_cayley_hrr_scan_autograd

            stacked_states, state = fused_cayley_hrr_scan_autograd(
                bound, rotor, gamma, state
            )
        else:
            # Collect states across time to run batched unbinding.
            states = []
            for t in range(seq_len):
                state = gamma * torch.matmul(state, rotor) + bound[:, t, :]
                states.append(state)
            stacked_states = torch.stack(states, dim=1)  # [B, L, D]
        retrieved = hrr_unbind(q, stacked_states, unitary_keys=self.unitary_keys)
        out = self.o_proj(retrieved)

        if return_state:
            return out, state
        return out


class HolographicSequenceBlock(nn.Module):
    """
    Drop-in [B, L, D] sequence block pairing HolographicHRRState with
    pre-norm residual connections and an FFN, matching IMFCayleySequenceLayer's API.
    """

    def __init__(self, dim: int, init_decay: float = 0.95, unitary_keys: bool = True, shift_keys: bool = False, matrix_state: bool = False, int8_state: bool = False):
        super().__init__()
        self.norm1 = nn.LayerNorm(dim)
        self.hrr = HolographicHRRState(dim, init_decay=init_decay, unitary_keys=unitary_keys, shift_keys=shift_keys, matrix_state=matrix_state, int8_state=int8_state)
        self.norm2 = nn.LayerNorm(dim)
        self.ffn = nn.Sequential(
            nn.Linear(dim, dim * 2),
            nn.GELU(),
            nn.Linear(dim * 2, dim),
        )

    def forward(
        self,
        x: torch.Tensor,
        initial_state: torch.Tensor | None = None,
        return_state: bool = False,
    ) -> torch.Tensor | tuple[torch.Tensor, torch.Tensor]:
        if return_state:
            hrr_out, state = self.hrr(self.norm1(x), initial_state=initial_state, return_state=True)
            h = x + hrr_out
            out = h + self.ffn(self.norm2(h))
            return out, state

        h = x + self.hrr(self.norm1(x), initial_state=initial_state, return_state=False)
        out = h + self.ffn(self.norm2(h))
        return out

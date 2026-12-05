"""
imf/fwsp_protected_editor.py

Forward Weight-Space Programming (`FWSP`) Protected Subspace Solvers
====================================================================
Implements deterministic, LLM-free, zero-backpropagation weight-space operators
motivated by Lin Yao, *"Do We Really Need an LLM for Weight-Space Programming?
A Unified Forward-Only Optimization Framework and Its Capability Boundaries"*
(`arXiv:2611.34612`), formally certified by `SymplecticClutchSpec.lean::fwsp_nullspace_protected_weight_invariance`:

1. `StreamingSufficientStats` (`O4` Recursive Sufficient Statistics):
   - Accumulates running uncentered second-moment Gram matrices `G = X^T X` and
     cross-covariances `C = X^T Y` in `float64` across forward passes with zero
     activation storage or raw replay buffers.

2. `extract_protected_subspace` (`Q_keep` Basis):
   - Computes the top-`r` orthonormal eigenvectors `Q_keep in R^{d x r}` (`Q^T Q = I_r`)
     of protected task activations (or directly from a `SpectralMonitor` covariance state)
     and constructs the idempotent nullspace projector `P_perp = I_d - Q_keep Q_keep^T`.

3. `solve_nullspace_protected_ridge` (`O1 / O3` `OrthGate` Closed-Form Patch):
   - Solves `min_Delta || X (Delta P_perp)^T - R ||_F^2 + ridge * || Delta P_perp ||_F^2`
     strictly inside `null(Q_keep^T)` so `(W + Delta P_perp) Q_keep == W Q_keep` to machine
     precision (`< 1e-12` in `float64`), guaranteeing zero interference on `span(Q_keep)`.

4. `compile_protected_fishergate_direction` (`Protected FisherGate` Readout Direction):
   - Given positive/target states `X_pos` (e.g., clean `### END` termination states) and
     negative/looping states `X_neg` (e.g., repetitive loop states), plus covariance `Sigma`
     and protected basis `Q_keep`, computes the covariance-whitened (`(Sigma + lam I)^{-1}`),
     nullspace-projected (`Q_keep^T d = 0`) unit readout vector `d in R^d` that compiles
     directly into a readout row `w_row <- w_row + alpha * d` with zero runtime overhead!
"""

from __future__ import annotations

from typing import Optional, Tuple

import torch


class StreamingSufficientStats:
    """
    `O4` Recursive Sufficient-Statistics Accumulator (`float64`, zero raw replay storage).
    Tracks `G = sum X_b^T X_b` (`[d_in, d_in]`) and optional `C = sum X_b^T Y_b` (`[d_in, d_out]`).
    """

    def __init__(self, d_in: int, d_out: Optional[int] = None, device: str | torch.device = "cpu"):
        if d_in < 1:
            raise ValueError("d_in must be >= 1")
        self.d_in = d_in
        self.d_out = d_out
        self.device = torch.device(device)
        self.n_samples: int = 0
        self.gram = torch.zeros((d_in, d_in), dtype=torch.float64, device=self.device)
        self.cross = (
            torch.zeros((d_in, d_out), dtype=torch.float64, device=self.device)
            if d_out is not None
            else None
        )
        self.sum_x = torch.zeros((d_in,), dtype=torch.float64, device=self.device)

    @torch.no_grad()
    def update(self, x: torch.Tensor, y: Optional[torch.Tensor] = None) -> None:
        xf = x.detach().reshape(-1, self.d_in).to(device=self.device, dtype=torch.float64)
        if xf.numel() == 0:
            return
        self.n_samples += int(xf.size(0))
        self.sum_x.add_(xf.sum(dim=0))
        self.gram.add_(xf.T @ xf)
        if y is not None:
            if self.cross is None:
                self.d_out = int(y.size(-1))
                self.cross = torch.zeros((self.d_in, self.d_out), dtype=torch.float64, device=self.device)
            yf = y.detach().reshape(-1, self.d_out).to(device=self.device, dtype=torch.float64)
            self.cross.add_(xf.T @ yf)

    @torch.no_grad()
    def covariance(self) -> torch.Tensor:
        if self.n_samples < 2:
            return torch.eye(self.d_in, dtype=torch.float64, device=self.device)
        mean = self.sum_x / float(self.n_samples)
        cov = (self.gram - float(self.n_samples) * torch.outer(mean, mean)) / float(self.n_samples - 1)
        return 0.5 * (cov + cov.T)


@torch.no_grad()
def extract_protected_subspace(
    gram_or_cov: torch.Tensor,
    rank: int,
) -> Tuple[torch.Tensor, torch.Tensor]:
    """
    Extracts top-`rank` orthonormal eigenvectors `Q_keep` (`[d, r]`, `Q_keep^T Q_keep = I_r`)
    from symmetric PSD `gram_or_cov` (`[d, d]`) and returns `(Q_keep, P_perp)` where
    `P_perp = I_d - Q_keep @ Q_keep.T`.
    """
    sym = 0.5 * (gram_or_cov.double() + gram_or_cov.double().T)
    d = sym.size(0)
    r = max(0, min(int(rank), d))
    eye = torch.eye(d, dtype=torch.float64, device=sym.device)
    if r == 0:
        return torch.zeros((d, 0), dtype=torch.float64, device=sym.device), eye
    evals, evecs = torch.linalg.eigh(sym)
    q_keep = evecs[:, d - r :]  # top-`r` eigenvectors in ascending eigh order -> last `r` columns
    # Re-orthonormalize via QR for machine-epsilon `Q^T Q = I`
    q_keep, _ = torch.linalg.qr(q_keep, mode="reduced")
    p_perp = eye - (q_keep @ q_keep.T)
    p_perp = 0.5 * (p_perp + p_perp.T)
    return q_keep, p_perp


@torch.no_grad()
def solve_nullspace_protected_ridge(
    target_gram: torch.Tensor,
    target_cross_residual: torch.Tensor,
    q_keep: torch.Tensor,
    ridge: float = 1e-2,
) -> torch.Tensor:
    """
    `O1 / O3` (`OrthGate`) Closed-Form Nullspace-Protected Weight Patch:
    Given target task `G_tar = X_tar^T X_tar` (`[d, d]`), `C_res = X_tar^T (Y_tar - X_tar W^T)` (`[d, m]`),
    and orthonormal protected basis `Q_keep` (`[d, r]`), returns `Delta_W` (`[m, d]`) such that:
      1. `Delta_W @ Q_keep == 0` identically (`(W + Delta_W) @ Q_keep == W @ Q_keep`), and
      2. `Delta_W` minimizes ridge-regularized squared error on `X_tar P_perp`.
    """
    g = target_gram.double()
    c = target_cross_residual.double()  # [d, m]
    q = q_keep.double()
    d = g.size(0)
    eye = torch.eye(d, dtype=torch.float64, device=g.device)
    p_perp = eye - (q @ q.T) if q.numel() > 0 else eye

    # Projected normal equations: (P_perp G P_perp + ridge * I) Z = P_perp C_res, then Delta_W = (P_perp Z)^T
    g_proj = p_perp @ g @ p_perp + float(ridge) * eye
    rhs = p_perp @ c
    z = torch.linalg.solve(g_proj, rhs)  # [d, m]
    delta_w = (p_perp @ z).T  # [m, d] — right-multiplied by P_perp so Delta_W @ Q_keep == 0!
    return delta_w


@torch.no_grad()
def compile_protected_fishergate_direction(
    pos_states: torch.Tensor,
    neg_states: torch.Tensor,
    cov_matrix: torch.Tensor,
    q_keep: torch.Tensor,
    damping: float = 1e-2,
) -> torch.Tensor:
    """
    `Protected FisherGate` (`arXiv:2611.34612`):
    Computes a covariance-whitened (`(Sigma + damping * I)^{-1}`), nullspace-projected (`Q_keep^T d = 0`)
    unit direction `d in R^d` separating `pos_states` from `neg_states` for zero-overhead static
    readout compilation (`lm_head.weight[tok_id] += alpha * d`).
    """
    xp = pos_states.detach().reshape(-1, cov_matrix.size(0)).double()
    xn = neg_states.detach().reshape(-1, cov_matrix.size(0)).double()
    diff = xp.mean(dim=0) - xn.mean(dim=0)  # [d]

    d = cov_matrix.size(0)
    sig = 0.5 * (cov_matrix.double() + cov_matrix.double().T) + float(damping) * torch.eye(
        d, dtype=torch.float64, device=cov_matrix.device
    )
    whitened = torch.linalg.solve(sig, diff)  # Sigma^{-1} (mu_pos - mu_neg)

    q = q_keep.double()
    if q.numel() > 0:
        # Enforce exact orthogonality `Q_keep^T d == 0`
        whitened = whitened - q @ (q.T @ whitened)
        whitened = whitened - q @ (q.T @ whitened)  # twice for Kahan/iterated Classical Gram-Schmidt precision

    norm = whitened.norm()
    if norm < 1e-12:
        return torch.zeros_like(whitened)
    return whitened / norm

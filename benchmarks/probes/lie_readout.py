"""Controlled test of the skew-symmetric (wedge) memory readout used by imf.continuous_lie_ssm.

Single write M = v k^T - k v^T, immediate read with q = k (no rotation, no decay: the best case).
For unit k, v with cosine rho = <k, v>:   M k = v - rho * k,   |Mk|^2 = 1 - rho^2,
so cos(Mk, v) = sqrt(1 - rho^2) exactly, and <Mk, k> = 0 always.
The plain outer-product write v k^T recalls v exactly (cos = 1).
"""
import torch


def make_pair(rho: float, d: int = 64, n: int = 512, gen=None):
    """n unit pairs (k, v) with <k, v> = rho exactly."""
    k = torch.nn.functional.normalize(torch.randn(n, d, generator=gen, dtype=torch.float64), dim=-1)
    r = torch.randn(n, d, generator=gen, dtype=torch.float64)
    r = torch.nn.functional.normalize(r - (r * k).sum(-1, keepdim=True) * k, dim=-1)   # r ⟂ k
    v = rho * k + (1 - rho ** 2) ** 0.5 * r
    return k, v


def recall_cos(rho: float, d: int = 64, n: int = 512, gen=None):
    k, v = make_pair(rho, d, n, gen)
    wedge = v[:, :, None] * k[:, None, :] - k[:, :, None] * v[:, None, :]
    outer = v[:, :, None] * k[:, None, :]
    cw = torch.nn.functional.cosine_similarity((wedge @ k[:, :, None]).squeeze(-1), v, dim=-1).mean().item()
    co = torch.nn.functional.cosine_similarity((outer @ k[:, :, None]).squeeze(-1), v, dim=-1).mean().item()
    return {"rho": rho, "wedge_cos": cw, "outer_cos": co, "theory_wedge_cos": (1 - rho ** 2) ** 0.5}

"""Plato's Key: Closed-Form Orthogonal Procrustes Alignment + Global Scale."""
import argparse
from typing import Tuple
import torch


def fit_procrustes_map(H_donor: torch.Tensor, H_recip: torch.Tensor) -> Tuple[torch.Tensor, float]:
    """Fit R in O(d) and scalar alpha minimizing ||alpha * H_donor @ R - H_recip||_F."""
    H_d = H_donor.float()
    H_r = H_recip.float()
    U, _, Vt = torch.linalg.svd(H_d.T @ H_r, full_matrices=False)
    R = U @ Vt
    denom = float((H_d @ R).pow(2).sum().item())
    alpha = float(((H_d @ R) * H_r).sum().item()) / max(denom, 1e-8)
    return R, alpha


def main() -> None:
    ap = argparse.ArgumentParser(description="Plato's Key Procrustes Alignment Demo")
    ap.add_argument("--dim", type=int, default=768)
    ap.add_argument("--n-facts", type=int, default=512)
    args = ap.parse_args()

    torch.manual_seed(42)
    Q, _ = torch.linalg.qr(torch.randn(args.dim, args.dim))
    H_d = torch.randn(args.n_facts, args.dim)
    H_r = 1.25 * (H_d @ Q)
    R, alpha = fit_procrustes_map(H_d, H_r)
    err = float((alpha * (H_d @ R) - H_r).norm().item() / H_r.norm().item())
    print(f"[+] Plato's Key Procrustes (d={args.dim}, n={args.n_facts}): alpha={alpha:.4f}, rel_err={err:.2e}")


if __name__ == "__main__":
    main()

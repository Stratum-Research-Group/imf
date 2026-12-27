"""
scripts/ncg_heat_kernel_action.py
=================================
Item (d) from ncg-spectral-triple-imf-v2-2026-12-27-03e128be.txt:
Heat-kernel trace Z(t) = Tr(exp(-t * D^2)) with D^2 = L (graph Laplacian).
In the small-t scaling regime, Z(t) ~ a_0 * t^{-d/2}, so:
  log Z(t) = log(a_0) - (d / 2) * log(t)
Fits a linear regression over a mid-scale window t in [t_lo, t_hi] and reports
effective dimension d_fit = -2 * slope, intercept, and R^2.
"""

import numpy as np


def _laplacian(A: np.ndarray) -> np.ndarray:
    return np.diag(A.sum(axis=1)) - A


def torus_laplacian(L: int, dims: int) -> np.ndarray:
    shape = (L,) * dims
    N = L ** dims
    idx = np.arange(N).reshape(shape)
    rows = np.concatenate([idx.ravel() for _ in range(dims)])
    cols = np.concatenate([np.roll(idx, -1, axis=ax).ravel() for ax in range(dims)])
    A = np.zeros((N, N))
    A[rows, cols] = 1.0
    A[cols, rows] = 1.0
    return _laplacian(A)


def hypercube_laplacian(k: int) -> np.ndarray:
    n = 1 << k
    A = np.zeros((n, n))
    for i in range(n):
        for bit in range(k):
            A[i, i ^ (1 << bit)] = 1.0
    return _laplacian(A)


def simplex_laplacian(d: int) -> np.ndarray:
    n = d + 1
    return _laplacian(np.ones((n, n)) - np.eye(n))


def orthoplex_laplacian(d: int) -> np.ndarray:
    n = 2 * d
    A = np.ones((n, n)) - np.eye(n)
    for i in range(d):
        A[i, i + d] = 0.0
        A[i + d, i] = 0.0
    return _laplacian(A)


def fit_heat_kernel(L: np.ndarray, t_lo: float = 0.2, t_hi: float = 2.0, n_pts: int = 25):
    lam = np.clip(np.linalg.eigvalsh(L), 0.0, None)
    ts = np.geomspace(t_lo, t_hi, n_pts)
    Z = np.exp(-np.outer(ts, lam)).sum(axis=1)
    x = np.log(ts)
    y = np.log(Z)
    slope, intercept = np.polyfit(x, y, 1)
    y_hat = slope * x + intercept
    ss_res = np.sum((y - y_hat) ** 2)
    ss_tot = np.sum((y - y.mean()) ** 2)
    r2 = 1.0 - (ss_res / ss_tot) if ss_tot > 0 else 1.0
    return {
        "n_nodes": int(L.shape[0]),
        "d_fit": -2.0 * float(slope),
        "intercept": float(intercept),
        "r2": float(r2),
        "a0_fit": float(np.exp(intercept)),
    }


def spectral_window(L: np.ndarray, min_ratio: float = 10.0):
    """Return (t_lo, t_hi, ratio) or (None, None, ratio) if no scaling window exists."""
    lam = np.clip(np.linalg.eigvalsh(L), 0.0, None)
    lam_nz = lam[lam > 1e-9]
    lam_min = float(lam_nz.min())
    lam_max = float(lam_nz.max())
    ratio = lam_max / lam_min
    t_lo = 1.0 / lam_max
    t_hi = 0.5 / lam_min
    if ratio < min_ratio or t_lo >= t_hi:
        return None, None, ratio
    return round(t_lo, 4), round(t_hi, 4), ratio


def main() -> None:
    graphs = {
        "2D torus 20x20": torus_laplacian(20, 2),
        "3D torus 8x8x8": torus_laplacian(8, 3),
        "hypercube k=6 (V=64)": hypercube_laplacian(6),
        "hypercube k=8 (V=256)": hypercube_laplacian(8),
        "simplex d=16 (K_17)": simplex_laplacian(16),
        "orthoplex d=16 (V=32)": orthoplex_laplacian(16),
    }

    print("HEAT-KERNEL / SPECTRAL ACTION FIT: log Tr(e^{-t L}) vs log t")
    print("  (window rule: [1/lam_max, 0.5/lam_min]; requires lam_max/lam_min >= 10)")
    print(f"  {'graph':<24} {'ratio':>6} {'window':<17} {'n_nodes':>7} {'d_fit':>7} {'R^2':>7} {'a0_fit':>9}")
    for name, L in graphs.items():
        lo, hi, ratio = spectral_window(L)
        if lo is None:
            print(f"  {name:<24} {ratio:>6.2f} {'no scaling window':<17} {L.shape[0]:>7d} {'--':>7} {'--':>7} {'--':>9}")
            continue
        res = fit_heat_kernel(L, t_lo=lo, t_hi=hi)
        win = f"[{lo},{hi}]"
        print(
            f"  {name:<24} {ratio:>6.2f} {win:<17} {res['n_nodes']:>7d} {res['d_fit']:>7.3f} "
            f"{res['r2']:>7.4f} {res['a0_fit']:>9.2f}"
        )


if __name__ == "__main__":
    main()

"""
scripts/ncg_heat_kernel_action.py
=================================
Item (d) from ncg-spectral-triple-imf-v3-2026-12-27-4ba1cee4.txt:
Exact 1D-factorised lattice spectral-dimension estimator:
  d_s(t) = 2t * sum(lam e^{-t lam}) / sum(e^{-t lam})
  d_est  = max_t d_s(t) / 1.2178
where 1.2178 is the exact maximum of 2t * (2 - 2 I_1(2t)/I_0(2t)) on a 1D ring.

Guard: graphs with lam_max / lam_min < 10 report "no scaling window" because
the factor 1.2178 is a property of commuting 1D lattices and does not transfer
to hypercubes, simplices, or orthoplexes.
"""

import numpy as np

LATTICE_1D_PEAK = 1.2178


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


def spectral_dimension_peak(L: np.ndarray, min_ratio: float = 10.0, n_pts: int = 400):
    """Return (d_est, ds_peak, t_peak, ratio) or (None, None, None, ratio) below min_ratio."""
    lam = np.clip(np.linalg.eigvalsh(L), 0.0, None)
    lam_nz = lam[lam > 1e-9]
    lam_min = float(lam_nz.min())
    lam_max = float(lam_nz.max())
    ratio = lam_max / lam_min
    if ratio < min_ratio:
        return None, None, None, ratio
    ts = np.geomspace(0.05 / lam_max, 5.0 / lam_min, n_pts)
    e = np.exp(-np.outer(ts, lam))
    ds = 2.0 * ts * (e @ lam) / e.sum(axis=1)
    idx = int(np.argmax(ds))
    ds_peak = float(ds[idx])
    t_peak = float(ts[idx])
    return ds_peak / LATTICE_1D_PEAK, ds_peak, t_peak, ratio


def main() -> None:
    graphs = {
        "2D torus 20x20": torus_laplacian(20, 2),
        "3D torus 8x8x8": torus_laplacian(8, 3),
        "hypercube k=6 (V=64)": hypercube_laplacian(6),
        "hypercube k=8 (V=256)": hypercube_laplacian(8),
        "simplex d=16 (K_17)": simplex_laplacian(16),
        "orthoplex d=16 (V=32)": orthoplex_laplacian(16),
    }

    print(f"LATTICE SPECTRAL DIMENSION: max_t d_s(t) / {LATTICE_1D_PEAK} (requires lam_max/lam_min >= 10)")
    print(f"  {'graph':<24} {'ratio':>6} {'status / d_est':<18} {'n_nodes':>7} {'ds_peak':>8} {'t_peak':>7}")
    for name, L in graphs.items():
        d_est, ds_peak, t_peak, ratio = spectral_dimension_peak(L)
        if d_est is None:
            print(f"  {name:<24} {ratio:>6.2f} {'no scaling window':<18} {L.shape[0]:>7d} {'--':>8} {'--':>7}")
            continue
        print(f"  {name:<24} {ratio:>6.2f} {d_est:<18.3f} {L.shape[0]:>7d} {ds_peak:>8.3f} {t_peak:>7.3f}")


if __name__ == "__main__":
    main()

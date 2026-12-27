"""
scripts/ncg_polytope_spectral_dim.py
====================================
Item (b) from ncg-spectral-triple-imf-v2-2026-12-27-03e128be.txt:
Spectral dimension d_s(t) = 2t * sum(lam e^{-lam t}) / sum(e^{-lam t})
for the three polytope connector graph families:
  - Simplex K_{d+1}
  - Orthoplex (cross-polytope): K_{2d} minus antipodal pairs (i, i + d)
  - Hypercube Q_k: vertices in {0, 1}^k, edges at Hamming distance 1
"""

import numpy as np


def _laplacian(A: np.ndarray) -> np.ndarray:
    assert np.allclose(A, A.T), "adjacency must be symmetric"
    L = np.diag(A.sum(axis=1)) - A
    assert np.abs(L.sum(axis=1)).max() < 1e-12, "row sums must be zero"
    return L


def simplex_laplacian(d: int) -> np.ndarray:
    n = d + 1
    A = np.ones((n, n)) - np.eye(n)
    return _laplacian(A)


def orthoplex_laplacian(d: int) -> np.ndarray:
    n = 2 * d
    A = np.ones((n, n)) - np.eye(n)
    for i in range(d):
        A[i, i + d] = 0.0
        A[i + d, i] = 0.0
    return _laplacian(A)


def hypercube_laplacian(k: int) -> np.ndarray:
    n = 1 << k
    A = np.zeros((n, n))
    for i in range(n):
        for bit in range(k):
            A[i, i ^ (1 << bit)] = 1.0
    return _laplacian(A)


def spectral_dimension(L: np.ndarray, t: np.ndarray) -> np.ndarray:
    lam = np.clip(np.linalg.eigvalsh(L), 0.0, None)
    e = np.exp(-np.outer(t, lam))
    return 2.0 * t * (e @ lam) / e.sum(axis=1)


def main() -> None:
    ts = np.array([0.05, 0.20, 0.50, 1.00, 2.00, 5.00, 10.00])
    graphs = {
        "simplex d=4 (K_5)": simplex_laplacian(4),
        "simplex d=8 (K_9)": simplex_laplacian(8),
        "simplex d=16 (K_17)": simplex_laplacian(16),
        "orthoplex d=4 (V=8)": orthoplex_laplacian(4),
        "orthoplex d=8 (V=16)": orthoplex_laplacian(8),
        "orthoplex d=16 (V=32)": orthoplex_laplacian(16),
        "hypercube k=4 (V=16)": hypercube_laplacian(4),
        "hypercube k=6 (V=64)": hypercube_laplacian(6),
        "hypercube k=8 (V=256)": hypercube_laplacian(8),
    }

    print("POLYTOPE LATTICE SPECTRAL DIMENSION d_s(t)")
    print("   t:                        " + "  ".join(f"{v:>7.2f}" for v in ts))
    for name, L in graphs.items():
        lam = np.clip(np.linalg.eigvalsh(L), 0.0, None)
        lmin = lam[lam > 1e-9].min()
        ds = spectral_dimension(L, ts)
        assert np.all(np.isfinite(ds)) and ds.min() >= 0.0
        print(f"   {name:<24}" + "  ".join(f"{v:>7.2f}" for v in ds) + f"   | 1/lam_min={1/lmin:.3f}")


if __name__ == "__main__":
    main()

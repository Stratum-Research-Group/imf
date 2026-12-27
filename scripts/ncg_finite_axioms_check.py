"""
scripts/ncg_finite_axioms_check.py
==================================
Item (e) from ncg-spectral-triple-imf-v2-2026-12-27-03e128be.txt:
Finite spectral-triple axiom checks on the two-tier clutch model
  A = C + C,  H = C^{d_hi} + C^{d_lo},
  D = [[i * Om_hi, C], [C^T, i * Om_lo]]  (Om real skew -> D Hermitian),
  gamma = diag(I_hi, -I_lo)               (Z/2 chirality grading),
  J = K                                   (antilinear complex conjugation).

Checks:
  - D Hermitian, gamma Hermitian & involutive
  - Real structure signs: J^2 = eps * I, J D = eps' * D J, J gamma = eps'' * gamma J
    (for J = K: J X J^{-1} = conj(X))
  - Order-zero: [a, J b* J^{-1}] = 0
  - Order-one (opposite algebra): [[D, a], J b* J^{-1}] = 0
  - KO-dimension table lookup for (eps, eps', eps'')
"""

import numpy as np

KO_SIGNS = {
    (+1, +1, +1): 0,
    (+1, -1, None): 1,
    (-1, +1, -1): 2,
    (-1, +1, None): 3,
    (-1, +1, +1): 4,
    (-1, -1, None): 5,
    (+1, +1, -1): 6,
    (+1, -1, None): 7,
}


def skew(rng: np.random.Generator, d: int) -> np.ndarray:
    X = rng.standard_normal((d, d))
    return 0.5 * (X - X.T)


def check_sign(lhs: np.ndarray, rhs: np.ndarray, tol: float = 1e-12):
    if np.allclose(lhs, rhs, atol=tol):
        return +1
    if np.allclose(lhs, -rhs, atol=tol):
        return -1
    return None


def main() -> None:
    rng = np.random.default_rng(42)
    d_hi, d_lo = 8, 4
    Om_hi, Om_lo = skew(rng, d_hi), skew(rng, d_lo)
    C = rng.standard_normal((d_hi, d_lo)) * 0.25

    D = np.block([[1j * Om_hi, C], [C.T, 1j * Om_lo]])
    gamma = np.block([
        [np.eye(d_hi), np.zeros((d_hi, d_lo))],
        [np.zeros((d_lo, d_hi)), -np.eye(d_lo)],
    ])

    # Basic self-adjoint / grading checks
    d_herm = np.allclose(D, D.conj().T)
    g_herm = np.allclose(gamma, gamma.conj().T)
    g_inv = np.allclose(gamma @ gamma, np.eye(d_hi + d_lo))

    # For J = K (complex conjugation): J^2 = +I, and J X J^{-1} = conj(X)
    eps = +1
    eps_p = check_sign(D.conj(), D)
    eps_pp = check_sign(gamma.conj(), gamma)
    ko_dim = KO_SIGNS.get((eps, eps_p, eps_pp), "non-KO / mixed")

    # Algebra A = C + C: f = diag(f1 * I_hi, f2 * I_lo)
    def rep(f1, f2):
        return np.block([
            [f1 * np.eye(d_hi), np.zeros((d_hi, d_lo))],
            [np.zeros((d_lo, d_hi)), f2 * np.eye(d_lo)],
        ])

    max_ord0 = 0.0
    max_ord1 = 0.0
    max_gcomm = 0.0
    for _ in range(50):
        a1, a2, b1, b2 = rng.standard_normal(4) + 1j * rng.standard_normal(4)
        a = rep(a1, a2)
        b = rep(b1, b2)
        b_opp = b.conj().T.conj()  # J b* J^{-1} = conj(b^H) = b^T
        max_ord0 = max(max_ord0, float(np.linalg.norm(a @ b_opp - b_opp @ a, 2)))
        d_a = D @ a - a @ D
        max_ord1 = max(max_ord1, float(np.linalg.norm(d_a @ b_opp - b_opp @ d_a, 2)))
        max_gcomm = max(max_gcomm, float(np.linalg.norm(gamma @ a - a @ gamma, 2)))

    print("FINITE SPECTRAL-TRIPLE AXIOM CHECKS (two-tier clutch, J = K)")
    print(f"  D Hermitian:          {d_herm}")
    print(f"  gamma Hermitian:      {g_herm}")
    print(f"  gamma^2 = I:          {g_inv}")
    print(f"  J^2 = eps * I:        eps = {eps:+d}")
    print(f"  J D = eps' * D J:     eps' = {eps_p}")
    print(f"  J gamma = eps'' g J:  eps'' = {eps_pp:+d}")
    print(f"  KO-dimension:         {ko_dim}")
    print(f"  max ||[gamma, a]||:   {max_gcomm:.2e}")
    print(f"  max ||[a, Jb*J^-1]||: {max_ord0:.2e}  (order-zero)")
    print(f"  max ||[[D,a],Jb*J^-1]||: {max_ord1:.2e}  (order-one, opposite algebra)")


if __name__ == "__main__":
    main()

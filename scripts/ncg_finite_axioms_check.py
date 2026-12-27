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

    # Compare two real structures: J = K and J = gamma * K
    def eval_real_structure(label: str, U: np.ndarray):
        # For J = U K (U unitary): J^2 = U * conj(U), and J X J^{-1} = U * conj(X) * U^H
        j2 = U @ U.conj()
        eps = check_sign(j2, np.eye(d_hi + d_lo))
        j_d_jinv = U @ D.conj() @ U.conj().T
        eps_p = check_sign(j_d_jinv, D)
        j_g_jinv = U @ gamma.conj() @ U.conj().T
        eps_pp = check_sign(j_g_jinv, gamma)
        ko_dim = KO_SIGNS.get((eps, eps_p, eps_pp), "non-KO / mixed")
        if eps_p is None and ko_dim == "non-KO / mixed":
            # Also check odd KO-dimensions (gamma not required)
            ko_odd = KO_SIGNS.get((eps, eps_p, None))
            if ko_odd is not None:
                ko_dim = ko_odd

        max_ord0 = 0.0
        max_ord1 = 0.0
        for _ in range(50):
            a1, a2, b1, b2 = rng.standard_normal(4) + 1j * rng.standard_normal(4)
            a = rep(a1, a2)
            b = rep(b1, b2)
            b_opp = U @ b.conj().T.conj() @ U.conj().T
            max_ord0 = max(max_ord0, float(np.linalg.norm(a @ b_opp - b_opp @ a, 2)))
            d_a = D @ a - a @ D
            max_ord1 = max(max_ord1, float(np.linalg.norm(d_a @ b_opp - b_opp @ d_a, 2)))

        print(f"\n  [{label}]")
        print(f"    J^2 = eps * I:            eps = {eps}")
        print(f"    J D = eps' * D J:         eps' = {eps_p}")
        print(f"    J gamma = eps'' g J:      eps'' = {eps_pp}")
        print(f"    KO-dimension:             {ko_dim}")
        print(f"    max ||[a, Jb*J^-1]||:     {max_ord0:.2e}  (order-zero)")
        print(f"    max ||[[D,a],Jb*J^-1]||:  {max_ord1:.2e}  (order-one, opposite algebra)")

    # Algebra A = C + C: f = diag(f1 * I_hi, f2 * I_lo)
    def rep(f1, f2):
        return np.block([
            [f1 * np.eye(d_hi), np.zeros((d_hi, d_lo))],
            [np.zeros((d_lo, d_hi)), f2 * np.eye(d_lo)],
        ])

    max_gcomm = max(
        float(np.linalg.norm(gamma @ rep(*(rng.standard_normal(2) + 1j * rng.standard_normal(2))) - rep(*(rng.standard_normal(2) + 1j * rng.standard_normal(2))) @ gamma, 2))
        for _ in range(1)
    )
    print("FINITE SPECTRAL-TRIPLE AXIOM CHECKS (two-tier clutch)")
    print(f"  D Hermitian:          {d_herm}")
    print(f"  gamma Hermitian:      {g_herm}")
    print(f"  gamma^2 = I:          {g_inv}")
    eval_real_structure("J = K", np.eye(d_hi + d_lo))
    eval_real_structure("J = gamma * K", gamma)


if __name__ == "__main__":
    main()

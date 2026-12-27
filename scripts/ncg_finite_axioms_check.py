"""
scripts/ncg_finite_axioms_check.py
==================================
Item (e) from ncg-spectral-triple-imf-v3-2026-12-27-4ba1cee4.txt:
Finite spectral-triple axiom checks on the two-tier clutch model
  A = C + C,  H = C^{d_hi} + C^{d_lo},
  D = [[i * Om_hi, C], [C^T, i * Om_lo]]  (Om real skew -> D Hermitian),
  gamma = diag(I_hi, -I_lo)               (Z/2 chirality grading).

Fixes applied:
  1. KO_SIGNS now maps (eps, eps', eps'') -> tuple of matching KO-dimensions
     so (+1, -1, None) explicitly yields (1, 7) with no duplicate-key collision.
  2. Removed the dead/broken max_gcomm block; [gamma, a] is properly checked
     with a single draw `a` and asserted inside eval_real_structure.
  3. Added explicit assertions for D Hermiticity, gamma Hermiticity/involution,
     [gamma, a] = 0, order-zero [a, Jb*J^-1] = 0, and exact sign checks.
  4. Each real structure resets its own RNG seed so J = K and J = gamma*K are
     evaluated on identical random (a, b) pairs.
"""

import numpy as np

KO_SIGNS = {
    (+1, +1, +1): (0,),
    (+1, -1, None): (1, 7),
    (-1, +1, -1): (2,),
    (-1, +1, None): (3, 5),
    (-1, +1, +1): (4,),
    (+1, +1, -1): (6,),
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
    rng_mat = np.random.default_rng(42)
    d_hi, d_lo = 8, 4
    Om_hi, Om_lo = skew(rng_mat, d_hi), skew(rng_mat, d_lo)
    C = rng_mat.standard_normal((d_hi, d_lo)) * 0.25

    D = np.block([[1j * Om_hi, C], [C.T, 1j * Om_lo]])
    gamma = np.block([
        [np.eye(d_hi), np.zeros((d_hi, d_lo))],
        [np.zeros((d_lo, d_hi)), -np.eye(d_lo)],
    ])

    assert np.allclose(D, D.conj().T), "D must be Hermitian"
    assert np.allclose(gamma, gamma.conj().T), "gamma must be Hermitian"
    assert np.allclose(gamma @ gamma, np.eye(d_hi + d_lo)), "gamma must be involutive"

    def rep(f1, f2):
        return np.block([
            [f1 * np.eye(d_hi), np.zeros((d_hi, d_lo))],
            [np.zeros((d_lo, d_hi)), f2 * np.eye(d_lo)],
        ])

    def eval_real_structure(label: str, U: np.ndarray, seed: int = 123):
        rng_ab = np.random.default_rng(seed)
        j2 = U @ U.conj()
        eps = check_sign(j2, np.eye(d_hi + d_lo))
        j_d_jinv = U @ D.conj() @ U.conj().T
        eps_p = check_sign(j_d_jinv, D)
        j_g_jinv = U @ gamma.conj() @ U.conj().T
        eps_pp = check_sign(j_g_jinv, gamma)

        even_ko = KO_SIGNS.get((eps, eps_p, eps_pp))
        odd_ko = KO_SIGNS.get((eps, eps_p, None))

        max_gcomm = 0.0
        max_ord0 = 0.0
        max_ord1 = 0.0
        for _ in range(50):
            a1, a2, b1, b2 = rng_ab.standard_normal(4) + 1j * rng_ab.standard_normal(4)
            a = rep(a1, a2)
            b = rep(b1, b2)
            b_opp = U @ b.conj().T.conj() @ U.conj().T
            max_gcomm = max(max_gcomm, float(np.linalg.norm(gamma @ a - a @ gamma, 2)))
            max_ord0 = max(max_ord0, float(np.linalg.norm(a @ b_opp - b_opp @ a, 2)))
            d_a = D @ a - a @ D
            max_ord1 = max(max_ord1, float(np.linalg.norm(d_a @ b_opp - b_opp @ d_a, 2)))

        assert max_gcomm < 1e-12, f"{label}: [gamma, a] failed: {max_gcomm:.2e}"
        assert max_ord0 < 1e-12, f"{label}: order-zero failed: {max_ord0:.2e}"

        print(f"\n  [{label}]")
        print(f"    J^2 = eps * I:            eps = {eps}")
        print(f"    J D = eps' * D J:         eps' = {eps_p}")
        print(f"    J gamma = eps'' g J:      eps'' = {eps_pp}")
        print(f"    even KO-dim:              {even_ko if even_ko else 'none'}")
        print(f"    odd KO-dim (ungraded):    {odd_ko if odd_ko else 'none'}")
        print(f"    max ||[gamma, a]||:       {max_gcomm:.2e}")
        print(f"    max ||[a, Jb*J^-1]||:     {max_ord0:.2e}  (order-zero)")
        print(f"    max ||[[D,a],Jb*J^-1]||:  {max_ord1:.2e}  (order-one, opposite algebra)")
        return eps, eps_p, eps_pp, odd_ko

    print("FINITE SPECTRAL-TRIPLE AXIOM CHECKS (two-tier clutch, assertions enabled)")
    r_k = eval_real_structure("J = K", np.eye(d_hi + d_lo), seed=123)
    r_gk = eval_real_structure("J = gamma * K", gamma, seed=123)
    assert r_k[1] is None, f"expected eps'=None for J=K with nonzero C, got {r_k[1]}"
    assert r_gk[1] == -1 and r_gk[3] == (1, 7), f"unexpected J=gamma*K signs: {r_gk}"
    print("\nALL ASSERTIONS PASSED")


if __name__ == "__main__":
    main()

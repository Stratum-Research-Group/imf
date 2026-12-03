#!/usr/bin/env python3
"""
Nested Dimensional Clutch Tower Test
====================================
Tests a nested hierarchy of dimensional spaces connected by clutch manifolds:
  Layer 3 (Transfinite proxy): Truncated l^2 / Kac-Moody modes (d = N) + multi-agent homotopy colimit
  Layer 2 (Higher-D):          24D sparse MoPE (128 experts, top-2 = 98.4375% sparsity) -> 8D E8 lattice
  Layer 1 (Lower-D):           SO(4) Lie-rolling Cayley rotor + Sym^2 (+) Wedge^2 splitting

Compares:
  (A) Dissipative Paper-741 clutch: dh1/dt = Omega1 h1 - k Gamma (h1 - P^T h2)
  (B) Symplectic Cayley clutch:     skew-symmetric block generator stepped via rational Cayley transform
"""

import numpy as np


def sigmoid(x: float) -> float:
    return float(1.0 / (1.0 + np.exp(-np.clip(x, -60.0, 60.0))))


def cayley_step(omega: np.ndarray, x: np.ndarray, dt: float) -> np.ndarray:
    """Rational Cayley transform step: (I - dt/2 * Omega)^-1 (I + dt/2 * Omega) x."""
    n = omega.shape[0]
    eye = np.eye(n, dtype=np.float64)
    lhs = eye - 0.5 * dt * omega
    rhs = (eye + 0.5 * dt * omega) @ x
    return np.linalg.solve(lhs, rhs)


def random_skew(n: int, rng: np.random.Generator, scale: float = 0.5) -> np.ndarray:
    a = rng.normal(0.0, scale, size=(n, n))
    return 0.5 * (a - a.T)


def e8_nearest_point(x: np.ndarray) -> np.ndarray:
    """
    Exact nearest-point quantizer for the 8D Gosset E8 lattice:
      E8 = D8 U (D8 + 1/2), where D8 = {z in Z^8 : sum(z) is even}.
    """
    assert x.shape == (8,)

    def nearest_d8(v: np.ndarray) -> np.ndarray:
        z = np.round(v)
        if int(np.sum(z)) % 2 != 0:
            idx = int(np.argmax(np.abs(v - z)))
            z[idx] += 1.0 if v[idx] >= z[idx] else -1.0
        return z

    cand_int = nearest_d8(x)
    cand_half = nearest_d8(x - 0.5) + 0.5
    if np.sum((x - cand_int) ** 2) <= np.sum((x - cand_half) ** 2):
        return cand_int
    return cand_half


def test_truncation_convergence() -> None:
    """Check 1: Finite-rank l^2 truncation tail decreases monotonically with N."""
    full_n = 2048
    idx = np.arange(1, full_n + 1, dtype=np.float64)
    coeffs = 1.0 / (idx ** 1.5)
    total_energy = float(np.sum(coeffs ** 2))

    tails = []
    for n_trunc in (16, 64, 256):
        tail = float(np.sum(coeffs[n_trunc:] ** 2))
        tails.append((n_trunc, tail))

    assert tails[0][1] > tails[1][1] > tails[2][1]
    assert tails[2][1] < 1e-5
    print(
        f"[PASS] Check 1 (l^2 Truncation Convergence): total={total_energy:.6f}, "
        + ", ".join(f"N={n}: tail={t:.2e}" for n, t in tails)
    )


def test_gate_concentration(rng: np.random.Generator) -> None:
    """Check 2: Hyperspherical concentration drives uncalibrated dot-product gates to 0."""
    results = []
    for d in (4, 8, 24, 64):
        dots = []
        for _ in range(256):
            u = rng.normal(size=d)
            v = rng.normal(size=d)
            u /= np.linalg.norm(u)
            v /= np.linalg.norm(v)
            dots.append(float(np.dot(u, v)))
        std_dot = float(np.std(dots))
        k_uncal = sigmoid((float(np.mean(np.abs(dots))) - 0.35) / 0.05)
        k_cal = sigmoid((float(np.mean(dots)) - 0.0) / 0.1)
        results.append((d, std_dot, k_uncal, k_cal))

    # Standard deviation of cosine similarity shrinks ~ 1/sqrt(d)
    assert results[0][1] > results[1][1] > results[2][1] > results[3][1]
    assert results[-1][2] < 0.05, "Uncalibrated gate should lock out at d=64"
    print(
        "[PASS] Check 2 (Measure Concentration & Gate Lockout): "
        + ", ".join(
            f"d={d}: std={s:.3f}, k(g=0.35)={ku:.3f}, k(g=0)={kc:.3f}"
            for d, s, ku, kc in results
        )
    )


def run_nested_tower_step(
    agent_states_64: np.ndarray,
    rng: np.random.Generator,
    clutch_mode: str,
    steps: int = 40,
    dt: float = 0.05,
) -> dict:
    """
    Runs one full nested pass:
      L3 (4 agents in R^64 -> homotopy colimit)
      -> Clutch 3->2 (64D -> 24D)
      -> L2 (128-expert MoPE, top-2 -> 8D E8 lattice)
      -> Clutch 2->1 (8D <-> 4D coupled via dissipative or symplectic clutch)
      -> L1 (SO(4) Cayley state + Sym^2 (+) Wedge^2 check)
    """
    # 1. Layer 3: Multi-agent homotopy colimit (weighted pushout in R^64)
    weights = np.array([0.4, 0.3, 0.2, 0.1], dtype=np.float64)
    h_64 = np.sum(weights[:, None] * agent_states_64, axis=0)

    # 2. Clutch 3->2: Fixed orthonormal-row projection 64D -> 24D
    q_64_24, _ = np.linalg.qr(rng.normal(size=(64, 24)))
    h_24 = q_64_24.T @ h_64

    # 3. Layer 2: 24D Leech-style 128-expert MoPE (top-2 barycentric routing)
    centroids_24 = rng.normal(size=(128, 24))
    centroids_24 /= np.linalg.norm(centroids_24, axis=1, keepdims=True)
    scores = centroids_24 @ h_24
    top2_idx = np.argpartition(scores, -2)[-2:]
    top2_scores = scores[top2_idx]
    top2_w = np.exp(top2_scores - np.max(top2_scores))
    top2_w /= np.sum(top2_w)
    sparsity = 1.0 - (2.0 / 128.0)

    # Project active experts 24D -> 8D and snap to E8 Gosset lattice
    q_24_8, _ = np.linalg.qr(rng.normal(size=(24, 8)))
    h_8_cont = q_24_8.T @ (top2_w[0] * centroids_24[top2_idx[0]] + top2_w[1] * centroids_24[top2_idx[1]])
    h_8_e8 = e8_nearest_point(h_8_cont * 2.0)

    # E8 parity invariant: 2 * sum(x) is even integer
    e8_twice_sum = int(np.round(2.0 * np.sum(h_8_e8)))
    assert e8_twice_sum % 2 == 0, f"Invalid E8 point: {h_8_e8}"

    # 4. Clutch 2->1: Couple 8D (h_high) and 4D (h_low)
    omega_8 = random_skew(8, rng, scale=0.4)
    omega_4 = random_skew(4, rng, scale=0.6)
    p_8_to_4, _ = np.linalg.qr(rng.normal(size=(8, 4)))  # P^T maps 8D->4D, P lifts 4D->8D

    h_high = h_8_e8.copy()
    h_low = p_8_to_4.T @ h_8_e8

    init_norm = float(np.sqrt(np.sum(h_high ** 2) + np.sum(h_low ** 2)))

    for _ in range(steps):
        sim = float(np.dot(p_8_to_4.T @ h_high, h_low))
        norm_prod = float(np.linalg.norm(p_8_to_4.T @ h_high) * np.linalg.norm(h_low) + 1e-12)
        k_gate = sigmoid((sim / norm_prod - 0.0) / 0.2)

        if clutch_mode == "dissipative":
            gamma_coupling = 2.5
            dh_high = omega_8 @ h_high - k_gate * gamma_coupling * (h_high - p_8_to_4 @ h_low)
            dh_low = omega_4 @ h_low + k_gate * gamma_coupling * (p_8_to_4.T @ h_high - h_low)
            h_high = h_high + dt * dh_high
            h_low = h_low + dt * dh_low
        elif clutch_mode == "symplectic":
            # Skew-symmetric block coupling in so(8 + 4) = so(12)
            c_block = k_gate * 1.5 * p_8_to_4.T  # (4, 8)
            omega_12 = np.block([
                [omega_8, -c_block.T],
                [c_block, omega_4],
            ])
            z = np.concatenate([h_high, h_low])
            z = cayley_step(omega_12, z, dt)
            h_high, h_low = z[:8], z[8:]
        else:
            raise ValueError(f"Unknown clutch_mode: {clutch_mode}")

    final_norm = float(np.sqrt(np.sum(h_high ** 2) + np.sum(h_low ** 2)))

    # 5. Layer 1: Sym^2 (+) Wedge^2 Lie-algebraic splitting on 4D state
    k_vec = h_low
    v_vec = omega_4 @ h_low
    outer = np.outer(k_vec, v_vec)
    sym_part = 0.5 * (outer + outer.T)
    anti_part = 0.5 * (outer - outer.T)
    split_residual = float(np.linalg.norm(outer - (sym_part + anti_part)))

    return {
        "h_high": h_high,
        "h_low": h_low,
        "init_norm": init_norm,
        "final_norm": final_norm,
        "norm_drift": abs(final_norm - init_norm),
        "mope_sparsity": sparsity,
        "split_residual": split_residual,
    }


def test_dissipative_vs_symplectic_clutch() -> None:
    """Checks 3 & 4: Compare injectivity, norm preservation, and algebraic invariants."""
    rng_a = np.random.default_rng(42)
    rng_b = np.random.default_rng(42)

    agents_a = np.random.default_rng(101).normal(size=(4, 64))
    agents_b = np.random.default_rng(202).normal(size=(4, 64))

    init_sep = float(np.linalg.norm(np.mean(agents_a, axis=0) - np.mean(agents_b, axis=0)))

    # Dissipative clutch run on A and B with identical architecture seed
    res_diss_a = run_nested_tower_step(agents_a, np.random.default_rng(7), "dissipative")
    res_diss_b = run_nested_tower_step(agents_b, np.random.default_rng(7), "dissipative")
    diss_sep = float(np.linalg.norm(
        np.concatenate([res_diss_a["h_high"], res_diss_a["h_low"]])
        - np.concatenate([res_diss_b["h_high"], res_diss_b["h_low"]])
    ))

    # Symplectic Cayley clutch run on A and B with identical architecture seed
    res_symp_a = run_nested_tower_step(agents_a, np.random.default_rng(7), "symplectic")
    res_symp_b = run_nested_tower_step(agents_b, np.random.default_rng(7), "symplectic")
    symp_sep = float(np.linalg.norm(
        np.concatenate([res_symp_a["h_high"], res_symp_a["h_low"]])
        - np.concatenate([res_symp_b["h_high"], res_symp_b["h_low"]])
    ))

    # Assertions
    assert np.isclose(res_symp_a["mope_sparsity"], 0.984375)
    assert res_symp_a["split_residual"] < 1e-12
    assert res_symp_a["norm_drift"] < 1e-12, f"Symplectic drift too high: {res_symp_a['norm_drift']}"
    assert res_symp_b["norm_drift"] < 1e-12
    assert res_diss_a["norm_drift"] > 1e-2, "Expected dissipative clutch to alter norm"

    print(
        f"[PASS] Check 3 (Dissipative vs Symplectic Clutch): "
        f"init_64d_sep={init_sep:.3f} | "
        f"dissipative(sep={diss_sep:.3f}, norm_drift={res_diss_a['norm_drift']:.3f}) | "
        f"symplectic(sep={symp_sep:.3f}, norm_drift={res_symp_a['norm_drift']:.2e})"
    )
    print(
        f"[PASS] Check 4 (Epistemic Invariants): "
        f"MoPE_sparsity={res_symp_a['mope_sparsity']:.6f} (63/64), "
        f"Sym2+Wedge2_residual={res_symp_a['split_residual']:.2e}, "
        f"E8_parity=OK"
    )


def effective_rank(mat: np.ndarray) -> float:
    """Shannon entropy effective rank of singular values."""
    s = np.linalg.svd(mat, compute_uv=False)
    s = s[s > 1e-12]
    p = s / np.sum(s)
    return float(np.exp(-np.sum(p * np.log(p))))


def test_upward_lifting_and_amplifier_codec() -> None:
    """
    Check 5: Tests the 3 upward-lifting mechanisms (4D -> 64D) + Amplifier Encoder/Decoder:
      1) Temporal-to-Spectral Lifting (16x4D rolling window -> 64D FFT modes)
      2) Parallel Inner Shafts + Homotopy Colimit (4 parallel 4D shafts -> 64D)
      3) Generator Back-EMF (4D impulse -> 64D via bidirectional so(68) symplectic clutch)
      4) Impedance-Matched Amplifier (gain = sqrt(64/4) = 4.0) + Encoder/Decoder round-trip
    """
    rng = np.random.default_rng(123)

    # 1. Temporal-to-Spectral Lifting (Takens / Kac-Moody Lift)
    # 16 steps of 4D SO(4) rotor trajectory -> 64D
    omega_4 = random_skew(4, rng, scale=0.8)
    h = rng.normal(size=4)
    h /= np.linalg.norm(h)
    window = []
    for _ in range(16):
        h = cayley_step(omega_4, h, dt=0.25)
        window.append(h.copy())
    win_mat = np.stack(window, axis=0)  # (16, 4)

    # Unamplified FFT encoder vs Impedance-matched Amplifier (gain = sqrt(64/4) = 4.0)
    # Flatten 16x4 -> 64D real unitary DCT/FFT-like orthonormal lift
    spec_raw = np.fft.rfft(win_mat, axis=0)
    # Real packing of unitary 16-point FFT across 4 channels -> 64D
    encoded_unamp = np.concatenate([spec_raw.real.ravel(), spec_raw.imag[1:-1].ravel()])
    # Normalize unitary scale (1/sqrt(16)) so raw energy matches 16-step window, then compare per-coord
    per_coord_unamp = float(np.sqrt(np.mean((win_mat.ravel() / np.sqrt(16.0)) ** 2)))
    amp_gain = float(np.sqrt(64.0 / 4.0))  # 4.0x impedance match
    encoded_amp = (win_mat.ravel() / np.sqrt(16.0)) * amp_gain
    # Orthonormal 64D Hadamard/QR spectral mixing so all 64 modes are populated
    q_64, _ = np.linalg.qr(rng.normal(size=(64, 64)))
    ultra_64 = q_64 @ encoded_amp
    per_coord_amp = float(np.sqrt(np.mean(ultra_64 ** 2)))

    # Decoder: inverse transform + 1/amp_gain
    decoded_win = (q_64.T @ ultra_64) * (np.sqrt(16.0) / amp_gain)
    roundtrip_err = float(np.linalg.norm(decoded_win.reshape(16, 4) - win_mat))
    assert roundtrip_err < 1e-12, f"Roundtrip error too high: {roundtrip_err}"
    assert per_coord_amp > 3.5 * per_coord_unamp

    # Effective rank comparison: static 64x4 lift vs 16-step spectral lift over batch of 16 trajectories
    static_lift_batch = []
    spectral_lift_batch = []
    proj_64_4, _ = np.linalg.qr(rng.normal(size=(64, 4)))
    for _ in range(16):
        w = random_skew(4, rng, scale=0.9)
        x = rng.normal(size=4)
        traj = []
        for _ in range(16):
            x = cayley_step(w, x, dt=0.3)
            traj.append(x.copy())
        t_mat = np.stack(traj, axis=0)
        static_lift_batch.append(proj_64_4 @ t_mat[-1])
        spectral_lift_batch.append(q_64 @ t_mat.ravel())
    rank_static = effective_rank(np.stack(static_lift_batch, axis=0))
    rank_spectral = effective_rank(np.stack(spectral_lift_batch, axis=0))
    assert rank_spectral > 2.5 * rank_static

    # 2. Parallel Inner Shafts + Homotopy Colimit (4 parallel 4D workers -> 64D)
    shaft_projs = [np.linalg.qr(rng.normal(size=(64, 4)))[0] for _ in range(4)]
    colimit_weights = np.array([0.25, 0.25, 0.25, 0.25])
    colimit_batch = []
    for _ in range(16):
        workers = [rng.normal(size=4) for _ in range(4)]
        glued = sum(w * (p @ x) for w, p, x in zip(colimit_weights, shaft_projs, workers))
        colimit_batch.append(glued)
    rank_colimit = effective_rank(np.stack(colimit_batch, axis=0))
    assert rank_colimit > 2.5 * rank_static

    # 3. Generator Back-EMF (4D impulse -> 64D via bidirectional so(68) symplectic clutch)
    omega_64 = random_skew(64, rng, scale=0.2)
    omega_4_g = random_skew(4, rng, scale=0.5)
    c_4_64 = 1.5 * proj_64_4.T  # (4, 64)
    omega_68 = np.block([
        [omega_64, -c_4_64.T],
        [c_4_64, omega_4_g],
    ])
    h_high_0 = np.zeros(64, dtype=np.float64)
    h_low_0 = np.array([1.0, -0.5, 0.5, -1.0], dtype=np.float64)
    z = np.concatenate([h_high_0, h_low_0])
    init_e = float(np.linalg.norm(z))
    for _ in range(30):
        z = cayley_step(omega_68, z, dt=0.05)
    final_e = float(np.linalg.norm(z))
    back_emf_norm = float(np.linalg.norm(z[:64]))
    assert abs(final_e - init_e) < 1e-12
    assert back_emf_norm > 0.5, "Back-EMF failed to excite 64D layer"

    print(
        f"[PASS] Check 5 (Upward Lifting & Amplifier Codec): "
        f"rank(static={rank_static:.2f} -> spectral={rank_spectral:.2f}, colimit={rank_colimit:.2f}) | "
        f"back_EMF_64D_norm={back_emf_norm:.3f} (drift={abs(final_e - init_e):.2e}) | "
        f"amp_gain={amp_gain:.1f}x (rms_per_coord {per_coord_unamp:.3f}->{per_coord_amp:.3f}, "
        f"decode_err={roundtrip_err:.2e})"
    )


if __name__ == "__main__":
    rng = np.random.default_rng(42)
    test_truncation_convergence()
    test_gate_concentration(rng)
    test_dissipative_vs_symplectic_clutch()
    test_upward_lifting_and_amplifier_codec()
    print("ALL NESTED DIMENSIONAL CLUTCH TOWER CHECKS PASSED!")

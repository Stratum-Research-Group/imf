#!/usr/bin/env python3
"""Vol IV - run record IVX-12. CPU-only numpy port of csrc/fused_blackwell_bit_yoshida6.cu (lines 15-103): the 7 coefficients,
drift-kick-drift sub-steps, force F(q) = -W tanh(q) - 0.01 q. Tests arithmetic only; no CUDA runs.
A) order of convergence, scalar case (W = [[2.0]]), float64, T = 2, against a reference at dt/64.
B) energy behaviour for W diagonal (a gradient field, V = sum w_i log cosh q_i + 0.005 |q|^2): max relative |H-H0|/|H0| over a
   run of 20,000 steps at dt = 0.05, float64 and float32.
C) whether F is a gradient for general W: Jacobian J_ij = dF_i/dq_j = -W_ij sech^2(q_j) - 0.01 delta_ij; a gradient field needs J symmetric.
   Report max |J_ij - J_ji| for random W (dim 16, seed 12), symmetric W, and diagonal W."""
import json, numpy as np
w1, w2, w3 = -1.17767998417887, 0.235573213359357, 0.784513610477560
w0 = 1 - 2 * (w1 + w2 + w3)
C = [w3, w2, w1, w0, w1, w2, w3]
def force(q, W, dt_):
    return -(W @ np.tanh(q)) - dt_(0.01) * q
def run(q, p, W, dt, n, ft):
    one = ft(1.0); q = q.astype(ft); p = p.astype(ft); W = W.astype(ft); dt = ft(dt)
    for _ in range(n):
        for w in C:
            w = ft(w); c = ft(0.5) * w * dt; d = w * dt
            q = q + c * p
            f = -(W @ np.tanh(q)) - ft(0.01) * q
            p = p + d * f
            q = q + c * p
    return q, p
out = {"environment": "CPU-only, numpy " + np.__version__, "w0": w0, "sum_of_coefficients": float(sum(C))}
# A
W = np.array([[2.0]]); q0 = np.array([1.0]); p0 = np.array([0.0]); T = 2.0
refn = 64 * 200
qr, pr = run(q0, p0, W, T / refn, refn, np.float64)
errs = {}
prev = None
for n in (10, 20, 40, 80):
    q, p = run(q0, p0, W, T / n, n, np.float64)
    e = float(np.hypot(q[0] - qr[0], p[0] - pr[0])); errs[n] = e
orders = []
ns = sorted(errs)
for a, b in zip(ns, ns[1:]):
    orders.append(float(np.log2(errs[a] / errs[b])))
out["A_convergence"] = {"errors_by_steps": errs, "observed_order_between_successive_halvings": orders}
# B
wd = np.diag(np.linspace(0.5, 2.0, 16)); rng = np.random.default_rng(12)
q0 = rng.normal(0, 0.5, 16); p0 = rng.normal(0, 0.5, 16)
def H(q, p, W):
    q = q.astype(np.float64); p = p.astype(np.float64)
    return 0.5 * float(p @ p) + float(np.sum(np.diag(W) * np.log(np.cosh(q)))) + 0.005 * float(q @ q)
H0 = H(q0, p0, wd)
B = {}
for name, ft in (("float64", np.float64), ("float32", np.float32)):
    q, p = q0.copy(), p0.copy(); worst = 0.0
    for blk in range(200):
        q, p = run(q, p, wd, 0.05, 100, ft)
        worst = max(worst, abs(H(q, p, wd) - H0) / abs(H0))
    B[name] = {"H0": H0, "steps": 20000, "dt": 0.05, "max_rel_energy_error": worst}
out["B_energy_diagonal_W"] = B
# C
def asym(W, q):
    s2 = 1 / np.cosh(q) ** 2
    J = -W * s2[None, :] - 0.01 * np.eye(len(q))
    return float(np.max(np.abs(J - J.T)))
q = rng.normal(0, 0.5, 16)
Wg = rng.normal(0, 1, (16, 16)); Ws = (Wg + Wg.T) / 2
out["C_jacobian_asymmetry"] = {"random_W": asym(Wg, q), "symmetric_W": asym(Ws, q), "diagonal_W": asym(np.diag(np.diag(Wg)), q)}
print(json.dumps(out, indent=1))

#!/usr/bin/env python3
"""Vol IV - run record IVX-8. CPU-only Python (no numpy). Two arithmetic checks, neither runs CUDA.
A) csrc/fused_blackwell_bit_adjoint_neural_ode.cu lines 49-85: reverse loop applying a_new = a - 0.5*dt*(vjp1+vjp2),
   vjp = a*J, for the adjoint ODE da/dt = -a*J (banner). Port for a scalar J=lam and compare with the exact solution
   a(t) = a(T)*exp(lam*(T-t)) at t=0, for dt>0 and dt<0.
B) csrc/fused_blackwell_bit_dynamic_rope.cu lines 55-82: rotate a pair of 2-bit decoded values by angle, re-quantize to
   {-1.5,-0.5,0.5,1.5}. Report how often the output code equals the input code and the max abs error against the exact rotation."""
import json, math, random
def heun_reverse(lam, aT, dt, steps):
    a = aT
    for _ in range(steps):
        v1 = a * lam
        ap = a - dt * v1
        v2 = ap * lam
        a -= 0.5 * dt * (v1 + v2)
    return a
out = {"environment": "CPU-only, Python"}
T, steps, lam, aT = 1.0, 1000, 0.8, 1.0
exact = aT * math.exp(lam * (T - 0.0))
A = {"lam": lam, "T": T, "steps": steps, "aT": aT, "exact_a0": exact}
for name, dt in (("dt_positive", T / steps), ("dt_negative", -T / steps)):
    got = heun_reverse(lam, aT, dt, steps)
    A[name] = {"dt": dt, "ported_a0": got, "abs_err_vs_exact": abs(got - exact)}
out["A_adjoint_scalar"] = A
levels = [-1.5, -0.5, 0.5, 1.5]
def quant(x):
    return min(max(round(x + 1.5), 0), 3)   # python round: banker's, differs from roundf only at exact .5
random.seed(8)
same = 0; n = 0; maxerr = 0.0
for _ in range(100000):
    q0, q1 = random.choice(levels), random.choice(levels)
    ang = random.uniform(0, 2 * math.pi)
    c, s = math.cos(ang), math.sin(ang)
    r0, r1 = q0 * c - q1 * s, q0 * s + q1 * c
    c0, c1 = quant(r0), quant(r1)
    i0, i1 = int(q0 + 1.5), int(q1 + 1.5)
    same += (c0 == i0 and c1 == i1); n += 1
    maxerr = max(maxerr, abs(levels[c0] - r0), abs(levels[c1] - r1))
out["B_rope_requant"] = {"trials": n, "seed": 8, "angle": "uniform [0, 2pi)", "pair_code_unchanged_fraction": same / n,
                         "max_abs_err_vs_exact_rotation": maxerr}
print(json.dumps(out, indent=1))

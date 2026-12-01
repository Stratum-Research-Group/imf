#!/usr/bin/env python3
"""
Vol IV expansion, experiment 2 (run record IVX-2):
(a) Measure the error of the sigmoid minimax polynomial used by
    csrc/fused_blackwell_bit_swiglu_ffn.cu (0.5 + 0.197z - 0.004z^3,
    clamped to |z|<=6) against exact sigmoid, and against a
    least-squares best-fit cubic of the same form, to test the
    banner's "minimax" label.
(b) Port the SwiGLU kernel's contraction to CPU and demonstrate
    the hardcoded `for (hw = 0; hw < 4; ++hw)` truncation: with
    hidden_words > 4, activation words beyond the first four do
    not affect the output.
All CPU, float32/64, torch 2.14.1+cpu. IMF @ d35ba310.
"""
import json
import math
import torch

results = {"environment": "CPU-only test environment, torch " + torch.__version__,
           "source": "csrc/fused_blackwell_bit_swiglu_ffn.cu @ d35ba310"}

# (a) polynomial vs exact sigmoid
z = torch.linspace(-6.0, 6.0, 120001, dtype=torch.float64)
exact = 1.0 / (1.0 + torch.exp(-z))
poly = 0.5 + 0.197 * z - 0.004 * z ** 3
err_poly = (poly - exact).abs()

# least-squares cubic fit of form 0.5 + a*z + b*z^3 over the same grid
A = torch.stack([z, z ** 3], dim=1)
target = exact - 0.5
sol = torch.linalg.lstsq(A, target).solution
a_fit, b_fit = sol.tolist()
fit = 0.5 + a_fit * z + b_fit * z ** 3
err_fit = (fit - exact).abs()

results["sigmoid_polynomial"] = {
    "kernel_coefficients": {"linear": 0.197, "cubic": -0.004},
    "max_abs_error_kernel_poly": float(err_poly.max()),
    "at_z": float(z[err_poly.argmax()]),
    "least_squares_best_fit": {"linear": round(a_fit, 5), "cubic": round(b_fit, 6),
                               "max_abs_error": float(err_fit.max())},
    "note": "kernel poly max error vs best achievable by same cubic form",
}

# (b) truncation demonstration: port of the kernel's per-token math
def swiglu_port(x_packed, w_gate, w_up, w_down, hidden_words, inter_words, out_word=0):
    """Faithful port: gate/up contract ONLY over hw in 0..3 (kernel's
    hardcoded loop), reading x words (hw % hidden_words)."""
    down_accum = [0.0] * 16
    for iw in range(inter_words):
        gate_val = up_val = 0.0
        for hw in range(4):  # <-- the kernel's hardcoded bound
            xw = x_packed[hw % hidden_words]
            gw = w_gate[hw * inter_words + iw]
            uw = w_up[hw * inter_words + iw]
            for b in range(8):
                xv = float((xw >> (b * 2)) & 0x3) - 1.5
                gv = float((gw >> (b * 2)) & 0x3) - 1.5
                uv = float((uw >> (b * 2)) & 0x3) - 1.5
                gate_val += xv * gv
                up_val += xv * uv
        zc = min(max(gate_val * 0.1, -6.0), 6.0)
        swish = (gate_val * 0.1) * (0.5 + 0.197 * zc - 0.004 * zc ** 3)
        activated = swish * up_val
        dw = w_down[iw * hidden_words + out_word]
        for b in range(16):
            dv = float((dw >> (b * 2)) & 0x3) - 1.5
            down_accum[b] += activated * dv * 0.05
    return down_accum

torch.manual_seed(7)
hidden_words, inter_words = 8, 4   # hidden_dim 128 > 64: words 4..7 exist
x = torch.randint(0, 2 ** 31, (hidden_words,), dtype=torch.int64).tolist()
wg = torch.randint(0, 2 ** 31, (4 * inter_words,), dtype=torch.int64).tolist()
wu = torch.randint(0, 2 ** 31, (4 * inter_words,), dtype=torch.int64).tolist()
wd = torch.randint(0, 2 ** 31, (inter_words * hidden_words,), dtype=torch.int64).tolist()

base = swiglu_port(x, wg, wu, wd, hidden_words, inter_words)
x_mutated = list(x); x_mutated[5] ^= 0xAAAAAAAA  # flip bits in word 5 (beyond hw<4)
after = swiglu_port(x_mutated, wg, wu, wd, hidden_words, inter_words)
x_control = list(x); x_control[1] ^= 0xAAAAAAAA  # flip bits in word 1 (inside hw<4)
control = swiglu_port(x_control, wg, wu, wd, hidden_words, inter_words)

results["truncation_demo"] = {
    "hidden_words": hidden_words,
    "output_change_when_word5_mutated": max(abs(a - b) for a, b in zip(base, after)),
    "output_change_when_word1_mutated": max(abs(a - b) for a, b in zip(base, control)),
    "conclusion": "words beyond the first four are dead inputs to the kernel",
}

print(json.dumps(results, indent=1))

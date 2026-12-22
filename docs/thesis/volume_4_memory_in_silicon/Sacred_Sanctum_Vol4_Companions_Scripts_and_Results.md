# Sacred Sanctum Vol IV: Companion Scripts and Captured Outputs

> **Annotation (22 December 2026).** The Lean 4 material quoted in this file is a measurement record from the pilot tree `lean_pilot/Pilot/`, which was retired in the module collapse at commit `c9679598` on 21 December 2026. The quotation is historical: it records what the audit saw at the time, not the current state of the repository. Live proof paths are mapped in `docs/thesis/PROOF_PATH_REDIRECTS.md`.

Experiments exp1 to exp81. Scripts and captured results in the order they were produced. Not part of the manuscript word count.

**Author:** Nicholas Charles Mynhardt  
**Organization:** Stratum Research Group (SRG)

<div class="pb"></div>

## Vol4 exp1 attention reproduction

~~~~~~~~text
#!/usr/bin/env python3
"""
Vol IV expansion, experiment 1: reproduce the exact algorithm of
csrc/fused_blackwell_bit_attention.cu (IMF @ d35ba310) on CPU in float32
and check it against a reference masked-softmax attention. Also compute
the kernel's global-memory traffic model analytically.

The .cu implements, per (batch b, query q):
  pass 1: max_score = max over k<=q of (q . K[k]) * scale
  pass 2: out = sum_k exp(score_k - max) * V[k] / sum_k exp(score_k - max)
This is textbook causal softmax attention, computed with two full re-reads
of K per query.
"""
import json
import torch

torch.manual_seed(0)
HEAD_DIM = 32  # matches #define HEAD_DIM 32


def cu_algorithm(Q, K, V, scale):
    """Line-for-line port of fused_blackwell_bit_attention_kernel."""
    batch, seq_len, d = Q.shape
    out = torch.zeros_like(Q)
    for b in range(batch):
        for q_idx in range(seq_len):
            q_local = Q[b, q_idx]
            max_score = -1e20
            for k_idx in range(q_idx + 1):
                score = float((q_local * K[b, k_idx]).sum()) * scale
                if score > max_score:
                    max_score = score
            sum_exp = 0.0
            out_accum = torch.zeros(d)
            for k_idx in range(q_idx + 1):
                score = float((q_local * K[b, k_idx]).sum()) * scale
                score = torch.exp(torch.tensor(score - max_score)).item()
                sum_exp += score
                out_accum += score * V[b, k_idx]
            inv_sum = (1.0 / sum_exp) if sum_exp > 1e-6 else 0.0
            out[b, q_idx] = out_accum * inv_sum
    return out


def reference_attention(Q, K, V, scale):
    seq_len = Q.shape[1]
    scores = torch.einsum("bqd,bkd->bqk", Q, K) * scale
    mask = torch.triu(torch.ones(seq_len, seq_len, dtype=torch.bool), diagonal=1)
    scores = scores.masked_fill(mask, float("-inf"))
    return torch.softmax(scores, dim=-1) @ V


def traffic_model(seq_lens, batch=1, d=HEAD_DIM, bytes_per_float=4):
    """Bytes the .cu algorithm moves, counting only Q/K/V/Out traffic:
    per query q: read q (d), read K twice (2*(q+1)*d), read V once
    ((q+1)*d), write out (d)."""
    rows = []
    for n in seq_lens:
        q_bytes = batch * n * d * bytes_per_float
        k_bytes = batch * 2 * (n * (n + 1) // 2) * d * bytes_per_float
        v_bytes = batch * (n * (n + 1) // 2) * d * bytes_per_float
        out_bytes = batch * n * d * bytes_per_float
        flops = batch * 2 * 2 * (n * (n + 1) // 2) * d  # two score passes, dot products
        flops += batch * 2 * (n * (n + 1) // 2) * d      # V accumulation
        total = q_bytes + k_bytes + v_bytes + out_bytes
        rows.append({
            "seq_len": n,
            "bytes_moved": total,
            "flops": flops,
            "source_level_flop_per_byte_no_reuse": round(flops / total, 3),
        })
    return rows


results = {
    "record_type": "captured run output (not committed to any repository)",
    "environment": "CPU-only test environment, torch " + torch.__version__,
    "source": "csrc/fused_blackwell_bit_attention.cu @ d35ba310",
    "scope": "CPU float32 port agrees with reference on tested cases only; "
             "CUDA indexing, compilation, races, bounds and device numerical "
             "behavior are untested",
    "traffic_model_assumptions": "source-level load/store counts under a "
             "no-reuse assumption (no cache, register, or compiler reuse); "
             "these are NOT measured HBM traffic and establish no bottleneck",
    "correctness": [], "source_level_load_model": traffic_model([512, 2048, 8192, 32768])}

for seq_len in (64, 128, 256):
    Q = torch.randn(1, seq_len, HEAD_DIM)
    K = torch.randn(1, seq_len, HEAD_DIM)
    V = torch.randn(1, seq_len, HEAD_DIM)
    scale = 1.0 / (HEAD_DIM ** 0.5)
    got = cu_algorithm(Q, K, V, scale)
    want = reference_attention(Q, K, V, scale)
    results["correctness"].append({
        "seq_len": seq_len,
        "max_abs_diff_vs_reference": float((got - want).abs().max()),
    })

print(json.dumps(results, indent=1))
~~~~~~~~

<div class="pb"></div>

## Vol4 exp1 attention reproduction result

~~~~~~~~text
{
 "record_type": "captured run output (not committed to any repository)",
 "environment": "CPU-only test environment, torch 2.14.1+cpu",
 "source": "csrc/fused_blackwell_bit_attention.cu @ d35ba310",
 "scope": "CPU float32 port agrees with reference on tested cases only; CUDA indexing, compilation, races, bounds and device numerical behavior are untested",
 "traffic_model_assumptions": "source-level load/store counts under a no-reuse assumption (no cache, register, or compiler reuse); these are NOT measured HBM traffic and establish no bottleneck",
 "correctness": [
  {
   "seq_len": 64,
   "max_abs_diff_vs_reference": 3.2782554626464844e-07
  },
  {
   "seq_len": 128,
   "max_abs_diff_vs_reference": 3.5762786865234375e-07
  },
  {
   "seq_len": 256,
   "max_abs_diff_vs_reference": 5.364418029785156e-07
  }
 ],
 "source_level_load_model": [
  {
   "seq_len": 512,
   "bytes_moved": 50561024,
   "flops": 25214976,
   "source_level_flop_per_byte_no_reuse": 0.499
  },
  {
   "seq_len": 2048,
   "bytes_moved": 806223872,
   "flops": 402849792,
   "source_level_flop_per_byte_no_reuse": 0.5
  },
  {
   "seq_len": 8192,
   "bytes_moved": 12888571904,
   "flops": 6443237376,
   "source_level_flop_per_byte_no_reuse": 0.5
  },
  {
   "seq_len": 32768,
   "bytes_moved": 206173110272,
   "flops": 103082360832,
   "source_level_flop_per_byte_no_reuse": 0.5
  }
 ]
}
~~~~~~~~

<div class="pb"></div>

## Vol4 exp2 swiglu sigmoid truncation

~~~~~~~~text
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
~~~~~~~~

<div class="pb"></div>

## Vol4 exp2 swiglu sigmoid truncation result

~~~~~~~~text
{
 "environment": "CPU-only test environment, torch 2.14.1+cpu",
 "source": "csrc/fused_blackwell_bit_swiglu_ffn.cu @ d35ba310",
 "sigmoid_polynomial": {
  "kernel_coefficients": {
   "linear": 0.197,
   "cubic": -0.004
  },
  "max_abs_error_kernel_poly": 0.1795273768433654,
  "at_z": 6.0,
  "least_squares_best_fit": {
   "linear": 0.18061,
   "cubic": -0.003092,
   "max_abs_error": 0.08177242657952877
  },
  "note": "kernel poly max error vs best achievable by same cubic form"
 },
 "truncation_demo": {
  "hidden_words": 8,
  "output_change_when_word5_mutated": 0.0,
  "output_change_when_word1_mutated": 0.6845167337500002,
  "conclusion": "words beyond the first four are dead inputs to the kernel"
 }
}
~~~~~~~~

<div class="pb"></div>

## Vol4 exp3 host benchmarks ivx3

~~~~~~~~text
Vol IV - Run record IVX-3: host benchmark build and run
=======================================================
Environment: CPU-only test environment, g++ (C++20), pip libtorch torch 2.14.1+cpu.
Source: IMF @ d35ba310, csrc/benchmark_subbit_kernel.cpp, csrc/benchmark_leech24_kernel.cpp
(headers imf_subbit_kernel.hpp, imf_leech24_kernel.hpp).

Build commands (verbatim):
  TORCH=/home/sandbox/.local/lib/python3.10/site-packages/torch
  g++ -O2 -std=c++20 -D_GLIBCXX_USE_CXX11_ABI=1 -I$TORCH/include \
      -I$TORCH/include/torch/csrc/api/include benchmark_leech24_kernel.cpp \
      -o /tmp/bench_leech -L$TORCH/lib -ltorch -ltorch_cpu -lc10 -Wl,-rpath,$TORCH/lib
  g++ -O2 -std=c++20 -D_GLIBCXX_USE_CXX11_ABI=1 -I$TORCH/include \
      -I$TORCH/include/torch/csrc/api/include benchmark_subbit_kernel.cpp \
      -o /tmp/bench_subbit -L$TORCH/lib -ltorch -ltorch_cpu -lc10 -Wl,-rpath,$TORCH/lib

Captured run output (verbatim):

$ /tmp/bench_leech
===================================================================
  IMF 24D Leech Lattice (Lambda_24) C++ Sub-Bit Kernel Benchmark
===================================================================
[*] Execution Device: CPU
[*] Layer Shape: [8160, 8160] (~66.58M params)

--- Benchmark Results ---
  [Dense FP16 Baseline] Latency: 36502.8 us | Memory: 127.002 MB
  [Leech 24D Sub-Bit  ] Latency: 486244 us | Memory: 13.2294 MB
  Compression Ratio:   9.6x
  Speedup / Parity:    0.0750709x
===================================================================

$ /tmp/bench_subbit
==========================================================
  IMF Native C++ Sub-Bit Kernel POPCOUNT Benchmark
==========================================================
[*] Device: CPU
[OK] Forward output shape: [1, 16, 576]
[OK] Sub-bit dual-path forward pass latency: 124.029 microseconds per call
[OK] LittleBit-2 C++ kernel successfully validated!

Caveats: CPU-only; the CPU fp16 matmul path differs from any GPU's;
latencies compare the two paths as run in this environment only.
Captured run output, not committed to any repository.
~~~~~~~~

<div class="pb"></div>

## Vol4 exp4 atomicmax float bits

~~~~~~~~text
#!/usr/bin/env python3
"""Vol IV - experiment 4 (IVX-4): signed-int ordering of float32 bit patterns,
the comparison atomicMax((int*)&smem_max, __float_as_int(x)) performs in
csrc/fused_blackwell_bit_flash_decoding.cu. Pure Python struct, CPU only.
This tests the integer-ordering arithmetic, not the CUDA kernel."""
import json, struct
def as_int(x): return struct.unpack('<i', struct.pack('<f', x))[0]
init = -1e20
cases = {"all_negative": [-1.0, -2.0, -0.5], "mixed": [-1.0, 0.5, -2.0], "all_positive": [0.5, 1.0, 2.0]}
out = {"environment": "CPU-only, Python struct", "init_smem_max": init, "init_as_int": as_int(init), "cases": {}}
for name, vals in cases.items():
    m = as_int(init)
    for v in vals: m = max(m, as_int(v))   # what atomicMax over ints does
    picked = struct.unpack('<f', struct.pack('<i', m))[0]
    out["cases"][name] = {"scores": vals, "float_max": max(vals), "int_ordering_picks": picked, "agrees": picked == max(vals)}
print(json.dumps(out, indent=1))
~~~~~~~~

<div class="pb"></div>

## Vol4 exp4 atomicmax float bits result

~~~~~~~~text
{
 "environment": "CPU-only, Python struct",
 "init_smem_max": -1e+20,
 "init_as_int": -525502228,
 "cases": {
  "all_negative": {
   "scores": [
    -1.0,
    -2.0,
    -0.5
   ],
   "float_max": -0.5,
   "int_ordering_picks": -1.0000000200408773e+20,
   "agrees": false
  },
  "mixed": {
   "scores": [
    -1.0,
    0.5,
    -2.0
   ],
   "float_max": 0.5,
   "int_ordering_picks": 0.5,
   "agrees": true
  },
  "all_positive": {
   "scores": [
    0.5,
    1.0,
    2.0
   ],
   "float_max": 2.0,
   "int_ordering_picks": 2.0,
   "agrees": true
  }
 }
}
~~~~~~~~

<div class="pb"></div>

## Vol4 exp5 iouring census

~~~~~~~~text
#!/usr/bin/env python3
"""Vol IV - run record IVX-5: token census over csrc/fused_iouring_*.cpp.
Static text search only; nothing is compiled or run. Usage: exp5_iouring_census.py <csrc dir>"""
import glob, json, os, re, sys
d = sys.argv[1] if len(sys.argv) > 1 else "/downloads/imf/csrc"
files = sorted(glob.glob(os.path.join(d, "fused_iouring_*.cpp")))
T = {f: open(f, errors="replace").read() for f in files}
has = lambda f, pat: re.search(pat, T[f]) is not None
head = lambda f: "\n".join(T[f].splitlines()[:12])
Q = [f for f in files if has(f, r"io_uring_queue_init|io_uring_setup")]
NOTOK = [f for f in files if not has(f, r"io_uring_queue_init|io_uring_setup|IORING")]
SIM = [f for f in files if re.search("simulat", T[f], re.I)]
VER = [f for f in files if "verified = 1" in T[f]]
ENTER = r"io_uring_enter|io_uring_submit|IORING_OP_"
TEST = r"if.*verified|verified ==|verified &&"
r = {
 "files": len(files),
 "total_lines": sum(len(T[f].splitlines()) for f in files),
 "queue_init_or_setup": len(Q),
 "mention_liburing": sum(has(f, "liburing") for f in files),
 "no_ring_token": len(NOTOK),
 "simulat": len(SIM),
 "simulat_and_no_ring_token": len(set(SIM) & set(NOTOK)),
 "simulat_without_queue_init": sum(f not in Q for f in SIM),
 "simulat_with_Production_header": sum(bool(re.search("production", head(f), re.I)) for f in SIM),
 "Production_header_all": sum(bool(re.search("production", head(f), re.I)) for f in files),
 "ring_files_without_enter_submit_op": sum(not has(f, ENTER) for f in Q),
 "verified_eq_1_files": len(VER),
 "verified_eq_1_without_enter_submit_op": sum(not has(f, ENTER) for f in VER),
 "verified_eq_1_never_tested": sum(not has(f, TEST) for f in VER),
 "motivic_in_filename": sum("motivic" in os.path.basename(f) for f in files),
 "cohomology_or_motivic_in_text": sum(has(f, r"[Cc]ohomology|[Mm]otivic|Elliptic") for f in files),
}
print(json.dumps(r, indent=1))
~~~~~~~~

<div class="pb"></div>

## Vol4 exp5 iouring census result

~~~~~~~~text
{
 "files": 91,
 "total_lines": 10549,
 "queue_init_or_setup": 68,
 "mention_liburing": 38,
 "no_ring_token": 12,
 "simulat": 15,
 "simulat_and_no_ring_token": 6,
 "simulat_without_queue_init": 13,
 "simulat_with_Production_header": 10,
 "Production_header_all": 30,
 "ring_files_without_enter_submit_op": 27,
 "verified_eq_1_files": 25,
 "verified_eq_1_without_enter_submit_op": 22,
 "verified_eq_1_never_tested": 23,
 "motivic_in_filename": 10,
 "cohomology_or_motivic_in_text": 17
}
~~~~~~~~

<div class="pb"></div>

## Vol4 exp6 unused params

~~~~~~~~text
#!/usr/bin/env python3
"""Vol IV - run record IVX-6: unused-parameter census for __global__ kernels in csrc/*.cu.
Static text analysis. For each __global__ function, parameters are parsed from the signature and a
parameter counts as 'unused' if its name does not occur again in the function body (brace-matched).
Limits: comments/strings are not stripped, macros and helper calls are not followed."""
import glob, json, os, re, sys
d = sys.argv[1] if len(sys.argv) > 1 else "/downloads/imf/csrc"
pat = sys.argv[2] if len(sys.argv) > 2 else "*.cu"
rows = []
for f in sorted(glob.glob(os.path.join(d, pat))):
    t = open(f, errors="replace").read()
    for m in re.finditer(r"__global__[^(;{]*?\b(\w+)\s*\(", t):
        name = m.group(1); i = m.end(); depth = 1
        while i < len(t) and depth:
            depth += (t[i] == "("); depth -= (t[i] == ")"); i += 1
        sig = t[m.end():i-1]
        j = t.find("{", i)
        if j < 0 or t[i:j].strip(): continue   # declaration only
        k = j; depth = 0
        while k < len(t):
            depth += (t[k] == "{"); depth -= (t[k] == "}"); k += 1
            if depth == 0: break
        body = t[j:k]
        sig = re.sub(r"//[^\n]*", "", sig)
        params = []
        for p in sig.split(","):
            mm = re.search(r"(\w+)\s*(?:\[[^\]]*\])?\s*$", p.strip())
            if mm: params.append(mm.group(1))
        unused = [p for p in params if not re.search(r"\b%s\b" % re.escape(p), body)]
        rows.append({"file": os.path.basename(f), "kernel": name, "params": len(params), "unused": unused})
out = {"pattern": pat, "kernels": len(rows),
       "kernels_with_unused_param": sum(bool(r["unused"]) for r in rows),
       "total_unused_params": sum(len(r["unused"]) for r in rows),
       "rows": [r for r in rows if r["unused"]]}
print(json.dumps(out, indent=1))
~~~~~~~~

<div class="pb"></div>

## Vol4 exp6 unused params result

~~~~~~~~text
{
 "pattern": "*.cu",
 "kernels": 164,
 "kernels_with_unused_param": 9,
 "total_unused_params": 15,
 "rows": [
  {
   "file": "fused_blackwell_bit_adjoint_neural_ode.cu",
   "kernel": "fused_blackwell_bit_adjoint_neural_ode_kernel",
   "params": 7,
   "unused": [
    "X_traj"
   ]
  },
  {
   "file": "fused_blackwell_bit_chunked_sliding_attn.cu",
   "kernel": "fused_blackwell_bit_chunked_sliding_attn_kernel",
   "params": 10,
   "unused": [
    "base_theta",
    "scale_factor",
    "num_heads"
   ]
  },
  {
   "file": "fused_blackwell_bit_dynamic_rope.cu",
   "kernel": "fused_blackwell_bit_dynamic_rope_kernel",
   "params": 11,
   "unused": [
    "stride_seq",
    "stride_head"
   ]
  },
  {
   "file": "fused_blackwell_bit_flash_decoding.cu",
   "kernel": "fused_blackwell_bit_flash_decoding_kernel",
   "params": 11,
   "unused": [
    "paged_v_packed",
    "partial_out",
    "num_heads"
   ]
  },
  {
   "file": "fused_blackwell_bit_flash_sigmoid_attn.cu",
   "kernel": "fused_blackwell_bit_flash_sigmoid_attn_kernel",
   "params": 9,
   "unused": [
    "bias"
   ]
  },
  {
   "file": "fused_blackwell_bit_linear_retention.cu",
   "kernel": "fused_blackwell_bit_linear_retention_kernel",
   "params": 8,
   "unused": [
    "num_heads"
   ]
  },
  {
   "file": "fused_blackwell_bit_mla_absorb.cu",
   "kernel": "fused_blackwell_bit_mla_absorb_kernel",
   "params": 7,
   "unused": [
    "w_uk_absorbed",
    "batch_size"
   ]
  },
  {
   "file": "fused_blackwell_bit_rope_attention.cu",
   "kernel": "fused_blackwell_bit_rope_attention_kernel",
   "params": 11,
   "unused": [
    "rope_base"
   ]
  },
  {
   "file": "fused_blackwell_serre_modularity_conductor.cu",
   "kernel": "fused_blackwell_serre_conductor_kernel",
   "params": 9,
   "unused": [
    "p_prime"
   ]
  }
 ]
}
~~~~~~~~

<div class="pb"></div>

## Vol4 exp7 bit rotation positional

~~~~~~~~text
#!/usr/bin/env python3
"""Vol IV - run record IVX-7: positional behavior of the bit-rotation 'RoPE' in
csrc/fused_blackwell_bit_rope_attention.cu (lines 47-50): hamming = popcount(rotl(q,i%32) ^ rotl(k,j%32)).
CPU-only Python port of that arithmetic on random 32-bit words. Tests the arithmetic, not the CUDA kernel."""
import json, random
M = 0xFFFFFFFF
def rotl(x, n):
    n %= 32
    return ((x << n) | (x >> ((32 - n) % 32))) & M
pc = lambda x: bin(x).count("1")
random.seed(7)
trials = 20000
rel_ok = 0; shift_ok = 0; alias = 0
for _ in range(trials):
    q, k = random.getrandbits(32), random.getrandbits(32)
    i, j = random.randrange(4096), random.randrange(4096)
    s = pc(rotl(q, i) ^ rotl(k, j))
    # relative form: popcount(q ^ rotl(k, j - i))
    rel_ok += (s == pc(q ^ rotl(k, (j - i) % 32)))
    # same relative offset, both positions shifted by an arbitrary t
    t = random.randrange(4096)
    shift_ok += (s == pc(rotl(q, i + t) ^ rotl(k, j + t)))
    # aliasing: positions 32 apart give identical scores
    alias += (s == pc(rotl(q, i) ^ rotl(k, j + 32)))
out = {"environment": "CPU-only, Python", "seed": 7, "trials": trials,
       "score_equals_popcount_q_xor_rot_k_by_(j-i)": rel_ok,
       "score_unchanged_when_both_positions_shift": shift_ok,
       "score_unchanged_when_j_moves_by_32": alias}
print(json.dumps(out, indent=1))
~~~~~~~~

<div class="pb"></div>

## Vol4 exp7 bit rotation positional result

~~~~~~~~text
{
 "environment": "CPU-only, Python",
 "seed": 7,
 "trials": 20000,
 "score_equals_popcount_q_xor_rot_k_by_(j-i)": 20000,
 "score_unchanged_when_both_positions_shift": 20000,
 "score_unchanged_when_j_moves_by_32": 20000
}
~~~~~~~~

<div class="pb"></div>

## Vol4 exp8 adjoint and rope quant

~~~~~~~~text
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
~~~~~~~~

<div class="pb"></div>

## Vol4 exp8 adjoint and rope quant result

~~~~~~~~text
{
 "environment": "CPU-only, Python",
 "A_adjoint_scalar": {
  "lam": 0.8,
  "T": 1.0,
  "steps": 1000,
  "aT": 1.0,
  "exact_a0": 2.225540928492468,
  "dt_positive": {
   "dt": 0.001,
   "ported_a0": 0.44932900248297447,
   "abs_err_vs_exact": 1.7762119260094935
  },
  "dt_negative": {
   "dt": -0.001,
   "ported_a0": 2.225540738693563,
   "abs_err_vs_exact": 1.8979890503700858e-07
  }
 },
 "B_rope_requant": {
  "trials": 100000,
  "seed": 8,
  "angle": "uniform [0, 2pi)",
  "pair_code_unchanged_fraction": 0.14151,
  "max_abs_err_vs_exact_rotation": 0.6213203435058512
 }
}
~~~~~~~~

<div class="pb"></div>

## Vol4 exp9 banner vs code tokens

~~~~~~~~text
#!/usr/bin/env python3
"""Vol IV - run record IVX-9: banner-vs-code token check over csrc/*.cu (static text analysis; nothing compiled).
Banner = the leading comment text (the first block comment or the run of // lines at file start; skipping #include lines
is not needed because only comment text is taken). Code = file text with all comments removed.
Each claim phrase in the banner is paired with a code token whose presence the claim implies.
Limits: a phrase may be used loosely; a token may live in a header the file includes; absence is 'not found in the file'."""
import glob, json, os, re, sys
d = sys.argv[1] if len(sys.argv) > 1 else "/downloads/imf/csrc"
pat = sys.argv[2] if len(sys.argv) > 2 else "*.cu"
CLAIMS = {  # claim name: (banner regex, code regex that should exist)
 "shared memory": (r"shared[- ]memory|smem|shared tile", r"__shared__|extern\s+__shared__"),
 "warp-level": (r"warp[- ]level|warp shuffle|warp register|in warp", r"__shfl|__syncwarp|__ballot|__activemask"),
 "popcount": (r"popcount|hamming", r"__popc|__popcll|popcount"),
 "tensor core / MMA": (r"tensor core|\bmma\b|wgmma|tcgen05", r"\bmma\.|wmma|wgmma|tcgen05|mma_sync|nvcuda::wmma"),
 "async copy / TMA": (r"cp\.async|\bTMA\b|tensor memory accelerator", r"cp\.async|cp_async|cuda::memcpy_async|__pipeline|cp\.reduce\.async|tma"),
 "atomics": (r"atomic", r"atomic[A-Z]\w*\(|atomic_"),
}
def strip(t):
    return re.sub(r"//[^\n]*|/\*.*?\*/", "", t, flags=re.S)
def banner(t):
    m = re.match(r"\s*(/\*.*?\*/)", t, re.S)
    if m: return m.group(1)
    lines = []
    for ln in t.splitlines():
        s = ln.strip()
        if s.startswith("//"): lines.append(s)
        elif s.startswith("#") or not s: 
            if lines: break
            continue
        else: break
    return "\n".join(lines)
rows = []; tot = {k: [0, 0] for k in CLAIMS}  # [claimed, claimed_but_absent]
files = sorted(glob.glob(os.path.join(d, pat)))
for f in files:
    t = open(f, errors="replace").read()
    b, c = banner(t), strip(t)
    miss = []
    for k, (bp, cp) in CLAIMS.items():
        if re.search(bp, b, re.I):
            tot[k][0] += 1
            if not re.search(cp, c, re.I if k == "async copy / TMA" else 0):
                tot[k][1] += 1; miss.append(k)
    if miss: rows.append({"file": os.path.basename(f), "claimed_but_not_found": miss})
out = {"pattern": pat, "files": len(files),
       "files_with_a_claim_not_found": len(rows),
       "by_claim": {k: {"files_claiming": v[0], "claimed_not_found_in_code": v[1]} for k, v in tot.items()},
       "rows": rows}
print(json.dumps(out, indent=1))
~~~~~~~~

<div class="pb"></div>

## Vol4 exp9 banner vs code tokens result

~~~~~~~~text
{
 "pattern": "*.cu",
 "files": 160,
 "files_with_a_claim_not_found": 24,
 "by_claim": {
  "shared memory": {
   "files_claiming": 11,
   "claimed_not_found_in_code": 5
  },
  "warp-level": {
   "files_claiming": 35,
   "claimed_not_found_in_code": 18
  },
  "popcount": {
   "files_claiming": 3,
   "claimed_not_found_in_code": 1
  },
  "tensor core / MMA": {
   "files_claiming": 0,
   "claimed_not_found_in_code": 0
  },
  "async copy / TMA": {
   "files_claiming": 0,
   "claimed_not_found_in_code": 0
  },
  "atomics": {
   "files_claiming": 0,
   "claimed_not_found_in_code": 0
  }
 },
 "rows": [
  {
   "file": "fused_blackwell_arakelov_intersection.cu",
   "claimed_but_not_found": [
    "warp-level"
   ]
  },
  {
   "file": "fused_blackwell_bit_attention.cu",
   "claimed_but_not_found": [
    "warp-level"
   ]
  },
  {
   "file": "fused_blackwell_bit_berry_phase.cu",
   "claimed_but_not_found": [
    "warp-level"
   ]
  },
  {
   "file": "fused_blackwell_bit_caputo_sde.cu",
   "claimed_but_not_found": [
    "warp-level"
   ]
  },
  {
   "file": "fused_blackwell_bit_chunked_sliding_attn.cu",
   "claimed_but_not_found": [
    "shared memory"
   ]
  },
  {
   "file": "fused_blackwell_bit_clifford_fft.cu",
   "claimed_but_not_found": [
    "warp-level"
   ]
  },
  {
   "file": "fused_blackwell_bit_flash_sigmoid_attn.cu",
   "claimed_but_not_found": [
    "shared memory"
   ]
  },
  {
   "file": "fused_blackwell_bit_glru.cu",
   "claimed_but_not_found": [
    "shared memory"
   ]
  },
  {
   "file": "fused_blackwell_bit_krylov_schur.cu",
   "claimed_but_not_found": [
    "warp-level"
   ]
  },
  {
   "file": "fused_blackwell_bit_lanczos.cu",
   "claimed_but_not_found": [
    "warp-level"
   ]
  },
  {
   "file": "fused_blackwell_bit_linear_residual.cu",
   "claimed_but_not_found": [
    "shared memory"
   ]
  },
  {
   "file": "fused_blackwell_bit_lorentz_add.cu",
   "claimed_but_not_found": [
    "warp-level"
   ]
  },
  {
   "file": "fused_blackwell_bit_polar_svd.cu",
   "claimed_but_not_found": [
    "warp-level"
   ]
  },
  {
   "file": "fused_blackwell_bit_rmsnorm.cu",
   "claimed_but_not_found": [
    "warp-level"
   ]
  },
  {
   "file": "fused_blackwell_bit_ssm_ode_solver.cu",
   "claimed_but_not_found": [
    "warp-level"
   ]
  },
  {
   "file": "fused_blackwell_bit_yoshida6.cu",
   "claimed_but_not_found": [
    "warp-level"
   ]
  },
  {
   "file": "fused_blackwell_chunked_ssm.cu",
   "claimed_but_not_found": [
    "warp-level"
   ]
  },
  {
   "file": "fused_blackwell_fp4_permute.cu",
   "claimed_but_not_found": [
    "warp-level"
   ]
  },
  {
   "file": "fused_blackwell_grr_todd_chern.cu",
   "claimed_but_not_found": [
    "warp-level"
   ]
  },
  {
   "file": "fused_blackwell_lie_rolling_kv.cu",
   "claimed_but_not_found": [
    "warp-level"
   ]
  },
  {
   "file": "fused_blackwell_mixed_ternary_fp4.cu",
   "claimed_but_not_found": [
    "popcount"
   ]
  },
  {
   "file": "fused_blackwell_serre_duality_trace.cu",
   "claimed_but_not_found": [
    "warp-level"
   ]
  },
  {
   "file": "fused_blackwell_weil_reciprocity_divisor.cu",
   "claimed_but_not_found": [
    "warp-level"
   ]
  },
  {
   "file": "fused_plq_gemv.cu",
   "claimed_but_not_found": [
    "shared memory"
   ]
  }
 ]
}
~~~~~~~~

<div class="pb"></div>

## Vol4 exp10 recompute iouring bandwidth

~~~~~~~~text
#!/usr/bin/env python3
"""Vol IV - run record IVX-10. CPU-only arithmetic over the committed result file
docs/benchmarks/reproducible_iouring_hardware_benchmark.json at IMF @ d35ba310, using the formulas visible in
scripts/benchmark_iouring_hardware.py: gather/scatter bandwidth = (total_bytes/2**20)/time ; rollback bandwidth = size_mb/time,
where the rollback read length is min(size_bytes, 16 MiB) (script line 97). Recomputes each row from its latency_us and
reports the bytes the script actually requested per iteration. Nothing is measured; the file's numbers are taken as given."""
import json, sys
p = sys.argv[1] if len(sys.argv) > 1 else "/downloads/imf/docs/benchmarks/reproducible_iouring_hardware_benchmark.json"
d = json.load(open(p))
rows = []
for k, v in d["gather_scatter_engine"].items():
    t = v["latency_us"] / 1e6
    rows.append({"row": "gather_scatter/" + k, "reported_MiB_s": v["bandwidth_mb_per_sec"],
                 "recomputed_MiB_s_from_total_bytes": round((v["total_bytes"] / 2**20) / t, 2),
                 "bytes_requested_per_iter": v["total_bytes"]})
for k, v in d["checkpoint_rollback_engine"].items():
    t = v["latency_us"] / 1e6
    req = min(v["size_mb"] * 2**20, 16 * 2**20)
    rows.append({"row": "checkpoint_rollback/" + k, "reported_MiB_s": v["bandwidth_mb_per_sec"],
                 "recomputed_MiB_s_from_size_mb": round(v["size_mb"] / t, 2),
                 "bytes_requested_per_iter": req,
                 "MiB_s_if_requested_bytes_were_transferred": round((req / 2**20) / t, 2),
                 "reported_over_requested_ratio": round(v["bandwidth_mb_per_sec"] / ((req / 2**20) / t), 3)})
print(json.dumps({"source": p, "rows": rows}, indent=1))
~~~~~~~~

<div class="pb"></div>

## Vol4 exp10 recompute iouring bandwidth result

~~~~~~~~text
{
 "source": "/downloads/imf/docs/benchmarks/reproducible_iouring_hardware_benchmark.json",
 "rows": [
  {
   "row": "gather_scatter/16_vecs_4KB",
   "reported_MiB_s": 273.42,
   "recomputed_MiB_s_from_total_bytes": 273.43,
   "bytes_requested_per_iter": 65536
  },
  {
   "row": "gather_scatter/64_vecs_4KB",
   "reported_MiB_s": 612.29,
   "recomputed_MiB_s_from_total_bytes": 612.29,
   "bytes_requested_per_iter": 262144
  },
  {
   "row": "gather_scatter/256_vecs_4KB",
   "reported_MiB_s": 669.84,
   "recomputed_MiB_s_from_total_bytes": 669.84,
   "bytes_requested_per_iter": 1048576
  },
  {
   "row": "gather_scatter/1024_vecs_4KB",
   "reported_MiB_s": 1179.11,
   "recomputed_MiB_s_from_total_bytes": 1179.11,
   "bytes_requested_per_iter": 4194304
  },
  {
   "row": "checkpoint_rollback/1MB",
   "reported_MiB_s": 39228.45,
   "recomputed_MiB_s_from_size_mb": 39231.07,
   "bytes_requested_per_iter": 1048576,
   "MiB_s_if_requested_bytes_were_transferred": 39231.07,
   "reported_over_requested_ratio": 1.0
  },
  {
   "row": "checkpoint_rollback/4MB",
   "reported_MiB_s": 34498.67,
   "recomputed_MiB_s_from_size_mb": 34497.63,
   "bytes_requested_per_iter": 4194304,
   "MiB_s_if_requested_bytes_were_transferred": 34497.63,
   "reported_over_requested_ratio": 1.0
  },
  {
   "row": "checkpoint_rollback/16MB",
   "reported_MiB_s": 13530.2,
   "recomputed_MiB_s_from_size_mb": 13530.2,
   "bytes_requested_per_iter": 16777216,
   "MiB_s_if_requested_bytes_were_transferred": 13530.2,
   "reported_over_requested_ratio": 1.0
  },
  {
   "row": "checkpoint_rollback/64MB",
   "reported_MiB_s": 43159.37,
   "recomputed_MiB_s_from_size_mb": 43159.26,
   "bytes_requested_per_iter": 16777216,
   "MiB_s_if_requested_bytes_were_transferred": 10789.81,
   "reported_over_requested_ratio": 4.0
  }
 ]
}
~~~~~~~~

<div class="pb"></div>

## Vol4 exp11 timing hygiene census

~~~~~~~~text
#!/usr/bin/env python3
"""Vol IV - run record IVX-11: timing-hygiene token census over Python files under scripts/ and benchmarks/ (static text search).
A file 'times' if it contains time.perf_counter or time.time or timeit; 'touches CUDA' if it contains 'cuda' (case-insens.)
or '.so' loads via ctypes.CDLL; 'syncs' if it contains cuda.synchronize / torch.cuda.Event / cudaDeviceSynchronize / cudaEvent.
'warms up' if it contains 'warm'. Limits: a file may synchronize in an imported helper; presence is not correct use."""
import glob, json, os, re, sys
root = sys.argv[1] if len(sys.argv) > 1 else "/downloads/imf"
files = [f for sub in ("scripts", "benchmarks") for f in glob.glob(os.path.join(root, sub, "**", "*.py"), recursive=True)]
rows = {"files": len(files), "time": 0, "time_and_cuda": 0, "time_cuda_no_sync": 0, "time_cuda_no_warmup": 0,
        "time_cuda_no_sync_no_warmup": 0, "ctypes_cdll_files": 0, "writes_json": 0}
bad = []
for f in files:
    t = open(f, errors="replace").read()
    tm = re.search(r"perf_counter|time\.time\(|timeit", t) is not None
    cu = re.search(r"cuda|CDLL", t, re.I) is not None
    sy = re.search(r"synchronize|cuda\.Event|cudaEvent|torch\.cuda\.Event", t) is not None
    wu = re.search(r"warm", t, re.I) is not None
    rows["time"] += tm
    rows["ctypes_cdll_files"] += ("CDLL" in t)
    rows["writes_json"] += ("json.dump" in t)
    if tm and cu:
        rows["time_and_cuda"] += 1
        rows["time_cuda_no_sync"] += (not sy)
        rows["time_cuda_no_warmup"] += (not wu)
        if not sy and not wu: rows["time_cuda_no_sync_no_warmup"] += 1
        if not sy: bad.append(os.path.relpath(f, root))
rows["files_time_cuda_no_sync"] = sorted(bad)[:40]
print(json.dumps(rows, indent=1))
~~~~~~~~

<div class="pb"></div>

## Vol4 exp11 timing hygiene census result

~~~~~~~~text
{
 "files": 590,
 "time": 360,
 "time_and_cuda": 244,
 "time_cuda_no_sync": 54,
 "time_cuda_no_warmup": 68,
 "time_cuda_no_sync_no_warmup": 50,
 "ctypes_cdll_files": 11,
 "writes_json": 107,
 "files_time_cuda_no_sync": [
  "benchmarks/benchmark_iouring_eventfd_reactor.py",
  "benchmarks/benchmark_multiturn_drift.py",
  "benchmarks/legacy_benchmarks/benchmark_1b_multidomain_eval.py",
  "benchmarks/legacy_benchmarks/benchmark_4k_speculative.py",
  "benchmarks/legacy_benchmarks/benchmark_comprehensive_rigorous_evaluation.py",
  "benchmarks/legacy_benchmarks/benchmark_full_mbpp_gsm8k.py",
  "benchmarks/legacy_benchmarks/benchmark_joint_recon_ablation.py",
  "benchmarks/legacy_benchmarks/benchmark_long_context_mqar.py",
  "benchmarks/legacy_benchmarks/benchmark_mqar.py",
  "benchmarks/legacy_benchmarks/benchmark_multihop_logic_chains.py",
  "benchmarks/legacy_benchmarks/benchmark_polytope_ablation.py",
  "benchmarks/legacy_benchmarks/benchmark_polytope_k_ablation.py",
  "scripts/autonomous_knowledge_distiller.py",
  "scripts/bench_all.py",
  "scripts/benchmark_cognitive_flow_state_machine.py",
  "scripts/benchmark_iouring_hardware.py",
  "scripts/benchmark_soliton_downstream.py",
  "scripts/benchmark_subbit_quantization_fidelity.py",
  "scripts/build_frontier_science_corpus.py",
  "scripts/cli_distill.py",
  "scripts/continuous_autonomous_hyper_distillation.py",
  "scripts/eval/evaluate_1b_foundation_benchmarks.py",
  "scripts/experiments/demo_autonomous_mcts_prover.py",
  "scripts/experiments/demo_char_lm.py",
  "scripts/generate_council_ideas_export.py",
  "scripts/imf_foundation_fast_infer.py",
  "scripts/run_all_benchmarks_and_audit.py",
  "scripts/run_architecture_ablations.py",
  "scripts/run_distillation_heldout_benchmark.py",
  "scripts/run_megagym_pipeline.py",
  "scripts/serialize_7b_distilled_step1000_to_imf.py",
  "scripts/stress_test_iouring_dma.py",
  "scripts/train_cognitive_workflow_sft.py",
  "scripts/train_plan_and_design_sft.py",
  "scripts/training/train_1b_curriculum_deepening.py",
  "scripts/training/train_1b_foundation_model.py",
  "scripts/training/train_1b_sft_finetuning.py",
  "scripts/training/train_235m_lie_riemannian.py",
  "scripts/training/train_distillation_drafter.py",
  "scripts/training/train_distributed_imf.py"
 ]
}
~~~~~~~~

<div class="pb"></div>

## Vol4 exp12 yoshida6 port

~~~~~~~~text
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
~~~~~~~~

<div class="pb"></div>

## Vol4 exp12 yoshida6 port result

~~~~~~~~text
{
 "environment": "CPU-only, numpy 2.2.6",
 "w0": 1.3151863206839063,
 "sum_of_coefficients": 1.0,
 "A_convergence": {
  "errors_by_steps": {
   "10": 1.2033535042105803e-06,
   "20": 1.9274235017148556e-08,
   "40": 3.0306399759355305e-10,
   "80": 4.7562203021229436e-12
  },
  "observed_order_between_successive_halvings": [
   5.9642431075677305,
   5.990907313618507,
   5.993663127059761
  ]
 },
 "B_energy_diagonal_W": {
  "float64": {
   "H0": 3.7817501370882263,
   "steps": 20000,
   "dt": 0.05,
   "max_rel_energy_error": 7.307523352412013e-11
  },
  "float32": {
   "H0": 3.7817501370882263,
   "steps": 20000,
   "dt": 0.05,
   "max_rel_energy_error": 1.0699944278638516e-05
  }
 },
 "C_jacobian_asymmetry": {
  "random_W": 3.491000516382266,
  "symmetric_W": 0.5648026390580609,
  "diagonal_W": 0.0
 }
}
~~~~~~~~

<div class="pb"></div>

## Vol4 exp13 lanczos port

~~~~~~~~text
# IVX-13: numpy port of fused_blackwell_bit_lanczos.cu (IMF d35ba310). CPU only.
import numpy as np, json
def lanczos(A,v0,steps,dt):
    A=A.astype(dt); N=16; V=np.zeros((9,N),dt); al=np.zeros(8,dt); be=np.zeros(8,dt)
    n=np.sqrt(np.sum(v0.astype(dt)**2)); n=dt(1) if n<dt(1e-8) else n
    V[0]=v0.astype(dt)/n
    for j in range(min(steps,8)):
        w=A@V[j]; a=np.sum(V[j]*w); al[j]=a
        w=w-a*V[j]
        if j>0: w=w-be[j-1]*V[j-1]
        for k in range(j+1):
            p=np.sum(V[k]*w); w=w-p*V[k]
        b=np.sqrt(np.sum(w*w)); be[j]=b
        V[j+1]= w/b if b>dt(1e-7) else 0
    return al,be,V
rng=np.random.default_rng(13); res={}
for dt in (np.float64,np.float32):
    errs=[];orth=[];ext=[]
    for t in range(200):
        M=rng.standard_normal((16,16)); A=(M+M.T)/2; v=rng.standard_normal(16)
        al,be,V=lanczos(A,v,8,dt)
        T=np.diag(al.astype(float))+np.diag(be[:7].astype(float),1)+np.diag(be[:7].astype(float),-1)
        Vk=V[:8].astype(float); orth.append(np.abs(Vk@Vk.T-np.eye(8)).max())
        errs.append(np.abs(Vk@A.astype(float)@Vk.T-T).max())
        ev=np.linalg.eigvalsh(A); te=np.linalg.eigvalsh(T)
        ext.append((abs(te[-1]-ev[-1]),abs(te[0]-ev[0])))
    ext=np.array(ext)
    res[dt.__name__]={"max_orth_err":max(orth),"max_|V^TAV-T|":max(errs),
      "median_top_eig_err_8steps":float(np.median(ext[:,0])),"median_bottom_eig_err_8steps":float(np.median(ext[:,1])),"max_top_eig_err":float(ext[:,0].max())}
# nonsymmetric A (kernel has no symmetry check)
M=rng.standard_normal((16,16)); al,be,V=lanczos(M,rng.standard_normal(16),8,np.float64)
Vk=V[:8]; res["nonsym_|V^TAV-T|_max"]=float(np.abs(Vk@M@Vk.T-(np.diag(al)+np.diag(be[:7],1)+np.diag(be[:7],-1))).max())
# zero v0
al,be,V=lanczos(np.eye(16),np.zeros(16),8,np.float32); res["zero_v0_alpha"]=al.tolist();res["zero_v0_beta"]=be.tolist()
# breakdown: A=I
al,be,V=lanczos(np.eye(16),rng.standard_normal(16),8,np.float64); res["identity_beta"]=be.tolist()
# static float count per thread
res["static_float_array_elems"]=256+9*16+8+8+16
print(json.dumps(res,indent=1))
json.dump(res,open("exp13_lanczos_port.result.json","w"),indent=1)
~~~~~~~~

<div class="pb"></div>

## Vol4 exp13 lanczos port result

~~~~~~~~text
{
 "float64": {
  "max_orth_err": 4.440892098500626e-16,
  "max_|V^TAV-T|": 1.7763568394002505e-15,
  "median_top_eig_err_8steps": 0.003926207542146454,
  "median_bottom_eig_err_8steps": 0.0032014611302462193,
  "max_top_eig_err": 1.8505605965971963
 },
 "float32": {
  "max_orth_err": 2.1396983507226963e-07,
  "max_|V^TAV-T|": 7.172454177251097e-07,
  "median_top_eig_err_8steps": 0.0060401924095332404,
  "median_bottom_eig_err_8steps": 0.004107337380252485,
  "max_top_eig_err": 1.36316152056687
 },
 "nonsym_|V^TAV-T|_max": 6.533009548717385,
 "zero_v0_alpha": [
  0.0,
  0.0,
  0.0,
  0.0,
  0.0,
  0.0,
  0.0,
  0.0
 ],
 "zero_v0_beta": [
  0.0,
  0.0,
  0.0,
  0.0,
  0.0,
  0.0,
  0.0,
  0.0
 ],
 "identity_beta": [
  3.090738766346832e-17,
  7.42186159878722e-33,
  0.0,
  0.0,
  0.0,
  0.0,
  0.0,
  0.0
 ],
 "static_float_array_elems": 432
}
~~~~~~~~

<div class="pb"></div>

## Vol4 exp14 krylov schur port

~~~~~~~~text
# IVX-14: numpy port of fused_blackwell_bit_krylov_schur.cu (IMF d35ba310), float64, CPU only.
import numpy as np, json
def kernel(A,v0,iters):
    N=16;K=8;V=np.zeros((K+1,N));al=np.zeros(K);be=np.zeros(K)
    n=np.linalg.norm(v0); n=1.0 if n<1e-8 else n; V[0]=v0/n
    for it in range(iters):
        for j in range(K):
            w=A@V[j];a=V[j]@w;al[j]=a;w=w-a*V[j]
            if j>0:w=w-be[j-1]*V[j-1]
            for k in range(j+1): w=w-(V[k]@w)*V[k]
            b=np.linalg.norm(w);be[j]=b;V[j+1]=w/b if b>1e-7 else 0
    return al[:4].copy(),V[:4].copy()
rng=np.random.default_rng(14);res={}
same=[];top_gap=[];resid=[]
for t in range(200):
    M=rng.standard_normal((16,16));A=(M+M.T)/2;v=rng.standard_normal(16)
    a1,V1=kernel(A,v,1);a5,V5=kernel(A,v,5)
    same.append(max(np.abs(a1-a5).max(),np.abs(V1-V5).max()))
    ev=np.linalg.eigvalsh(A)
    top_gap.append(np.abs(np.sort(a1)[::-1]-ev[::-1][:4]).max())
    # residual of first output vector as eigenvector
    x=V1[0];resid.append(np.linalg.norm(A@x-(x@A@x)*x))
res["max_diff_iter1_vs_iter5"]=float(max(same))
res["median_max_abs_gap_alpha_vs_top4_eig"]=float(np.median(top_gap))
res["median_residual_of_output_vec0"]=float(np.median(resid))
res["min_residual_of_output_vec0"]=float(np.min(resid))
print(json.dumps(res,indent=1));json.dump(res,open("exp14_krylov_schur_port.result.json","w"),indent=1)
~~~~~~~~

<div class="pb"></div>

## Vol4 exp14 krylov schur port result

~~~~~~~~text
{
 "max_diff_iter1_vs_iter5": 0.0,
 "median_max_abs_gap_alpha_vs_top4_eig": 4.427610577306689,
 "median_residual_of_output_vec0": 2.6559730918099005,
 "min_residual_of_output_vec0": 1.39826170636603
}
~~~~~~~~

<div class="pb"></div>

## Vol4 exp15 ssm rk4 port

~~~~~~~~text
# IVX-15: numpy port of the per-state RK4 recurrence in fused_blackwell_bit_ssm_ode_solver.cu (IMF d35ba310). CPU only.
import numpy as np, json
def step(x,a,b,u,dt,f=np.float64):
    x,a,b,u,dt=map(f,(x,a,b,u,dt)); h=f(0.5)
    k1=a*x+b*u;k2=a*(x+h*dt*k1)+b*u;k3=a*(x+h*dt*k2)+b*u;k4=a*(x+dt*k3)+b*u
    return x+(dt/f(6))*(k1+f(2)*k2+f(2)*k3+k4)
def exact(x,a,b,u,dt): return np.exp(a*dt)*x+(np.exp(a*dt)-1)/a*b*u
res={}
a,b,u,x0=-1.5,0.8,0.7,0.3
errs=[]
for dt in (0.4,0.2,0.1,0.05):
    # integrate to T=0.8 with constant u (zero-order hold)
    n=int(round(0.8/dt));x=x0
    for _ in range(n): x=step(x,a,b,u,dt)
    errs.append(abs(x-exact(x0,a,b,u,0.8)))
res["global_errors_dt_0.4_0.2_0.1_0.05"]=errs
res["observed_orders"]=[float(np.log2(errs[i]/errs[i+1])) for i in range(3)]
# stability: x'=a x, u=0, 50 steps
st={}
for adt in (-2.0,-2.7,-2.8,-3.0):
    x=1.0
    for _ in range(50): x=step(x,adt,0,0,1.0)
    st[str(adt)]=abs(x)
res["abs_x_after_50_steps_by_a_dt"]=st
# float32 vs float64, 1000 steps
x64=x32=0.3
for i in range(1000):
    uu=[-1.0,-0.3,0.3,1.0][i%4]
    x64=step(x64,-0.5,0.8,uu,0.05); x32=step(x32,-0.5,0.8,uu,0.05,np.float32)
res["f32_vs_f64_rel_diff_1000_steps"]=float(abs(x32-x64)/abs(x64))
print(json.dumps(res,indent=1));json.dump(res,open("exp15_ssm_rk4_port.result.json","w"),indent=1)
~~~~~~~~

<div class="pb"></div>

## Vol4 exp15 ssm rk4 port result

~~~~~~~~text
{
 "global_errors_dt_0.4_0.2_0.1_0.05": [
  4.738419310529318e-05,
  2.299349613155144e-06,
  1.2673516130989881e-07,
  7.439790727925555e-09
 ],
 "observed_orders": [
  4.365108122912649,
  4.181337097286135,
  4.090410989354162
 ],
 "abs_x_after_50_steps_by_a_dt": {
  "-2.0": 1.3929555690985494e-24,
  "-2.7": 0.001568299483997708,
  "-2.8": 3.027206454545899,
  "-3.0": 8224981.09330487
 },
 "f32_vs_f64_rel_diff_1000_steps": 1.5246311630158144e-06
}
~~~~~~~~

<div class="pb"></div>

## Vol4 exp16 caputo noise port

~~~~~~~~text
# IVX-16: numpy port of fused_blackwell_bit_caputo_sde.cu update (IMF d35ba310), W=0 so only noise acts. CPU only, float64.
import numpy as np, json
rng=np.random.default_rng(16)
def run(noise_fn,N,dt,alpha,trials=20000,W=None):
    y=np.zeros(trials); h=np.zeros(trials)
    beta=alpha/(1-alpha+1e-6); dec=np.exp(-beta*dt)
    fixed=rng.standard_normal(trials)
    for s in range(N):
        drift=np.zeros(trials)
        h=dec*h+(1-dec)*drift
        n=fixed if noise_fn=="kernel_fixed" else rng.standard_normal(trials)
        y+=(1-alpha)*drift*dt+alpha*h*dt+n*np.sqrt(dt)
    return float(y.var())
res={}
for N,dt in ((100,0.01),(400,0.0025)):
    res[f"N={N},dt={dt}"]={"T":N*dt,"var_kernel_fixed_noise":run("kernel_fixed",N,dt,0.5),
      "var_fresh_noise_each_step":run("fresh",N,dt,0.5),"expected_fixed_N2dt":N*N*dt,"expected_fresh_Ndt":N*dt}
print(json.dumps(res,indent=1));json.dump(res,open("exp16_caputo_noise_port.result.json","w"),indent=1)
~~~~~~~~

<div class="pb"></div>

## Vol4 exp16 caputo noise port result

~~~~~~~~text
{
 "N=100,dt=0.01": {
  "T": 1.0,
  "var_kernel_fixed_noise": 98.09604274623182,
  "var_fresh_noise_each_step": 1.0008474395919067,
  "expected_fixed_N2dt": 100.0,
  "expected_fresh_Ndt": 1.0
 },
 "N=400,dt=0.0025": {
  "T": 1.0,
  "var_kernel_fixed_noise": 398.33883233253744,
  "var_fresh_noise_each_step": 0.9918586174458301,
  "expected_fixed_N2dt": 400.0,
  "expected_fresh_Ndt": 1.0
 }
}
~~~~~~~~

<div class="pb"></div>

## Vol4 exp17 polar svd port

~~~~~~~~text
# IVX-17: numpy port of fused_blackwell_bit_polar_svd.cu (IMF d35ba310), float32 and float64, CPU only.
import numpy as np, json
def svd(A,sweeps,f):
    A=A.astype(f).copy();N=16;V=np.eye(N,dtype=f)
    for s in range(sweeps):
        for p in range(N-1):
            for q in range(p+1,N):
                a=np.sum(A[:,p]*A[:,p]);b=np.sum(A[:,q]*A[:,q]);c=np.sum(A[:,p]*A[:,q])
                if abs(c)>f(1e-7):
                    z=(b-a)/(f(2)*c)
                    t=f(1)/(z+np.sqrt(f(1)+z*z)) if z>=0 else f(-1)/(-z+np.sqrt(f(1)+z*z))
                    cs=f(1)/np.sqrt(f(1)+t*t);sn=cs*t
                    ap=A[:,p].copy();aq=A[:,q].copy();A[:,p]=cs*ap-sn*aq;A[:,q]=sn*ap+cs*aq
                    vp=V[:,p].copy();vq=V[:,q].copy();V[:,p]=cs*vp-sn*vq;V[:,q]=sn*vp+cs*vq
    S=np.sqrt(np.sum(A*A,axis=0));U=np.where(S>f(1e-7),A/np.where(S>f(1e-7),S,1),0)
    return U,S,V
rng=np.random.default_rng(17);res={}
for f in (np.float64,np.float32):
    for sw in (3,5,8):
        er=[];ou=[];sv=[]
        for t in range(100):
            A=rng.standard_normal((16,16));U,S,V=svd(A,sw,f)
            er.append(np.abs(U.astype(float)*S.astype(float)@V.astype(float).T-A).max())
            sv.append(np.abs(np.sort(S.astype(float))[::-1]-np.linalg.svd(A,compute_uv=False)).max())
            ou.append(np.abs(U.astype(float).T@U.astype(float)-np.eye(16)).max())
        res[f"{f.__name__}_sweeps{sw}"]={"max_recon_err":max(er),"max_sv_err":max(sv),"max_U_orth_err":max(ou)}
# rank-deficient: rank 8
B=rng.standard_normal((16,8))@rng.standard_normal((8,16));U,S,V=svd(B,5,np.float32)
res["rank8_float32_sweeps5"]={"num_S_below_1e-4":int((S<1e-4).sum()),"U_orth_err":float(np.abs(U.astype(float).T@U.astype(float)-np.eye(16)).max())}
# polar factor availability: kernel never forms H = V S V^T
res["note"]="kernel outputs U,S,V only; polar factors (Q=U V^T, H=V S V^T) are not formed in the file"
print(json.dumps(res,indent=1));json.dump(res,open("exp17_polar_svd_port.result.json","w"),indent=1)
~~~~~~~~

<div class="pb"></div>

## Vol4 exp17 polar svd port result

~~~~~~~~text
{
 "float64_sweeps3": {
  "max_recon_err": 8.43769498715119e-15,
  "max_sv_err": 0.41050841803620575,
  "max_U_orth_err": 0.8986777228895253
 },
 "float64_sweeps5": {
  "max_recon_err": 1.509903313490213e-14,
  "max_sv_err": 0.019178043688314772,
  "max_U_orth_err": 0.6022740922563105
 },
 "float64_sweeps8": {
  "max_recon_err": 1.7763568394002505e-14,
  "max_sv_err": 2.882971639195375e-13,
  "max_U_orth_err": 5.465332342303805e-06
 },
 "float32_sweeps3": {
  "max_recon_err": 6.779799341050108e-06,
  "max_sv_err": 0.5049377369165143,
  "max_U_orth_err": 0.9335684649807996
 },
 "float32_sweeps5": {
  "max_recon_err": 1.0258988097699984e-05,
  "max_sv_err": 0.06799772785324716,
  "max_U_orth_err": 0.9958065214852571
 },
 "float32_sweeps8": {
  "max_recon_err": 8.334825664313428e-06,
  "max_sv_err": 9.707131178871009e-06,
  "max_U_orth_err": 8.896883602449446e-06
 },
 "rank8_float32_sweeps5": {
  "num_S_below_1e-4": 8,
  "U_orth_err": 0.8595765648756657
 },
 "note": "kernel outputs U,S,V only; polar factors (Q=U V^T, H=V S V^T) are not formed in the file"
}
~~~~~~~~

<div class="pb"></div>

## Vol4 exp18 clifford fft port

~~~~~~~~text
# IVX-18: numpy port of fused_blackwell_bit_clifford_fft.cu (IMF d35ba310), float32/float64, CPU only.
import numpy as np, json
def brev4(x): return int(format(x,'04b')[::-1],2)
def kern(inp,f):
    N=16;s=np.zeros((N,2),f)
    for t in range(N): s[brev4(t)]=inp[t]
    ln=2
    while ln<=N:
        ang=f(-2*np.pi)/f(ln);half=ln>>1
        for t in range(N//2):
            blk=t//half;off=t%half;i=blk*ln+off;th=ang*f(off)
            w=(np.cos(th),np.sin(th));u=s[i].copy();x=s[i+half]
            v=np.array([x[0]*w[0]-x[1]*w[1],x[0]*w[1]+x[1]*w[0]],f)
            s[i]=u+v;s[i+half]=u-v
        ln<<=1
    return s
rng=np.random.default_rng(18);res={}
for f in (np.float64,np.float32):
    e=[]
    for t in range(200):
        z=rng.standard_normal(16)+1j*rng.standard_normal(16)
        out=kern(np.stack([z.real,z.imag],1).astype(f),f)
        ref=np.fft.fft(z);e.append(np.abs((out[:,0]+1j*out[:,1])-ref).max())
    res[f.__name__+"_max_abs_err_vs_numpy_fft"]=float(max(e))
res["bit_reversal_table_matches_comment"]=[brev4(i) for i in range(16)]
# Parseval
z=rng.standard_normal(16)+1j*rng.standard_normal(16)
out=kern(np.stack([z.real,z.imag],1),np.float64);Z=out[:,0]+1j*out[:,1]
res["parseval_rel_err"]=float(abs(np.sum(abs(Z)**2)-16*np.sum(abs(z)**2))/(16*np.sum(abs(z)**2)))
print(json.dumps(res,indent=1));json.dump(res,open("exp18_clifford_fft_port.result.json","w"),indent=1)
~~~~~~~~

<div class="pb"></div>

## Vol4 exp18 clifford fft port result

~~~~~~~~text
{
 "float64_max_abs_err_vs_numpy_fft": 3.972054645195637e-15,
 "float32_max_abs_err_vs_numpy_fft": 2.536550137717504e-06,
 "bit_reversal_table_matches_comment": [
  0,
  8,
  4,
  12,
  2,
  10,
  6,
  14,
  1,
  9,
  5,
  13,
  3,
  11,
  7,
  15
 ],
 "parseval_rel_err": 1.174106385436608e-16
}
~~~~~~~~

<div class="pb"></div>

## Vol4 exp19 berry mobius port

~~~~~~~~text
# IVX-19: numpy ports of fused_blackwell_bit_berry_phase.cu and fused_blackwell_bit_lorentz_add.cu (IMF d35ba310). CPU only.
import numpy as np, json
rng=np.random.default_rng(19);res={}
def berry(re,im,f=np.float64):
    n=re.shape[0];prod=complex(1,0);pr=f(1);pi=f(0)
    for k in range(n):
        j=(k+1)%n;ov=np.sum(np.conj(re[k]+1j*im[k])*(re[j]+1j*im[j]))
        ov=complex(ov);prod*=ov
    return -np.arctan2(prod.imag,prod.real)
def state(theta,phi):
    v=np.zeros(16,complex);v[0]=np.cos(theta/2);v[1]=np.exp(1j*phi)*np.sin(theta/2);return v
# Bloch-sphere loop at polar angle theta; expected |gamma| = pi(1-cos theta) mod 2pi (solid angle/2)
for theta in (0.6,1.2,2.0):
    for n in (8,64,512):
        S=np.array([state(theta,2*np.pi*k/n) for k in range(n)])
        g=berry(S.real,S.imag)
        res[f"theta={theta},nodes={n}"]={"kernel_formula_phase":float(g),"expected_magnitude_pi(1-cos)":float(np.pi*(1-np.cos(theta)))}
# gauge invariance: random per-node phases
S=np.array([state(1.2,2*np.pi*k/64) for k in range(64)]);g0=berry(S.real,S.imag)
G=S*np.exp(1j*rng.uniform(0,2*np.pi,64))[:,None];g1=berry(G.real,G.imag)
res["gauge_invariance_abs_diff"]=float(abs(g0-g1))
# unnormalized states: arg unaffected by scale
U=S*rng.uniform(0.2,5,64)[:,None];res["scale_invariance_abs_diff"]=float(abs(g0-berry(U.real,U.imag)))
# Mobius
def mob(u,v,f=np.float64):
    u=u.astype(f);v=v.astype(f);d=np.sum(u*v);nu=np.sum(u*u);nv=np.sum(v*v)
    den=f(1)+f(2)*d+nu*nv
    if abs(den)<f(1e-7): den=f(1e-7) if den>=0 else f(-1e-7)
    return ((f(1)+f(2)*d+nv)*u+(f(1)-nu)*v)/den
def rb(r):
    x=rng.standard_normal(16);return x/np.linalg.norm(x)*r
inside=[];ref=[];comm=[];inv=[]
for t in range(2000):
    u=rb(rng.uniform(0,.95));v=rb(rng.uniform(0,.95));o=mob(u,v)
    inside.append(np.linalg.norm(o))
    # reference: Mobius addition of the standard form, c=1 (same formula, independent arrangement)
    nu=u@u;nv=v@v;d=u@v;ref.append(np.abs(o-((1+2*d+nv)*u+(1-nu)*v)/(1+2*d+nu*nv)).max())
    comm.append(np.abs(mob(u,v)-mob(v,u)).max());inv.append(np.abs(mob(-u,u)).max())
res["mobius_max_output_norm_inputs_<0.95"]=float(max(inside));res["mobius_max_noncommutativity"]=float(max(comm));res["mobius_max_|(-u)+u|"]=float(max(inv))
# float32 near boundary
bad=0;tot=2000
for t in range(tot):
    u=rb(0.99999);v=rb(0.99999);o=mob(u,v,np.float32)
    bad+= float(np.linalg.norm(o.astype(float)))>=1.0
res["float32_inputs_norm_0.99999_outputs_with_norm>=1"]=f"{bad}/{tot}"
# outside ball input
u=rb(1.5);v=rb(1.5);res["inputs_norm_1.5_output_norm"]=float(np.linalg.norm(mob(u,v)))
print(json.dumps(res,indent=1));json.dump(res,open("exp19_berry_mobius_port.result.json","w"),indent=1)
~~~~~~~~

<div class="pb"></div>

## Vol4 exp19 berry mobius port result

~~~~~~~~text
{
 "theta=0.6,nodes=8": {
  "kernel_formula_phase": -0.5063167701234835,
  "expected_magnitude_pi(1-cos)": 0.5487243490435332
 },
 "theta=0.6,nodes=64": {
  "kernel_formula_phase": -0.548060396705395,
  "expected_magnitude_pi(1-cos)": 0.5487243490435332
 },
 "theta=0.6,nodes=512": {
  "kernel_formula_phase": -0.5487139745722693,
  "expected_magnitude_pi(1-cos)": 0.5487243490435332
 },
 "theta=1.2,nodes=8": {
  "kernel_formula_phase": -1.9497415710792003,
  "expected_magnitude_pi(1-cos)": 2.0032121941545813
 },
 "theta=1.2,nodes=64": {
  "kernel_formula_phase": -2.002417297852987,
  "expected_magnitude_pi(1-cos)": 2.0032121941545813
 },
 "theta=1.2,nodes=512": {
  "kernel_formula_phase": -2.0031997833623856,
  "expected_magnitude_pi(1-cos)": 2.0032121941545813
 },
 "theta=2.0,nodes=8": {
  "kernel_formula_phase": 1.7760227318426178,
  "expected_magnitude_pi(1-cos)": 4.4489564981009275
 },
 "theta=2.0,nodes=64": {
  "kernel_formula_phase": 1.833359974957395,
  "expected_magnitude_pi(1-cos)": 4.4489564981009275
 },
 "theta=2.0,nodes=512": {
  "kernel_formula_phase": 1.8342152430789116,
  "expected_magnitude_pi(1-cos)": 4.4489564981009275
 },
 "gauge_invariance_abs_diff": 4.440892098500626e-16,
 "scale_invariance_abs_diff": 8.881784197001252e-16,
 "mobius_max_output_norm_inputs_<0.95": 0.9965233850236711,
 "mobius_max_noncommutativity": 0.9975131172524222,
 "mobius_max_|(-u)+u|": 3.581838864443363e-17,
 "float32_inputs_norm_0.99999_outputs_with_norm>=1": "1239/2000",
 "inputs_norm_1.5_output_norm": 0.8298392181788263
}
~~~~~~~~

<div class="pb"></div>

## Vol4 exp20 iouring reaping census

~~~~~~~~text
#!/usr/bin/env python3
"""Vol IV - run record IVX-20: static census over csrc/fused_iouring_*.cpp (IMF d35ba310).
Counts files that obtain SQEs / submit / reap CQEs, and groups files by a normalized-text fingerprint.
Static text search only; nothing is compiled or run."""
import glob, hashlib, json, os, re, sys, collections
d = sys.argv[1] if len(sys.argv) > 1 else "/downloads/imf/csrc"
files = sorted(glob.glob(os.path.join(d, "fused_iouring_*.cpp")))
T = {f: open(f, errors="replace").read() for f in files}
has = lambda f, p: re.search(p, T[f]) is not None
def strip(s):
    s = re.sub(r"//[^\n]*|/\*.*?\*/", "", s, flags=re.S)       # comments
    s = re.sub(r"\b[A-Za-z_]*[A-Za-z_]\w*\b", lambda m: m.group(0), s)
    s = re.sub(r"\d+(\.\d+)?f?", "N", s)                        # numbers
    s = re.sub(r"\s+", " ", s)
    return s
r = {"files": len(files)}
r["get_sqe"] = sum(has(f, r"io_uring_get_sqe") for f in files)
r["submit_or_enter"] = sum(has(f, r"io_uring_submit|io_uring_enter") for f in files)
r["reap_cqe"] = sum(has(f, r"io_uring_wait_cqe|io_uring_peek_cqe|io_uring_cqe_seen|io_uring_for_each_cqe") for f in files)
r["get_sqe_without_submit"] = sum(has(f, r"io_uring_get_sqe") and not has(f, r"io_uring_submit|io_uring_enter") for f in files)
r["submit_without_reap"] = sum(has(f, r"io_uring_submit|io_uring_enter") and not has(f, r"io_uring_wait_cqe|io_uring_peek_cqe|io_uring_cqe_seen|io_uring_for_each_cqe") for f in files)
Q = [f for f in files if has(f, r"io_uring_queue_init|io_uring_setup")]
r["queue_init_or_setup"] = len(Q)
r["queue_init_without_get_sqe"] = sum(not has(f, r"io_uring_get_sqe") for f in Q)
r["queue_init_without_get_sqe_nor_IORING_OP"] = sum(not has(f, r"io_uring_get_sqe|IORING_OP_") for f in Q)
r["submit_without_reap_files"] = [os.path.basename(f) for f in files if has(f, r"io_uring_submit|io_uring_enter") and not has(f, r"io_uring_wait_cqe|io_uring_peek_cqe|io_uring_cqe_seen|io_uring_for_each_cqe")]
groups = collections.defaultdict(list)
for f in files:
    groups[hashlib.sha1(strip(T[f]).encode()).hexdigest()].append(os.path.basename(f))
r["distinct_fingerprints_comment_and_number_stripped"] = len(groups)
r["largest_fingerprint_groups_sizes"] = sorted((len(v) for v in groups.values()), reverse=True)[:10]
r["files_in_groups_of_2_or_more"] = sum(len(v) for v in groups.values() if len(v) > 1)
r["example_largest_group"] = max(groups.values(), key=len)[:6]
print(json.dumps(r, indent=1))
json.dump(r, open("exp20_iouring_templates_and_reaping.result.json", "w"), indent=1)
~~~~~~~~

<div class="pb"></div>

## Vol4 exp20 iouring reaping census result

~~~~~~~~text
{
 "files": 91,
 "get_sqe": 38,
 "submit_or_enter": 39,
 "reap_cqe": 37,
 "get_sqe_without_submit": 0,
 "submit_without_reap": 2,
 "queue_init_or_setup": 68,
 "queue_init_without_get_sqe": 30,
 "queue_init_without_get_sqe_nor_IORING_OP": 28,
 "submit_without_reap_files": [
  "fused_iouring_memfd_secret_stream.cpp",
  "fused_iouring_shm_ipc_ring.cpp"
 ],
 "distinct_fingerprints_comment_and_number_stripped": 91,
 "largest_fingerprint_groups_sizes": [
  1,
  1,
  1,
  1,
  1,
  1,
  1,
  1,
  1,
  1
 ],
 "files_in_groups_of_2_or_more": 0,
 "example_largest_group": [
  "fused_iouring_adams_novikov_splice_stream.cpp"
 ]
}
~~~~~~~~

<div class="pb"></div>

## Vol4 exp21 timing refinement

~~~~~~~~text
#!/usr/bin/env python3
"""Vol IV - run record IVX-21: refinement of IVX-11's 54 files that time, mention CUDA, and have no sync token.
Splits them by whether the file shows a GPU-executing token (.cuda( / device='cuda' / torch.cuda.* call other than is_available / CDLL / launch_)
or only mentions cuda in text. Static text search; presence is not correct use."""
import glob, json, os, re, sys
root = sys.argv[1] if len(sys.argv) > 1 else "/downloads/imf"
files = [f for sub in ("scripts", "benchmarks") for f in glob.glob(os.path.join(root, sub, "**", "*.py"), recursive=True)]
EXEC = r"\.cuda\(|device\s*=\s*[\"']cuda|\.to\([\"']cuda|CDLL|torch\.cuda\.(?!is_available|get_device|device_count|manual_seed)|\blaunch_\w+\("
rows = {"no_sync_files": 0, "gpu_exec_token": 0, "mention_only": 0}; ex = []; mo = []
for f in files:
    t = open(f, errors="replace").read()
    tm = re.search(r"perf_counter|time\.time\(|timeit", t); cu = re.search(r"cuda|CDLL", t, re.I)
    sy = re.search(r"synchronize|cuda\.Event|cudaEvent|torch\.cuda\.Event", t)
    if tm and cu and not sy:
        rows["no_sync_files"] += 1
        if re.search(EXEC, t): rows["gpu_exec_token"] += 1; ex.append(os.path.relpath(f, root))
        else: rows["mention_only"] += 1; mo.append(os.path.relpath(f, root))
rows["gpu_exec_files"] = sorted(ex); rows["mention_only_files"] = sorted(mo)
allpy = glob.glob(os.path.join(root, "**", "*.py"), recursive=True)
def where(pat):
    out = []
    for f in allpy:
        for i, l in enumerate(open(f, errors="replace"), 1):
            if pat in l: out.append(f"{os.path.relpath(f, root)}:{i}")
    return sorted(out)
rows["py_files_searched"] = len(allpy)
rows["mean_target_entropy_occurrences"] = where("mean_target_entropy")
rows["literal_1.82e-6_occurrences"] = where("1.82e-6")
rows["context_retention_100_literal"] = where("Context Retention:      100.0%")
print(json.dumps(rows, indent=1)); json.dump(rows, open("exp21_timing_refinement.result.json", "w"), indent=1)
~~~~~~~~

<div class="pb"></div>

## Vol4 exp21 timing refinement result

~~~~~~~~text
{
 "no_sync_files": 54,
 "gpu_exec_token": 33,
 "mention_only": 21,
 "gpu_exec_files": [
  "benchmarks/benchmark_iouring_eventfd_reactor.py",
  "benchmarks/benchmark_multiturn_drift.py",
  "benchmarks/legacy_benchmarks/benchmark_1b_multidomain_eval.py",
  "benchmarks/legacy_benchmarks/benchmark_4k_speculative.py",
  "benchmarks/legacy_benchmarks/benchmark_comprehensive_rigorous_evaluation.py",
  "benchmarks/legacy_benchmarks/benchmark_full_mbpp_gsm8k.py",
  "benchmarks/legacy_benchmarks/benchmark_multihop_logic_chains.py",
  "scripts/autonomous_knowledge_distiller.py",
  "scripts/benchmark_cognitive_flow_state_machine.py",
  "scripts/benchmark_iouring_hardware.py",
  "scripts/benchmark_soliton_downstream.py",
  "scripts/benchmark_subbit_quantization_fidelity.py",
  "scripts/cli_distill.py",
  "scripts/continuous_autonomous_hyper_distillation.py",
  "scripts/eval/evaluate_1b_foundation_benchmarks.py",
  "scripts/experiments/demo_autonomous_mcts_prover.py",
  "scripts/run_architecture_ablations.py",
  "scripts/run_distillation_heldout_benchmark.py",
  "scripts/stress_test_iouring_dma.py",
  "scripts/train_cognitive_workflow_sft.py",
  "scripts/train_plan_and_design_sft.py",
  "scripts/training/train_1b_curriculum_deepening.py",
  "scripts/training/train_1b_foundation_model.py",
  "scripts/training/train_1b_sft_finetuning.py",
  "scripts/training/train_235m_lie_riemannian.py",
  "scripts/training/train_distributed_imf.py",
  "scripts/training/train_execution_grounded_rl.py",
  "scripts/training/train_high_density_code.py",
  "scripts/training/train_hybrid_fluency_lm.py",
  "scripts/training/train_imf_1b_flagship.py",
  "scripts/training/train_imf_250m.py",
  "scripts/training/train_scaled_125m_omni118.py",
  "scripts/training/train_sft_instruct.py"
 ],
 "mention_only_files": [
  "benchmarks/legacy_benchmarks/benchmark_joint_recon_ablation.py",
  "benchmarks/legacy_benchmarks/benchmark_long_context_mqar.py",
  "benchmarks/legacy_benchmarks/benchmark_mqar.py",
  "benchmarks/legacy_benchmarks/benchmark_polytope_ablation.py",
  "benchmarks/legacy_benchmarks/benchmark_polytope_k_ablation.py",
  "scripts/bench_all.py",
  "scripts/build_frontier_science_corpus.py",
  "scripts/experiments/demo_char_lm.py",
  "scripts/generate_council_ideas_export.py",
  "scripts/imf_foundation_fast_infer.py",
  "scripts/run_all_benchmarks_and_audit.py",
  "scripts/run_megagym_pipeline.py",
  "scripts/serialize_7b_distilled_step1000_to_imf.py",
  "scripts/training/train_distillation_drafter.py",
  "scripts/training/train_flagship_omnilm_100_k4.py",
  "scripts/training/train_flagship_omnilm_mope.py",
  "scripts/training/train_grpo_rl_reasoning.py",
  "scripts/training/train_imf_corpus.py",
  "scripts/training/train_mope_reasoning.py",
  "scripts/training/train_omni_lm.py",
  "scripts/training/train_scaled_imf.py"
 ],
 "py_files_searched": 1417,
 "mean_target_entropy_occurrences": [
  "benchmarks/benchmark_multiturn_drift.py:72",
  "imf/serving_daemon.py:145"
 ],
 "literal_1.82e-6_occurrences": [
  "benchmarks/benchmark_multiturn_drift.py:72",
  "imf/serving_daemon.py:145",
  "imf/telemetry_ws.py:32",
  "imf/telemetry_ws.py:52"
 ],
 "context_retention_100_literal": [
  "benchmarks/benchmark_multiturn_drift.py:86"
 ]
}
~~~~~~~~

<div class="pb"></div>

## Vol4 exp22 printed literal claims

~~~~~~~~text
#!/usr/bin/env python3
"""Vol IV - run record IVX-22: static census of print() lines under scripts/ and benchmarks/ (IMF d35ba310) whose text contains a
result-like phrase and no interpolation or variable. Phrases: 100.0%, 100%, Zero , Stable, PASSED, Verified, SUCCESS, Exact.
A print counts as 'literal' if its argument contains no '{' and no '%s'/'%d'/'%.' and no '+' or ',' joining a variable.
Presence is triage; a literal line may follow a real assertion. Static text search only."""
import glob, json, os, re, sys
root = sys.argv[1] if len(sys.argv) > 1 else "/downloads/imf"
files = [f for sub in ("scripts", "benchmarks") for f in glob.glob(os.path.join(root, sub, "**", "*.py"), recursive=True)]
PH = re.compile(r"100\.0%|100%|\bZero\b|\bStable\b|PASSED|\bVerified\b|SUCCESS|\bExact\b")
hits = []; per_file = {}
for f in files:
    L = open(f, errors="replace").read().splitlines()
    for i, l in enumerate(L, 1):
        m = re.match(r"\s*print\(\s*f?([\"'])(.*)\1\s*\)\s*$", l)
        if not m: continue
        s = m.group(2)
        if PH.search(s) and "{" not in s and "%s" not in s and "%d" not in s:
            hits.append((os.path.relpath(f, root), i)); per_file[os.path.relpath(f, root)] = per_file.get(os.path.relpath(f, root), 0) + 1
r = {"py_files": len(files), "literal_result_phrase_prints": len(hits), "files_with_one_or_more": len(per_file),
     "top_files": sorted(per_file.items(), key=lambda kv: -kv[1])[:10], "first_20_locations": [f"{a}:{b}" for a, b in hits[:20]]}
print(json.dumps(r, indent=1)); json.dump(r, open("exp22_printed_literal_claims.result.json", "w"), indent=1)
~~~~~~~~

<div class="pb"></div>

## Vol4 exp22 printed literal claims result

~~~~~~~~text
{
 "py_files": 590,
 "literal_result_phrase_prints": 129,
 "files_with_one_or_more": 103,
 "top_files": [
  [
   "scripts/verify_vol1_worked_examples.py",
   16
  ],
  [
   "scripts/verify_vol2_worked_examples.py",
   6
  ],
  [
   "scripts/serialize_7b_distilled_step1000_to_imf.py",
   2
  ],
  [
   "scripts/verify_cross_volume_citations.py",
   2
  ],
  [
   "scripts/benchmark_autonomous_swarm.py",
   2
  ],
  [
   "benchmarks/benchmark_iouring_double_buffering_ring.py",
   2
  ],
  [
   "benchmarks/benchmark_iouring_bidirectional_splice.py",
   2
  ],
  [
   "benchmarks/benchmark_iouring_mmap_splice_ring.py",
   2
  ],
  [
   "scripts/audit_monograph_style.py",
   1
  ],
  [
   "scripts/audit_trilogy_internal_links.py",
   1
  ]
 ],
 "first_20_locations": [
  "scripts/audit_monograph_style.py:37",
  "scripts/audit_trilogy_internal_links.py:43",
  "scripts/verify_parquet_lake_ci.py:54",
  "scripts/verify_vol1_worked_examples.py:37",
  "scripts/verify_vol1_worked_examples.py:43",
  "scripts/verify_vol1_worked_examples.py:96",
  "scripts/verify_vol1_worked_examples.py:99",
  "scripts/verify_vol1_worked_examples.py:103",
  "scripts/verify_vol1_worked_examples.py:130",
  "scripts/verify_vol1_worked_examples.py:140",
  "scripts/verify_vol1_worked_examples.py:143",
  "scripts/verify_vol1_worked_examples.py:146",
  "scripts/verify_vol1_worked_examples.py:157",
  "scripts/verify_vol1_worked_examples.py:160",
  "scripts/verify_vol1_worked_examples.py:175",
  "scripts/verify_vol1_worked_examples.py:178",
  "scripts/verify_vol1_worked_examples.py:181",
  "scripts/verify_vol1_worked_examples.py:186",
  "scripts/verify_vol1_worked_examples.py:189",
  "scripts/run_all_hardware_benchmarks.py:29"
 ]
}
~~~~~~~~

<div class="pb"></div>

## Vol4 exp23 passed without assert

~~~~~~~~text
#!/usr/bin/env python3
"""Vol IV - run record IVX-23: for scripts/verify_vol1_worked_examples.py and scripts/verify_vol2_worked_examples.py (IMF d35ba310),
for each print() containing 'PASSED', report whether any assert / isclose / allclose / raise / if-test appears between the preceding
banner( or PASSED print and this print. 'Static' reading of text only; a worked example may be checked by a function called in that span,
which this test does not see (method limit): spans with only a call are reported separately."""
import json, os, re, sys
root = sys.argv[1] if len(sys.argv) > 1 else "/downloads/imf"
out = {}
for name in ("verify_vol1_worked_examples.py", "verify_vol2_worked_examples.py"):
    L = open(os.path.join(root, "scripts", name), errors="replace").read().splitlines()
    prev = 0; rows = []
    for i, l in enumerate(L, 1):
        if re.search(r"\bbanner\(", l) and "def banner" not in l: prev = i
        if re.match(r"\s*print\(f?[\"'][^\"']*EX [0-9.]+: PASSED", l):
            span = "\n".join(L[prev:i-1])
            asserted = bool(re.search(r"\bassert\b|isclose|allclose|\braise\b|\bif\b", span))
            called = bool(re.search(r"\w+\(", span))
            rows.append({"line": i, "assert_like_in_span": asserted, "any_call_in_span": called, "span_lines": i - 1 - prev})
            prev = i
    out[name] = {"PASSED_prints": len(rows), "with_assert_like": sum(r["assert_like_in_span"] for r in rows),
                 "without_assert_like": [r["line"] for r in rows if not r["assert_like_in_span"]],
                 "without_assert_and_no_call": [r["line"] for r in rows if not r["assert_like_in_span"] and not r["any_call_in_span"]]}
print(json.dumps(out, indent=1)); json.dump(out, open("exp23_passed_without_assert.result.json", "w"), indent=1)
~~~~~~~~

<div class="pb"></div>

## Vol4 exp23 passed without assert result

~~~~~~~~text
{
 "verify_vol1_worked_examples.py": {
  "PASSED_prints": 19,
  "with_assert_like": 11,
  "without_assert_like": [
   99,
   103,
   143,
   146,
   160,
   178,
   181,
   189
  ],
  "without_assert_and_no_call": [
   99,
   103,
   143,
   146,
   160,
   178,
   181,
   189
  ]
 },
 "verify_vol2_worked_examples.py": {
  "PASSED_prints": 17,
  "with_assert_like": 17,
  "without_assert_like": [],
  "without_assert_and_no_call": []
 }
}
~~~~~~~~

<div class="pb"></div>

## Vol4 exp24 pipe benchmark accounting

~~~~~~~~text
#!/usr/bin/env python3
"""Vol IV - run record IVX-24: byte accounting for three benchmarks under benchmarks/ (IMF d35ba310):
benchmark_iouring_double_buffering_ring.py, benchmark_iouring_bidirectional_splice.py, benchmark_iouring_mmap_splice_ring.py.
Each adds os.path.getsize(file) (x2 in the duplex one) to total_bytes but moves at most 16384 bytes per file (f.read(16384) or mm[:16384]).
This script sums both quantities over the files of dist/parquet_lake in the checkout and counts io_uring / splice calls in the three scripts' code.
Static + file-size arithmetic only; the benchmarks themselves were not run."""
import glob, json, os, re, sys
root = sys.argv[1] if len(sys.argv) > 1 else "/downloads/imf"
files = sorted(glob.glob(os.path.join(root, "dist/parquet_lake/*.parquet")))
sizes = [os.path.getsize(f) for f in files]
moved = sum(min(s, 16384) for s in sizes)
r = {"parquet_files": len(files), "sum_getsize_bytes": sum(sizes), "sum_bytes_moved_per_pass": moved,
     "counted_over_moved_single": round(sum(sizes) / moved, 2), "counted_over_moved_duplex_script_if_one_direction_moved": round(2 * sum(sizes) / moved, 2),
     "files_larger_than_16384": sum(s > 16384 for s in sizes)}
for n in ("benchmark_iouring_double_buffering_ring.py", "benchmark_iouring_bidirectional_splice.py", "benchmark_iouring_mmap_splice_ring.py"):
    t = open(os.path.join(root, "benchmarks", n)).read()
    code = re.sub(r'""".*?"""', "", t, flags=re.S); code = re.sub(r"print\(.*\)", "", code); code = re.sub(r"#.*", "", code)
    r[n] = {"io_uring_in_code": len(re.findall(r"io_uring|liburing", code)), "splice_in_code": len(re.findall(r"splice", code)),
            "uses_os_pipe_write_read": all(k in code for k in ("os.pipe", "os.write", "os.read"))}
print(json.dumps(r, indent=1)); json.dump(r, open("exp24_pipe_benchmark_accounting.result.json", "w"), indent=1)
~~~~~~~~

<div class="pb"></div>

## Vol4 exp24 pipe benchmark accounting result

~~~~~~~~text
{
 "parquet_files": 75,
 "sum_getsize_bytes": 367932,
 "sum_bytes_moved_per_pass": 367932,
 "counted_over_moved_single": 1.0,
 "counted_over_moved_duplex_script_if_one_direction_moved": 2.0,
 "files_larger_than_16384": 0,
 "benchmark_iouring_double_buffering_ring.py": {
  "io_uring_in_code": 0,
  "splice_in_code": 0,
  "uses_os_pipe_write_read": true
 },
 "benchmark_iouring_bidirectional_splice.py": {
  "io_uring_in_code": 0,
  "splice_in_code": 0,
  "uses_os_pipe_write_read": true
 },
 "benchmark_iouring_mmap_splice_ring.py": {
  "io_uring_in_code": 0,
  "splice_in_code": 0,
  "uses_os_pipe_write_read": true
 }
}
~~~~~~~~

<div class="pb"></div>

## Vol4 exp25 all result

~~~~~~~~text
{
 "pattern": "*.cu",
 "kernels": 165,
 "kernels_with_unused_param": 9,
 "total_unused_params": 15,
 "rows": [
  {
   "file": "fused_blackwell_bit_adjoint_neural_ode.cu",
   "kernel": "fused_blackwell_bit_adjoint_neural_ode_kernel",
   "params": 7,
   "unused": [
    "X_traj"
   ]
  },
  {
   "file": "fused_blackwell_bit_chunked_sliding_attn.cu",
   "kernel": "fused_blackwell_bit_chunked_sliding_attn_kernel",
   "params": 10,
   "unused": [
    "base_theta",
    "scale_factor",
    "num_heads"
   ]
  },
  {
   "file": "fused_blackwell_bit_dynamic_rope.cu",
   "kernel": "fused_blackwell_bit_dynamic_rope_kernel",
   "params": 11,
   "unused": [
    "stride_seq",
    "stride_head"
   ]
  },
  {
   "file": "fused_blackwell_bit_flash_decoding.cu",
   "kernel": "fused_blackwell_bit_flash_decoding_kernel",
   "params": 11,
   "unused": [
    "paged_v_packed",
    "partial_out",
    "num_heads"
   ]
  },
  {
   "file": "fused_blackwell_bit_flash_sigmoid_attn.cu",
   "kernel": "fused_blackwell_bit_flash_sigmoid_attn_kernel",
   "params": 9,
   "unused": [
    "bias"
   ]
  },
  {
   "file": "fused_blackwell_bit_linear_retention.cu",
   "kernel": "fused_blackwell_bit_linear_retention_kernel",
   "params": 8,
   "unused": [
    "num_heads"
   ]
  },
  {
   "file": "fused_blackwell_bit_mla_absorb.cu",
   "kernel": "fused_blackwell_bit_mla_absorb_kernel",
   "params": 7,
   "unused": [
    "w_uk_absorbed",
    "batch_size"
   ]
  },
  {
   "file": "fused_blackwell_bit_rope_attention.cu",
   "kernel": "fused_blackwell_bit_rope_attention_kernel",
   "params": 11,
   "unused": [
    "rope_base"
   ]
  },
  {
   "file": "fused_blackwell_serre_modularity_conductor.cu",
   "kernel": "fused_blackwell_serre_conductor_kernel",
   "params": 9,
   "unused": [
    "p_prime"
   ]
  }
 ]
}
~~~~~~~~

<div class="pb"></div>

## Vol4 exp25 bit result

~~~~~~~~text
{
 "pattern": "fused_blackwell_bit_*.cu",
 "kernels": 64,
 "kernels_with_unused_param": 8,
 "total_unused_params": 14,
 "rows": [
  {
   "file": "fused_blackwell_bit_adjoint_neural_ode.cu",
   "kernel": "fused_blackwell_bit_adjoint_neural_ode_kernel",
   "params": 7,
   "unused": [
    "X_traj"
   ]
  },
  {
   "file": "fused_blackwell_bit_chunked_sliding_attn.cu",
   "kernel": "fused_blackwell_bit_chunked_sliding_attn_kernel",
   "params": 10,
   "unused": [
    "base_theta",
    "scale_factor",
    "num_heads"
   ]
  },
  {
   "file": "fused_blackwell_bit_dynamic_rope.cu",
   "kernel": "fused_blackwell_bit_dynamic_rope_kernel",
   "params": 11,
   "unused": [
    "stride_seq",
    "stride_head"
   ]
  },
  {
   "file": "fused_blackwell_bit_flash_decoding.cu",
   "kernel": "fused_blackwell_bit_flash_decoding_kernel",
   "params": 11,
   "unused": [
    "paged_v_packed",
    "partial_out",
    "num_heads"
   ]
  },
  {
   "file": "fused_blackwell_bit_flash_sigmoid_attn.cu",
   "kernel": "fused_blackwell_bit_flash_sigmoid_attn_kernel",
   "params": 9,
   "unused": [
    "bias"
   ]
  },
  {
   "file": "fused_blackwell_bit_linear_retention.cu",
   "kernel": "fused_blackwell_bit_linear_retention_kernel",
   "params": 8,
   "unused": [
    "num_heads"
   ]
  },
  {
   "file": "fused_blackwell_bit_mla_absorb.cu",
   "kernel": "fused_blackwell_bit_mla_absorb_kernel",
   "params": 7,
   "unused": [
    "w_uk_absorbed",
    "batch_size"
   ]
  },
  {
   "file": "fused_blackwell_bit_rope_attention.cu",
   "kernel": "fused_blackwell_bit_rope_attention_kernel",
   "params": 11,
   "unused": [
    "rope_base"
   ]
  }
 ]
}
~~~~~~~~

<div class="pb"></div>

## Vol4 exp25 unused params comments stripped

~~~~~~~~text
#!/usr/bin/env python3
"""Vol IV - run record IVX-25: unused-parameter census for __global__ kernels in csrc/*.cu.
Static text analysis. For each __global__ function, parameters are parsed from the signature and a
parameter counts as 'unused' if its name does not occur again in the function body (brace-matched).
Revision of IVX-6: // and /* */ comments are removed before parsing (IVX-6 left them in, so an unbalanced parenthesis inside a comment in one signature hid a kernel, and names in comments counted as uses). Limits: strings are not stripped, macros and helper calls are not followed."""
import glob, json, os, re, sys
d = sys.argv[1] if len(sys.argv) > 1 else "/downloads/imf/csrc"
pat = sys.argv[2] if len(sys.argv) > 2 else "*.cu"
rows = []
for f in sorted(glob.glob(os.path.join(d, pat))):
    t = re.sub(r"/\*.*?\*/|//[^\n]*", lambda m: " " * 0 if False else re.sub(r"[^\n]", " ", m.group(0)), open(f, errors="replace").read(), flags=re.S)
    for m in re.finditer(r"__global__[^(;{]*?\b(\w+)\s*\(", t):
        name = m.group(1); i = m.end(); depth = 1
        while i < len(t) and depth:
            depth += (t[i] == "("); depth -= (t[i] == ")"); i += 1
        sig = t[m.end():i-1]
        j = t.find("{", i)
        if j < 0 or t[i:j].strip(): continue   # declaration only
        k = j; depth = 0
        while k < len(t):
            depth += (t[k] == "{"); depth -= (t[k] == "}"); k += 1
            if depth == 0: break
        body = t[j:k]
        sig = re.sub(r"//[^\n]*", "", sig)
        params = []
        for p in sig.split(","):
            mm = re.search(r"(\w+)\s*(?:\[[^\]]*\])?\s*$", p.strip())
            if mm: params.append(mm.group(1))
        unused = [p for p in params if not re.search(r"\b%s\b" % re.escape(p), body)]
        rows.append({"file": os.path.basename(f), "kernel": name, "params": len(params), "unused": unused})
out = {"pattern": pat, "kernels": len(rows),
       "kernels_with_unused_param": sum(bool(r["unused"]) for r in rows),
       "total_unused_params": sum(len(r["unused"]) for r in rows),
       "rows": [r for r in rows if r["unused"]]}
print(json.dumps(out, indent=1))
~~~~~~~~

<div class="pb"></div>

## Vol4 exp26 cross attention gate port

~~~~~~~~text
# IVX-26: numpy port of the gate arithmetic in fused_blackwell_bit_cross_attention_gate.cu (IMF d35ba310). CPU only, float64.
import numpy as np, json, itertools
sig=lambda x:1/(1+np.exp(-x))
def poly(x):
    z=np.clip(x,-6,6);return 0.5+0.197*z-0.004*z**3
xs=np.linspace(-12,12,24001);err=np.abs(poly(xs)-sig(xs))
res={"poly_max_abs_err_on_[-12,12]":float(err.max()),"argmax_x":float(xs[err.argmax()]),
 "poly_value_at_6":float(poly(6.0)),"sigmoid_at_6":float(sig(6.0)),"poly_value_at_-6":float(poly(-6.0)),
 "max_err_on_[-2,2]":float(np.abs(poly(np.linspace(-2,2,4001))-sig(np.linspace(-2,2,4001))).max()),
 "polynomial_terms":"x^0, x^1, x^3 (degree 3, odd part)"}
# gate range given q_accum in [-24,24] (16 values of -1.5..+1.5), *0.1, plus bias in {-1,0,1}
res["q_accum_bounds"]=[-24.0,24.0]
res["gate_range_bias0"]=[float(poly(-2.4)),float(poly(2.4))]
# output quantisation: combined = g*kv + (1-g)*q, round(combined+1.5) clipped to 0..3
rng=np.random.default_rng(26);n=0;same_as_q=0;same_as_kv=0
for _ in range(20000):
    q=rng.integers(0,4,16);kv=rng.integers(0,4,16);qv=q-1.5;kvv=kv-1.5
    g=poly(qv.sum()*0.1+rng.uniform(-1,1))
    out=np.clip(np.round(g*kvv+(1-g)*qv+1.5),0,3).astype(int)
    n+=1;same_as_q+=int((out==q).all());same_as_kv+=int((out==kv).all())
res["trials"]=n;res["out_equals_q_all16"]=same_as_q;res["out_equals_kv_all16"]=same_as_kv
print(json.dumps(res,indent=1));json.dump(res,open("exp26_cross_attention_gate_port.result.json","w"),indent=1)
~~~~~~~~

<div class="pb"></div>

## Vol4 exp26 cross attention gate port result

~~~~~~~~text
{
 "poly_max_abs_err_on_[-12,12]": 0.18199385582539784,
 "argmax_x": -12.0,
 "poly_value_at_6": 0.818,
 "sigmoid_at_6": 0.9975273768433653,
 "poly_value_at_-6": 0.18200000000000005,
 "max_err_on_[-2,2]": 0.039061710546283046,
 "polynomial_terms": "x^0, x^1, x^3 (degree 3, odd part)",
 "q_accum_bounds": [
  -24.0,
  24.0
 ],
 "gate_range_bias0": [
  0.08249599999999999,
  0.917504
 ],
 "trials": 20000,
 "out_equals_q_all16": 140,
 "out_equals_kv_all16": 122
}
~~~~~~~~

<div class="pb"></div>

## Vol4 exp27 bit cross attention port

~~~~~~~~text
# IVX-27: numpy port of fused_blackwell_bit_cross_attention.cu (IMF d35ba310). CPU only; three-pass structure kept, with per-pass operation counters.
import numpy as np, json
def kernel(qw,kw,V,scale,head_dim,threads=128):
    hw=qw.shape[0];seq_kv=kw.shape[0]
    pc=lambda x:np.array([bin(int(v)).count("1") for v in x])
    cnt={"popc_words":0,"expf":0}
    def score(kv):
        h=int(pc(qw^kw[kv]).sum());cnt["popc_words"]+=hw;return (hw*32-2*h)*scale
    lm=[-1e20]*threads
    for t in range(threads):
        for kv in range(t,seq_kv,threads): lm[t]=max(lm[t],score(kv))
    gm=max(lm);ls=[0.0]*threads
    for t in range(threads):
        for kv in range(t,seq_kv,threads): ls[t]+=np.exp(score(kv)-gm);cnt["expf"]+=1
    gs=sum(ls);out=np.zeros(head_dim)
    for d in range(head_dim):          # d plays the thread-per-output-dim role (head_dim <= threads)
        acc=0.0
        for kv in range(seq_kv):
            p=np.exp(score(kv)-gm)/(gs+1e-8);cnt["expf"]+=1;acc+=p*float(np.float16(V[kv,d]))
        out[d]=acc
    return out,cnt
rng=np.random.default_rng(27);res={}
head_dim=64;hw=head_dim//32;seq_kv=48;scale=1/np.sqrt(head_dim)
qb=rng.integers(0,2**32,hw,dtype=np.uint64);kb=rng.integers(0,2**32,(seq_kv,hw),dtype=np.uint64)
V=rng.standard_normal((seq_kv,head_dim)).astype(np.float16)
out,cnt=kernel(qb,kb,V,scale,head_dim)
def bits(w): return np.array([[(int(x)>>i)&1 for i in range(32)] for x in w]).reshape(-1)*2-1
q=bits(qb);K=np.stack([bits(r) for r in kb]);s=(K@q)*scale
p=np.exp(s-s.max());p/=p.sum();ref=p@V.astype(np.float64)
res["max_abs_diff_vs_reference_softmax"]=float(np.abs(out-ref).max())
res["counters_one_query"]=cnt;res["seq_kv"]=seq_kv;res["head_dim"]=head_dim;res["hidden_words"]=hw
res["expf_per_query_ratio_to_minimal_seq_kv"]=cnt["expf"]/seq_kv
res["popc_words_ratio_to_minimal"]=cnt["popc_words"]/(seq_kv*hw)
# scale sensitivity: max softmax weight for random bit vectors, head_dim 64
for sc in (1.0,1/np.sqrt(64),1/64):
    s=(K@q)*sc;p=np.exp(s-s.max());p/=p.sum();res[f"max_weight_scale_{sc:.4f}"]=float(p.max())
print(json.dumps(res,indent=1));json.dump(res,open("exp27_bit_cross_attention_port.result.json","w"),indent=1)
~~~~~~~~

<div class="pb"></div>

## Vol4 exp27 bit cross attention port result

~~~~~~~~text
{
 "max_abs_diff_vs_reference_softmax": 8.409849483470566e-10,
 "counters_one_query": {
  "popc_words": 6336,
  "expf": 3120
 },
 "seq_kv": 48,
 "head_dim": 64,
 "hidden_words": 2,
 "expf_per_query_ratio_to_minimal_seq_kv": 65.0,
 "popc_words_ratio_to_minimal": 66.0,
 "max_weight_scale_1.0000": 0.9947166682006143,
 "max_weight_scale_0.1250": 0.15801015936010365,
 "max_weight_scale_0.0156": 0.028018544111784744
}
~~~~~~~~

<div class="pb"></div>

## Vol4 exp28 cholesky inv port

~~~~~~~~text
# IVX-28: numpy port of fused_blackwell_bit_cholesky_inv.cu (IMF d35ba310), DIM=8. CPU only.
# 'seq' follows the kernel's arithmetic with each dependent value visible when needed.
# 'snap' is a HYPOTHETICAL schedule for the L^-1 phase in which, in each iteration j, every lane reads the
# values as they were at the start of that iteration (writes by other lanes in the same iteration not yet visible).
# It is not a measured GPU behaviour; it only shows how much the result depends on that visibility.
import numpy as np, json
def chol_inv(A,f,mode="seq"):
    D=8;S=A.astype(f).copy()
    for j in range(D):
        sm=f(0)
        for k in range(j): sm+=S[j,k]*S[j,k]
        d=S[j,j]-sm; S[j,j]=np.sqrt(d) if d>f(1e-6) else f(1e-3)
        ljj=S[j,j]
        for i in range(j+1,D):
            sm=f(0)
            for k in range(j): sm+=S[i,k]*S[j,k]
            S[i,j]=(S[i,j]-sm)/ljj
    # L^-1 phase: lane i handles row i, columns j=0..i, in place
    if mode=="seq":
        for i in range(D):
            for j in range(i+1):
                if i==j: S[i,j]=f(1)/S[i,i]
                else:
                    sm=f(0)
                    for k in range(j,i): sm+=S[i,k]*S[k,j]
                    S[i,j]=-sm/S[i,i]
    else:
        for j in range(D):
            snap=S.copy()
            for i in range(j,D):
                if i==j: S[i,j]=f(1)/snap[i,i]
                else:
                    sm=f(0)
                    for k in range(j,i): sm+=snap[i,k]*snap[k,j]
                    S[i,j]=-sm/snap[i,i]
    L=np.tril(S);return L.T@L
rng=np.random.default_rng(28);res={}
def spd(cond):
    Q,_=np.linalg.qr(rng.standard_normal((8,8)));ev=np.logspace(0,np.log10(cond),8);return (Q*ev)@Q.T
for cond in (1e1,1e3,1e5):
    for f in (np.float64,np.float32):
        e=[];r=[]
        for t in range(100):
            A=spd(cond);I=chol_inv(A,f);ref=np.linalg.inv(A)
            e.append(np.abs(I-ref).max()/np.abs(ref).max());r.append(np.abs(A@I-np.eye(8)).max())
        res[f"cond={cond:g},{f.__name__}"]={"max_rel_err_vs_inv":max(e),"max_|A.Inv-I|":max(r)}
snap=[];seq=[]
for t in range(100):
    A=spd(1e2);ref=np.linalg.inv(A);snap.append(np.abs(chol_inv(A,np.float64,"snap")-ref).max()/np.abs(ref).max());seq.append(np.abs(chol_inv(A,np.float64,"seq")-ref).max()/np.abs(ref).max())
res["hypothetical_snapshot_schedule_cond1e2_max_rel_err"]=max(snap);res["sequential_cond1e2_max_rel_err"]=max(seq)
# non-SPD input: indefinite matrix, no flag
M=rng.standard_normal((8,8));A=(M+M.T)/2;I=chol_inv(A,np.float32)
res["indefinite_A_min_eig"]=float(np.linalg.eigvalsh(A).min());res["indefinite_finite_output"]=bool(np.isfinite(I).all());res["indefinite_|A.Inv-I|_max"]=float(np.abs(A@I-np.eye(8)).max())
print(json.dumps(res,indent=1));json.dump(res,open("exp28_cholesky_inv_port.result.json","w"),indent=1)
~~~~~~~~

<div class="pb"></div>

## Vol4 exp28 cholesky inv port result

~~~~~~~~text
{
 "cond=10,float64": {
  "max_rel_err_vs_inv": 7.786826305396959e-16,
  "max_|A.Inv-I|": 1.096428278229161e-15
 },
 "cond=10,float32": {
  "max_rel_err_vs_inv": 3.916983694250692e-07,
  "max_|A.Inv-I|": 5.003679656168103e-07
 },
 "cond=1000,float64": {
  "max_rel_err_vs_inv": 6.195537942732984e-14,
  "max_|A.Inv-I|": 8.565717019779341e-14
 },
 "cond=1000,float32": {
  "max_rel_err_vs_inv": 2.6242310681148312e-05,
  "max_|A.Inv-I|": 4.613981460861724e-05
 },
 "cond=100000,float64": {
  "max_rel_err_vs_inv": 5.2460653522505e-12,
  "max_|A.Inv-I|": 6.994039467152691e-12
 },
 "cond=100000,float32": {
  "max_rel_err_vs_inv": 0.002034518797241451,
  "max_|A.Inv-I|": 0.004285950295395086
 },
 "hypothetical_snapshot_schedule_cond1e2_max_rel_err": 1776.1740110505486,
 "sequential_cond1e2_max_rel_err": 3.403428373021351e-15,
 "indefinite_A_min_eig": -3.119934461429947,
 "indefinite_finite_output": false,
 "indefinite_|A.Inv-I|_max": NaN
}
~~~~~~~~

<div class="pb"></div>

## Vol4 exp29 givens qr port

~~~~~~~~text
# IVX-29: numpy port of fused_blackwell_bit_givens_qr.cu (IMF d35ba310), QR_DIM=16, float32/float64. CPU only.
import numpy as np, json
def qr(A,f):
    N=16;R=A.astype(f).copy();Q=np.eye(N,dtype=f)
    for j in range(N-1):
        for i in range(N-1,j,-1):
            c=f(1);s=f(0);a=R[i-1,j];b=R[i,j]
            if abs(b)>f(1e-7):
                r=np.hypot(a,b);c=a/r;s=-b/r
            top=R[i-1].copy();bot=R[i].copy();R[i-1]=c*top-s*bot;R[i]=s*top+c*bot
            l=Q[:,i-1].copy();rt=Q[:,i].copy();Q[:,i-1]=c*l-s*rt;Q[:,i]=s*l+c*rt
    return Q,R
rng=np.random.default_rng(29);res={}
for f in (np.float64,np.float32):
    for scale in (1.0,1e-6,1e-8):
        rec=[];orth=[];low=[]
        for t in range(100):
            A=rng.standard_normal((16,16))*scale;Q,R=qr(A,f);Q=Q.astype(float);R=R.astype(float)
            rec.append(np.abs(Q@R-A.astype(f).astype(float)).max()/scale);orth.append(np.abs(Q.T@Q-np.eye(16)).max());low.append(np.abs(np.tril(R,-1)).max()/scale)
        res[f"{f.__name__},scale={scale:g}"]={"max_|QR-A|/scale":max(rec),"max_|Q^TQ-I|":max(orth),"max_|strict_lower(R)|/scale":max(low)}
print(json.dumps(res,indent=1));json.dump(res,open("exp29_givens_qr_port.result.json","w"),indent=1)
~~~~~~~~

<div class="pb"></div>

## Vol4 exp29 givens qr port result

~~~~~~~~text
{
 "float64,scale=1": {
  "max_|QR-A|/scale": 4.440892098500626e-15,
  "max_|Q^TQ-I|": 1.3322676295501878e-15,
  "max_|strict_lower(R)|/scale": 3.918035134899609e-16
 },
 "float64,scale=1e-06": {
  "max_|QR-A|/scale": 4.658681209898652e-15,
  "max_|Q^TQ-I|": 1.2212453270876722e-15,
  "max_|strict_lower(R)|/scale": 0.09877631843080507
 },
 "float64,scale=1e-08": {
  "max_|QR-A|/scale": 0.0,
  "max_|Q^TQ-I|": 0.0,
  "max_|strict_lower(R)|/scale": 4.1456911745015335
 },
 "float32,scale=1": {
  "max_|QR-A|/scale": 1.988527149165975e-06,
  "max_|Q^TQ-I|": 6.02067643296067e-07,
  "max_|strict_lower(R)|/scale": 2.1315908327323996e-07
 },
 "float32,scale=1e-06": {
  "max_|QR-A|/scale": 1.9440555588606605e-06,
  "max_|Q^TQ-I|": 6.836533499310349e-07,
  "max_|strict_lower(R)|/scale": 0.09611759566041655
 },
 "float32,scale=1e-08": {
  "max_|QR-A|/scale": 0.0,
  "max_|Q^TQ-I|": 0.0,
  "max_|strict_lower(R)|/scale": 4.113406504302475
 }
}
~~~~~~~~

<div class="pb"></div>

## Vol4 exp30 hessenberg shifted qr port

~~~~~~~~text
# IVX-30: numpy ports of fused_blackwell_bit_hessenberg.cu and fused_blackwell_bit_shifted_qr.cu (IMF d35ba310). 16x16, CPU only.
import numpy as np, json, warnings
warnings.filterwarnings("ignore")
def hess(A,f):
    N=16;H=A.astype(f).copy();Q=np.eye(N,dtype=f)
    for j in range(N-2):
        for i in range(N-1,j+1,-1):
            c=f(1);s=f(0);a=H[i-1,j];b=H[i,j]
            if abs(b)>f(1e-7): r=np.hypot(a,b);c=a/r;s=-b/r
            t=H[i-1].copy();u=H[i].copy();H[i-1]=c*t-s*u;H[i]=s*t+c*u
            l=H[:,i-1].copy();rt=H[:,i].copy();H[:,i-1]=c*l-s*rt;H[:,i]=s*l+c*rt
            l=Q[:,i-1].copy();rt=Q[:,i].copy();Q[:,i-1]=c*l-s*rt;Q[:,i]=s*l+c*rt
    return H,Q
def sqr(H0,f,iters=15):
    N=16;H=H0.astype(f).copy()
    for it in range(iters):
        for m in range(N-1,0,-1):
            d=(H[m-1,m-1]-H[m,m])/f(2);b2=H[m,m-1]*H[m-1,m];sg=f(1) if d>=0 else f(-1)
            s=H[m,m]-b2/(d+sg*np.sqrt(d*d+b2+f(1e-8)))
            for k in range(m):
                c=f(1);sn=f(0);a=H[k,k]-s;b=H[k+1,k]
                if abs(b)>f(1e-7): r=np.hypot(a,b);c=a/r;sn=-b/r
                t=H[k].copy();u=H[k+1].copy();H[k]=c*t-sn*u;H[k+1]=sn*t+c*u
                l=H[:,k].copy();rt=H[:,k+1].copy();H[:,k]=c*l-sn*rt;H[:,k+1]=sn*l+c*rt
    return H
rng=np.random.default_rng(30);res={}
# Hessenberg reduction
for f in (np.float64,np.float32):
    sim=[];orth=[];sub=[];eig=[]
    for t in range(100):
        A=rng.standard_normal((16,16));H,Q=hess(A,f);Hf=H.astype(float);Qf=Q.astype(float)
        sim.append(np.abs(Qf@Hf@Qf.T-A.astype(f).astype(float)).max());orth.append(np.abs(Qf.T@Qf-np.eye(16)).max())
        sub.append(np.abs(np.tril(Hf,-2)).max())
        e1=np.sort_complex(np.linalg.eigvals(A));e2=np.sort_complex(np.linalg.eigvals(Hf));eig.append(np.abs(e1-e2).max())
    res[f"hessenberg_{f.__name__}"]={"max_|QHQ^T-A|":max(sim),"max_|Q^TQ-I|":max(orth),"max_|below_subdiag|":max(sub),"max_eig_diff":max(eig)}
# Shifted QR: general Hessenberg input (mostly complex eigenvalue pairs)
for f in (np.float64,np.float32):
    nan=0;conv=0;n=100
    for t in range(n):
        H=np.triu(rng.standard_normal((16,16)),-1);S=sqr(H,f)
        if not np.isfinite(S).all(): nan+=1;continue
        conv+=int(np.abs(np.diag(S,-1)).max()<1e-3)
    res[f"shifted_qr_general_hessenberg_{f.__name__}"]={"trials":n,"outputs_with_nonfinite":nan,"finite_and_subdiag_below_1e-3":conv}
# symmetric tridiagonal (real spectrum)
for f in (np.float64,np.float32):
    err=[];sub=[];nf=0;simd=[]
    for t in range(100):
        d=rng.standard_normal(16);e=rng.standard_normal(15);T=np.diag(d)+np.diag(e,1)+np.diag(e,-1)
        S=sqr(T,f).astype(float)
        if not np.isfinite(S).all(): nf+=1;continue
        ev=np.sort(np.linalg.eigvalsh(T));err.append(np.abs(np.sort(np.diag(S))-ev).max());sub.append(np.abs(np.diag(S,-1)).max())
        simd.append(abs(np.trace(S)-np.trace(T)))
    res[f"shifted_qr_symmetric_tridiagonal_{f.__name__}"]={"trials":100,"nonfinite":nf,"median_max_diag_vs_eigvalsh":float(np.median(err)) if err else None,"median_max_subdiag":float(np.median(sub)) if sub else None,"max_trace_diff":float(max(simd)) if simd else None}
# single-step diagnostic: how many (iter,m) steps until first non-finite, float64
T=np.diag(rng.standard_normal(16))+np.diag(rng.standard_normal(15),1)+np.diag(rng.standard_normal(15),-1)
for it in (1,2,3,5,15):
    S=sqr(T,np.float64,it);res[f"tridiag_one_matrix_iters_{it}"]={"finite":bool(np.isfinite(S).all()),"max_abs":float(np.nanmax(np.abs(S))) if np.isfinite(S).any() else None}
# diagnostics
up=[];nf0=0
for t in range(100):
    d=rng.standard_normal(16);e=rng.standard_normal(15);T=np.diag(d)+np.diag(e,1)+np.diag(e,-1);S=sqr(T,np.float64)
    up.append(np.abs(np.triu(S,1)).max())
res["symmetric_tridiagonal_float64_max_|strict_upper|_after_15_iters_median"]=float(np.median(up))
neg=0
for t in range(100):
    H=np.triu(rng.standard_normal((16,16)),-1);m=15
    dd=(H[m-1,m-1]-H[m,m])/2;b2=H[m,m-1]*H[m-1,m];neg+=int(dd*dd+b2+1e-8<0)
res["general_hessenberg_first_shift_radicand_negative_count_of_100"]=neg
# symmetric tridiagonal, nonsymmetric-ordering-free check: sorted diag vs eigvalsh, median over trials of sum|diff|
res["imag_eig_out"]="always written as 0.0 by the kernel (line 108)"
print(json.dumps(res,indent=1));json.dump(res,open("exp30_hessenberg_shifted_qr_port.result.json","w"),indent=1)
~~~~~~~~

<div class="pb"></div>

## Vol4 exp30 hessenberg shifted qr port result

~~~~~~~~text
{
 "hessenberg_float64": {
  "max_|QHQ^T-A|": 4.884981308350689e-15,
  "max_|Q^TQ-I|": 1.4432899320127035e-15,
  "max_|below_subdiag|": 4.591207568554851e-16,
  "max_eig_diff": 3.552713678800501e-14
 },
 "hessenberg_float32": {
  "max_|QHQ^T-A|": 2.8133663150242683e-06,
  "max_|Q^TQ-I|": 6.241473688994859e-07,
  "max_|below_subdiag|": 2.1558089713380468e-07,
  "max_eig_diff": 7.79547145497439e-05
 },
 "shifted_qr_general_hessenberg_float64": {
  "trials": 100,
  "outputs_with_nonfinite": 100,
  "finite_and_subdiag_below_1e-3": 0
 },
 "shifted_qr_general_hessenberg_float32": {
  "trials": 100,
  "outputs_with_nonfinite": 100,
  "finite_and_subdiag_below_1e-3": 0
 },
 "shifted_qr_symmetric_tridiagonal_float64": {
  "trials": 100,
  "nonfinite": 0,
  "median_max_diag_vs_eigvalsh": 0.0401237184586547,
  "median_max_subdiag": 9.173973475421432e-08,
  "max_trace_diff": 2.7533531010703882e-14
 },
 "shifted_qr_symmetric_tridiagonal_float32": {
  "trials": 100,
  "nonfinite": 0,
  "median_max_diag_vs_eigvalsh": 0.051040634032627596,
  "median_max_subdiag": 9.620816499023022e-08,
  "max_trace_diff": 1.5469565466830204e-05
 },
 "tridiag_one_matrix_iters_1": {
  "finite": false,
  "max_abs": 1.6099721822412323
 },
 "tridiag_one_matrix_iters_2": {
  "finite": false,
  "max_abs": null
 },
 "tridiag_one_matrix_iters_3": {
  "finite": false,
  "max_abs": null
 },
 "tridiag_one_matrix_iters_5": {
  "finite": false,
  "max_abs": null
 },
 "tridiag_one_matrix_iters_15": {
  "finite": false,
  "max_abs": null
 },
 "symmetric_tridiagonal_float64_max_|strict_upper|_after_15_iters_median": 0.18939978854055117,
 "general_hessenberg_first_shift_radicand_negative_count_of_100": 23,
 "imag_eig_out": "always written as 0.0 by the kernel (line 108)"
}
~~~~~~~~

<div class="pb"></div>

## Vol4 exp31 jacobi svd port

~~~~~~~~text
# IVX-31: numpy port of fused_blackwell_bit_jacobi_svd.cu (IMF d35ba310). 16x16, CPU only.
import numpy as np, json
def jac(A,f,sweeps=5):
    N=16;A=A.astype(f).copy();V=np.eye(N,dtype=f)
    for sw in range(sweeps):
        for p in range(N-1):
            for q in range(p+1,N):
                pp=f(np.sum(A[:,p]*A[:,p]));qq=f(np.sum(A[:,q]*A[:,q]));pq=f(np.sum(A[:,p]*A[:,q]))
                if abs(pq)>f(1e-6):
                    tau=(qq-pp)/(f(2)*pq)
                    t=f(1)/(tau+np.hypot(f(1),tau)) if tau>=0 else f(-1)/(-tau+np.hypot(f(1),tau))
                    c=f(1)/np.hypot(f(1),t);s=t*c
                    ap=A[:,p].copy();aq=A[:,q].copy();A[:,p]=c*ap-s*aq;A[:,q]=s*ap+c*aq
                    vp=V[:,p].copy();vq=V[:,q].copy();V[:,p]=c*vp-s*vq;V[:,q]=s*vp+c*vq
    sig=np.sqrt((A*A).sum(0));inv=np.where(sig>f(1e-6),f(1)/np.maximum(sig,f(1e-30)),f(0)).astype(f)
    return A*inv,sig,V
rng=np.random.default_rng(31);res={}
def stats(gen,f,sweeps=5,n=100):
    rec=[];ort=[];orth_off=[];sv=[];vo=[]
    for _ in range(n):
        A=gen();U,S,V=jac(A,f,sweeps);U=U.astype(float);S=S.astype(float);V=V.astype(float);A0=A.astype(f).astype(float)
        rec.append(np.abs(U@np.diag(S)@V.T-A0).max());vo.append(np.abs(V.T@V-np.eye(16)).max())
        G=(U*S)*0;Ac=U*S;g=Ac.T@Ac;orth_off.append(np.abs(g-np.diag(np.diag(g))).max()/max(np.abs(np.diag(g)).max(),1e-300))
        ref=np.linalg.svd(A0,compute_uv=False);sv.append(np.abs(np.sort(S)[::-1]-ref).max()/ref.max())
    return {"max_|U S V^T - A|":max(rec),"max_|V^TV-I|":max(vo),"max_rel_offdiag_of_A^TA_after":max(orth_off),"max_rel_sv_err_vs_reference":max(sv)}
g=lambda: rng.standard_normal((16,16))
for f in (np.float64,np.float32):
    res[f"gaussian_{f.__name__}_5sweeps"]=stats(g,f)
res["gaussian_float64_10sweeps_(not in kernel, diagnostic)"]=stats(g,np.float64,10)
# U orthogonality
for f in (np.float64,np.float32):
    uo=[]
    for _ in range(100):
        U,S,V=jac(g(),f);U=U.astype(float);uo.append(np.abs(U.T@U-np.eye(16)).max())
    res[f"U^TU-I_max_{f.__name__}"]=max(uo)
# U orthogonality distribution, float64: 5 sweeps (kernel) vs 10 and 15 sweeps (diagnostic)
for sw in (5,10,15):
    uo=[]
    for _ in range(100):
        U,S,V=jac(g(),np.float64,sw);U=U.astype(float);uo.append(np.abs(U.T@U-np.eye(16)).max())
    res[f"U^TU-I_float64_{sw}sweeps"]={"median":float(np.median(uo)),"max":float(max(uo)),"count_over_1e-3_of_100":int(sum(x>1e-3 for x in uo))}
# ill-conditioned: singular values 1..1e-4 and scale tests
def cond(k):
    def h():
        Q1,_=np.linalg.qr(rng.standard_normal((16,16)));Q2,_=np.linalg.qr(rng.standard_normal((16,16)))
        return Q1@np.diag(np.logspace(0,-k,16))@Q2.T
    return h
for k in (2,4,6):
    res[f"cond_1e{k}_float32"]=stats(cond(k),np.float32)
for sc in (1e-2,1e-3,1e-4):
    res[f"scale_{sc}_float32"]=stats(lambda:g()*sc,np.float32)
# rank-deficient: U zero columns
A=g();A[:,5]=0;U,S,V=jac(A,np.float64)
res["zero_column_input_float64"]={"min_sigma":float(S.min()),"U_col_norms_min":float(np.linalg.norm(U,axis=0).min())}
# sorted?
U,S,V=jac(g(),np.float64);res["sigma_sorted_descending_example"]=bool(np.all(np.diff(S)<=0))
print(json.dumps(res,indent=1));json.dump(res,open("exp31_jacobi_svd_port.result.json","w"),indent=1)
~~~~~~~~

<div class="pb"></div>

## Vol4 exp31 jacobi svd port result

~~~~~~~~text
{
 "gaussian_float64_5sweeps": {
  "max_|U S V^T - A|": 9.992007221626409e-15,
  "max_|V^TV-I|": 3.3306690738754696e-15,
  "max_rel_offdiag_of_A^TA_after": 0.000663213042819107,
  "max_rel_sv_err_vs_reference": 0.0008652611072324345
 },
 "gaussian_float32_5sweeps": {
  "max_|U S V^T - A|": 4.422122504621484e-06,
  "max_|V^TV-I|": 1.7914945744657018e-06,
  "max_rel_offdiag_of_A^TA_after": 0.002363499715135827,
  "max_rel_sv_err_vs_reference": 0.003154198517333105
 },
 "gaussian_float64_10sweeps_(not in kernel, diagnostic)": {
  "max_|U S V^T - A|": 1.199040866595169e-14,
  "max_|V^TV-I|": 3.3306690738754696e-15,
  "max_rel_offdiag_of_A^TA_after": 2.2526596758012283e-08,
  "max_rel_sv_err_vs_reference": 7.869360824193224e-12
 },
 "U^TU-I_max_float64": 0.9446971683803245,
 "U^TU-I_max_float32": 0.7990268858598415,
 "U^TU-I_float64_5sweeps": {
  "median": 0.0014294812930698137,
  "max": 0.9733850310415245,
  "count_over_1e-3_of_100": 54
 },
 "U^TU-I_float64_10sweeps": {
  "median": 1.8304298261512454e-06,
  "max": 0.0006244012295586821,
  "count_over_1e-3_of_100": 0
 },
 "U^TU-I_float64_15sweeps": {
  "median": 1.5233617813039064e-06,
  "max": 6.791159842016793e-05,
  "count_over_1e-3_of_100": 0
 },
 "cond_1e2_float32": {
  "max_|U S V^T - A|": 5.274818046241414e-07,
  "max_|V^TV-I|": 1.919680142958846e-06,
  "max_rel_offdiag_of_A^TA_after": 0.00038275448775118267,
  "max_rel_sv_err_vs_reference": 0.00330406885049915
 },
 "cond_1e4_float32": {
  "max_|U S V^T - A|": 5.022161240209044e-07,
  "max_|V^TV-I|": 1.7193162706874432e-06,
  "max_rel_offdiag_of_A^TA_after": 3.60919300993595e-05,
  "max_rel_sv_err_vs_reference": 0.0018300698403104143
 },
 "cond_1e6_float32": {
  "max_|U S V^T - A|": 4.671794249233585e-07,
  "max_|V^TV-I|": 1.2786771244055473e-06,
  "max_rel_offdiag_of_A^TA_after": 9.9906367693463e-07,
  "max_rel_sv_err_vs_reference": 0.0008003298354334685
 },
 "scale_0.01_float32": {
  "max_|U S V^T - A|": 4.828567107262316e-08,
  "max_|V^TV-I|": 1.6298814426995989e-06,
  "max_rel_offdiag_of_A^TA_after": 0.000839331766067144,
  "max_rel_sv_err_vs_reference": 0.0038827693939117312
 },
 "scale_0.001_float32": {
  "max_|U S V^T - A|": 3.176104192582213e-09,
  "max_|V^TV-I|": 1.0226877781294164e-06,
  "max_rel_offdiag_of_A^TA_after": 0.0228105081661194,
  "max_rel_sv_err_vs_reference": 0.12757503393061176
 },
 "scale_0.0001_float32": {
  "max_|U S V^T - A|": 3.1539035272309945e-11,
  "max_|V^TV-I|": 0.0,
  "max_rel_offdiag_of_A^TA_after": 0.6794983532693957,
  "max_rel_sv_err_vs_reference": 0.47340880095827087
 },
 "zero_column_input_float64": {
  "min_sigma": 0.0,
  "U_col_norms_min": 0.0
 },
 "sigma_sorted_descending_example": false
}
~~~~~~~~

<div class="pb"></div>

## Vol4 exp32 associative scan port

~~~~~~~~text
# IVX-32: numpy port of fused_blackwell_bit_associative_scan.cu (IMF d35ba310) plus the paper_523 listing variant. CPU only.
import numpy as np, json
def comb(sa,sb,fa,fb): return sa*fa, sa*fb+sb
def wscan(a,b,paper=False):
    a=a.copy();b=b.copy()
    off=1
    while off<32:
        oa=np.concatenate([np.zeros(off,a.dtype),a[:-off]]);ob=np.concatenate([np.zeros(off,b.dtype),b[:-off]])
        m=np.arange(32)>=off
        if paper:   # paper_523 lines 37-38: val.a updated first, then used in val.b
            na=np.where(m,a*oa,a);nb=np.where(m,na*ob+b,b)
        else:
            na=np.where(m,a*oa,a);nb=np.where(m,a*ob+b,b)
        a,b=na,nb;off*=2
    return a,b
def kernel(sym,lam,table,f,paper=False):
    T=len(sym);out=np.zeros(T,f);pa=f(1);pb=f(0)
    for ch in range((T+31)//32):
        t=ch*32+np.arange(32);a=np.where(t<T,f(lam),f(1)).astype(f);b=np.zeros(32,f)
        ok=t<T;b[ok]=table[sym[t[ok]]].astype(f)
        a,b=wscan(a,b,paper);b=a*pb+b;a=a*pa
        out[t[ok]]=b[ok];pa=a[31];pb=b[31]
    return out
def ref(sym,lam,table):
    h=0.0;o=[]
    for s in sym: h=lam*h+table[s];o.append(h)
    return np.array(o)
rng=np.random.default_rng(32);res={}
table=np.array([-1.5,-0.5,0.5,1.5])
for lam in (0.5,0.9,0.99,0.999):
    for f in (np.float64,np.float32):
        errs=[];perr=[]
        for _ in range(20):
            T=1024;sym=rng.integers(0,4,T);r=ref(sym,lam,table);k=kernel(sym,lam,table,f).astype(float)
            errs.append(np.abs(k-r).max()/np.abs(r).max())
        res[f"source_port_lam{lam}_{f.__name__}_T1024_max_rel_err"]=max(errs)
# paper listing variant
sym=rng.integers(0,4,256);r=ref(sym,0.9,table)
res["paper_listing_variant_lam0.9_T256_f64_max_rel_err"]=float(np.abs(kernel(sym,0.9,table,np.float64,True)-r).max()/np.abs(r).max())
res["source_port_lam0.9_T256_f64_max_rel_err"]=float(np.abs(kernel(sym,0.9,table,np.float64)-r).max()/np.abs(r).max())
# chunk boundaries and T not multiple of 32
for T in (1,31,32,33,100):
    sym=rng.integers(0,4,T);res[f"source_port_T{T}_f64_max_abs_err"]=float(np.abs(kernel(sym,0.9,table,np.float64)-ref(sym,0.9,table)).max())
# packed byte indexing when seq_len % 4 != 0 (line 85): [batch, seq_len//4, hidden]
def oob(batch,T,H):
    cap=batch*(T//4)*H;mx=0
    for b in range(batch):
        for t in range(T):
            for h in (0,H-1):
                idx=(b*(T//4)+t//4)*H+h;mx=max(mx,idx)
    return {"buffer_bytes_if_allocated_batch*(T//4)*H":cap,"max_index_read":mx,"reads_past_end":mx>=cap}
res["indexing_batch2_T30_H4"]=oob(2,30,4);res["indexing_batch2_T32_H4"]=oob(2,32,4)
# cross-batch aliasing: T=30 means t=28,29 map to row 7 = first row of next batch (T//4=7)
res["T30_note"]="t=28..29 -> t//4=7 == seq_len//4, i.e. the row that belongs to batch b+1 (or past the end for the last batch)"
# bandwidth arithmetic on paper figures
res["paper_arith"]={"output_bytes_per_transition":4,"implied_bytes_per_s_at_1.14e12_trans_s":4*1.14e12,"paper_bandwidth_bytes_per_s":418.4e9,"ratio":4*1.14e12/418.4e9,"paper_implied_peak_bytes_per_s_(418.4/0.934)":418.4e9/0.934,"max_trans_per_s_if_output_only_at_paper_bw":418.4e9/4}
res["paper_arith"]["chunk_latency_check_32steps_x64ch_in_0.09us_trans_per_s"]=32*64/0.09e-6
print(json.dumps(res,indent=1));json.dump(res,open("exp32_associative_scan_port.result.json","w"),indent=1)
~~~~~~~~

<div class="pb"></div>

## Vol4 exp32 associative scan port result

~~~~~~~~text
{
 "source_port_lam0.5_float64_T1024_max_rel_err": 1.5569134666320108e-16,
 "source_port_lam0.5_float32_T1024_max_rel_err": 7.790752013582344e-08,
 "source_port_lam0.9_float64_T1024_max_rel_err": 4.95494577640417e-16,
 "source_port_lam0.9_float32_T1024_max_rel_err": 2.82526103033884e-07,
 "source_port_lam0.99_float64_T1024_max_rel_err": 9.81389811186616e-16,
 "source_port_lam0.99_float32_T1024_max_rel_err": 1.3159004200423824e-06,
 "source_port_lam0.999_float64_T1024_max_rel_err": 4.330776558857078e-15,
 "source_port_lam0.999_float32_T1024_max_rel_err": 7.742824169917874e-06,
 "paper_listing_variant_lam0.9_T256_f64_max_rel_err": 0.3343991186112457,
 "source_port_lam0.9_T256_f64_max_rel_err": 2.8025079495648636e-16,
 "source_port_T1_f64_max_abs_err": 0.0,
 "source_port_T31_f64_max_abs_err": 1.1102230246251565e-15,
 "source_port_T32_f64_max_abs_err": 8.881784197001252e-16,
 "source_port_T33_f64_max_abs_err": 1.3322676295501878e-15,
 "source_port_T100_f64_max_abs_err": 8.881784197001252e-16,
 "indexing_batch2_T30_H4": {
  "buffer_bytes_if_allocated_batch*(T//4)*H": 56,
  "max_index_read": 59,
  "reads_past_end": true
 },
 "indexing_batch2_T32_H4": {
  "buffer_bytes_if_allocated_batch*(T//4)*H": 64,
  "max_index_read": 63,
  "reads_past_end": false
 },
 "T30_note": "t=28..29 -> t//4=7 == seq_len//4, i.e. the row that belongs to batch b+1 (or past the end for the last batch)",
 "paper_arith": {
  "output_bytes_per_transition": 4,
  "implied_bytes_per_s_at_1.14e12_trans_s": 4560000000000.0,
  "paper_bandwidth_bytes_per_s": 418400000000.0,
  "ratio": 10.898661567877628,
  "paper_implied_peak_bytes_per_s_(418.4/0.934)": 447965738758.02997,
  "max_trans_per_s_if_output_only_at_paper_bw": 104600000000.0,
  "chunk_latency_check_32steps_x64ch_in_0.09us_trans_per_s": 22755555555.555557
 }
}
~~~~~~~~

<div class="pb"></div>

## Vol4 exp33 causal sdpa port

~~~~~~~~text
# IVX-33: numpy port of fused_blackwell_bit_causal_sdpa.cu (IMF d35ba310), operation counts, and the tolerance of tests/test_fused_blackwell_kernels.py::test_causal_sdpa_correctness. CPU only.
import numpy as np, json
def kernel(Q,K,V,leak=0,drop=False,scale=None):
    B,H,S,D=Q.shape;sc=1/np.sqrt(D) if scale is None else scale;out=np.zeros_like(Q)
    for b in range(B):
        for h in range(H):
            for q in range(S):
                hi=min(q+leak,S-1);idx=list(range(0,hi+1))
                if drop and q>0: idx=idx[:-1] if q>1 else idx
                s=(K[b,h,idx]@Q[b,h,q])*sc;m=s.max();e=np.exp(s-m)
                out[b,h,q]=(e[:,None]*V[b,h,idx]).sum(0)/e.sum()
    return out
def ref(Q,K,V):
    D=Q.shape[-1];S=Q.shape[2];s=np.einsum("bhqd,bhkd->bhqk",Q,K)/np.sqrt(D)
    s=np.where(np.tril(np.ones((S,S),bool)),s,-np.inf);s=s-s.max(-1,keepdims=True);e=np.exp(s);p=e/e.sum(-1,keepdims=True)
    return np.einsum("bhqk,bhkd->bhqd",p,V)
rng=np.random.default_rng(33);res={}
B,H,S,D=2,4,16,32
Q,K,V=[rng.standard_normal((B,H,S,D)) for _ in range(3)]
R=ref(Q,K,V);O=kernel(Q,K,V)
res["port_vs_reference_max_abs_diff_f64"]=float(np.abs(O-R).max())
metric=lambda o:float(np.linalg.norm(o-R)/(B*H*S*D))   # as in the test (line 253)
res["test_threshold"]=1e-4;res["test_threshold_as_L2_norm"]=1e-4*B*H*S*D
res["test_threshold_as_rms_per_element"]=1e-4*B*H*S*D/np.sqrt(B*H*S*D)
res["output_rms"]=float(np.sqrt((R**2).mean()))
for eps in (1e-3,6e-3,1e-2,5e-2):
    n=R+eps*rng.standard_normal(R.shape);res[f"noise_std_{eps}_test_metric"]=metric(n)
res["bug_leak_one_future_key_metric"]=metric(kernel(Q,K,V,leak=1))
res["bug_drop_newest_key_metric"]=metric(kernel(Q,K,V,drop=True))
res["bug_wrong_scale_1_over_D_metric"]=metric(kernel(Q,K,V,scale=1/D))
res["bug_scale_applied_with_5pct_error_metric"]=metric(kernel(Q,K,V,scale=1.05/np.sqrt(D)))
res["bug_scale_applied_with_1pct_error_metric"]=metric(kernel(Q,K,V,scale=1.01/np.sqrt(D)))
# source-level operation counts (not measured)
def counts(S,D):
    kern=S*(S+1)*D*D        # FMAs: each of D threads, per query q does 2*(q+1)*D FMAs for scores
    ideal=S*(S+1)*D          # FMAs: QK^T causal S(S+1)/2*D plus PV S(S+1)/2*D
    return kern,ideal,kern/ideal
for (s,d) in ((16,32),(256,64)):
    k,i,r=counts(s,d);res[f"fma_count_S{s}_D{d}_per_head"]={"kernel_scores_fma":k,"ideal_causal_fma":i,"ratio":r}
res["benchmark_shape_B4_H8_S256_D64_total_kernel_fma"]=4*8*counts(256,64)[0]
res["benchmark_gflops_formula_in_suite_flops"]=4*4*8*256*256*64
res["json_kernel_gpu_us"]=11916.72;res["doc_table_kernel_gpu_us"]=12100.94
res["json_gflops_check_(4BHS^2D/us)"]=4*4*8*256*256*64/11916.72/1e3
print(json.dumps(res,indent=1));json.dump(res,open("exp33_causal_sdpa_port.result.json","w"),indent=1)
~~~~~~~~

<div class="pb"></div>

## Vol4 exp33 causal sdpa port result

~~~~~~~~text
{
 "port_vs_reference_max_abs_diff_f64": 6.661338147750939e-16,
 "test_threshold": 0.0001,
 "test_threshold_as_L2_norm": 0.4096,
 "test_threshold_as_rms_per_element": 0.0064,
 "output_rms": 0.5355581252686678,
 "noise_std_0.001_test_metric": 1.5703455632001548e-05,
 "noise_std_0.006_test_metric": 9.211524847179229e-05,
 "noise_std_0.01_test_metric": 0.00015711548821178905,
 "noise_std_0.05_test_metric": 0.0007714032284536599,
 "bug_leak_one_future_key_metric": 0.005098893659748592,
 "bug_drop_newest_key_metric": 0.003112157474112626,
 "bug_wrong_scale_1_over_D_metric": 0.00395840642830384,
 "bug_scale_applied_with_5pct_error_metric": 0.00022531621401805657,
 "bug_scale_applied_with_1pct_error_metric": 4.5342370192251094e-05,
 "fma_count_S16_D32_per_head": {
  "kernel_scores_fma": 278528,
  "ideal_causal_fma": 8704,
  "ratio": 32.0
 },
 "fma_count_S256_D64_per_head": {
  "kernel_scores_fma": 269484032,
  "ideal_causal_fma": 4210688,
  "ratio": 64.0
 },
 "benchmark_shape_B4_H8_S256_D64_total_kernel_fma": 8623489024,
 "benchmark_gflops_formula_in_suite_flops": 536870912,
 "json_kernel_gpu_us": 11916.72,
 "doc_table_kernel_gpu_us": 12100.94,
 "json_gflops_check_(4BHS^2D/us)": 45.051902872602525
}
~~~~~~~~

<div class="pb"></div>

## Vol4 exp34 gated delta net port

~~~~~~~~text
# IVX-34: lane-level numpy port of fused_blackwell_bit_gated_delta_net.cu (IMF d35ba310), update loop lines 77-81, vs the delta rule in its header (line 6). CPU only.
import numpy as np, json
N=16
def run(K,V,beta,fixed=False):
    T=len(K);S=np.zeros((N,N));out=np.zeros((T,N))
    for t in range(T):
        k=K[t];pred=S@k;out[t]=pred
        err=np.zeros(32);err[:N]=V[t]-pred
        for lane in range(32):
            for i in range(N*N//32):
                idx=lane+32*i;r=idx//N;c=idx%N
                S[r,c]+=beta[t]*(err[r] if fixed else err[lane])*k[c]
    return out,S
def ref(K,V,beta):
    T=len(K);S=np.zeros((N,N));out=np.zeros((T,N))
    for t in range(T):
        pred=S@K[t];out[t]=pred;S+=beta[t]*np.outer(V[t]-pred,K[t])
    return out,S
rng=np.random.default_rng(34);res={}
lut=np.array([-0.25,-0.25/3,0.25/3,0.25])   # chosen table; extremes give |k|^2 = 1 exactly
T=64
sym=rng.choice([0,3],size=(T,N));K=lut[sym];V=rng.standard_normal((T,N));beta=np.full(T,0.5)
o,S=run(K,V,beta);ro,RS=ref(K,V,beta);fo,FS=run(K,V,beta,True)
res["table_norm_sq_per_key"]=float((K**2).sum(1).mean())
res["kernel_vs_reference_max_abs_output_diff"]=float(np.abs(o-ro).max())
res["kernel_vs_reference_max_abs_state_diff"]=float(np.abs(S-RS).max())
res["kernel_state_odd_rows_max_abs"]=float(np.abs(S[1::2]).max())
res["kernel_state_even_rows_max_abs"]=float(np.abs(S[0::2]).max())
res["reference_state_odd_rows_max_abs"]=float(np.abs(RS[1::2]).max())
res["kernel_output_odd_lanes_max_abs_all_steps"]=float(np.abs(o[:,1::2]).max())
res["fixed_update_(err[r])_vs_reference_max_abs_output_diff"]=float(np.abs(fo-ro).max())
res["fixed_update_vs_reference_max_abs_state_diff"]=float(np.abs(FS-RS).max())
# repeated association: same (k,v) every step, 30 steps
k0=K[0];v0=rng.standard_normal(N);Kr=np.tile(k0,(30,1));Vr=np.tile(v0,(30,1));br=np.full(30,0.5)
o2,_=run(Kr,Vr,br);r2,_=ref(Kr,Vr,br)
res["repeat_30_steps_readout_error_norm_kernel"]=float(np.linalg.norm(o2[-1]-v0))
res["repeat_30_steps_readout_error_norm_reference_delta_rule"]=float(np.linalg.norm(r2[-1]-v0))
res["repeat_initial_error_norm"]=float(np.linalg.norm(v0))
# stability of the delta rule itself vs |k|^2*beta (reference)
for scale in (1.0,4.0):
    Ks=K*scale
    r3,_=ref(Ks,V,beta);res[f"reference_delta_rule_key_scale_{scale}_(beta*|k|^2={0.5*scale*scale})_max_abs_output_t63"]=float(np.abs(r3[-1]).max())
# update index map: which rows does lane l write, and with which lane's error
rows_updated=sorted({(lane+32*i)//N for lane in range(16) for i in range(N*N//32)})
res["rows_updated_by_lanes_0_to_15"]=rows_updated
res["rows_updated_by_lanes_16_to_31_use_err_lane_(always zero)"]=sorted({(lane+32*i)//N for lane in range(16,32) for i in range(N*N//32)})
print(json.dumps(res,indent=1));json.dump(res,open("exp34_gated_delta_net_port.result.json","w"),indent=1)
~~~~~~~~

<div class="pb"></div>

## Vol4 exp34 gated delta net port result

~~~~~~~~text
{
 "table_norm_sq_per_key": 1.0,
 "kernel_vs_reference_max_abs_output_diff": 2.898666481295911,
 "kernel_vs_reference_max_abs_state_diff": 2.489620050257617,
 "kernel_state_odd_rows_max_abs": 0.0,
 "kernel_state_even_rows_max_abs": 1.5077555479029305,
 "reference_state_odd_rows_max_abs": 1.692187371218694,
 "kernel_output_odd_lanes_max_abs_all_steps": 0.0,
 "fixed_update_(err[r])_vs_reference_max_abs_output_diff": 0.0,
 "fixed_update_vs_reference_max_abs_state_diff": 0.0,
 "repeat_30_steps_readout_error_norm_kernel": 5.0387032454295015,
 "repeat_30_steps_readout_error_norm_reference_delta_rule": 9.194648028160399e-09,
 "repeat_initial_error_norm": 4.936339075942158,
 "reference_delta_rule_key_scale_1.0_(beta*|k|^2=0.5)_max_abs_output_t63": 1.2437529713566808,
 "reference_delta_rule_key_scale_4.0_(beta*|k|^2=8.0)_max_abs_output_t63": 744527395323.1996,
 "rows_updated_by_lanes_0_to_15": [
  0,
  2,
  4,
  6,
  8,
  10,
  12,
  14
 ],
 "rows_updated_by_lanes_16_to_31_use_err_lane_(always zero)": [
  1,
  3,
  5,
  7,
  9,
  11,
  13,
  15
 ]
}
~~~~~~~~

<div class="pb"></div>

## Vol4 exp35 mqa port and counts

~~~~~~~~text
# IVX-35: numpy port of fused_blackwell_bit_mqa.cu (IMF d35ba310) vs a +-1 dot-product reference, plus source-level operation counts at the paper_453 shape. CPU only.
import numpy as np, json
def popc(x): return np.array([bin(int(v)).count("1") for v in np.ravel(x)]).reshape(np.shape(x))
def kernel(Qb,Kb,V,scale):
    B,H,S,W=Qb.shape;D=V.shape[-1];out=np.zeros((B,H,S,D),np.float16)
    for b in range(B):
        for h in range(H):
            for i in range(S):
                ham=popc(Qb[b,h,i][None,:]^Kb[b,:i+1]).sum(1);dot=W*32-2.0*ham;s=dot*scale
                m=s.max();e=np.exp(s-m);gs=e.sum();p=e/(gs+1e-8)
                out[b,h,i]=(p[:,None]*V[b,:i+1].astype(np.float32)).sum(0).astype(np.float16)
    return out
def ref(Qb,Kb,V,scale):
    B,H,S,W=Qb.shape;D=V.shape[-1]
    def pm(x): return np.unpackbits(x.view(np.uint8),axis=-1).astype(float)*-2+1   # bit 1 -> -1
    q=pm(Qb);k=pm(Kb);o=np.zeros((B,H,S,D))
    for b in range(B):
        for h in range(H):
            s=(q[b,h]@k[b].T)*scale;s=np.where(np.tril(np.ones((S,S),bool)),s,-np.inf);s-=s.max(1,keepdims=True);e=np.exp(s);p=e/e.sum(1,keepdims=True);o[b,h]=p@V[b].astype(float)
    return o
rng=np.random.default_rng(35);res={}
B,H,S,W,D=1,4,24,4,128
Qb=rng.integers(0,2**32,(B,H,S,W),dtype=np.uint64).astype(np.uint32);Kb=rng.integers(0,2**32,(B,S,W),dtype=np.uint64).astype(np.uint32)
V=rng.standard_normal((B,S,D)).astype(np.float16);scale=1/np.sqrt(D)
k=kernel(Qb,Kb,V,scale).astype(float);r=ref(Qb,Kb,V,scale)
res["port_vs_reference_max_abs_diff_(fp16_output)"]=float(np.abs(k-r).max());res["reference_output_rms"]=float(np.sqrt((r**2).mean()))
# counts at paper_453 shape: B=1, H=32, N=4096, D=128 (hidden_words 4)
Bq,Hq,N,Dq=1,32,4096,128;hw=Dq//32
pos=N*(N+1)//2
c={}
c["score_evaluations_pass1_per_(b,h)_sum_over_positions"]=pos
c["score_evaluations_pass2"]=pos
c["score_evaluations_pass3_(each_of_head_dim_threads_recomputes)"]=pos*Dq
c["total_expf_calls_(pass2+pass3)_B1"]=Hq*(pos+pos*Dq)
c["pass3_fma_calls_(accum+=p*v)_B1"]=Hq*pos*Dq
c["pass3_popc_calls_B1"]=Hq*pos*Dq*hw
c["ideal_expf_calls_once_per_score_B1"]=Hq*pos
c["redundancy_factor_pass3_vs_once"]=Dq
c["blocks_launched_B1_(seq_len*H)"]=N*Hq
res["counts_at_paper_shape_B1_H32_N4096_D128"]=c
peak_fma=4608*2.572e9   # CUDA cores x boost clock (NVIDIA / TechPowerUp, see chapter)
res["peak_fp32_fma_per_s_(4608 cores x 2.572 GHz)"]=peak_fma
res["lower_bound_seconds_if_each_pass3_fma_costs_one_peak_slot"]=c["pass3_fma_calls_(accum+=p*v)_B1"]/peak_fma
res["paper_latency_seconds"]=62e-6
res["lower_bound_over_paper_latency"]=c["pass3_fma_calls_(accum+=p*v)_B1"]/peak_fma/62e-6
res["if_only_final_position_is_computed_lower_bound_seconds"]=Hq*N*Dq/peak_fma
# paper table bytes at stated shape
kv_fp16_per_head=2*N*Dq*2
res["bytes_fp16_K_plus_V_one_head"]=kv_fp16_per_head
res["bytes_MHA_fp16_KV_32_heads"]=kv_fp16_per_head*Hq;res["bytes_MQA_fp16_KV_one_shared_head"]=kv_fp16_per_head
res["bytes_bit_mqa_K_bitplane"]=N*Dq//8;res["bytes_bit_mqa_V_fp16_(source_dtype_half)"]=N*Dq*2
res["bytes_bit_mqa_K_plus_V"]=N*Dq//8+N*Dq*2
res["paper_table_traffic_bytes"]={"MHA":1024*1024,"MQA":32*1024,"bit_MQA":2*1024}
res["ratios_computed_over_paper"]={"MHA":kv_fp16_per_head*Hq/(1024*1024),"MQA":kv_fp16_per_head/(32*1024),"bit_MQA":(N*Dq//8+N*Dq*2)/(2*1024)}
res["paper_arith_intensity_ratio_bit_over_MQA_row"]=614.4/38.4;res["paper_traffic_ratio_MQA_over_bit"]=32/2
print(json.dumps(res,indent=1));json.dump(res,open("exp35_mqa_port_and_counts.result.json","w"),indent=1)
~~~~~~~~

<div class="pb"></div>

## Vol4 exp35 mqa port and counts result

~~~~~~~~text
{
 "port_vs_reference_max_abs_diff_(fp16_output)": 0.000935420663998876,
 "reference_output_rms": 0.4521544355480619,
 "counts_at_paper_shape_B1_H32_N4096_D128": {
  "score_evaluations_pass1_per_(b,h)_sum_over_positions": 8390656,
  "score_evaluations_pass2": 8390656,
  "score_evaluations_pass3_(each_of_head_dim_threads_recomputes)": 1074003968,
  "total_expf_calls_(pass2+pass3)_B1": 34636627968,
  "pass3_fma_calls_(accum+=p*v)_B1": 34368126976,
  "pass3_popc_calls_B1": 137472507904,
  "ideal_expf_calls_once_per_score_B1": 268500992,
  "redundancy_factor_pass3_vs_once": 128,
  "blocks_launched_B1_(seq_len*H)": 131072
 },
 "peak_fp32_fma_per_s_(4608 cores x 2.572 GHz)": 11851776000000.0,
 "lower_bound_seconds_if_each_pass3_fma_costs_one_peak_slot": 0.002899829272507344,
 "paper_latency_seconds": 6.2e-05,
 "lower_bound_over_paper_latency": 46.771439879150705,
 "if_only_final_position_is_computed_lower_bound_seconds": 1.4155866597546223e-06,
 "bytes_fp16_K_plus_V_one_head": 2097152,
 "bytes_MHA_fp16_KV_32_heads": 67108864,
 "bytes_MQA_fp16_KV_one_shared_head": 2097152,
 "bytes_bit_mqa_K_bitplane": 65536,
 "bytes_bit_mqa_V_fp16_(source_dtype_half)": 1048576,
 "bytes_bit_mqa_K_plus_V": 1114112,
 "paper_table_traffic_bytes": {
  "MHA": 1048576,
  "MQA": 32768,
  "bit_MQA": 2048
 },
 "ratios_computed_over_paper": {
  "MHA": 64.0,
  "MQA": 64.0,
  "bit_MQA": 544.0
 },
 "paper_arith_intensity_ratio_bit_over_MQA_row": 16.0,
 "paper_traffic_ratio_MQA_over_bit": 16.0
}
~~~~~~~~

<div class="pb"></div>

## Vol4 exp36 sliding window port and bounds

~~~~~~~~text
# IVX-36: numpy port of fused_blackwell_bit_sliding_window_attention.cu (IMF d35ba310), checks of paper_446's table arithmetic, 32-bit index thresholds. CPU only.
import numpy as np, json
def popc(x): return np.array([bin(int(v)).count("1") for v in np.ravel(x)]).reshape(np.shape(x))
def kernel(Qb,Kb,V,win,scale):
    BH,S,W=Qb.shape;D=V.shape[-1];out=np.zeros((BH,S,D),np.float16)
    for bh in range(BH):
        for i in range(S):
            s0=i-win if i>win else 0;ham=popc(Qb[bh,i][None,:]^Kb[bh,s0:i+1]).sum(1)
            s=(W*32-2.0*ham)*scale;e=np.exp(s-s.max());p=e/(e.sum()+1e-8)
            out[bh,i]=(p[:,None]*V[bh,s0:i+1].astype(np.float32)).sum(0).astype(np.float16)
    return out
def ref(Qb,Kb,V,win,scale):
    BH,S,W=Qb.shape;D=V.shape[-1];pm=lambda x:np.unpackbits(x.view(np.uint8),axis=-1).astype(float)*-2+1
    q=pm(Qb);k=pm(Kb);o=np.zeros((BH,S,D));idx=np.arange(S)
    mask=(idx[None,:]<=idx[:,None])&(idx[None,:]>=idx[:,None]-win)
    for bh in range(BH):
        s=np.where(mask,(q[bh]@k[bh].T)*scale,-np.inf);s-=s.max(1,keepdims=True);e=np.exp(s);o[bh]=(e/e.sum(1,keepdims=True))@V[bh].astype(float)
    return o
rng=np.random.default_rng(36);res={}
BH,S,W,D=2,40,4,128
Qb=rng.integers(0,2**32,(BH,S,W),dtype=np.uint64).astype(np.uint32);Kb=rng.integers(0,2**32,(BH,S,W),dtype=np.uint64).astype(np.uint32);V=rng.standard_normal((BH,S,D)).astype(np.float16)
for win in (3,10,100):
    res[f"port_vs_reference_win{win}_max_abs_diff"]=float(np.abs(kernel(Qb,Kb,V,win,1/np.sqrt(D)).astype(float)-ref(Qb,Kb,V,win,1/np.sqrt(D))).max())
res["keys_attended_for_window_size_512_(interior_query)"]=513
# paper_446 table arithmetic
tab=[(16384,1.82,0.18,10.11),(65536,7.44,0.69,10.78),(262144,30.12,2.74,10.99),(1048576,124.60,10.92,11.41)]
Wn=512;Dd=128;peak=4608*2.572e9
rows=[]
for N,std,bit,sp in tab:
    items=N*(Wn+1)*Dd   # pass-3 (query, key, dim) items per head, batch 1
    rows.append({"N":N,"speedup_recomputed":round(std/bit,2),"speedup_paper":sp,"pass3_items_per_head":items,"strict_bound_ms_(1 peak FMA slot/item)":items/peak*1e3,"paper_bit_ms":bit,"paper_over_strict_bound":bit/(items/peak*1e3),"fraction_of_peak_FMA_rate_implied_(1 slot/item)":(items/peak*1e3)/bit,"latency_ratio_to_previous_N":None})
for i in range(1,len(rows)): rows[i]["latency_ratio_to_previous_N"]=tab[i][2]/tab[i-1][2]
res["paper_table_checks"]=rows
res["source_ops_per_pass3_item_(4 xor,4 popc,4 load,expf,div,fma,half cvt,load v)"]=">= 12 distinct instructions on the stated W=4"
# 32-bit index thresholds (lines 35-38): bh*seq_len*head_dim as int
thr={}
for N in (16384,65536,262144,1048576):
    thr[N]={"V_and_out_offset_overflows_int32_when_bh_>=":int(np.ceil(2**31/(N*128))),"K_offset_overflows_when_bh_>=":int(np.ceil(2**31/(N*4)))}
res["int32_overflow_thresholds_head_dim128_hidden_words4"]=thr
print(json.dumps(res,indent=1));json.dump(res,open("exp36_sliding_window_port_and_bounds.result.json","w"),indent=1)
~~~~~~~~

<div class="pb"></div>

## Vol4 exp36 sliding window port and bounds result

~~~~~~~~text
{
 "port_vs_reference_win3_max_abs_diff": 0.0009629981895358242,
 "port_vs_reference_win10_max_abs_diff": 0.0007150082765003951,
 "port_vs_reference_win100_max_abs_diff": 0.0007150082765003951,
 "keys_attended_for_window_size_512_(interior_query)": 513,
 "paper_table_checks": [
  {
   "N": 16384,
   "speedup_recomputed": 10.11,
   "speedup_paper": 10.11,
   "pass3_items_per_head": 1075838976,
   "strict_bound_ms_(1 peak FMA slot/item)": 0.09077449455676516,
   "paper_bit_ms": 0.18,
   "paper_over_strict_bound": 1.982935855263158,
   "fraction_of_peak_FMA_rate_implied_(1 slot/item)": 0.5043027475375842,
   "latency_ratio_to_previous_N": null
  },
  {
   "N": 65536,
   "speedup_recomputed": 10.78,
   "speedup_paper": 10.78,
   "pass3_items_per_head": 4303355904,
   "strict_bound_ms_(1 peak FMA slot/item)": 0.36309797822706064,
   "paper_bit_ms": 0.69,
   "paper_over_strict_bound": 1.9003135279605263,
   "fraction_of_peak_FMA_rate_implied_(1 slot/item)": 0.5262289539522619,
   "latency_ratio_to_previous_N": 3.833333333333333
  },
  {
   "N": 262144,
   "speedup_recomputed": 10.99,
   "speedup_paper": 10.99,
   "pass3_items_per_head": 17213423616,
   "strict_bound_ms_(1 peak FMA slot/item)": 1.4523919129082425,
   "paper_bit_ms": 2.74,
   "paper_over_strict_bound": 1.8865431400767547,
   "fraction_of_peak_FMA_rate_implied_(1 slot/item)": 0.5300700412073878,
   "latency_ratio_to_previous_N": 3.971014492753624
  },
  {
   "N": 1048576,
   "speedup_recomputed": 11.41,
   "speedup_paper": 11.41,
   "pass3_items_per_head": 68853694464,
   "strict_bound_ms_(1 peak FMA slot/item)": 5.80956765163297,
   "paper_bit_ms": 10.92,
   "paper_over_strict_bound": 1.8796579461348686,
   "fraction_of_peak_FMA_rate_implied_(1 slot/item)": 0.5320116897099789,
   "latency_ratio_to_previous_N": 3.9854014598540144
  }
 ],
 "source_ops_per_pass3_item_(4 xor,4 popc,4 load,expf,div,fma,half cvt,load v)": ">= 12 distinct instructions on the stated W=4",
 "int32_overflow_thresholds_head_dim128_hidden_words4": {
  "16384": {
   "V_and_out_offset_overflows_int32_when_bh_>=": 1024,
   "K_offset_overflows_when_bh_>=": 32768
  },
  "65536": {
   "V_and_out_offset_overflows_int32_when_bh_>=": 256,
   "K_offset_overflows_when_bh_>=": 8192
  },
  "262144": {
   "V_and_out_offset_overflows_int32_when_bh_>=": 64,
   "K_offset_overflows_when_bh_>=": 2048
  },
  "1048576": {
   "V_and_out_offset_overflows_int32_when_bh_>=": 16,
   "K_offset_overflows_when_bh_>=": 512
  }
 }
}
~~~~~~~~

<div class="pb"></div>

## Vol4 exp37 gqa logsumexp port and bounds

~~~~~~~~text
# IVX-37: numpy port of fused_blackwell_bit_gqa_logsumexp.cu (IMF d35ba310) with a model of the warp reduction at different head_dim, plus arithmetic on paper_491. CPU only.
import numpy as np, json
def unpack(words):  # words uint32 [...,Wd] -> float [...,Wd*16] values {-1.5..1.5}
    sh=np.arange(16)*2;return (((words[...,None]>>sh)&3).astype(float)-1.5).reshape(*words.shape[:-1],-1)
def shfl_reduce(partial,fill):
    # partial: per-thread dot (len = words_per_head = blockDim). Lanes of the first warp beyond blockDim: modelled as `fill`.
    # Each warp reduces its own 32 lanes with shfl_down offsets 16..1 and lane 0 broadcasts (as lines 65-69); a second warp is never combined.
    n=len(partial);out=np.zeros(n)
    for w0 in range(0,n,32):
        lane=np.full(32,fill,float);m=min(32,n-w0);lane[:m]=partial[w0:w0+m]
        for off in (16,8,4,2,1):
            nxt=lane.copy()
            for l in range(32): nxt[l]=lane[l]+(lane[l+off] if l+off<32 else lane[l]*0+0)  # out-of-range reads return own value in HW; kernel adds it - modelled below
            lane=nxt
        out[w0:w0+m]=lane[0]
    return out
def shfl_down_hw(lane,off):
    # __shfl_down_sync: lane l reads lane l+off if l+off<32 else its own value
    return np.array([lane[l+off] if l+off<32 else lane[l] for l in range(32)])
def reduce_warp(partial,fill):
    lane=np.full(32,fill,float);m=len(partial);lane[:m]=partial
    for off in (16,8,4,2,1): lane=lane+shfl_down_hw(lane,off)
    return lane[0]
def kernel_scores(q,K,head_dim,fill):
    # q [D], K [T,D] floats; returns per-key score as lane 0 of warp 0 sees it
    Wd=head_dim//16;sc=1/np.sqrt(head_dim);out=[]
    for k in K:
        part=(q*k).reshape(Wd,16).sum(1)
        out.append(reduce_warp(part[:32],fill)*sc)   # only the first warp's 32 lanes feed lane 0 of warp 0
    return np.array(out)
def run(head_dim,fill,T=24,rng=None):
    Wd=head_dim//16
    qw=rng.integers(0,2**32,(Wd,),dtype=np.uint64).astype(np.uint32);kw=rng.integers(0,2**32,(T,Wd),dtype=np.uint64).astype(np.uint32);vw=rng.integers(0,2**32,(T,Wd),dtype=np.uint64).astype(np.uint32)
    q=unpack(qw);K=unpack(kw);V=unpack(vw)
    s_ref=(K@q)/np.sqrt(head_dim);s=kernel_scores(q,K,head_dim,fill)
    def out(sc):
        e=np.exp(sc-sc.max());return (e[:,None]*V).sum(0)/e.sum()
    o_ref=out(s_ref);o=out(s)
    return {"max_abs_score_diff":float(np.abs(s-s_ref).max()),"max_abs_normalized_output_diff":float(np.abs(o-o_ref).max()),"fraction_of_2bit_output_symbols_changed":float(np.mean(np.clip(np.round(o+1.5),0,3)!=np.clip(np.round(o_ref+1.5),0,3)))}
rng=np.random.default_rng(37);res={}
res["head_dim_512_words32_one_full_warp"]=run(512,0.0,rng=rng)
res["head_dim_128_words8_inactive_lanes_read_as_0.0_(best case)"]=run(128,0.0,rng=rng)
res["head_dim_128_words8_inactive_lanes_hold_1.0_(arbitrary stale value)"]=run(128,1.0,rng=rng)
res["head_dim_64_words4_inactive_lanes_hold_1.0"]=run(64,1.0,rng=rng)
res["head_dim_1024_words64_two_warps_each_reducing_only_own_lanes"]=run(1024,0.0,rng=rng)
# 2-bit re-quantization of a softmax average (lines 95-102): how often are the extreme symbols 0 and 3 produced
def sym_hist(T,reps=200,hd=512):
    cnt=np.zeros(4);Wd=hd//16
    for _ in range(reps):
        qw=rng.integers(0,2**32,(Wd,),dtype=np.uint64).astype(np.uint32);kw=rng.integers(0,2**32,(T,Wd),dtype=np.uint64).astype(np.uint32);vw=rng.integers(0,2**32,(T,Wd),dtype=np.uint64).astype(np.uint32)
        q=unpack(qw);K=unpack(kw);V=unpack(vw);sc=(K@q)/np.sqrt(hd);e=np.exp(sc-sc.max());o=(e[:,None]*V).sum(0)/e.sum()
        sy=np.clip(np.round(o+1.5),0,3).astype(int);cnt+=np.bincount(sy,minlength=4)
    return (cnt/cnt.sum()).tolist()
res["output_symbol_distribution_T1_(symbols_0..3)"]=sym_hist(1)
res["output_symbol_distribution_T16"]=sym_hist(16)
res["output_symbol_distribution_T256"]=sym_hist(256)
# paper_491 arithmetic
Hq,S,d=32,32768,128
pos=S*(S+1)//2
flops_causal=Hq*pos*d*2*2   # QK^T and PV, 2 flops per multiply-add
res["paper_shape"]={"Hq":Hq,"S":S,"d":d,"batch_assumed":1}
res["causal_attention_flops_Hq32_S32768_d128_B1"]=flops_causal
res["paper_latency_s"]=0.84e-3;res["paper_tflops"]=14.8
res["flops_implied_by_paper_latency_x_tflops"]=14.8e12*0.84e-3
res["algorithmic_flops_over_flops_implied_by_paper"]=flops_causal/(14.8e12*0.84e-3)
res["flops_per_s_implied_by_algorithmic_flops_and_paper_latency_TFLOPS"]=flops_causal/0.84e-3/1e12
res["card_fp32_peak_TFLOPS_(TechPowerUp_16GB_page)"]=23.70
res["lower_bound_seconds_at_card_fp32_peak"]=flops_causal/23.70e12
res["lower_bound_over_paper_latency"]=flops_causal/23.70e12/0.84e-3
res["serial_iterations_in_longest_block"]=S
res["paper_latency_per_iteration_ns_if_longest_block_must_finish_inside_it"]=0.84e-3/S*1e9
res["clocks_per_iteration_at_2.572GHz"]=0.84e-3/S*2.572e9
print(json.dumps(res,indent=1));json.dump(res,open("exp37_gqa_logsumexp_port_and_bounds.result.json","w"),indent=1)
~~~~~~~~

<div class="pb"></div>

## Vol4 exp37 gqa logsumexp port and bounds result

~~~~~~~~text
{
 "head_dim_512_words32_one_full_warp": {
  "max_abs_score_diff": 1.1102230246251565e-16,
  "max_abs_normalized_output_diff": 1.1102230246251565e-16,
  "fraction_of_2bit_output_symbols_changed": 0.0
 },
 "head_dim_128_words8_inactive_lanes_read_as_0.0_(best case)": {
  "max_abs_score_diff": 2.220446049250313e-16,
  "max_abs_normalized_output_diff": 2.220446049250313e-16,
  "fraction_of_2bit_output_symbols_changed": 0.0
 },
 "head_dim_128_words8_inactive_lanes_hold_1.0_(arbitrary stale value)": {
  "max_abs_score_diff": 2.121320343559643,
  "max_abs_normalized_output_diff": 2.220446049250313e-16,
  "fraction_of_2bit_output_symbols_changed": 0.0
 },
 "head_dim_64_words4_inactive_lanes_hold_1.0": {
  "max_abs_score_diff": 3.5,
  "max_abs_normalized_output_diff": 0.0,
  "fraction_of_2bit_output_symbols_changed": 0.0
 },
 "head_dim_1024_words64_two_warps_each_reducing_only_own_lanes": {
  "max_abs_score_diff": 1.4375,
  "max_abs_normalized_output_diff": 0.349247106973539,
  "fraction_of_2bit_output_symbols_changed": 0.111328125
 },
 "output_symbol_distribution_T1_(symbols_0..3)": [
  0.2486328125,
  0.24884765625,
  0.25150390625,
  0.251015625
 ],
 "output_symbol_distribution_T16": [
  0.01255859375,
  0.485224609375,
  0.48935546875,
  0.012861328125
 ],
 "output_symbol_distribution_T256": [
  0.0,
  0.498837890625,
  0.501162109375,
  0.0
 ],
 "paper_shape": {
  "Hq": 32,
  "S": 32768,
  "d": 128,
  "batch_assumed": 1
 },
 "causal_attention_flops_Hq32_S32768_d128_B1": 8796361457664,
 "paper_latency_s": 0.00084,
 "paper_tflops": 14.8,
 "flops_implied_by_paper_latency_x_tflops": 12432000000.0,
 "algorithmic_flops_over_flops_implied_by_paper": 707.5580323088803,
 "flops_per_s_implied_by_algorithmic_flops_and_paper_latency_TFLOPS": 10471.858878171428,
 "card_fp32_peak_TFLOPS_(TechPowerUp_16GB_page)": 23.7,
 "lower_bound_seconds_at_card_fp32_peak": 0.37115449188455696,
 "lower_bound_over_paper_latency": 441.8505855768535,
 "serial_iterations_in_longest_block": 32768,
 "paper_latency_per_iteration_ns_if_longest_block_must_finish_inside_it": 25.634765625,
 "clocks_per_iteration_at_2.572GHz": 65.9326171875
}
~~~~~~~~

<div class="pb"></div>

## Vol4 exp38 neural jump ode port

~~~~~~~~text
# IVX-38: numpy port of fused_blackwell_bit_neural_jump_ode.cu (IMF d35ba310): RK4 order, event handling, float32 time loop, shared-memory W load, paper_568 arithmetic. CPU only.
import numpy as np, json
D=16
f32=np.float32
def drift(y,W): return W@np.tanh(y)-0.1*y
def rk4(y,W,h):
    k1=drift(y,W);k2=drift(y+0.5*h*k1,W);k3=drift(y+0.5*h*k2,W);k4=drift(y+h*k3,W);return y+(h/6)*(k1+2*k2+2*k3+k4)
def kernel(y0,W,events,t0,t1,dt,max_iters=100000,time_f32=True):
    """events: list of (time, intensity, vec); mirrors lines 65-133. returns (y, iterations, hung, applied)"""
    F=f32 if time_f32 else float
    y=y0.copy();t=F(t0);ev=0;n=len(events);it=0;applied=0
    while t<F(t1):
        it+=1
        if it>max_iters: return y,it,True,applied
        step=F(dt)
        if t+step>F(t1): step=F(t1)-t
        jump=False
        if ev<n:
            et,inten,vec=events[ev]
            if F(et)>=t and F(et)<t+step: jump=True;step=F(et)-t
        if step>F(1e-6):
            y=rk4(y,W,float(step));t=F(t+step)
        if jump: y=y+inten*vec;ev+=1;applied+=1
    return y,it,False,applied
rng=np.random.default_rng(38);res={}
W=rng.standard_normal((D,D))*0.3;y0=rng.standard_normal(D)
# 1) RK4 order, no events (float64 time to isolate the integrator)
def ref(y0,W,T,h):
    y=y0.copy();n=int(round(T/h))
    for _ in range(n): y=rk4(y,W,h)
    return y
T=1.0;yr=ref(y0,W,T,1/1024)
errs={}
for n in (10,20,40,80):
    y,_,_,_=kernel(y0,W,[],0.0,T,T/n,time_f32=False);errs[n]=float(np.abs(y-yr).max())
res["rk4_error_vs_fine_reference_by_steps"]=errs
res["rk4_observed_order_20_to_40"]=float(np.log2(errs[20]/errs[40]));res["rk4_observed_order_40_to_80"]=float(np.log2(errs[40]/errs[80]))
# 2) jump split: event at 0.37 in float64 time; reference splits exactly there
ev=[(0.37,0.8,rng.standard_normal(D))]
ya,_,_,ap=kernel(y0,W,ev,0.0,T,0.1,time_f32=False)
yb=ref(y0,W,0.37,0.37/370)+0.8*ev[0][2];yb=ref(yb,W,0.63,0.63/630)
res["jump_event_kernel_vs_fine_reference_max_abs_diff_dt0.1"]=float(np.abs(ya-yb).max());res["jump_applied_count"]=ap
# 3) event ordering: event earlier than t_start, then a later event
evs=[(-0.5,1.0,np.ones(D)),(0.4,1.0,np.ones(D))]
yc,_,_,ap=kernel(y0,W,evs,0.0,T,0.1,time_f32=False)
yn,_,_,_=kernel(y0,W,[],0.0,T,0.1,time_f32=False)
res["stale_first_event_(time<t_start)_jumps_applied_of_2"]=ap
res["stale_first_event_output_equals_no_event_output"]=bool(np.allclose(yc,yn))
# 4) float32 time accumulation: which (t_end, dt) hang? (step <= 1e-6 and no jump -> t never advances, line 87)
hang=[];ok=0
for t1 in (0.3,0.5,0.7,1.0,2.0,3.0,5.0,10.0,100.0):
    for dt in (0.1,0.05,0.02,0.01,0.005,0.001,0.003,0.007):
        _,it,h,_=kernel(y0,W,[],0.0,t1,dt,max_iters=int(t1/dt)+20)
        if h: hang.append((t1,dt))
        else: ok+=1
res["float32_time_loop_cases_tested"]=ok+len(hang);res["float32_time_loop_cases_that_do_not_terminate_within_expected_steps_plus_20"]=len(hang);res["non_terminating_cases_(t_end,dt)"]=hang
# the same grid in float64 time
h64=0
for t1 in (0.3,0.5,0.7,1.0,2.0,3.0,5.0,10.0,100.0):
    for dt in (0.1,0.05,0.02,0.01,0.005,0.001,0.003,0.007):
        _,it,h,_=kernel(y0,W,[],0.0,t1,dt,max_iters=int(t1/dt)+20,time_f32=False);h64+=h
res["float64_time_loop_non_terminating_cases_same_grid"]=h64
# paper's own configuration: t 0 -> 1, dt 0.01
_,it,h,_=kernel(y0,W,[],0.0,1.0,0.01,max_iters=1000);res["paper_config_t0_1_dt0.01_float32_time_hangs"]=h;res["paper_config_iterations"]=it
# 5) shared-memory W staging: only threadIdx.x<256 with blockDim=128 loads (lines 52-56)
Wflat=W.ravel().copy();loaded=Wflat.copy();loaded[128:]=0.0
Wz=loaded.reshape(D,D)
yg,_,_,_=kernel(y0,W,[],0.0,T,0.01,time_f32=False);yz,_,_,_=kernel(y0,Wz,[],0.0,T,0.01,time_f32=False)
res["half_loaded_W_(rows_8_15_zero)_vs_full_W_max_abs_output_diff"]=float(np.abs(yg-yz).max());res["output_rms_full_W"]=float(np.sqrt((yg**2).mean()))
Wr=loaded.copy();Wr[128:]=rng.standard_normal(128)*0.3;yr2,_,_,_=kernel(y0,Wr.reshape(D,D),[],0.0,T,0.01,time_f32=False)
res["half_loaded_W_(rows_8_15_unrelated_values)_vs_full_W_max_abs_output_diff"]=float(np.abs(yg-yr2).max())
# 6) paper_568 arithmetic
B=16384;us={"torchdiffeq":1840.0,"multi_kernel":215.4,"fused":8.82}
res["paper_throughput_recomputed_traj_per_s"]={k:B/(v*1e-6) for k,v in us.items()}
res["paper_throughput_as_printed"]={"torchdiffeq":8.9e3,"multi_kernel":7.6e4,"fused":1.86e6,"abstract_claim":">1.8e7"}
res["printed_over_recomputed"]={k:p/(B/(us[k]*1e-6)) for k,p in {"torchdiffeq":8.9e3,"multi_kernel":7.6e4,"fused":1.86e6}.items()}
res["speedups_recomputed"]={"vs_multi_kernel":215.4/8.82,"vs_torchdiffeq":1840/8.82}
macs_per_stage=256;stages=4;steps=100
macs_thread=macs_per_stage*stages*steps
res["fma_instructions_per_thread_per_trajectory_(256 x 4 x 100)"]=macs_thread
res["min_time_if_one_fma_issue_per_clock_per_thread_us_at_2.572GHz"]=macs_thread/2.572e9*1e6
res["paper_fused_time_us"]=8.82;res["ratio_bound_over_paper"]=macs_thread/2.572e9*1e6/8.82
flops=B*macs_thread*2
res["total_flops_MACs_only"]=flops;res["implied_TFLOPS_at_8.82us"]=flops/8.82e-6/1e12;res["card_fp32_peak_TFLOPS"]=23.70;res["peak_bound_us"]=flops/23.70e12*1e6
print(json.dumps(res,indent=1));json.dump(res,open("exp38_neural_jump_ode_port.result.json","w"),indent=1)
~~~~~~~~

<div class="pb"></div>

## Vol4 exp38 neural jump ode port result

~~~~~~~~text
{
 "rk4_error_vs_fine_reference_by_steps": {
  "10": 6.342494778266428e-07,
  "20": 3.938126891256388e-08,
  "40": 2.452861469492973e-09,
  "80": 1.5302870082223308e-10
 },
 "rk4_observed_order_20_to_40": 4.004971935309791,
 "rk4_observed_order_40_to_80": 4.002591593370664,
 "jump_event_kernel_vs_fine_reference_max_abs_diff_dt0.1": 9.608377378178545e-07,
 "jump_applied_count": 1,
 "stale_first_event_(time<t_start)_jumps_applied_of_2": 0,
 "stale_first_event_output_equals_no_event_output": true,
 "float32_time_loop_cases_tested": 72,
 "float32_time_loop_cases_that_do_not_terminate_within_expected_steps_plus_20": 15,
 "non_terminating_cases_(t_end,dt)": [
  [
   0.3,
   0.02
  ],
  [
   0.3,
   0.01
  ],
  [
   0.3,
   0.005
  ],
  [
   0.3,
   0.001
  ],
  [
   0.5,
   0.01
  ],
  [
   0.5,
   0.005
  ],
  [
   0.7,
   0.02
  ],
  [
   0.7,
   0.01
  ],
  [
   0.7,
   0.005
  ],
  [
   1.0,
   0.02
  ],
  [
   1.0,
   0.01
  ],
  [
   1.0,
   0.005
  ],
  [
   2.0,
   0.05
  ],
  [
   3.0,
   0.1
  ],
  [
   100.0,
   0.001
  ]
 ],
 "float64_time_loop_non_terminating_cases_same_grid": 21,
 "paper_config_t0_1_dt0.01_float32_time_hangs": true,
 "paper_config_iterations": 1001,
 "half_loaded_W_(rows_8_15_zero)_vs_full_W_max_abs_output_diff": 1.1694381595956789,
 "output_rms_full_W": 1.008994756223339,
 "half_loaded_W_(rows_8_15_unrelated_values)_vs_full_W_max_abs_output_diff": 1.4734471891476366,
 "paper_throughput_recomputed_traj_per_s": {
  "torchdiffeq": 8904347.826086957,
  "multi_kernel": 76063138.3472609,
  "fused": 1857596371.882086
 },
 "paper_throughput_as_printed": {
  "torchdiffeq": 8900.0,
  "multi_kernel": 76000.0,
  "fused": 1860000.0,
  "abstract_claim": ">1.8e7"
 },
 "printed_over_recomputed": {
  "torchdiffeq": 0.0009995117187499999,
  "multi_kernel": 0.000999169921875,
  "fused": 0.0010012939453125
 },
 "speedups_recomputed": {
  "vs_multi_kernel": 24.421768707482993,
  "vs_torchdiffeq": 208.61678004535148
 },
 "fma_instructions_per_thread_per_trajectory_(256 x 4 x 100)": 102400,
 "min_time_if_one_fma_issue_per_clock_per_thread_us_at_2.572GHz": 39.813374805598755,
 "paper_fused_time_us": 8.82,
 "ratio_bound_over_paper": 4.513988073197138,
 "total_flops_MACs_only": 3355443200,
 "implied_TFLOPS_at_8.82us": 380.43573696145125,
 "card_fp32_peak_TFLOPS": 23.7,
 "peak_bound_us": 141.57988185654008
}
~~~~~~~~

<div class="pb"></div>

## Vol4 exp39 glru port

~~~~~~~~text
# IVX-39: numpy port of fused_blackwell_bit_glru.cu (IMF d35ba310): sigmoid polynomial degree and range, stationary variance vs the paper's "unit-variance" claim, negative lambda, output level use, lane-utilisation bound on paper_516 TFLOPS, 32-bit offset limit. CPU only.
import numpy as np, json
res={}
def sig(z):
    z=np.clip(z,-6,6);return 0.5+0.197*z-0.004*z**3
levels=np.array([0,1,2,3])-1.5
res["gate_values_reachable"]=levels.tolist()
res["sigmoid_poly_at_reachable_gates"]=sig(levels).tolist()
res["true_sigmoid_at_reachable_gates"]=(1/(1+np.exp(-levels))).tolist()
res["polynomial_degree_in_source"]=3
# stationary variance of h vs variance of u, port with random 2-bit inputs
rng=np.random.default_rng(39)
T=200000;D=128
def run(lam,T=20000,D=128,seed=0):
    r=np.random.default_rng(seed)
    x=r.integers(0,4,(T,D))-1.5;g=r.integers(0,4,(T,D))-1.5
    u=x*sig(g);h=np.zeros(D);H=np.empty((T,D))
    for t in range(T):
        h=lam*h+(1-np.abs(lam))*u[t];H[t]=h
    q=np.clip(np.round(H+1.5),0,3).astype(int)
    return u,H,q
out={}
for lam in (0.5,0.9,0.99,-0.9):
    lamv=np.full(128,lam);u,H,q=run(lamv)
    Hs=H[2000:]
    th=(1-abs(lam))**2/(1-lam**2)*u.var()
    out[str(lam)]={"var_u":float(u.var()),"var_h_measured":float(Hs.var()),"var_h_theory_(1-|l|)^2/(1-l^2)*var_u":float(th),"ratio_h_over_u":float(Hs.var()/u.var()),
      "output_level_fractions":[float((q[2000:]==k).mean()) for k in range(4)],"h_min":float(Hs.min()),"h_max":float(Hs.max())}
res["by_lambda"]=out
# lag-1 autocorrelation sign for negative lambda
u,H,q=run(np.full(128,-0.9));res["lambda_-0.9_lag1_autocorr_of_h"]=float(np.corrcoef(H[2000:-1,0],H[2001:,0])[0,1])
# variance-preserving alternative: scale sqrt(1-l^2)
res["variance_preserving_scale_sqrt(1-l^2)_vs_(1-|l|)_at_lam_0.9"]=[float(np.sqrt(1-0.81)),0.1]
# lane-utilisation bound on paper_516
peak=23.70;lanes=8/32
res["block_threads"]=8;res["max_lane_fraction_of_a_warp"]=lanes
res["fp32_peak_TFLOPS_card"]=peak;res["bound_TFLOPS_if_every_warp_is_one_8_thread_block"]=peak*lanes
res["paper_TFLOPS"]=15.24;res["paper_over_bound"]=15.24/(peak*lanes)
# paper arithmetic: flops per step implied
res["implied_flops_per_step_at_0.11us_and_15.24TFLOPS"]=15.24e12*0.11e-6
# 32-bit offset
words=8
res["batch_at_which_b*(seq*8)_exceeds_2^31_for_seq_65536"]=int(np.ceil(2**31/(65536*words)))
res["seq_at_which_t*8_alone_exceeds_2^31"]=int(np.ceil(2**31/words))
# per-thread loads of lambda per step
res["lambda_loads_per_thread_per_step_in_source"]=16
res["distinct_gate_factor_values"]=4
print(json.dumps(res,indent=1));json.dump(res,open("exp39_glru_port.result.json","w"),indent=1)
~~~~~~~~

<div class="pb"></div>

## Vol4 exp39 glru port result

~~~~~~~~text
{
 "gate_values_reachable": [
  -1.5,
  -0.5,
  0.5,
  1.5
 ],
 "sigmoid_poly_at_reachable_gates": [
  0.21800000000000003,
  0.40199999999999997,
  0.5980000000000001,
  0.782
 ],
 "true_sigmoid_at_reachable_gates": [
  0.18242552380635635,
  0.3775406687981454,
  0.6224593312018546,
  0.8175744761936437
 ],
 "polynomial_degree_in_source": 3,
 "by_lambda": {
  "0.5": {
   "var_u": 0.3683161296758188,
   "var_h_measured": 0.12267588586442886,
   "var_h_theory_(1-|l|)^2/(1-l^2)*var_u": 0.12277204322527292,
   "ratio_h_over_u": 0.33307226043128935,
   "output_level_fractions": [
    0.0003841145833333333,
    0.49913671875,
    0.5000481770833334,
    0.00043098958333333335
   ],
   "h_min": -1.1348864209501817,
   "h_max": 1.1434100386138653
  },
  "0.9": {
   "var_u": 0.3683161296758188,
   "var_h_measured": 0.019339928680093717,
   "var_h_theory_(1-|l|)^2/(1-l^2)*var_u": 0.01938505945662204,
   "ratio_h_over_u": 0.05250904622916233,
   "output_level_fractions": [
    0.0,
    0.499109375,
    0.500890625,
    0.0
   ],
   "h_min": -0.6298171623231253,
   "h_max": 0.6335055469160626
  },
  "0.99": {
   "var_u": 0.3683161296758188,
   "var_h_measured": 0.0018580732361366398,
   "var_h_theory_(1-|l|)^2/(1-l^2)*var_u": 0.0018508348224915523,
   "ratio_h_over_u": 0.0050447783478069835,
   "output_level_fractions": [
    0.0,
    0.49469878472222223,
    0.5053012152777778,
    0.0
   ],
   "h_min": -0.2017589936299237,
   "h_max": 0.19857819302705282
  },
  "-0.9": {
   "var_u": 0.3683161296758188,
   "var_h_measured": 0.019443776007275166,
   "var_h_theory_(1-|l|)^2/(1-l^2)*var_u": 0.01938505945662204,
   "ratio_h_over_u": 0.05279099784304591,
   "output_level_fractions": [
    0.0,
    0.49952821180555557,
    0.5004717881944445,
    0.0
   ],
   "h_min": -0.6536281960488062,
   "h_max": 0.6592535511653401
  }
 },
 "lambda_-0.9_lag1_autocorr_of_h": -0.9049977887920851,
 "variance_preserving_scale_sqrt(1-l^2)_vs_(1-|l|)_at_lam_0.9": [
  0.4358898943540673,
  0.1
 ],
 "block_threads": 8,
 "max_lane_fraction_of_a_warp": 0.25,
 "fp32_peak_TFLOPS_card": 23.7,
 "bound_TFLOPS_if_every_warp_is_one_8_thread_block": 5.925,
 "paper_TFLOPS": 15.24,
 "paper_over_bound": 2.572151898734177,
 "implied_flops_per_step_at_0.11us_and_15.24TFLOPS": 1676400.0,
 "batch_at_which_b*(seq*8)_exceeds_2^31_for_seq_65536": 4096,
 "seq_at_which_t*8_alone_exceeds_2^31": 268435456,
 "lambda_loads_per_thread_per_step_in_source": 16,
 "distinct_gate_factor_values": 4
}
~~~~~~~~

<div class="pb"></div>

## Vol4 exp40 cross entropy port

~~~~~~~~text
# IVX-40: numpy port of fused_blackwell_bit_cross_entropy.cu (IMF d35ba310): per-thread dot product indexing, uninitialised local_h for tid>=8, warp-0-only reduction, and arithmetic on paper_512's figures. CPU only.
import numpy as np, json
HD=128;HW=8;BLK=128
rng=np.random.default_rng(40)
def unpack(w): return np.array([((int(w)>>(2*b))&3)-1.5 for b in range(16)])
def make(V,ntok):
    hid=rng.integers(0,2**32,(ntok,HW),dtype=np.uint64);voc=rng.integers(0,2**32,(V,HW),dtype=np.uint64)
    tgt=rng.integers(0,V,ntok);return hid,voc,tgt
def coords(row): return np.concatenate([unpack(w) for w in row])
def correct(hid,voc,tgt,t):
    h=coords(hid[t]);Vf=np.stack([coords(r) for r in voc]);z=Vf@h
    m=z.max();return m+np.log(np.exp(z-m).sum())-z[tgt[t]],z
def kernel(hid,voc,tgt,t,uninit="zeros"):
    V=len(voc);Vf=np.stack([unpack_row(r) for r in voc])   # [V,8,16]
    loc=np.zeros((BLK,16))
    for tid in range(BLK):
        if tid<HW: loc[tid]=unpack(hid[t][tid])
        else: loc[tid]=0.0 if uninit=="zeros" else rng.uniform(-1.5,1.5,16)
    mx=np.full(BLK,-1e20);sm=np.zeros(BLK);tl=np.zeros(BLK)
    for tid in range(BLK):
        for v in range(tid,V,BLK):
            dot=0.0
            for hw in range(HW): dot+=float(loc[tid]@Vf[v,hw])   # local_h[b] * v_coord of word hw, bit b
            if v==tgt[t]: tl[tid]=dot
            nm=max(mx[tid],dot);sm[tid]=sm[tid]*np.exp(mx[tid]-nm)+np.exp(dot-nm);mx[tid]=nm
    # warp-0 shuffle-down tree, lane 0 result (lanes 0..31 only)
    M=mx[:32].copy();S=sm[:32].copy();T=tl[:32].copy()
    for off in (16,8,4,2,1):
        for l in range(32):
            om=M[l+off] if l+off<32 else M[l];os_=S[l+off] if l+off<32 else S[l]
            c=max(M[l],om);S[l]=S[l]*np.exp(M[l]-c)+os_*np.exp(om-c);M[l]=c
            T[l]=T[l]+(T[l+off] if l+off<32 else T[l])
    # lane l reads lane l+off, which a later iteration of the l loop updates, so this matches simultaneous shuffle semantics for lane 0
    return M[0]+np.log(max(S[0],1e-8))-T[0],tid_of_target(tgt[t])
def tid_of_target(v): return v%BLK
def unpack_row(r): return np.stack([unpack(w) for w in r])
res={}
V=1024;N=40
hid,voc,tgt=make(V,N)
rows=[]
for t in range(N):
    c,z=correct(hid,voc,tgt,t)
    kz,tt=kernel(hid,voc,tgt,t,"zeros");kr,_=kernel(hid,voc,tgt,t,"random")
    rows.append((c,kz,kr,tt<32))
a=np.array(rows,dtype=float)
res["tokens"]=N;res["vocab"]=V
res["mean_abs_err_kernel_vs_correct_uninit_zero"]=float(np.abs(a[:,1]-a[:,0]).mean())
res["mean_abs_err_kernel_vs_correct_uninit_random"]=float(np.abs(a[:,2]-a[:,0]).mean())
res["correct_loss_mean"]=float(a[:,0].mean());res["kernel_loss_mean_zero"]=float(a[:,1].mean())
res["fraction_targets_whose_logit_is_held_by_a_warp0_thread"]=float(a[:,3].mean())
res["theory_fraction_32_of_128"]=0.25
# single effects: dot using only own word vs correct dot
h=coords(hid[0]);Vf=np.stack([coords(r) for r in voc]);zc=Vf@h
Vw=np.stack([unpack_row(r) for r in voc]);zk=np.array([sum(unpack(hid[0][0])@Vw[v,hw] for hw in range(HW)) for v in range(V)])
res["thread0_dot_vs_correct_dot_corr"]=float(np.corrcoef(zc,zk)[0,1])
# bit-width: 8 words x 16 coords; correct dot uses word i against word i
# paper_512 arithmetic
B=1024;Vp=32768;d=4096
res["paper_logit_bytes_fp32_B_x_V"]=B*Vp*4;res["paper_claim_GB"]=12.8
res["paper_claim_over_fp32_logits_B_x_V"]=12.8e9/(B*Vp*4)
res["tokens_needed_for_12.8GB_at_fp32_V32768"]=12.8e9/(Vp*4)
fl=2*B*Vp*d;res["paper_flops_at_d4096"]=fl;res["implied_TFLOPS_at_0.48ms"]=fl/0.48e-3/1e12;res["peak_time_ms_at_23.7TFLOPS"]=fl/23.7e12*1e3
fl2=2*B*Vp*128;res["flops_at_kernel_HEAD_DIM128"]=fl2;res["peak_time_ms_d128"]=fl2/23.7e12*1e3
coords_=B*Vp*128;res["coordinate_ops_d128"]=coords_
for k in (3,4):
    res[f"min_time_ms_if_{k}_instr_per_coordinate_at_4608_lanes_2.572GHz"]=coords_*k/(4608*2.572e9)*1e3
print(json.dumps(res,indent=1));json.dump(res,open("exp40_cross_entropy_port.result.json","w"),indent=1)
~~~~~~~~

<div class="pb"></div>

## Vol4 exp40 cross entropy port result

~~~~~~~~text
{
 "tokens": 40,
 "vocab": 1024,
 "mean_abs_err_kernel_vs_correct_uninit_zero": 17.947263188389076,
 "mean_abs_err_kernel_vs_correct_uninit_random": 17.7150051923266,
 "correct_loss_mean": 48.98402852501411,
 "kernel_loss_mean_zero": 34.64588950749036,
 "fraction_targets_whose_logit_is_held_by_a_warp0_thread": 0.3,
 "theory_fraction_32_of_128": 0.25,
 "thread0_dot_vs_correct_dot_corr": 0.05892530897243161,
 "paper_logit_bytes_fp32_B_x_V": 134217728,
 "paper_claim_GB": 12.8,
 "paper_claim_over_fp32_logits_B_x_V": 95.367431640625,
 "tokens_needed_for_12.8GB_at_fp32_V32768": 97656.25,
 "paper_flops_at_d4096": 274877906944,
 "implied_TFLOPS_at_0.48ms": 572.6623061333333,
 "peak_time_ms_at_23.7TFLOPS": 11.598223921687763,
 "flops_at_kernel_HEAD_DIM128": 8589934592,
 "peak_time_ms_d128": 0.3624444975527426,
 "coordinate_ops_d128": 4294967296,
 "min_time_ms_if_3_instr_per_coordinate_at_4608_lanes_2.572GHz": 1.08717055469155,
 "min_time_ms_if_4_instr_per_coordinate_at_4608_lanes_2.572GHz": 1.4495607395887333
}
~~~~~~~~

<div class="pb"></div>

## Vol4 exp41 hyperspherical vq port

~~~~~~~~text
# IVX-41: numpy port of fused_blackwell_bit_hyperspherical_vq.cu (IMF d35ba310): argmax of x_hat.c_k with and without codeword normalisation, degenerate inputs, and issue/traffic arithmetic on paper_533's throughput. CPU only; float32.
import numpy as np, json
f=np.float32
rng=np.random.default_rng(41);D=128;K=256;B=4000
def kern(X,C):
    n=np.sqrt((X.astype(f)**2).sum(1,dtype=f)+f(1e-8));Xh=X/ (n[:,None]) if False else X*(f(1)/np.sqrt((X**2).sum(1,dtype=f)+f(1e-8)))[:,None]
    S=(Xh.astype(f)@C.T.astype(f));return S.argmax(1)  # first maximum, as the strict > test keeps the earliest
def true_cos(X,C):
    Xn=X/np.linalg.norm(X,axis=1,keepdims=True);Cn=C/np.linalg.norm(C,axis=1,keepdims=True);return (Xn@Cn.T).argmax(1)
res={}
X=rng.standard_normal((B,D)).astype(f)
base=rng.standard_normal((K,D)).astype(f)
unit=(base/np.linalg.norm(base,axis=1,keepdims=True)).astype(f)
res["agreement_with_cosine_unit_norm_codebook"]=float((kern(X,unit)==true_cos(X,unit)).mean())
for s in (0.05,0.1,0.3,0.5):
    sc=np.exp(rng.standard_normal(K)*s).astype(f);C=(unit*sc[:,None]).astype(f)
    res[f"agreement_with_cosine_lognormal_norm_sigma_{s}"]=float((kern(X,C)==true_cos(X,C)).mean())
# raw gaussian codebook (norms ~ sqrt(128)=11.3, spread ~ 1/sqrt(2*128)=6%)
C=base;res["agreement_raw_gaussian_codebook"]=float((kern(X,C)==true_cos(X,C)).mean())
res["raw_gaussian_codebook_norm_min_max"]=[float(np.linalg.norm(C,axis=1).min()),float(np.linalg.norm(C,axis=1).max())]
# a codebook after plain k-means style averaging has shorter norms for broad clusters: illustrate with mean of m unit vectors
for m in (1,2,4,8):
    C=np.stack([unit[rng.integers(0,K,m)].mean(0) for _ in range(K)]).astype(f)
    nn=np.linalg.norm(C,axis=1);res[f"mean_of_{m}_unit_vectors_codebook_norm_mean"]=float(nn.mean());res[f"agreement_mean_of_{m}_codebook"]=float((kern(X,C)==true_cos(X,C)).mean())
# degenerate inputs
z=np.zeros((1,D),f);res["zero_input_index"]=int(kern(z,unit)[0])
big=(rng.standard_normal((1,D))*1e20).astype(f)
with np.errstate(over="ignore"):
    sq=(big**2).sum(1,dtype=f);res["input_scale_1e20_sumsq_is_inf"]=bool(np.isinf(sq[0]))
    res["input_scale_1e20_index_vs_cos"]=[int(kern(big,unit)[0]),int(true_cos(big.astype(np.float64),unit)[0])]
# arithmetic on the paper figures
tps=[1.52e7,1.538e7,1.54e7];res["paper_throughput_variants_tokens_per_s"]=tps;res["0.065us_implies_tokens_per_s"]=1/0.065e-6
res["spread_of_variants_pct"]=(max(tps)-min(tps))/min(tps)*100
fma=K*D;res["fma_per_vector"]=fma
sh=K*6+6;res["shuffles_per_vector_(5 reduce + 1 broadcast per codeword, +6 for norm)"]=sh
SM=36;clk=2.572e9
res["shuffle_bound_vectors_per_s_if_1_warp_shuffle_per_clk_per_SM_(assumption)"]=SM*clk/sh
res["claimed_over_shuffle_bound"]=1.54e7/(SM*clk/sh)
res["codebook_bytes_read_per_vector"]=K*D*4
res["L1_like_traffic_TB_per_s_at_1.54e7_vectors_per_s"]=1.54e7*K*D*4/1e12
res["assumed_L1_bandwidth_TB_per_s_128B_clk_SM"]=128*SM*clk/1e12
print(json.dumps(res,indent=1));json.dump(res,open("exp41_hyperspherical_vq_port.result.json","w"),indent=1)
~~~~~~~~

<div class="pb"></div>

## Vol4 exp41 hyperspherical vq port result

~~~~~~~~text
{
 "agreement_with_cosine_unit_norm_codebook": 1.0,
 "agreement_with_cosine_lognormal_norm_sigma_0.05": 0.809,
 "agreement_with_cosine_lognormal_norm_sigma_0.1": 0.67175,
 "agreement_with_cosine_lognormal_norm_sigma_0.3": 0.304,
 "agreement_with_cosine_lognormal_norm_sigma_0.5": 0.166,
 "agreement_raw_gaussian_codebook": 0.76725,
 "raw_gaussian_codebook_norm_min_max": [
  9.26355266571045,
  13.119819641113281
 ],
 "mean_of_1_unit_vectors_codebook_norm_mean": 1.0,
 "agreement_mean_of_1_codebook": 1.0,
 "mean_of_2_unit_vectors_codebook_norm_mean": 0.7030426263809204,
 "agreement_mean_of_2_codebook": 0.81,
 "mean_of_4_unit_vectors_codebook_norm_mean": 0.5034641027450562,
 "agreement_mean_of_4_codebook": 0.74525,
 "mean_of_8_unit_vectors_codebook_norm_mean": 0.35862821340560913,
 "agreement_mean_of_8_codebook": 0.707,
 "zero_input_index": 0,
 "input_scale_1e20_sumsq_is_inf": true,
 "input_scale_1e20_index_vs_cos": [
  0,
  40
 ],
 "paper_throughput_variants_tokens_per_s": [
  15200000.0,
  15380000.0,
  15400000.0
 ],
 "0.065us_implies_tokens_per_s": 15384615.384615384,
 "spread_of_variants_pct": 1.3157894736842104,
 "fma_per_vector": 32768,
 "shuffles_per_vector_(5 reduce + 1 broadcast per codeword, +6 for norm)": 1542,
 "shuffle_bound_vectors_per_s_if_1_warp_shuffle_per_clk_per_SM_(assumption)": 60046692.60700389,
 "claimed_over_shuffle_bound": 0.2564670813893209,
 "codebook_bytes_read_per_vector": 131072,
 "L1_like_traffic_TB_per_s_at_1.54e7_vectors_per_s": 2.0185088,
 "assumed_L1_bandwidth_TB_per_s_128B_clk_SM": 11.851776
}
~~~~~~~~

<div class="pb"></div>

## Vol4 exp42 kv cache port

~~~~~~~~text
# IVX-42: numpy port of fused_blackwell_bit_kv_cache.cu (IMF d35ba310): 1-bit sign quantise / dequantise, reconstruction error with the paper's per-vector scale and with one global scale, attention-output fidelity on synthetic Gaussians, and arithmetic on paper_456's table. CPU only.
import numpy as np, json
rng=np.random.default_rng(42);res={}
def quant(x):  # line 31: val>=0 -> bit set
    return x>=0
def dequant(bits,s): return np.where(bits,s,-s)
# edge cases
res["minus_zero_bit"]=bool(quant(np.array([-0.0]))[0]);res["nan_bit"]=bool(quant(np.array([np.nan]))[0])
# 1) reconstruction, gaussian vectors D=128
X=rng.standard_normal((20000,128))
s_vec=np.abs(X).mean(1,keepdims=True)
R=dequant(quant(X),s_vec)
res["gauss_relative_mse_per_vector_scale"]=float(((X-R)**2).sum()/ (X**2).sum())
res["gauss_cosine_per_vector_scale"]=float((X*R).sum()/np.sqrt((X**2).sum()*(R**2).sum()))
res["theory_rel_mse_1-2/pi"]=1-2/np.pi;res["theory_cosine_sqrt(2/pi)"]=float(np.sqrt(2/np.pi))
for g in (0.5,1.0,2.0):
    Rg=dequant(quant(X),g);res[f"gauss_relative_mse_global_scale_{g}_(sigma=1)"]=float(((X-Rg)**2).sum()/(X**2).sum())
# heavy tail (student t, df=3), per-vector scale
T=rng.standard_t(3,(20000,128));sT=np.abs(T).mean(1,keepdims=True);RT=dequant(quant(T),sT)
res["student_t3_relative_mse_per_vector_scale"]=float(((T-RT)**2).sum()/(T**2).sum())
# 2) attention fidelity, N=1024 keys, D=128, queries 256, per-vector scale for K and V
N=1024;Q=rng.standard_normal((256,128));K=rng.standard_normal((N,128));V=rng.standard_normal((N,128))
def attn(Q,K,V):
    S=Q@K.T/np.sqrt(128);S-=S.max(1,keepdims=True);P=np.exp(S);P/=P.sum(1,keepdims=True);return P@V,P
O,P=attn(Q,K,V)
def qd(A): s=np.abs(A).mean(1,keepdims=True);return dequant(quant(A),s)
Ok,Pk=attn(Q,qd(K),V);Ov,_=attn(Q,K,qd(V));Ob,Pb=attn(Q,qd(K),qd(V))
rel=lambda A,B:float(np.linalg.norm(A-B)/np.linalg.norm(A))
res["attn_rel_err_keys_quantised_only"]=rel(O,Ok);res["attn_rel_err_values_quantised_only"]=rel(O,Ov);res["attn_rel_err_both"]=rel(O,Ob)
res["attn_top1_key_agreement_keys_quantised"]=float((P.argmax(1)==Pk.argmax(1)).mean())
res["attn_note"]="random Gaussian q,k,v: attention is nearly flat, which makes this a weak test; not a statement about a trained model"
# 3) paper_456 arithmetic
N_=131072;D=128;L=32
per_head=2*N_*D*2*L
res["fp16_kv_bytes_per_kv_head_at_N131072_D128_L32"]=per_head
res["heads_implied_by_16.38GB"]=16.38e9/per_head;res["bytes_at_8_heads_GB"]=8*per_head/1e9
res["table_ratios_(fp8,int4,1bit)_over_fp16"]=[8.19/16.38,4.10/16.38,1.02/16.38]
res["packed_bytes_per_128d_vector"]=16;res["fp16_bytes_per_128d_vector"]=256
res["compression_if_one_fp16_scale_per_vector_stored"]=256/(16+2)
res["dequant_bw_claims_GB_s"]={"fp8":840,"int4":1240,"1bit":2410};res["card_memory_bandwidth_GB_s"]=448
res["claims_over_card_bandwidth"]={k:v/448 for k,v in {"fp8":840,"int4":1240,"1bit":2410}.items()}
res["fp16_output_bytes_per_packed_byte_(line_61)"]=16
res["if_2410_counts_packed_bytes_read_output_write_GB_s"]=2410*16
res["tokens_at_which_token_idx*head_dim_overflows_int32_(D=128)"]=2**31//128
print(json.dumps(res,indent=1));json.dump(res,open("exp42_kv_cache_port.result.json","w"),indent=1)
~~~~~~~~

<div class="pb"></div>

## Vol4 exp42 kv cache port result

~~~~~~~~text
{
 "minus_zero_bit": true,
 "nan_bit": false,
 "gauss_relative_mse_per_vector_scale": 0.3606788400712548,
 "gauss_cosine_per_vector_scale": 0.7995756123899385,
 "theory_rel_mse_1-2/pi": 0.3633802276324186,
 "theory_cosine_sqrt(2/pi)": 0.7978845608028654,
 "gauss_relative_mse_global_scale_0.5_(sigma=1)": 0.45214601172827545,
 "gauss_relative_mse_global_scale_1.0_(sigma=1)": 0.40436118234965707,
 "gauss_relative_mse_global_scale_2.0_(sigma=1)": 1.808999000271741,
 "student_t3_relative_mse_per_vector_scale": 0.5980735938886567,
 "attn_rel_err_keys_quantised_only": 0.5534303216244066,
 "attn_rel_err_values_quantised_only": 0.60803591700733,
 "attn_rel_err_both": 0.7563058664511079,
 "attn_top1_key_agreement_keys_quantised": 0.23828125,
 "attn_note": "random Gaussian q,k,v: attention is nearly flat, which makes this a weak test; not a statement about a trained model",
 "fp16_kv_bytes_per_kv_head_at_N131072_D128_L32": 2147483648,
 "heads_implied_by_16.38GB": 7.627531886100769,
 "bytes_at_8_heads_GB": 17.179869184,
 "table_ratios_(fp8,int4,1bit)_over_fp16": [
  0.5,
  0.2503052503052503,
  0.06227106227106228
 ],
 "packed_bytes_per_128d_vector": 16,
 "fp16_bytes_per_128d_vector": 256,
 "compression_if_one_fp16_scale_per_vector_stored": 14.222222222222221,
 "dequant_bw_claims_GB_s": {
  "fp8": 840,
  "int4": 1240,
  "1bit": 2410
 },
 "card_memory_bandwidth_GB_s": 448,
 "claims_over_card_bandwidth": {
  "fp8": 1.875,
  "int4": 2.767857142857143,
  "1bit": 5.379464285714286
 },
 "fp16_output_bytes_per_packed_byte_(line_61)": 16,
 "if_2410_counts_packed_bytes_read_output_write_GB_s": 38560,
 "tokens_at_which_token_idx*head_dim_overflows_int32_(D=128)": 16777216
}
~~~~~~~~

<div class="pb"></div>

## Vol4 exp43 rmsnorm port

~~~~~~~~text
# IVX-43: ports of fused_blackwell_bit_rmsnorm.cu and fused_blackwell_bit_residual_rmsnorm.cu (IMF d35ba310); tolerance of tests/test_fused_blackwell_kernels.py::test_rmsnorm_residual_correctness; bandwidth arithmetic on forensic_csrc_so_kernels.json; paper_402 arithmetic. CPU only.
import numpy as np, json
rng=np.random.default_rng(43);res={}
f32=np.float32
def rms_kernel(X,R,G,eps,bd=512):
    x=X.astype(f32);r=R.astype(f32);val=x+r;n=X.shape[1]
    # per-thread partial sums (stride bd), then tree reduction as in lines 35-52
    out=np.empty_like(val)
    for i in range(X.shape[0]):
        part=np.zeros(bd,f32)
        for t in range(bd): part[t]=(val[i,t::bd]*val[i,t::bd]).sum(dtype=f32)
        s=bd//2
        while s>0:
            part[:s]+=part[s:2*s];s//=2
        rr=f32(1)/np.sqrt(part[0]/f32(n)+f32(eps))
        out[i]=val[i]*rr*G
    return out,val
def ref(X,R,G,eps):
    v=X.astype(np.float64)+R;return v*(1/np.sqrt((v**2).mean(1,keepdims=True)+eps))*G,v
for (nr,hd) in ((32,128),(64,4096)):
    X=rng.standard_normal((nr,hd)).astype(f32);R=rng.standard_normal((nr,hd)).astype(f32);G=rng.standard_normal(hd).astype(f32)
    o,v=rms_kernel(X,R,G,1e-6);ro,rv=ref(X,R,G,1e-6)
    res[f"port_vs_float64_max_abs_diff_{nr}x{hd}"]=float(np.abs(o-ro).max());res[f"port_residual_max_abs_diff_{nr}x{hd}"]=float(np.abs(v-rv).max())
# test tolerance, 32x128
nr,hd=32,128;X=rng.standard_normal((nr,hd));R=rng.standard_normal((nr,hd));G=rng.standard_normal(hd);ro,rv=ref(X,R,G,1e-6)
N=nr*hd
res["test_out_threshold_on_frobenius_error"]=1e-4*N;res["test_res_threshold_on_frobenius_error"]=1e-5*N
res["allowed_rms_error_per_element_out"]=1e-4*N/np.sqrt(N);res["allowed_rms_error_per_element_residual"]=1e-5*N/np.sqrt(N)
res["paper_652_elementwise_bounds_out_res"]=[1e-4,1e-5]
# a deliberately wrong kernel that the test accepts: scale rrms by (1+d)
for d in (1e-3,3e-3,5e-3,1e-2):
    bad=ro*(1+d);res[f"test_diff_out_if_output_scaled_by_1+{d}"]=float(np.linalg.norm(bad-ro)/N);res[f"passes_test_{d}"]=bool(np.linalg.norm(bad-ro)/N<1e-4)
    res[f"max_abs_elem_error_{d}"]=float(np.abs(bad-ro).max())
# bandwidth arithmetic from the repository's forensic result
us=736.55;Rr=4096;H=4096;b4=Rr*H*4*4
res["bytes_counted_by_suite_(4 arrays)"]=b4;res["GBps_recomputed"]=b4/us/1e3;res["GBps_repo_reported"]=364.45
res["fraction_of_448GBps"]=b4/us/1e3/448
res["min_time_us_4_arrays_at_448"]=b4/448e9*1e6
b5=Rr*H*4*5;res["GBps_if_5_arrays_moved_at_736.55us"]=b5/us/1e3;res["min_time_us_5_arrays_at_448"]=b5/448e9*1e6
res["suite_ref_gbps_uses_same_byte_count"]=True;res["ref_us"]=1746.19;res["speedup_recomputed"]=1746.19/736.55
# bit variant (residual_rmsnorm.cu)
def popc(w): return bin(int(w)).count("1")
def bit_kernel(inw,resw,gamma,wpr,eps=1e-6):
    lanes=32;val=np.zeros(lanes);out=np.full(wpr,np.nan)
    for l in range(min(lanes,wpr)): val[l]=(popc(inw[l])-16)+(popc(resw[l])-16)
    ss=(val**2).sum();rms=1/np.sqrt(ss/wpr+eps)
    for l in range(min(lanes,wpr)): out[l]=val[l]*rms*gamma[l]
    return out
for wpr in (32,128,4096):
    inw=rng.integers(0,2**32,wpr,dtype=np.uint64);resw=rng.integers(0,2**32,wpr,dtype=np.uint64);g=np.ones(wpr)
    o=bit_kernel(inw,resw,g,wpr);res[f"bit_variant_words_per_row_{wpr}_outputs_written"]=int((~np.isnan(o)).sum())
vals=[(popc(a)-16)+(popc(b)-16) for a,b in zip(rng.integers(0,2**32,20000,dtype=np.uint64),rng.integers(0,2**32,20000,dtype=np.uint64))]
res["bit_variant_value_range_observed"]=[int(min(vals)),int(max(vals))];res["bit_variant_possible_levels"]=65
res["bit_variant_bits_of_information_per_32_bit_word_out_of_32"]=float(np.log2(33))
# paper_402 arithmetic
M=N=4096;res["paper_402_latency_ratio"]=178.4/14.2;res["paper_402_bw_ratio"]=5.8/0.44
res["paper_402_bytes_implied_by_0.44GBps_x_14.2us"]=0.44e9*14.2e-6
words=32;minbytes=M*words*4*2+M*words*4
res["min_bytes_for_4096_rows_x_32_words_(2 reads+1 write)"]=minbytes;res["GBps_for_that_in_14.2us"]=minbytes/14.2e-6/1e9
res["gbps_paper_over_minimum_for_32_word_rows"]=0.44/(minbytes/14.2e-6/1e9)
print(json.dumps(res,indent=1));json.dump(res,open("exp43_rmsnorm_port.result.json","w"),indent=1)
~~~~~~~~

<div class="pb"></div>

## Vol4 exp43 rmsnorm port result

~~~~~~~~text
{
 "port_vs_float64_max_abs_diff_32x128": 6.876088507468125e-07,
 "port_residual_max_abs_diff_32x128": 2.384185791015625e-07,
 "port_vs_float64_max_abs_diff_64x4096": 1.2734620469245783e-06,
 "port_residual_max_abs_diff_64x4096": 2.384185791015625e-07,
 "test_out_threshold_on_frobenius_error": 0.4096,
 "test_res_threshold_on_frobenius_error": 0.04096,
 "allowed_rms_error_per_element_out": 0.0064,
 "allowed_rms_error_per_element_residual": 0.00064,
 "paper_652_elementwise_bounds_out_res": [
  0.0001,
  1e-05
 ],
 "test_diff_out_if_output_scaled_by_1+0.001": 1.6419010545231067e-05,
 "passes_test_0.001": true,
 "max_abs_elem_error_0.001": 0.006820033101847756,
 "test_diff_out_if_output_scaled_by_1+0.003": 4.92570316356969e-05,
 "passes_test_0.003": true,
 "max_abs_elem_error_0.003": 0.020460099305545043,
 "test_diff_out_if_output_scaled_by_1+0.005": 8.209505272616266e-05,
 "passes_test_0.005": true,
 "max_abs_elem_error_0.005": 0.03410016550924144,
 "test_diff_out_if_output_scaled_by_1+0.01": 0.000164190105452329,
 "passes_test_0.01": false,
 "max_abs_elem_error_0.01": 0.06820033101848555,
 "bytes_counted_by_suite_(4 arrays)": 268435456,
 "GBps_recomputed": 364.4497400040731,
 "GBps_repo_reported": 364.45,
 "fraction_of_448GBps": 0.8135038839376632,
 "min_time_us_4_arrays_at_448": 599.1862857142858,
 "GBps_if_5_arrays_moved_at_736.55us": 455.5621750050914,
 "min_time_us_5_arrays_at_448": 748.9828571428571,
 "suite_ref_gbps_uses_same_byte_count": true,
 "ref_us": 1746.19,
 "speedup_recomputed": 2.370769126332225,
 "bit_variant_words_per_row_32_outputs_written": 32,
 "bit_variant_words_per_row_128_outputs_written": 32,
 "bit_variant_words_per_row_4096_outputs_written": 32,
 "bit_variant_value_range_observed": [
  -16,
  15
 ],
 "bit_variant_possible_levels": 65,
 "bit_variant_bits_of_information_per_32_bit_word_out_of_32": 5.044394119358453,
 "paper_402_latency_ratio": 12.563380281690142,
 "paper_402_bw_ratio": 13.181818181818182,
 "paper_402_bytes_implied_by_0.44GBps_x_14.2us": 6248.0,
 "min_bytes_for_4096_rows_x_32_words_(2 reads+1 write)": 1572864,
 "GBps_for_that_in_14.2us": 110.76507042253522,
 "gbps_paper_over_minimum_for_32_word_rows": 0.003972371419270833
}
~~~~~~~~

<div class="pb"></div>

## Vol4 exp44 gated rmsnorm port

~~~~~~~~text
# IVX-44: numpy port of fused_blackwell_bit_gated_rmsnorm.cu (IMF d35ba310): per-warp sum of squares in a multi-warp block (hidden_dim > 512), the cubic gate beyond |z|=4, output level use, arithmetic on paper_498's table. CPU only; float64 unless noted.
import numpy as np, json
rng=np.random.default_rng(44);res={}
def sigp(x):
    z=np.clip(x,-6,6);return 0.5+0.197*z-0.004*z**3
def kernel(x2,r2,gamma,bias,eps,d):
    # x2,r2 integer codes 0..3 per channel; block = max(d/16,32) threads; each warp reduces ONLY its own 32 words (lines 53-56)
    wpt=d//16;xv=x2-1.5;rv=r2-1.5;s=xv+rv
    out=np.zeros(d);scale_used=np.zeros(d)
    nwarps=(max(wpt,32)+31)//32
    for w in range(nwarps):
        lo=w*32*16;hi=min((w+1)*32*16,d)
        if lo>=d: break
        ss=(s[lo:hi]**2).sum()                       # sum over this warp's words only
        sc=1/np.sqrt(ss/d+eps)                       # divided by hidden_dim (line 58)
        scale_used[lo:hi]=sc
        nv=s[lo:hi]*sc*gamma[lo:hi]
        g=sigp(nv+bias[lo:hi]);out[lo:hi]=np.clip(np.round(nv*g+1.5),0,3)
    return out,scale_used
def correct(x2,r2,gamma,bias,eps,d):
    s=(x2-1.5)+(r2-1.5);sc=1/np.sqrt((s**2).mean()+eps);nv=s*sc*gamma;g=sigp(nv+bias);return np.clip(np.round(nv*g+1.5),0,3),sc
for d in (256,512,1024,4096):
    N=300;mism=[];ratio=[]
    for _ in range(N):
        x2=rng.integers(0,4,d).astype(float);r2=rng.integers(0,4,d).astype(float);ga=np.ones(d);bi=np.zeros(d)
        o,su=kernel(x2,r2,ga,bi,1e-6,d);c,sc=correct(x2,r2,ga,bi,1e-6,d)
        mism.append((o!=c).mean());ratio.append(su.mean()/sc)
    res[f"d_{d}_fraction_of_output_codes_differing_from_correct"]=float(np.mean(mism))
    res[f"d_{d}_mean_scale_used_over_correct_scale"]=float(np.mean(ratio))
    res[f"d_{d}_warps_in_block"]=max(d//16,32)//32
# theory for one-warp-of-W: scale ratio sqrt(W)
res["theory_scale_ratio_for_d4096_(8 warps)_sqrt(8)"]=float(np.sqrt(8))
# polynomial beyond +-4
z=np.linspace(-6,6,120001);p=sigp(z);lg=1/(1+np.exp(-z))
res["poly_max_abs_error_vs_logistic_on_[-6,6]"]=float(np.abs(p-lg).max());res["argmax_z"]=float(z[np.abs(p-lg).argmax()])
res["poly_min_value_on_[-6,6]"]=float(p.min());res["poly_max_value_on_[-6,6]"]=float(p.max())
neg=z[p<0];res["interval_where_poly_negative"]=[float(neg.min()),float(neg.max())] if len(neg) else None
gt=z[p>1];res["interval_where_poly_above_1"]=[float(gt.min()),float(gt.max())] if len(gt) else None
res["poly_error_at_|z|=3"]=float(abs(sigp(3.0)-1/(1+np.exp(-3.0))))
res["derivative_zero_at_|z|"]=float(np.sqrt(0.197/(3*0.004)))
zz=np.linspace(-6,6,1200001);yy=zz*sigp(zz)
res["min_of_z*gate_for_z>-5"]=float(yy[zz>-5].min());res["z_at_that_min"]=float(zz[zz>-5][yy[zz>-5].argmin()])
res["largest_z_where_z*gate_below_-1_(level_0_needs_this)"]=float(zz[yy<-1].max())
# output level use for random 2-bit x, r; gamma 1; bias 0; d=512 (kernel correct there)
d=512;cnt=np.zeros(4)
for _ in range(400):
    x2=rng.integers(0,4,d).astype(float);r2=rng.integers(0,4,d).astype(float)
    c,_=correct(x2,r2,np.ones(d),np.zeros(d),1e-6,d)
    for k in range(4): cnt[k]+=(c==k).sum()
res["output_level_fractions_d512_gamma1_bias0"]=(cnt/cnt.sum()).tolist()
# paper_498 arithmetic
d=4096;B=64
inb=B*(d//16)*4*2;outb=B*(d//16)*4;par=2*d*4
res["packed_bytes_in_out_for_B64_d4096"]=inb+outb;res["gamma_bias_bytes"]=par
res["min_time_us_at_448GBps_incl_params_once"]=(inb+outb+par)/448e9*1e6
res["paper_latency_us"]=1.92
res["elements"]=B*d
print(json.dumps(res,indent=1));json.dump(res,open("exp44_gated_rmsnorm_port.result.json","w"),indent=1)
~~~~~~~~

<div class="pb"></div>

## Vol4 exp44 gated rmsnorm port result

~~~~~~~~text
{
 "d_256_fraction_of_output_codes_differing_from_correct": 0.0,
 "d_256_mean_scale_used_over_correct_scale": 1.0,
 "d_256_warps_in_block": 1,
 "d_512_fraction_of_output_codes_differing_from_correct": 0.0,
 "d_512_mean_scale_used_over_correct_scale": 1.0,
 "d_512_warps_in_block": 1,
 "d_1024_fraction_of_output_codes_differing_from_correct": 0.125029296875,
 "d_1024_mean_scale_used_over_correct_scale": 1.414779762679656,
 "d_1024_warps_in_block": 2,
 "d_4096_fraction_of_output_codes_differing_from_correct": 0.43752685546875,
 "d_4096_mean_scale_used_over_correct_scale": 2.8309013002849226,
 "d_4096_warps_in_block": 8,
 "theory_scale_ratio_for_d4096_(8 warps)_sqrt(8)": 2.8284271247461903,
 "poly_max_abs_error_vs_logistic_on_[-6,6]": 0.1795273768433654,
 "argmax_z": 6.0,
 "poly_min_value_on_[-6,6]": -0.03212964852634803,
 "poly_max_value_on_[-6,6]": 1.032129648526348,
 "interval_where_poly_negative": [
  -4.8395,
  -3.2092
 ],
 "interval_where_poly_above_1": [
  3.209200000000001,
  4.839500000000001
 ],
 "poly_error_at_|z|=3": 0.03042587317756662,
 "derivative_zero_at_|z|": 4.051748593714406,
 "min_of_z*gate_for_z>-5": -0.32934476681000685,
 "z_at_that_min": -1.3744799999999993,
 "largest_z_where_z*gate_below_-1_(level_0_needs_this)": -5.94076,
 "output_level_fractions_d512_gamma1_bias0": [
  0.0,
  0.3749462890625,
  0.5582763671875,
  0.06677734375
 ],
 "packed_bytes_in_out_for_B64_d4096": 196608,
 "gamma_bias_bytes": 32768,
 "min_time_us_at_448GBps_incl_params_once": 0.512,
 "paper_latency_us": 1.92,
 "elements": 262144
}
~~~~~~~~

<div class="pb"></div>

## Vol4 exp45 rmsnorm quant port

~~~~~~~~text
# IVX-45: numpy port of fused_blackwell_bit_residual_rmsnorm_quant.cu (IMF d35ba310): block reduction correctness, dependence of the packed sign bits on the RMS scale, and traffic/latency arithmetic on paper_460's table. CPU only.
import numpy as np, json
rng=np.random.default_rng(45);res={}
f16=np.float16;f32=np.float32
def kernel(inp,resd,gam,eps,bd=128):
    D=inp.shape[1];hw=D//32;outs=[];bits=[]
    for t in range(inp.shape[0]):
        z=inp[t].astype(f32)+resd[t].astype(f32)
        part=np.zeros(bd,f32)
        for k in range(bd): part[k]=(z[k::bd]**2).sum(dtype=f32)
        w=part.reshape(-1,32).sum(1,dtype=f32)       # warp sums then loop over warps (lines 51-62)
        tot=w.sum(dtype=f32);rms=f32(1)/np.sqrt(tot/f32(D)+f32(eps))
        normed=(z*rms)*gam.astype(f32);outs.append(normed.astype(f16));bits.append(normed>=0)
    return np.array(outs),np.array(bits)
D=4096;T=64
inp=rng.standard_normal((T,D)).astype(f16);rs=rng.standard_normal((T,D)).astype(f16);gam=(rng.standard_normal(D)).astype(f16)
o,b=kernel(inp,rs,gam,1e-6)
z=inp.astype(np.float64)+rs.astype(np.float64);ref=z/np.sqrt((z**2).mean(1,keepdims=True)+1e-6)*gam.astype(np.float64)
res["port_fp16_output_max_abs_diff_vs_float64"]=float(np.abs(o.astype(np.float64)-ref).max())
res["port_fp16_output_max_rel_diff_(|ref|>0.1)"]=float((np.abs(o.astype(np.float64)-ref)/np.abs(ref))[np.abs(ref)>0.1].max())
# sign bits equal sign(z*gamma), independent of rms
sg=(z*gam.astype(np.float64))>=0
res["bits_equal_to_sign_of_z_times_gamma_fraction"]=float((b==sg).mean())
res["bits_equal_to_sign_of_float64_reference_fraction"]=float((b==(ref>=0)).mean())
o2,b2=kernel(inp,rs,gam,1e6)   # absurd eps changes the output scale a lot
res["bits_unchanged_when_eps_1e6_fraction"]=float((b==b2).mean());res["fp16_output_changed_when_eps_1e6"]=bool((o!=o2).any())
# paper_460 arithmetic
el=T*D;res["elements"]=el
a=el*2;res["bytes_per_fp16_array"]=a
res["kernel_minimum_bytes_(2 fp16 reads + 1 fp16 write + packed bits)"]=3*a+el//8
res["paper_fused_row_bytes"]=0.52e6;res["paper_unquantised_row_bytes"]=1.57e6;res["paper_disjoint_row_bytes"]=3.14e6
res["paper_rows_in_units_of_one_fp16_array"]=[0.52e6/a,1.57e6/a,3.14e6/a]
res["min_time_us_at_448GBps_for_kernel_bytes"]=(3*a+el//8)/448e9*1e6
res["fused_latency_us"]=32;res["GBps_implied_by_kernel_minimum_bytes"]=(3*a+el//8)/32e-6/1e9
res["speedup_recomputed_0.218_over_0.032"]=0.218/0.032;res["speedup_in_abstract"]=6.84
res["paper_498_latency_us_same_shape_64x4096"]=1.92;res["ratio_paper460_fused_over_paper498"]=32/1.92
res["token_offset_overflow_tokens_D4096"]=2**31//4096
print(json.dumps(res,indent=1));json.dump(res,open("exp45_rmsnorm_quant_port.result.json","w"),indent=1)
~~~~~~~~

<div class="pb"></div>

## Vol4 exp45 rmsnorm quant port result

~~~~~~~~text
{
 "port_fp16_output_max_abs_diff_vs_float64": 0.003827251397652276,
 "port_fp16_output_max_rel_diff_(|ref|>0.1)": 0.00048706165073114974,
 "bits_equal_to_sign_of_z_times_gamma_fraction": 1.0,
 "bits_equal_to_sign_of_float64_reference_fraction": 1.0,
 "bits_unchanged_when_eps_1e6_fraction": 1.0,
 "fp16_output_changed_when_eps_1e6": true,
 "elements": 262144,
 "bytes_per_fp16_array": 524288,
 "kernel_minimum_bytes_(2 fp16 reads + 1 fp16 write + packed bits)": 1605632,
 "paper_fused_row_bytes": 520000.0,
 "paper_unquantised_row_bytes": 1570000.0,
 "paper_disjoint_row_bytes": 3140000.0,
 "paper_rows_in_units_of_one_fp16_array": [
  0.9918212890625,
  2.994537353515625,
  5.98907470703125
 ],
 "min_time_us_at_448GBps_for_kernel_bytes": 3.584,
 "fused_latency_us": 32,
 "GBps_implied_by_kernel_minimum_bytes": 50.176,
 "speedup_recomputed_0.218_over_0.032": 6.8125,
 "speedup_in_abstract": 6.84,
 "paper_498_latency_us_same_shape_64x4096": 1.92,
 "ratio_paper460_fused_over_paper498": 16.666666666666668,
 "token_offset_overflow_tokens_D4096": 524288
}
~~~~~~~~

<div class="pb"></div>

## Vol4 exp46 softmax layernorm port

~~~~~~~~text
# IVX-46: numpy ports of fused_blackwell_bit_softmax.cu and fused_blackwell_bit_layernorm.cu (IMF d35ba310) and arithmetic on paper_395 and paper_388. CPU only.
import numpy as np, json
rng=np.random.default_rng(46);res={}
def popc(a): return np.array([bin(int(v)).count("1") for v in a])
def softmax_kernel(words,wpr,tau):
    lanes=np.full(32,-1e20);
    for l in range(min(32,wpr)): lanes[l]=(popc([words[l]])[0]-16)/tau
    m=lanes.max();e=np.where(np.arange(32)<wpr,np.exp(lanes-m),0.0);s=e.sum();p=e/s if s>1e-12 else e*0
    return p[:min(32,wpr)]
def softmax_ref(words,wpr,tau):
    z=(popc(words)-16)/tau;z-=z.max();e=np.exp(z);return e/e.sum()
for wpr in (16,32,64,1024):
    w=rng.integers(0,2**32,wpr,dtype=np.uint64);p=softmax_kernel(w,wpr,1.0);r=softmax_ref(w,wpr,1.0)
    res[f"softmax_wpr_{wpr}_outputs_written"]=int(len(p));res[f"softmax_wpr_{wpr}_prob_mass_written_by_kernel"]=float(p.sum())
    res[f"softmax_wpr_{wpr}_true_mass_of_first_32_words"]=float(r[:32].sum())
    if wpr<=32: res[f"softmax_wpr_{wpr}_max_abs_diff_vs_reference"]=float(np.abs(p-r[:len(p)]).max())
res["softmax_logit_range_tau_1"]=[-16,16];res["softmax_distinct_logit_levels"]=33
with np.errstate(all="ignore"):
    w=rng.integers(0,2**32,8,dtype=np.uint64);res["softmax_tau_0_result"]=[float(x) if np.isfinite(x) else str(x) for x in softmax_kernel(w,8,0.0)][:4]
# paper_395 arithmetic
N=32768
res["p395_rows_reading_bytes_in_out"]=N*32*4*2;res["p395_GBps_if_N_is_rows_at_12.1us"]=N*32*4*2/12.1e-6/1e9
res["p395_bytes_implied_by_0.38GBps_x_12.1us"]=0.38e9*12.1e-6;res["p395_row_of_32768_bits_bytes"]=32768//8
res["p395_ratios"]=[142.6/12.1,4.2/0.38,38/16]
# layernorm
def ln_kernel(mag,sign,N):
    pos=np.logical_and(mag,sign).sum();neg=np.logical_and(mag,~sign).sum()
    mean=(pos-neg)/N;var_k=1/np.sqrt((pos+neg)/N+1e-5)
    val=np.where(mag,np.where(sign,1.0,-1.0),0.0);return (val-mean)*var_k,mean,(pos+neg)/N
def ln_ref(mag,sign,N):
    val=np.where(mag,np.where(sign,1.0,-1.0),0.0);return (val-val.mean())/np.sqrt(val.var()+1e-5)
N=4096;rows=[]
for pa,pp in ((0.5,0.5),(0.5,0.7),(0.5,0.9),(0.9,0.9),(0.9,0.5)):
    sd=[];dd=[]
    for _ in range(50):
        mag=rng.random(N)<pa;sign=rng.random(N)<pp
        o,mu,e2=ln_kernel(mag,sign,N);r=ln_ref(mag,sign,N);sd.append(o.std());dd.append(np.abs(o-r).max())
    res[f"layernorm_p_active_{pa}_p_pos_{pp}_output_std_mean"]=float(np.mean(sd));res[f"layernorm_p_active_{pa}_p_pos_{pp}_max_abs_diff_vs_true_layernorm"]=float(np.mean(dd))
res["layernorm_output_mean"]=float(o.mean())
# paper_388 arithmetic
M,Nn=2048,4096;el=M*Nn
res["p388_elements"]=el;res["p388_elements_per_s_from_0.22ms"]=el/0.22e-3;res["p388_claimed_elements_per_s"]=7.82e11;res["p388_claim_over_recomputed"]=7.82e11/(el/0.22e-3)
res["p388_time_us_implied_by_claimed_rate"]=el/7.82e11*1e6
res["p388_output_bytes_float32"]=el*4;res["p388_min_time_us_writes_only_at_448GBps"]=el*4/448e9*1e6
res["p388_claimed_rate_implied_write_GBps"]=el*4/(el/7.82e11)/1e9
res["p388_input_bytes_2_planes"]=el//4
print(json.dumps(res,indent=1));json.dump(res,open("exp46_softmax_layernorm_port.result.json","w"),indent=1)
~~~~~~~~

<div class="pb"></div>

## Vol4 exp46 softmax layernorm port result

~~~~~~~~text
{
 "softmax_wpr_16_outputs_written": 16,
 "softmax_wpr_16_prob_mass_written_by_kernel": 1.0,
 "softmax_wpr_16_true_mass_of_first_32_words": 1.0,
 "softmax_wpr_16_max_abs_diff_vs_reference": 0.0,
 "softmax_wpr_32_outputs_written": 32,
 "softmax_wpr_32_prob_mass_written_by_kernel": 0.9999999999999999,
 "softmax_wpr_32_true_mass_of_first_32_words": 0.9999999999999999,
 "softmax_wpr_32_max_abs_diff_vs_reference": 0.0,
 "softmax_wpr_64_outputs_written": 32,
 "softmax_wpr_64_prob_mass_written_by_kernel": 1.0000000000000002,
 "softmax_wpr_64_true_mass_of_first_32_words": 0.45881822072803746,
 "softmax_wpr_1024_outputs_written": 32,
 "softmax_wpr_1024_prob_mass_written_by_kernel": 1.0000000000000002,
 "softmax_wpr_1024_true_mass_of_first_32_words": 0.018356070102677733,
 "softmax_logit_range_tau_1": [
  -16,
  16
 ],
 "softmax_distinct_logit_levels": 33,
 "softmax_tau_0_result": [
  "nan",
  "nan",
  "nan",
  "nan"
 ],
 "p395_rows_reading_bytes_in_out": 8388608,
 "p395_GBps_if_N_is_rows_at_12.1us": 693.2733884297521,
 "p395_bytes_implied_by_0.38GBps_x_12.1us": 4598.0,
 "p395_row_of_32768_bits_bytes": 4096,
 "p395_ratios": [
  11.785123966942148,
  11.052631578947368,
  2.375
 ],
 "layernorm_p_active_0.5_p_pos_0.5_output_std_mean": 0.9998910380833448,
 "layernorm_p_active_0.5_p_pos_0.5_max_abs_diff_vs_true_layernorm": 0.0001422130002596367,
 "layernorm_p_active_0.5_p_pos_0.7_output_std_mean": 0.9607119982623809,
 "layernorm_p_active_0.5_p_pos_0.7_max_abs_diff_vs_true_layernorm": 0.06927744301871637,
 "layernorm_p_active_0.5_p_pos_0.9_output_std_mean": 0.8240318117635094,
 "layernorm_p_active_0.5_p_pos_0.9_max_abs_diff_vs_true_layernorm": 0.42299676083493454,
 "layernorm_p_active_0.9_p_pos_0.9_output_std_mean": 0.6516851762403071,
 "layernorm_p_active_0.9_p_pos_0.9_max_abs_diff_vs_true_layernorm": 0.9696690742892229,
 "layernorm_p_active_0.9_p_pos_0.5_output_std_mean": 0.9998302229491247,
 "layernorm_p_active_0.9_p_pos_0.5_max_abs_diff_vs_true_layernorm": 0.00017774556103522965,
 "layernorm_output_mean": -1.0408340855860843e-16,
 "p388_elements": 8388608,
 "p388_elements_per_s_from_0.22ms": 38130036363.63636,
 "p388_claimed_elements_per_s": 782000000000.0,
 "p388_claim_over_recomputed": 20.50876617431641,
 "p388_time_us_implied_by_claimed_rate": 10.727120204603581,
 "p388_output_bytes_float32": 33554432,
 "p388_min_time_us_writes_only_at_448GBps": 74.89828571428572,
 "p388_claimed_rate_implied_write_GBps": 3128.0,
 "p388_input_bytes_2_planes": 2097152
}
~~~~~~~~

<div class="pb"></div>

## Vol4 exp47 linear residual port

~~~~~~~~text
# IVX-47: numpy port of fused_blackwell_bit_linear_residual.cu (IMF d35ba310): code map, float32 accumulation error at the paper's and the suite's shapes, and traffic arithmetic on paper_722 and the repository's forensic result (190.47 us vs 61.54 us). CPU only.
import numpy as np, json
f32=np.float32;rng=np.random.default_rng(47);res={}
LUT=np.array([0,1,0,-1],dtype=f32)   # code 0->0, 1->+1, 2->0, 3->-1 (line 47)
def run(B,I,O,lane=32):
    x=rng.standard_normal((B,I)).astype(f32);sc=(rng.random(O)+0.5).astype(f32);r=rng.standard_normal((B,O)).astype(f32)
    pw=rng.integers(0,256,(O,I//4),dtype=np.uint8)
    W=np.zeros((O,I),f32)
    for i in range(4): W[:,i::4]=LUT[(pw>>(2*i))&3]
    y=np.empty((B,O),f32)
    # per-lane strided partial sums over packed words, then shuffle-down tree (lines 40-56)
    for b in range(B):
        for o in range(O):
            part=np.zeros(lane,f32)
            for t in range(lane):
                for p in range(t,I//4,lane):
                    for i in range(4): part[t]=part[t]+W[o,4*p+i]*x[b,4*p+i]
            s=lane//2
            while s>0: part[:s]=part[:s]+part[s:2*s];s//=2
            y[b,o]=part[0]*sc[o]+r[b,o]
    ref=(x.astype(np.float64)@W.T.astype(np.float64))*sc.astype(np.float64)+r
    return float(np.abs(y-ref).max()),float(np.abs(ref).max())
e,m=run(8,64,32);res["max_abs_err_vs_float64_B8_I64_O32"]=e;res["max_abs_value"]=m
e,m=run(2,2048,64);res["max_abs_err_vs_float64_B2_I2048_O64_(subset of suite shape)"]=e;res["max_abs_value_2048"]=m
res["codes_mapping_to_zero"]=[0,2];res["fraction_of_random_codes_that_are_zero"]=0.5
# paper_722 arithmetic: B=8, D=64 (taken as in=64; out=32 is the test's shape)
B,I,O=8,64,32
b=O*I//4+B*I*4+B*O*4+B*O*4+O*4
res["p722_bytes_B8_I64_O32_(w+x+res+y+scales)"]=b
res["p722_GBps_at_7.8us"]=b/7.8e-6/1e9
res["p722_bytes_needed_for_2.1TBps_at_7.8us"]=2.1e12*7.8e-6
res["p722_claimed_over_card_bandwidth_448"]=2100/448
# repository forensic shape
B,I,O=32,2048,2048
wb=O*I//4;xb=B*I*4;rb=B*O*4;yb=B*O*4;tot=wb+xb+rb+yb+O*4
res["suite_unique_bytes"]=tot;res["suite_GBps_at_190.47us"]=tot/190.47e-6/1e9;res["suite_min_time_us_at_448"]=tot/448e9*1e6
xre=B*O*I*4;res["suite_x_bytes_re-read_by_every_output_row"]=xre;res["suite_x_reread_TBps_at_190.47us"]=xre/190.47e-6/1e12
res["suite_flops"]=2*B*I*O;res["suite_gflops_recomputed"]=2*B*I*O/190.47e-6/1e9;res["ref_gflops_recomputed"]=2*B*I*O/61.54e-6/1e9
res["suite_kernel_over_torch_time"]=190.47/61.54;res["suite_speedup_recomputed"]=61.54/190.47
res["p722_claim_speedup_over_unfused_baseline"]=3.64
res["blocks_launched_suite"]=(O+3)//4*B;res["threads_per_block"]=128
print(json.dumps(res,indent=1));json.dump(res,open("exp47_linear_residual_port.result.json","w"),indent=1)
~~~~~~~~

<div class="pb"></div>

## Vol4 exp47 linear residual port result

~~~~~~~~text
{
 "max_abs_err_vs_float64_B8_I64_O32": 1.6395542346003822e-06,
 "max_abs_value": 23.107908846242555,
 "max_abs_err_vs_float64_B2_I2048_O64_(subset of suite shape)": 1.303390023110751e-05,
 "max_abs_value_2048": 128.79950501864903,
 "codes_mapping_to_zero": [
  0,
  2
 ],
 "fraction_of_random_codes_that_are_zero": 0.5,
 "p722_bytes_B8_I64_O32_(w+x+res+y+scales)": 4736,
 "p722_GBps_at_7.8us": 0.6071794871794872,
 "p722_bytes_needed_for_2.1TBps_at_7.8us": 16380000.0,
 "p722_claimed_over_card_bandwidth_448": 4.6875,
 "suite_unique_bytes": 1843200,
 "suite_GBps_at_190.47us": 9.67711450622145,
 "suite_min_time_us_at_448": 4.114285714285715,
 "suite_x_bytes_re-read_by_every_output_row": 536870912,
 "suite_x_reread_TBps_at_190.47us": 2.8186638945765736,
 "suite_flops": 268435456,
 "suite_gflops_recomputed": 1409.3319472882868,
 "ref_gflops_recomputed": 4361.967110822229,
 "suite_kernel_over_torch_time": 3.0950601234969124,
 "suite_speedup_recomputed": 0.3230955006037696,
 "p722_claim_speedup_over_unfused_baseline": 3.64,
 "blocks_launched_suite": 16384,
 "threads_per_block": 128
}
~~~~~~~~

<div class="pb"></div>

## Vol4 exp48 maxpool transpose port

~~~~~~~~text
# IVX-48: numpy ports of fused_blackwell_bit_transpose.cu and fused_blackwell_bit_maxpool.cu (IMF d35ba310), with a reference bit-matrix transpose, and arithmetic on paper_381. CPU only.
import numpy as np, json
rng=np.random.default_rng(48);res={}
M32=0xffffffff
def stage(v,lane,xor,lo_mask,hi_mask,sh):
    partner=[v[l^xor] for l in range(32)];out=[]
    for l in range(32):
        if l&xor: out.append(((v[l]&lo_mask)|((partner[l]&hi_mask)>>sh))&M32)   # lines 53,61,69,77,85
        else:     out.append((((partner[l]&lo_mask)<<sh)|(v[l]&hi_mask))&M32)   # lines 55,63,71,79,87
    return out
def kernel(rows):
    v=list(rows)
    for xor,lo,hi,sh in ((1,0x55555555,0xaaaaaaaa,1),(2,0x33333333,0xcccccccc,2),(4,0x0f0f0f0f,0xf0f0f0f0,4),(8,0x00ff00ff,0xff00ff00,8),(16,0x0000ffff,0xffff0000,16)):
        v=stage(v,range(32),xor,lo,hi,sh)
    return v
def true_transpose(rows):
    out=[0]*32
    for i in range(32):
        for j in range(32):
            if (rows[j]>>i)&1: out[i]|=1<<j        # output word i, bit j = input word j, bit i
    return out
def pc(ws): return sum(bin(w).count("1") for w in ws)
N=500;ok=0;same_pc=0;lost=[];wrong_bits=[]
for _ in range(N):
    rows=[int(x) for x in rng.integers(0,2**32,32,dtype=np.uint64)]
    k=kernel(rows);t=true_transpose(rows)
    ok+= (k==t);same_pc+=(pc(k)==pc(rows));lost.append(pc(rows)-pc(k));wrong_bits.append(sum(bin(a^b).count("1") for a,b in zip(k,t)))
res["random_matrices"]=N;res["matches_true_transpose"]=ok;res["popcount_preserved"]=same_pc
res["mean_bits_lost_(input popcount - output popcount)"]=float(np.mean(lost));res["mean_input_popcount"]=512.0
res["mean_differing_bits_vs_true_transpose_of_1024"]=float(np.mean(wrong_bits))
# identity matrix and single-bit probes
ident=[1<<i for i in range(32)];res["identity_matrix_maps_to_identity"]=kernel(ident)==ident
single=[0]*32;single[5]=1<<9;ks=kernel(single);res["single_bit_(row5,col9)_output_nonzero_words"]=[i for i,w in enumerate(ks) if w];res["single_bit_expected_(row9,col5)"]=[9]
allones=[M32]*32;res["all_ones_maps_to_all_ones"]=kernel(allones)==allones
# a corrected stage, for comparison: keep own half, take partner's half shifted into the vacated half
def stage_ok(v,xor,lo,hi,sh):
    out=[]
    for l in range(32):
        p=v[l^xor]
        out.append(((v[l]&lo)|((p&lo)<<sh))&M32 if not (l&xor) else (((p&hi)>>sh)|(v[l]&hi))&M32)
    return out
def kernel_fixed(rows):
    v=list(rows)
    for xor,lo,hi,sh in ((16,0x0000ffff,0xffff0000,16),(8,0x00ff00ff,0xff00ff00,8),(4,0x0f0f0f0f,0xf0f0f0f0,4),(2,0x33333333,0xcccccccc,2),(1,0x55555555,0xaaaaaaaa,1)):
        v=stage_ok(v,xor,lo,hi,sh)
    return v
rows=[int(x) for x in rng.integers(0,2**32,32,dtype=np.uint64)];res["reference_butterfly_with_corrected_stage_matches_true_transpose"]=kernel_fixed(rows)==true_transpose(rows)
# maxpool: OR over window words, bitwise
def maxpool(inw,B,window,out_words):
    out=np.zeros((B,out_words),dtype=np.uint64)
    for b in range(B):
        for o in range(out_words):
            acc=0
            for w in range(window): acc|=int(inw[b,o*window+w])
            out[b,o]=acc
    return out
B,ow,wd=4,64,4;inw=rng.integers(0,2**32,(B,ow*wd),dtype=np.uint64);o=maxpool(inw,B,wd,ow)
ref=np.zeros_like(o)
for b in range(B):
    for o_i in range(ow):
        bits=0
        for i in range(32):
            if any((int(inw[b,o_i*wd+w])>>i)&1 for w in range(wd)): bits|=1<<i
        ref[b,o_i]=bits
res["maxpool_matches_per_bit_boolean_max"]=bool((o==ref).all())
# paper_381 arithmetic
for win in (2,4):
    for mb in (16e6,16*2**20):
        tot=mb*(1+1/win);res[f"p381_GBps_if_16MB_{int(mb)}_is_input_window_{win}"]=tot/0.08e-3/1e9
res["p381_bytes_needed_for_438.4GBps_at_0.08ms"]=438.4e9*0.08e-3
res["p381_fraction_of_448"]=438.4/448;res["p381_claimed_pct_implies_peak"]=438.4/0.978
res["p381_16MB_in_plus_16MB_out_max_GBps_at_0.08ms"]=2*16*2**20/0.08e-3/1e9
print(json.dumps(res,indent=1));json.dump(res,open("exp48_maxpool_transpose_port.result.json","w"),indent=1)
~~~~~~~~

<div class="pb"></div>

## Vol4 exp48 maxpool transpose port result

~~~~~~~~text
{
 "random_matrices": 500,
 "matches_true_transpose": 0,
 "popcount_preserved": 0,
 "mean_bits_lost_(input popcount - output popcount)": 479.898,
 "mean_input_popcount": 512.0,
 "mean_differing_bits_vs_true_transpose_of_1024": 512.07,
 "identity_matrix_maps_to_identity": false,
 "single_bit_(row5,col9)_output_nonzero_words": [],
 "single_bit_expected_(row9,col5)": [
  9
 ],
 "all_ones_maps_to_all_ones": false,
 "reference_butterfly_with_corrected_stage_matches_true_transpose": true,
 "maxpool_matches_per_bit_boolean_max": true,
 "p381_GBps_if_16MB_16000000_is_input_window_2": 300.0,
 "p381_GBps_if_16MB_16777216_is_input_window_2": 314.5728,
 "p381_GBps_if_16MB_16000000_is_input_window_4": 249.99999999999997,
 "p381_GBps_if_16MB_16777216_is_input_window_4": 262.14399999999995,
 "p381_bytes_needed_for_438.4GBps_at_0.08ms": 35072000.0,
 "p381_fraction_of_448": 0.9785714285714285,
 "p381_claimed_pct_implies_peak": 448.2617586912065,
 "p381_16MB_in_plus_16MB_out_max_GBps_at_0.08ms": 419.43039999999996
}
~~~~~~~~

<div class="pb"></div>

## Vol4 exp49 mope topk port

~~~~~~~~text
import numpy as np, json
rng=np.random.default_rng(49)
E,K,D=64,4,128;W=D//16
def pack(v):  # v [n,128] in 0..3 -> uint32 [n,8]
    v=v.reshape(v.shape[0],W,16).astype(np.uint64); out=np.zeros((v.shape[0],W),np.uint64)
    for i in range(16): out|=v[:,:,i]<<np.uint64(2*i)
    return out.astype(np.uint32)
def unpack(p):
    p=p.astype(np.uint64); return np.stack([((p>>np.uint64(2*i))&3) for i in range(16)],-1).reshape(p.shape[0],-1).astype(np.float32)-1.5
def shfl_reduce(x):  # x[32], mirror of shfl_down loop (lane+off>=32 returns own value)
    x=x.copy()
    for off in (16,8,4,2,1):
        y=x.copy()
        for l in range(32):
            y[l]=x[l]+(x[l+off] if l+off<32 else x[l])
        x=y
    return x[0]
def kernel(h,rw):
    hv=unpack(h[None])[0].reshape(W,16); sc=np.zeros(E,np.float32)
    for e in range(E):
        r=unpack(rw[e][None])[0].reshape(W,16)
        lane=np.zeros(32,np.float32)
        for t in range(W): 
            d=np.float32(0)
            for i in range(16): d+=hv[t,i]*r[t,i]
            lane[t]=d
        sc[e]=shfl_reduce(lane)
    bv=[-1e20]*K;bi=[-1]*K
    for e in range(E):
        s=sc[e]
        for k in range(K):
            if s>bv[k]:
                for j in range(K-1,k,-1): bv[j]=bv[j-1];bi[j]=bi[j-1]
                bv[k]=s;bi[k]=e;break
    ex=[np.exp(np.float32(v-bv[0])) for v in bv]; z=sum(ex)
    return bi,[x/z for x in ex],sc
agree=0;wok=0;N=300;maxerr=0;ties=0
for n in range(N):
    h=pack(rng.integers(0,4,(1,D)))[0];rw=pack(rng.integers(0,4,(E,D)))
    bi,bw,sc=kernel(h,rw)
    ref=(unpack(rw)@unpack(h[None])[0])
    ord_=np.argsort(-ref,kind='stable')[:K]
    # tie-aware: compare score values of selected
    if np.allclose(np.sort(ref[bi])[::-1],np.sort(ref)[::-1][:K]): agree+=1
    if len(set(np.sort(ref)[::-1][:K+1]))<K+1: ties+=1
    maxerr=max(maxerr,float(np.abs(sc-ref).max()))
    if abs(sum(bw)-1)<1e-5: wok+=1
# tie order: equal scores keep lower index first
# ops count
fma=E*16; decode_per=E*16*3  # shift,and,cvt per rw element (+sub)
res=dict(N=N,topk_value_agree=agree,weights_sum1=wok,score_maxabs_err=maxerr,runs_with_ties_in_top5=ties,
 active_lanes=W,lane_util=W/32,fma_per_active_lane=fma,shuffles_per_block=E*6,
 claim_us_per_token=0.18,claim_total_us=0.18*1024,
 issue_lb_us=None)
# issue-rate lower bound, labelled model: per active lane ~ E*(16*(4 decode+1 fma)+6)=...
inst=E*(16*5+8)
res['warp_instr_per_block_model']=inst
res['model_note']='5 inst per element (shift,and,cvt,sub,fma) plus 8 per expert; MODEL, not SASS'
json.dump(res,open('exp49_mope_topk_port.result.json','w'),indent=1);print(res)
~~~~~~~~

<div class="pb"></div>

## Vol4 exp49 mope topk port result

~~~~~~~~text
{
 "N": 300,
 "topk_value_agree": 300,
 "weights_sum1": 300,
 "score_maxabs_err": 0,
 "runs_with_ties_in_top5": 75,
 "active_lanes": 8,
 "lane_util": 0.25,
 "fma_per_active_lane": 1024,
 "shuffles_per_block": 384,
 "claim_us_per_token": 0.18,
 "claim_total_us": 184.32,
 "issue_lb_us": null,
 "warp_instr_per_block_model": 5632,
 "model_note": "5 inst per element (shift,and,cvt,sub,fma) plus 8 per expert; MODEL, not SASS"
}
~~~~~~~~

<div class="pb"></div>

## Vol4 exp50 retention port

~~~~~~~~text
import numpy as np, json
rng=np.random.default_rng(50)
B,H,T,D=1,2,64,64
Q,K,V=[rng.standard_normal((B,H,T,D)).astype(np.float32) for _ in range(3)]
g=np.array([0.9,0.99],np.float32)
def kern(Q,K,V,g):
    O=np.zeros_like(Q)
    for b in range(B):
        for h in range(H):
            for t in range(T):
                a=np.zeros(D,np.float32)
                for j in range(t+1):
                    a+=np.float32(Q[b,h,t]@K[b,h,j])*np.float32(g[h]**(t-j))*V[b,h,j]
                O[b,h,t]=a
    return O
def recurrent(Q,K,V,g):  # S_t = g S_{t-1} + K_t^T V_t ; O_t = Q_t S_t
    O=np.zeros_like(Q)
    for b in range(B):
        for h in range(H):
            S=np.zeros((D,D),np.float64)
            for t in range(T):
                S=g[h]*S+np.outer(K[b,h,t],V[b,h,t]); O[b,h,t]=Q[b,h,t]@S
    return O
O1=kern(Q,K,V,g);O2=recurrent(Q,K,V,g)
err=float(np.abs(O1-O2).max())
# cost model
T0=2048;H0=8;D0=64
steps=T0*(T0+1)//2  # per head
claim_tps=12.65e6;claim_us=0.079
steps_avg=(T0+1)/2
bytes_per_step=2*D0*4*2  # K row + V row floats, per warp step... 64 floats each
bytes_per_step=64*4*2
slots=4608/128*4; clk=2.572e9
budget=claim_us*1e-6*slots*clk/steps_avg
res=dict(max_abs_diff_kernel_vs_recurrent=err,T_checked=T,
 key_steps_per_query_avg_T2048=steps_avg,
 kv_bytes_per_query_MB=steps_avg*bytes_per_step/1e6,
 implied_kv_traffic_TBps=claim_tps*steps_avg*bytes_per_step/1e12,
 issue_budget_warp_instr_per_key_step_model=budget,
 steps_total_ratio_T2048_vs_linear=(T0+1)/2)
json.dump(res,open('exp50_retention_port.result.json','w'),indent=1);print(res)
~~~~~~~~

<div class="pb"></div>

## Vol4 exp50 retention port result

~~~~~~~~text
{
 "max_abs_diff_kernel_vs_recurrent": 3.814697265625e-05,
 "T_checked": 64,
 "key_steps_per_query_avg_T2048": 1024.5,
 "kv_bytes_per_query_MB": 0.524544,
 "implied_kv_traffic_TBps": 6.6354816,
 "issue_budget_warp_instr_per_key_step_model": 28.559367496339675,
 "steps_total_ratio_T2048_vs_linear": 1024.5
}
~~~~~~~~

<div class="pb"></div>

## Vol4 exp51 polynomial gelu port

~~~~~~~~text
import numpy as np, json, math
c1,c2,c3,c4=0.5,0.3989422804,-0.06649038,0.005540865
def poly(x):
    x2=x*x;x3=x2*x;x5=x3*x2
    p=c1*x+c2*x2+c3*x3+c4*x5
    return np.where(x>3,x,np.where(x<-3,0.0,np.maximum(0.0,p)))
erf=np.vectorize(math.erf)
def gelu(x): return 0.5*x*(1+erf(x/math.sqrt(2)))
def gelu_tanh(x): return 0.5*x*(1+np.tanh(math.sqrt(2/math.pi)*(x+0.044715*x**3)))
x=np.linspace(-6,6,24001)
P=poly(x);G=gelu(x);T=gelu_tanh(x)
err=np.abs(P-G)
def seg(lo,hi):
    m=(x>=lo)&(x<=hi);i=np.argmax(err*m);return dict(max=float(err[i]),at=float(x[i]))
# sign agreement (bitplane bit = act>0)
bit_p=P>0;bit_g=G>0
mism=int((bit_p!=bit_g).sum())
res=dict(max_err_all=seg(-6,6),max_err_in_pm3=seg(-3,3),max_err_abs_x_gt3=seg(3.0001,6),max_err_neg=seg(-6,-3.0001),
 jump_at_plus3=float(poly(np.array([3.0]))[0]-poly(np.array([3.0001]))[0]),
 poly_at_3=float(poly(np.array([3.0]))[0]),gelu_at_3=float(gelu(np.array([3.0]))[0]),
 poly_at_minus3_inside=float((c1*-3+c2*9+c3*-27+c4*-243)),gelu_at_minus3=float(gelu(np.array([-3.0]))[0]),
 poly_at_minus_1=float(poly(np.array([-1.0]))[0]),gelu_at_minus_1=float(gelu(np.array([-1.0]))[0]),
 poly_at_minus_0p5=float(poly(np.array([-0.5]))[0]),gelu_at_minus_0p5=float(gelu(np.array([-0.5]))[0]),
 gelu_min=float(G.min()),gelu_argmin=float(x[np.argmin(G)]),
 frac_negative_gelu_region=float((G<0).mean()),poly_negative_values=int((P<0).sum()),
 bit_sign_mismatch=mism,n=len(x),mismatch_frac=mism/len(x),
 max_err_tanh_vs_erf=float(np.abs(T-G).max()))
json.dump(res,open('exp51_polynomial_gelu_port.result.json','w'),indent=1);print(json.dumps(res,indent=1))
m=(x>=-3)&(x<=3)
ok=err<=0.0031
r2=dict(frac_in_pm3_within_0p0031=float(ok[m].mean()),
 within_range=[float(x[ok&m].min()),float(x[ok&m].max())] if (ok&m).any() else None,
 err_at={str(v):float(abs(poly(np.array([v]))[0]-gelu(np.array([v]))[0])) for v in (-3,-2.5,-2,-1,0,0.5,1,2,2.9,3)},
 mismatch_x_ranges=[float(x[bit_p!=bit_g].min()),float(x[bit_p!=bit_g].max())],
 mismatch_pos_x=int(((bit_p!=bit_g)&(x>0)).sum()),mismatch_neg_x=int(((bit_p!=bit_g)&(x<0)).sum()))
res.update(r2);json.dump(res,open('exp51_polynomial_gelu_port.result.json','w'),indent=1);print(json.dumps(r2,indent=1))
~~~~~~~~

<div class="pb"></div>

## Vol4 exp51 polynomial gelu port result

~~~~~~~~text
{
 "max_err_all": {
  "max": 2.5433402826948903,
  "at": -3.0
 },
 "max_err_in_pm3": {
  "max": 2.5433402826948903,
  "at": -3.0
 },
 "max_err_abs_x_gt3": {
  "max": 0.00404372514777096,
  "at": 3.0005000000000006
 },
 "max_err_neg": {
  "max": 0.004043725147770927,
  "at": -3.0004999999999997
 },
 "jump_at_plus3": 1.6415704586,
 "poly_at_3": 4.6416704586,
 "gelu_at_3": 2.99595030590511,
 "poly_at_minus3_inside": 2.5392905886,
 "gelu_at_minus3": -0.00404969409489031,
 "poly_at_minus_1": 0.0,
 "gelu_at_minus_1": -0.15865525393145707,
 "poly_at_minus_0p5": 0.0,
 "gelu_at_minus_0p5": -0.15426876936299344,
 "gelu_min": -0.1699711981042905,
 "gelu_argmin": -0.7519999999999998,
 "frac_negative_gelu_region": 0.4999791675346861,
 "poly_negative_values": 0,
 "bit_sign_mismatch": 3844,
 "n": 24001,
 "mismatch_frac": 0.1601599933336111,
 "max_err_tanh_vs_erf": 0.0004732355179518609,
 "frac_in_pm3_within_0p0031": 0.09115907007749355,
 "within_range": [
  -0.006000000000000227,
  1.1094999999999997
 ],
 "err_at": {
  "-3": 2.5433402826948903,
  "-2.5": 1.7567255056581907,
  "-2": 0.9958847454963586,
  "-1": 0.15865525393145707,
  "0": 0.0,
  "0.5": 0.004133806005756524,
  "1": 0.00335198066854292,
  "2": 0.28665402549635854,
  "2.9": 1.425376634953964,
  "3": 1.6457201526948904
 },
 "mismatch_x_ranges": [
  -3.0,
  -1.0785
 ],
 "mismatch_pos_x": 0,
 "mismatch_neg_x": 3844
}
~~~~~~~~

<div class="pb"></div>

## Vol4 exp52 rotor slerp port

~~~~~~~~text
import numpy as np, json
f=np.float32
def kern(r0,r1,t):
    r0=r0.astype(f);r1=r1.astype(f);t=f(t)
    dot=f(np.sum(r0*r1))
    if dot<0: dot=-dot; r1=-r1
    if dot>f(0.9995): return (f(1)-t)*r0+t*r1
    th=f(np.arccos(dot)); s=f(np.sin(th)); inv=f(1)/s
    return f(np.sin((f(1)-t)*th))*inv*r0+f(np.sin(t*th))*inv*r1
def ref(r0,r1,t):  # float64 slerp, shortest path
    r0=r0/np.linalg.norm(r0);r1=r1/np.linalg.norm(r1)
    d=r0@r1
    if d<0: r1=-r1;d=-d
    th=np.arccos(min(d,1)); 
    if th<1e-12: return r0
    return (np.sin((1-t)*th)*r0+np.sin(t*th)*r1)/np.sin(th)
rng=np.random.default_rng(52)
def unit(v): return v/np.linalg.norm(v)
# 1 random unit pairs
me=0;mn=0
for _ in range(2000):
    a=unit(rng.standard_normal(4));b=unit(rng.standard_normal(4));t=rng.uniform()
    o=kern(a,b,t);e=ref(a,b,t);me=max(me,float(np.abs(o-e).max()));mn=max(mn,abs(float(np.linalg.norm(o.astype(np.float64)))-1))
# 2 the test case
o=kern(np.array([1,0,0,0.]),np.array([0,1,0,0.]),0.5); tc=[float(x) for x in o]; tc_err=abs(tc[0]-2**-0.5)
# 3 fallback region: angle at threshold
th=np.arccos(0.9995)
a=np.array([1,0,0,0.]);b=np.array([np.cos(th*0.999),np.sin(th*0.999),0,0])
fb_err=0;fb_norm=0;fb_ang=0
for t in np.linspace(0,1,101):
    o=kern(a,b,t).astype(np.float64);e=ref(a,b,t)
    fb_err=max(fb_err,float(np.abs(o-e).max()));fb_norm=max(fb_norm,abs(np.linalg.norm(o)-1))
    ang=np.arccos(np.clip(o@e/np.linalg.norm(o),-1,1));fb_ang=max(fb_ang,float(ang))
# 4 antipodal: r1=-r0 -> dot=-1 -> flip -> dot=1 -> lerp
o4=kern(np.array([1,0,0,0.]),np.array([-1,0,0,0.]),0.5)
# 5 non-unit inputs, scale 2 and 0.5, same direction orth
o5=kern(2*np.array([1,0,0,0.]),2*np.array([0,1,0,0.]),0.5)  # dot=0
o6=kern(np.array([2.,0,0,0]),np.array([2.,0.1,0,0]),0.5)    # dot=4 -> fallback
o7=kern(np.array([0.5,0,0,0]),np.array([0,0.5,0,0]),0.5)    # dot 0 -> slerp then scaled
# 8 near-orthogonal and near-antipodal precision: float32 vs float64, dot ~ 0.999 region
me2=0
for _ in range(2000):
    a=unit(rng.standard_normal(4));d=rng.uniform(0.99,0.9995);p=unit(rng.standard_normal(4)-a*(rng.standard_normal(4)@a))
    p=unit(p-a*(p@a));b=d*a+np.sqrt(1-d*d)*p;t=rng.uniform()
    me2=max(me2,float(np.abs(kern(a,b,t)-ref(a,b,t)).max()))
B=65536;by=B*4*4*3;us=2.39
res=dict(random_unit_max_abs_err=me,random_unit_max_norm_dev=mn,test_case_out=tc,test_case_err0=tc_err,
 fallback_max_abs_err_at_threshold=fb_err,fallback_max_norm_dev=fb_norm,fallback_max_angle_rad=fb_ang,
 theta_threshold_rad=float(th),theta_threshold_deg=float(np.degrees(th)),
 antipodal_out=[float(x) for x in o4],scaled2_orth_out=[float(x) for x in o5],scaled2_out_norm=float(np.linalg.norm(o5)),
 nonunit_dot4_out=[float(x) for x in o6],half_scale_orth_out_norm=float(np.linalg.norm(o7)),
 near_threshold_f32_max_err=me2,
 bench_bytes=by,bench_us=us,implied_GBps=by/us/1e3,dram_ratio=by/us/1e3/448,
 flat_time_ratio_65536_over_1024=2.40/2.44,work_ratio=65536/1024)
json.dump(res,open('exp52_rotor_slerp_port.result.json','w'),indent=1);print(json.dumps(res,indent=1))
~~~~~~~~

<div class="pb"></div>

## Vol4 exp52 rotor slerp port result

~~~~~~~~text
{
 "random_unit_max_abs_err": 1.7449391531698666e-07,
 "random_unit_max_norm_dev": 1.9038151721773033e-07,
 "test_case_out": [
  0.7071067690849304,
  0.7071067690849304,
  0.0,
  0.0
 ],
 "test_case_err0": 1.2101617152815436e-08,
 "fallback_max_abs_err_at_threshold": 0.00012474711497600932,
 "fallback_max_norm_dev": 0.0001247626647575828,
 "fallback_max_angle_rad": 5.079525872784702e-07,
 "theta_threshold_rad": 0.03162409436562762,
 "theta_threshold_deg": 1.811927138073909,
 "antipodal_out": [
  1.0,
  0.0,
  0.0,
  0.0
 ],
 "scaled2_orth_out": [
  1.4142135381698608,
  1.4142135381698608,
  0.0,
  0.0
 ],
 "scaled2_out_norm": 1.9999998807907104,
 "nonunit_dot4_out": [
  2.0,
  0.05000000074505806,
  0.0,
  0.0
 ],
 "half_scale_orth_out_norm": 0.4999999701976776,
 "near_threshold_f32_max_err": 1.6325772156378093e-07,
 "bench_bytes": 3145728,
 "bench_us": 2.39,
 "implied_GBps": 1316.2041841004184,
 "dram_ratio": 2.937955768081291,
 "flat_time_ratio_65536_over_1024": 0.9836065573770492,
 "work_ratio": 64.0
}
~~~~~~~~

<div class="pb"></div>

## Vol4 exp53 spec verify port

~~~~~~~~text
import numpy as np, json
rng=np.random.default_rng(53)
def kern(draft,mask_bits,u):
    K=len(draft);acc=0;out=[None]*(K+1)
    for k in range(K):
        t=draft[k];valid=(mask_bits[k][t//32]>>(t%32))&1
        if valid and u[k]<0.95: out[acc]=t;acc+=1
        else: break
    return acc,out
V=4096
# accepted-length distribution when every draft token valid
for K in (4,5):
    pass
def mean_acc(K,n=200000):
    u=rng.random((n,K));ok=(u<0.95);run=np.cumprod(ok,axis=1);return float(run.sum(1).mean())
res={}
for K in (4,5): res[f'mean_accepted_all_valid_K{K}']=mean_acc(K); res[f'closed_form_K{K}']=sum(0.95**k for k in range(1,K+1))
# acceptance vs p/q: draft with p/q=0.3 should be accepted w.p. 0.3; kernel accepts w.p. 0.95 whenever mask bit set
n=100000;acc=0
mask=[np.full(V//32,0xFFFFFFFF,np.uint32)]
for _ in range(n):
    a,_=kern([7],mask,[rng.random()]);acc+=a
res['kernel_accept_rate_any_pq_if_mask_set']=acc/n; res['standard_accept_rate_pq_0.3']=0.3; res['standard_accept_rate_pq_1.0']=1.0
# tail slot
a,out=kern([1,2,3,4,5],[np.full(V//32,0xFFFFFFFF,np.uint32)]*5,[0.1]*5)
res['all_accept_out']=[x for x in out];res['unwritten_recovery_slot_is_None']=out[5] is None
# arithmetic on the paper table
tab={'pytorch':(0.244,184.2,48.2),'unfused':(0.082,22.4,86.5),'fused':(0.018,0.0,136.8)}
step_ms_per_token_unf=1000/86.5; step_ms_per_token_fus=1000/136.8
res['ms_per_token_unfused']=step_ms_per_token_unf;res['ms_per_token_fused']=step_ms_per_token_fus
res['ms_per_token_saved']=step_ms_per_token_unf-step_ms_per_token_fus
res['verif_plus_sync_saved_ms']=(0.082-0.018)+(22.4-0.0)/1000
res['ratio_saved_throughput_to_saved_verify_min']=res['ms_per_token_saved']/res['verif_plus_sync_saved_ms']
res['verify_share_of_fused_token_time']=0.018/step_ms_per_token_fus
res['latency_ratio_pytorch_over_fused']=0.244/0.018
res['velocity_ratio']=136.8/48.2
json.dump(res,open('exp53_spec_verify_port.result.json','w'),indent=1);print(json.dumps(res,indent=1))
~~~~~~~~

<div class="pb"></div>

## Vol4 exp53 spec verify port result

~~~~~~~~text
{
 "mean_accepted_all_valid_K4": 3.52402,
 "closed_form_K4": 3.52438125,
 "mean_accepted_all_valid_K5": 4.299065,
 "closed_form_K5": 4.298162187499999,
 "kernel_accept_rate_any_pq_if_mask_set": 0.94931,
 "standard_accept_rate_pq_0.3": 0.3,
 "standard_accept_rate_pq_1.0": 1.0,
 "all_accept_out": [
  1,
  2,
  3,
  4,
  5,
  null
 ],
 "unwritten_recovery_slot_is_None": true,
 "ms_per_token_unfused": 11.560693641618498,
 "ms_per_token_fused": 7.309941520467835,
 "ms_per_token_saved": 4.250752121150662,
 "verif_plus_sync_saved_ms": 0.0864,
 "ratio_saved_throughput_to_saved_verify_min": 49.19851992072525,
 "verify_share_of_fused_token_time": 0.0024624,
 "latency_ratio_pytorch_over_fused": 13.555555555555557,
 "velocity_ratio": 2.8381742738589213
}
~~~~~~~~

<div class="pb"></div>

## Vol4 exp54 contract verify port

~~~~~~~~text
import numpy as np, json
rng=np.random.default_rng(54)
VW=256;DL=4
def kernel_logit(h,Wrows,token,hdim,bd=128):
    """h:[hdim] codes0-3, Wrows[row][vocab_entry] codes0-3 for rows < hidden_words; emulates strided loop, warp0 reduce only"""
    hw_n=hdim//16; w_col=token//16; w_bit=token%16
    partial=np.zeros(bd)
    for tid in range(bd):
        a=0.0
        for hw in range(tid,hw_n,bd):
            wcode=Wrows[hw][(w_col%VW)*16+w_bit]
            for bit in range(16):
                a+=(h[hw*16+bit]-1.5)*(wcode-1.5)
        partial[tid]=a
    return partial[:32].sum(), partial.sum()   # warp-0 only (what tid0 gets) vs all threads
def run(hdim,vocab,token):
    h=rng.integers(0,4,hdim)
    Wfull=rng.integers(0,4,(hdim,vocab))          # intended [hidden_dim, vocab]
    Wrows=[Wfull[r] for r in range(hdim//16)]     # rows actually read by kernel (hw index)
    kw,ka=kernel_logit(h,[np.concatenate([w[:4096]]) if vocab>4096 else w for w in Wrows],token,hdim)
    intended=float(((h-1.5)*(Wfull[:,token]-1.5)).sum())
    return kw,ka,intended
res={}
# 1 shapes: d=4096 vocab 4096
kw,ka,it=run(4096,4096,1234)
res['d4096_v4096']=dict(kernel_tid0=kw,all_threads_sum=ka,intended_dot=it)
# fraction of hidden words that tid0 covers
for hd in (512,1024,2048,4096):
    hw=hd//16;cov=[i for i in range(hw) if (i%128)<32]
    res[f'warp0_word_coverage_d{hd}']=len(cov)/hw
# 2 aliasing at vocab 32768 (paper 495)
res['alias_tokens_per_column_at_vocab_32768']=32768/4096
res['token0_and_token4096_same_weight_index']=((0//16)%VW,0%16)==((4096//16)%VW,4096%16)
# 3 effective weight sharing: kernel logit == sum_hw (sum_bit h)*w[hw]  (all threads)
hd=1024;h=rng.integers(0,4,hd);Wr=rng.integers(0,4,(hd//16,4096));tok=777
_,all_=kernel_logit(h,Wr,tok,hd)
form=sum((h[hw*16:(hw+1)*16]-1.5).sum()*(Wr[hw][tok]-1.5) for hw in range(hd//16))
res['all_threads_equals_word_sum_formula']=abs(all_-form)<1e-9
# 4 acceptance rule + bonus
def accept(tok,target_p,draft_p):
    out=[None]*(DL+1);c=0
    for k in range(DL):
        if target_p[k]>=draft_p[k] or draft_p[k]<=0:
            out[c]=tok[k];c+=1
        else: break
    out[c]=tok[min(c,DL-1)];return c+1,out
n,o=accept([10,11,12,13],[5,-1,5,5],[1,2,1,1]); res['reject_at_k1']=dict(count=n,out=o)
n,o=accept([10,11,12,13],[5,5,5,5],[1,2,1,1]); res['all_accept']=dict(count=n,out=o)
n,o=accept([10,11,12,13],[-9,-9,-9,-9],[-1,-2,-3,-4]); res['negative_draft_values_always_accept']=dict(count=n,out=o)
# 5 scale of logit vs probability
res['max_abs_logit_d4096']=4096*1.5*1.5
res['paper_vocab_words_needed_32768']=32768//16
json.dump(res,open('exp54_contract_verify_port.result.json','w'),indent=1,default=float);print(json.dumps(res,indent=1,default=float))
~~~~~~~~

<div class="pb"></div>

## Vol4 exp54 contract verify port result

~~~~~~~~text
{
 "d4096_v4096": {
  "kernel_tid0": -5.5,
  "all_threads_sum": 32.5,
  "intended_dot": -67.5
 },
 "warp0_word_coverage_d512": 1.0,
 "warp0_word_coverage_d1024": 0.5,
 "warp0_word_coverage_d2048": 0.25,
 "warp0_word_coverage_d4096": 0.25,
 "alias_tokens_per_column_at_vocab_32768": 8.0,
 "token0_and_token4096_same_weight_index": true,
 "all_threads_equals_word_sum_formula": 1.0,
 "reject_at_k1": {
  "count": 2,
  "out": [
   10,
   11,
   null,
   null,
   null
  ]
 },
 "all_accept": {
  "count": 5,
  "out": [
   10,
   11,
   12,
   13,
   13
  ]
 },
 "negative_draft_values_always_accept": {
  "count": 5,
  "out": [
   10,
   11,
   12,
   13,
   13
  ]
 },
 "max_abs_logit_d4096": 9216.0,
 "paper_vocab_words_needed_32768": 2048
}
~~~~~~~~

<div class="pb"></div>

## Vol4 exp55 swiglu ffn port

~~~~~~~~text
import numpy as np, json
rng=np.random.default_rng(55)
def unp(w):  # uint32 words -> codes
    return np.stack([(w>>np.uint32(2*i))&3 for i in range(16)],-1)
def swish(x):
    z=np.clip(x,-6,6);return x*(0.5+0.197*z-0.004*z**3)
def kernel(x_w,Wg,Wu,Wd,hid,inter):
    hw=hid//16;iw_n=inter//16;out=np.zeros(hw,np.uint32);
    for h in range(hw):
        acc=np.zeros(16)
        for iw in range(iw_n):
            g=u=0.0
            for k in range(4):
                xw=int(x_w[k%hw]);gw=int(Wg[k][iw]);uw=int(Wu[k][iw])
                for b in range(8):
                    xv=((xw>>(2*b))&3)-1.5;gv=((gw>>(2*b))&3)-1.5;uv=((uw>>(2*b))&3)-1.5
                    g+=xv*gv;u+=xv*uv
            act=swish(np.float64(g*0.1))*u
            dw=int(Wd[iw][h])
            for b in range(16): acc[b]+=act*(((dw>>(2*b))&3)-1.5)*0.05
        w=0
        for b in range(16):
            q=int(min(max(np.round(acc[b]+1.5),0),3));w|=q<<(2*b)
        out[h]=w
    return out
def mk(hid,inter):
    hw=hid//16;iw=inter//16
    r=lambda *s: rng.integers(0,2**32,s,dtype=np.uint64).astype(np.uint32)
    return r(hw),r(hid,iw),r(hid,iw),r(inter,hw)
hid,inter=256,512
x,Wg,Wu,Wd=mk(hid,inter)
o1=kernel(x,Wg,Wu,Wd,hid,inter)
x2=x.copy();x2[4:]=rng.integers(0,2**32,len(x2)-4,dtype=np.uint64).astype(np.uint32)
o2=kernel(x2,Wg,Wu,Wd,hid,inter)
# also change upper 8 codes of the first 4 words
x3=x.copy();x3[:4]=(x3[:4]&np.uint32(0xFFFF))|(rng.integers(0,2**16,4).astype(np.uint32)<<np.uint32(16))
o3=kernel(x3,Wg,Wu,Wd,hid,inter)
# weight rows beyond 4 for gate/up are unused:
Wg2=Wg.copy();Wg2[4:]=0;Wu2=Wu.copy();Wu2[4:]=0
o4=kernel(x,Wg2,Wu2,Wd,hid,inter)
# down rows beyond inter_words unused
Wd2=Wd.copy();Wd2[inter//16:]=0
o5=kernel(x,Wg,Wu,Wd2,hid,inter)
res=dict(out_same_when_x_words_ge4_change=bool((o1==o2).all()),
 out_same_when_x_codes_8to15_change=bool((o1==o3).all()),
 out_same_when_gate_up_rows_ge4_zeroed=bool((o1==o4).all()),
 down_rows_total=inter,down_rows_read=inter//16)
# intended SwiGLU, same constants, declared layouts
def intended(x_w,Wg,Wu,Wd,hid,inter):
    xv=unp(x_w).reshape(-1)-1.5
    G=(unp(Wg).reshape(hid,inter)-1.5);U=(unp(Wu).reshape(hid,inter)-1.5);D=(unp(Wd).reshape(inter,hid)-1.5)
    g=xv@G;u=xv@U;a=swish(g*0.1)*u
    y=a@D*0.05
    return np.clip(np.round(y+1.5),0,3).astype(int).reshape(-1),y
_,y=intended(x,Wg,Wu,Wd,hid,inter)
oi=np.clip(np.round(y+1.5),0,3).astype(int)
ok=unp(o1).reshape(-1).astype(int)
res['codes_equal_fraction_vs_intended']=float((ok==oi).mean())
res['intended_code_hist']=np.bincount(oi,minlength=4).tolist();res['kernel_code_hist']=np.bincount(ok,minlength=4).tolist()
res['intended_pre_quant_std']=float(y.std())
# sigmoid poly
z=np.linspace(-6,6,12001);s=1/(1+np.exp(-z));p=0.5+0.197*z-0.004*z**3
e=np.abs(p-s);res['sigmoid_poly_max_err']=float(e.max());res['sigmoid_poly_err_at']=float(z[e.argmax()])
res['poly_at_6']=float(0.5+0.197*6-0.004*216);res['sigmoid_at_6']=float(1/(1+np.exp(-6)))
res['poly_max_value']=float(p.max());res['poly_argmax_z']=float(z[p.argmax()])
res['poly_monotone_on_pm6']=bool((np.diff(p)>=0).all())
# op counts at paper config
d,f=4096,14336
res['true_flops_per_token']=3*2*d*f
res['implied_TFLOPS_at_128p4us']=3*2*d*f/128.4e-6/1e12
res['paper_flops_at_15p2TF']=15.2e12*128.4e-6
res['ratio_paper_flops_to_true']=15.2e12*128.4e-6/(3*2*d*f)
hw=d//16;iwn=f//16
res['kernel_MACs_per_token']=hw*iwn*(4*8*2+16)
res['true_MACs_per_token']=3*d*f
res['kernel_fraction_of_true_work']=res['kernel_MACs_per_token']/res['true_MACs_per_token']
res['gate_up_MACs_redundancy_across_threads']=hw
json.dump(res,open('exp55_swiglu_ffn_port.result.json','w'),indent=1);print(json.dumps(res,indent=1))
~~~~~~~~

<div class="pb"></div>

## Vol4 exp55 swiglu ffn port result

~~~~~~~~text
{
 "out_same_when_x_words_ge4_change": true,
 "out_same_when_x_codes_8to15_change": true,
 "out_same_when_gate_up_rows_ge4_zeroed": true,
 "down_rows_total": 512,
 "down_rows_read": 32,
 "codes_equal_fraction_vs_intended": 0.0546875,
 "intended_code_hist": [
  118,
  4,
  2,
  132
 ],
 "kernel_code_hist": [
  9,
  117,
  120,
  10
 ],
 "intended_pre_quant_std": 33.7078263825616,
 "sigmoid_poly_max_err": 0.1795273768433654,
 "sigmoid_poly_err_at": 6.0,
 "poly_at_6": 0.818,
 "sigmoid_at_6": 0.9975273768433653,
 "poly_max_value": 1.032129645568,
 "poly_argmax_z": 4.052,
 "poly_monotone_on_pm6": false,
 "true_flops_per_token": 352321536,
 "implied_TFLOPS_at_128p4us": 2.7439371962616823,
 "paper_flops_at_15p2TF": 1951680000.0,
 "ratio_paper_flops_to_true": 5.539485386439732,
 "kernel_MACs_per_token": 18350080,
 "true_MACs_per_token": 176160768,
 "kernel_fraction_of_true_work": 0.10416666666666667,
 "gate_up_MACs_redundancy_across_threads": 256
}
~~~~~~~~

<div class="pb"></div>

## Vol4 exp56 dequant gemv port

~~~~~~~~text
import numpy as np, json
rng=np.random.default_rng(56)
def kern(Wp,X,sc,bs,mut=None):
    M,h=Wp.shape;Y=np.zeros(M,np.float32)
    lo=(Wp&15).astype(np.int32)-8;hi=((Wp>>4)&15).astype(np.int32)-8
    for r in range(M):
        s=sc[0] if mut=='scale0' else sc[r]
        b=bs[0] if mut=='bias0' else bs[r]
        w0=lo[r]*s+b;w1=hi[r]*s+b
        Y[r]=np.sum(w0*X[0::2]+w1*X[1::2],dtype=np.float32)
    return Y
def ref(Wp,X,sc,bs):
    M,h=Wp.shape;W=np.zeros((M,2*h),np.float64)
    W[:,0::2]=((Wp&15).astype(int)-8)*sc[:,None]+bs[:,None];W[:,1::2]=(((Wp>>4)&15).astype(int)-8)*sc[:,None]+bs[:,None]
    return W@X.astype(np.float64)
M,K=64,128
Wp=rng.integers(0,256,(M,K//2)).astype(np.uint8);X=rng.standard_normal(K).astype(np.float32)
sc=np.full(M,0.1,np.float32);bs=np.zeros(M,np.float32)
res={}
res['uniform_scale_max_err']=float(np.abs(kern(Wp,X,sc,bs)-ref(Wp,X,sc,bs)).max())
res['test_like_mutant_scale0_max_err']=float(np.abs(kern(Wp,X,sc,bs,'scale0')-ref(Wp,X,sc,bs)).max())
res['test_like_mutant_bias0_max_err']=float(np.abs(kern(Wp,X,sc,bs,'bias0')-ref(Wp,X,sc,bs)).max())
sc2=rng.uniform(0.05,0.2,M).astype(np.float32);bs2=rng.uniform(-0.3,0.3,M).astype(np.float32)
res['varied_scale_bias_max_err']=float(np.abs(kern(Wp,X,sc2,bs2)-ref(Wp,X,sc2,bs2)).max())
res['varied_mutant_scale0_max_err']=float(np.abs(kern(Wp,X,sc2,bs2,'scale0')-ref(Wp,X,sc2,bs2)).max())
res['varied_mutant_bias0_max_err']=float(np.abs(kern(Wp,X,sc2,bs2,'bias0')-ref(Wp,X,sc2,bs2)).max())
res['output_scale_for_tolerance_context']=float(np.abs(ref(Wp,X,sc,bs)).mean())
# bench arithmetic
Mb=Kb=4096
b4=Mb*Kb//2+Kb*4+Mb*4;us=128.64;bf=Mb*Kb*4+Kb*4+Mb*4;usr=167.43
res.update(kernel_bytes=b4,kernel_GBps=b4/us/1e3,kernel_frac_of_448=b4/us/1e3/448,
 ref_bytes=bf,ref_GBps=bf/usr/1e3,ref_frac_of_448=bf/usr/1e3/448,
 byte_ratio_ref_over_kernel=bf/b4,time_ratio_ref_over_kernel=usr/us,
 ideal_us_at_448=b4/448e3,headroom_over_ideal=us/(b4/448e3),
 stride_between_adjacent_threads_bytes=Kb//2)
json.dump(res,open('exp56_dequant_gemv_port.result.json','w'),indent=1);print(json.dumps(res,indent=1))
~~~~~~~~

<div class="pb"></div>

## Vol4 exp56 dequant gemv port result

~~~~~~~~text
{
 "uniform_scale_max_err": 2.2583497969463906e-06,
 "test_like_mutant_scale0_max_err": 2.2583497969463906e-06,
 "test_like_mutant_bias0_max_err": 2.2583497969463906e-06,
 "varied_scale_bias_max_err": 1.7539865950766398e-06,
 "varied_mutant_scale0_max_err": 10.90134817957918,
 "varied_mutant_bias0_max_err": 6.839398850050383,
 "output_scale_for_tolerance_context": 4.645300819704978,
 "kernel_bytes": 8421376,
 "kernel_GBps": 65.46467661691543,
 "kernel_frac_of_448": 0.1461265103056148,
 "ref_bytes": 67141632,
 "ref_GBps": 401.01315176491664,
 "ref_frac_of_448": 0.8951186423324032,
 "byte_ratio_ref_over_kernel": 7.972762645914397,
 "time_ratio_ref_over_kernel": 1.3015391791044777,
 "ideal_us_at_448": 18.797714285714285,
 "headroom_over_ideal": 6.843385214007782,
 "stride_between_adjacent_threads_bytes": 2048
}
~~~~~~~~

<div class="pb"></div>

## Vol4 exp57 syrk port

~~~~~~~~text
import numpy as np, json
rng=np.random.default_rng(57)
N=16
def kern(pack,lut,K,alpha,beta,Cin):
    nb=K//4;C=(beta*Cin if beta!=0 else np.zeros((N,N),np.float64)).astype(np.float64)
    for bk in range(nb):
        for p in range(4):
            a=np.array([lut[(int(pack[bk,r])>>(2*p))&3] for r in range(N)],np.float64)
            for idx in range(N*(N+1)//2):
                r=0;c=idx
                while c>r: c-=(r+1);r+=1
                prod=alpha*a[r]*a[c];C[r,c]+=prod
                if r!=c:C[c,r]+=prod
    return C
def unpack(pack,lut,K):
    A=np.zeros((N,K))
    for bk in range(K//4):
        for p in range(4):
            for r in range(N):A[r,bk*4+p]=lut[(int(pack[bk,r])>>(2*p))&3]
    return A
lut=np.array([-1.5,-0.5,0.5,1.5]);res={}
for K in (64,):
    pack=rng.integers(0,256,(K//4,N)).astype(np.uint8);Cin=rng.standard_normal((N,N));Cin=Cin+Cin.T
    for al,be in ((1,0),(0.5,0),(1,1),(0.5,0.25)):
        C=kern(pack,lut,K,al,be,Cin);A=unpack(pack,lut,K);R=al*A@A.T+be*Cin
        res[f'K{K}_alpha{al}_beta{be}_max_err']=float(np.abs(C-R).max())
    res['symmetric_exact']=bool(np.allclose(C,C.T))
# non-symmetric beta C input: kernel copies beta*Cin into both triangles as-is, updates both
Cn=rng.standard_normal((N,N));C=kern(pack,lut,64,1.0,1.0,Cn);A=unpack(pack,lut,64)
res['nonsymmetric_Cin_preserved_max_err']=float(np.abs(C-(A@A.T+Cn)).max())
# K not multiple of 4: tail dropped
K=62;nb=K//4;res['K62_columns_processed']=nb*4
# triangular index mapping: unique, covers all 136
seen=set()
for idx in range(136):
    r=0;c=idx
    while c>r:c-=(r+1);r+=1
    seen.add((r,c))
res['tri_map_unique']=len(seen);res['tri_map_all_c_le_r']=all(c<=r for r,c in seen)
# while-loop iterations total over 136 idx
iters=0
for idx in range(136):
    r=0;c=idx
    while c>r:c-=(r+1);r+=1;iters+=1
res['while_iterations_total_per_rank1']=iters;res['while_iterations_per_idx_avg']=iters/136
# cycle/instruction bound at paper config (MODEL)
K=64
inst_step=16*3+ (136/32)*(8+iters/136*3+8)  # load/shift/lut + per-lane tri work (approx)
res['model_warp_instr_per_rank1_step']=inst_step
res['model_warp_instr_per_update']=inst_step*K
res['model_cycles_single_warp_per_update_at_1ipc']=inst_step*K
res['model_us_single_warp_at_2.572GHz']=inst_step*K/2.572e9*1e6
res['claimed_latency_us']=0.071;res['claimed_cycles']=0.071e-6*2.572e9;res['claimed_cycles_per_rank1_step']=0.071e-6*2.572e9/K
# traffic counts
inb=N*K//4;fl=N*K*4;c=N*N*4
res['bytes_ours_beta0']=inb+c;res['bytes_fp32_beta0']=fl+c;res['ratio_beta0']=(fl+c)/(inb+c)
res['bytes_ours_beta1']=inb+2*c;res['bytes_fp32_beta1']=fl+2*c;res['ratio_beta1']=(fl+2*c)/(inb+2*c)
res['input_only_ratio']=fl/inb
res['paper_ratio']=1.94
res['claim_updates_per_s']=1.428e7;res['implied_input_GBps']=1.428e7*inb/1e9;res['implied_total_GBps_beta0']=1.428e7*(inb+c)/1e9
json.dump(res,open('exp57_syrk_port.result.json','w'),indent=1,default=float);print(json.dumps(res,indent=1,default=float))
~~~~~~~~

<div class="pb"></div>

## Vol4 exp57 syrk port result

~~~~~~~~text
{
 "K64_alpha1_beta0_max_err": 0.0,
 "K64_alpha0.5_beta0_max_err": 0.0,
 "K64_alpha1_beta1_max_err": 1.4210854715202004e-14,
 "K64_alpha0.5_beta0.25_max_err": 7.105427357601002e-15,
 "symmetric_exact": true,
 "nonsymmetric_Cin_preserved_max_err": 1.4210854715202004e-14,
 "K62_columns_processed": 60,
 "tri_map_unique": 136,
 "tri_map_all_c_le_r": true,
 "while_iterations_total_per_rank1": 1360,
 "while_iterations_per_idx_avg": 10.0,
 "model_warp_instr_per_rank1_step": 243.5,
 "model_warp_instr_per_update": 15584.0,
 "model_cycles_single_warp_per_update_at_1ipc": 15584.0,
 "model_us_single_warp_at_2.572GHz": 6.059097978227061,
 "claimed_latency_us": 0.071,
 "claimed_cycles": 182.612,
 "claimed_cycles_per_rank1_step": 2.8533125,
 "bytes_ours_beta0": 1280,
 "bytes_fp32_beta0": 5120,
 "ratio_beta0": 4.0,
 "bytes_ours_beta1": 2304,
 "bytes_fp32_beta1": 6144,
 "ratio_beta1": 2.6666666666666665,
 "input_only_ratio": 16.0,
 "paper_ratio": 1.94,
 "claim_updates_per_s": 14280000.0,
 "implied_input_GBps": 3.65568,
 "implied_total_GBps_beta0": 18.2784
}
~~~~~~~~

<div class="pb"></div>

## Vol4 exp58 serial mma port

~~~~~~~~text
import numpy as np, json
rng=np.random.default_rng(58)
def popc(x): return np.array([bin(int(v)).count('1') for v in x])
def kern(a0,a1,b0,b1,grid=4,block=64):
    N=len(a0);tot=0;stride=grid*block;C=0
    for blk in range(grid):
        for w in range(block//32):
            lanes=[]
            for l in range(32):
                idx=blk*block+w*32+l;acc=0;i=idx
                while i<N:
                    c00=bin(int(a0[i]&b0[i])).count('1');c01=bin(int(a0[i]&b1[i])).count('1')
                    c10=bin(int(a1[i]&b0[i])).count('1');c11=bin(int(a1[i]&b1[i])).count('1')
                    acc+=c00+2*(c01+c10)+4*c11;i+=stride
                lanes.append(acc)
            C+=sum(lanes)   # shfl_down reduction -> lane0 -> atomicAdd
    return C
def ref(a0,a1,b0,b1):
    s=0
    for i in range(len(a0)):
        for bit in range(32):
            a=((int(a1[i])>>bit)&1)*2+((int(a0[i])>>bit)&1);b=((int(b1[i])>>bit)&1)*2+((int(b0[i])>>bit)&1);s+=a*b
    return s
res={}
for N in (7,100,1000):
    r=lambda:rng.integers(0,2**32,N,dtype=np.uint64).astype(np.uint32)
    a0,a1,b0,b1=r(),r(),r(),r()
    res[f'N{N}_kernel_eq_scalar_dot']=bool(kern(a0,a1,b0,b1)==ref(a0,a1,b0,b1))
# int32 overflow bound: max per word 32*9
res['max_per_word']=32*9;res['int32_overflow_words']=(2**31)//(32*9);res['int32_overflow_elements']=res['int32_overflow_words']*32
# bandwidth bound if streaming from DRAM
bytes_per_word=16;words_s=448e9/bytes_per_word
res['stream_words_per_s_at_448']=words_s
res['input_bits_per_s_at_448']=448e9*8
res['and_ops_per_s_at_448_4_per_bitposition']=words_s*32*4
res['claim_bitops_per_s']=5.94e12
res['claim_over_input_bit_bound']=5.94e12/(448e9*8)
res['claim_over_and_bound']=5.94e12/(words_s*32*4)
res['min_thread_instr_per_word_model']=4+4+4+4+4  # 4 ld, 4 and, 4 popc, 4 add/mad..., loop
res['sub_clock_ns_at_2.572GHz']=1/2.572
json.dump(res,open('exp58_serial_mma_port.result.json','w'),indent=1);print(json.dumps(res,indent=1))
~~~~~~~~

<div class="pb"></div>

## Vol4 exp58 serial mma port result

~~~~~~~~text
{
 "N7_kernel_eq_scalar_dot": true,
 "N100_kernel_eq_scalar_dot": true,
 "N1000_kernel_eq_scalar_dot": true,
 "max_per_word": 288,
 "int32_overflow_words": 7456540,
 "int32_overflow_elements": 238609280,
 "stream_words_per_s_at_448": 28000000000.0,
 "input_bits_per_s_at_448": 3584000000000.0,
 "and_ops_per_s_at_448_4_per_bitposition": 3584000000000.0,
 "claim_bitops_per_s": 5940000000000.0,
 "claim_over_input_bit_bound": 1.6573660714285714,
 "claim_over_and_bound": 1.6573660714285714,
 "min_thread_instr_per_word_model": 20,
 "sub_clock_ns_at_2.572GHz": 0.38880248833592534
}
~~~~~~~~

<div class="pb"></div>

## Vol4 exp59 activations port

~~~~~~~~text
import numpy as np, json
f=np.float32
def gelu(x): x=x.astype(f);return f(0.5)*x*(f(1)+np.tanh(f(0.79788456)*(x+f(0.044715)*x*x*x)))
x=np.linspace(-10,10,2000001).astype(f)
g=gelu(x);bit0=np.abs(g)>f(0.5);bit1=g>0
code=(bit1.astype(int)<<1)|bit0.astype(int)  # sign<<1 | mag
res=dict(code_counts={str(k):int((code==k).sum()) for k in range(4)})
res['code_sign0_mag1_reachable']=int(((~bit1)&bit0).sum())
res['bit1_equals_x_gt_0_mismatches']=int((bit1!=(x>0)).sum())
xs=float(x[bit0&(x>0)].min());res['mag_threshold_x_star']=xs
res['bit0_equals_x_gt_xstar_mismatches']=int((bit0!=(x>=f(xs))).sum())
res['gelu_min']=float(g.min());res['gelu_min_abs_lt_half']=bool(abs(g.min())<0.5)
# ballot packing: tail handling
N=70;v=np.concatenate([np.linspace(-2,2,N),np.zeros(26)]).astype(f)
res['tail_words']=(N+31)//32
# throughput bounds
claim=2.14e11
res['claim_in_GBps']=claim*4/1e9;res['claim_in_out_GBps']=claim*(4+0.25)/1e9
res['ratio_in_to_448']=claim*4/448e9;res['ratio_in_out_to_448']=claim*4.25/448e9
res['max_activations_per_s_at_448']=448e9/4.25
res['claim_tiles_per_s']=claim/32;res['implied_ns_per_tile_throughput']=32/claim*1e9
res['claim_latency_ns']=2.8;res['concurrent_tiles_implied']=2.8e-9*claim/32
res['compression']=128/8
json.dump(res,open('exp59_activations_port.result.json','w'),indent=1);print(json.dumps(res,indent=1))
~~~~~~~~

<div class="pb"></div>

## Vol4 exp59 activations port result

~~~~~~~~text
{
 "code_counts": {
  "0": 1000001,
  "1": 0,
  "2": 66844,
  "3": 933156
 },
 "code_sign0_mag1_reachable": 0,
 "bit1_equals_x_gt_0_mismatches": 0,
 "mag_threshold_x_star": 0.6684499979019165,
 "bit0_equals_x_gt_xstar_mismatches": 0,
 "gelu_min": -0.17004074156284332,
 "gelu_min_abs_lt_half": true,
 "tail_words": 3,
 "claim_in_GBps": 856.0,
 "claim_in_out_GBps": 909.5,
 "ratio_in_to_448": 1.9107142857142858,
 "ratio_in_out_to_448": 2.0301339285714284,
 "max_activations_per_s_at_448": 105411764705.88235,
 "claim_tiles_per_s": 6687500000.0,
 "implied_ns_per_tile_throughput": 0.14953271028037382,
 "claim_latency_ns": 2.8,
 "concurrent_tiles_implied": 18.724999999999998,
 "compression": 16.0
}
~~~~~~~~

<div class="pb"></div>

## Vol4 exp60 bit conv port

~~~~~~~~text
import numpy as np, json
rng=np.random.default_rng(60)
M=0xFFFFFFFF
def fshr(lo,hi,k): k&=31;return ((((hi<<32)|lo)>>k)&M)
def kern(inw,filt,N,K):
    out=[]
    for i in range(N):
        cur=inw[i];nxt=inw[i+1] if i+1<N else 0;s=0
        for k in range(K):
            sh=fshr(int(cur),int(nxt),k);m=(~(sh^int(filt[k])))&M;mc=bin(m).count('1');s+=mc-(32-mc)
        out.append(s)
    return out
def ref(inw,filt,N,K):
    bits=[]
    for w in inw: bits+= [(int(w)>>b)&1 for b in range(32)]
    bits+= [0]*64
    out=[]
    for i in range(N):
        s=0
        for k in range(K):
            for j in range(32):
                a=bits[i*32+k+j];f=(int(filt[k])>>j)&1;s+= 1 if a==f else -1
        out.append(s)
    return out
res={}
for N,K in ((8,4),(40,16),(10,31)):
    inw=rng.integers(0,2**32,N,dtype=np.uint64);filt=rng.integers(0,2**32,K,dtype=np.uint64)
    res[f'N{N}_K{K}_equal_to_bit_reference']=kern(inw,filt,N,K)==ref(inw,filt,N,K)
# K>32 wraps shift
inw=rng.integers(0,2**32,6,dtype=np.uint64);filt=rng.integers(0,2**32,40,dtype=np.uint64)
res['K40_equals_bit_reference']=kern(inw,filt,6,40)==ref(inw,filt,6,40)
# at K=16: what is output? number of distinct summed windows
res['outputs_per_word']=1
# paper arithmetic
N=1048576;K=16;t=0.14e-3;claim=1.42e13
res['claim_ops_in_run']=claim*t
res['NxK']=N*K;res['ratio_claim_to_NxK']=claim*t/(N*K)
res['bitcomparisons_if_N_words']=N*K*32;res['ratio_claim_to_bitcmp_words']=claim*t/(N*K*32)
nw=N//32;res['bitcomparisons_if_N_bits']=nw*K*32;res['ratio_claim_to_bitcmp_bits']=claim*t/(nw*K*32)
res['actual_rate_words_reading_bitcmp_per_s']=N*K*32/t
res['bytes_in_if_words_MB']=N*4/1e6;res['GBps_if_words']=(N*4*2)/t/1e9
res['model_warp_instr_if_words']=N*K*8/32;res['model_us_issue_bound']=N*K*8/32/(144*2.572e9)*1e6
json.dump(res,open('exp60_bit_conv_port.result.json','w'),indent=1);print(json.dumps(res,indent=1))
~~~~~~~~

<div class="pb"></div>

## Vol4 exp60 bit conv port result

~~~~~~~~text
{
 "N8_K4_equal_to_bit_reference": true,
 "N40_K16_equal_to_bit_reference": true,
 "N10_K31_equal_to_bit_reference": true,
 "K40_equals_bit_reference": false,
 "outputs_per_word": 1,
 "claim_ops_in_run": 1987999999.9999998,
 "NxK": 16777216,
 "ratio_claim_to_NxK": 118.49403381347655,
 "bitcomparisons_if_N_words": 536870912,
 "ratio_claim_to_bitcmp_words": 3.702938556671142,
 "bitcomparisons_if_N_bits": 16777216,
 "ratio_claim_to_bitcmp_bits": 118.49403381347655,
 "actual_rate_words_reading_bitcmp_per_s": 3834792228571.4287,
 "bytes_in_if_words_MB": 4.194304,
 "GBps_if_words": 59.91862857142857,
 "model_warp_instr_if_words": 4194304.0,
 "model_us_issue_bound": 11.324693278036978
}
~~~~~~~~

<div class="pb"></div>

## Vol4 exp61 cross layer mixer port

~~~~~~~~text
import numpy as np, json
rng=np.random.default_rng(61)
f=np.float32
def sig(x):
    z=np.clip(x,-6,6);return f(0.5)+f(0.197)*z-f(0.004)*z**3
z=np.linspace(-20,20,400001).astype(f);a=sig(z)
res=dict(alpha_max=float(a.max()),alpha_argmax=float(z[a.argmax()]),alpha_min=float(a.min()),alpha_argmin=float(z[a.argmin()]),
 z_range_alpha_gt1=[float(z[a>1].min()),float(z[a>1].max())],z_range_alpha_lt0=[float(z[a<0].min()),float(z[a<0].max())],
 alpha_at_pm6=[float(sig(f(6))),float(sig(f(-6)))],alpha_at_pm20=[float(sig(f(20))),float(sig(f(-20)))])
# output effect: mixed outside [-1.5,1.5]? clamp after round
cv=np.array([-1.5,-0.5,0.5,1.5]);sv=cv.copy()
over=0;tot=0;chg=0
for c in cv:
    for s in sv:
        for zz in np.linspace(-8,8,1601):
            al=float(sig(f(zz)));m=al*c+(1-al)*s;tot+=1
            if m>1.5 or m<-1.5: over+=1
            # alpha clamped to [0,1] counterpart
            alc=min(max(al,0),1);mc=alc*c+(1-alc)*s
            if int(np.clip(np.round(m+1.5),0,3))!=int(np.clip(np.round(mc+1.5),0,3)): chg+=1
res['mixed_outside_range_cases']=over;res['cases']=tot;res['quantised_code_differs_from_clamped_alpha_cases']=chg
# launcher coverage
def covered(hidden_dim):
    wpt=hidden_dim//16;block=128 if wpt>128 else wpt
    return min(wpt,block)/wpt,wpt,block
for d in (1024,2048,4096,8192):
    c,w,b=covered(d);res[f'hidden{d}']=dict(words=w,block=b,fraction_words_written=c)
# arithmetic on paper config
d=4096;B=64;w=d//16;by=B*w*4*3+B*d*4*2  # tokens each read gate w,b (from L2/global) counted per block
res['paper_bytes_in_out_packed']=B*w*4*3;res['paper_gate_bytes_per_block']=d*8;res['paper_bytes_total_with_gate_per_block']=by
res['GBps_packed_only_at_1.42us']=B*w*4*3/1.42e-6/1e9;res['GBps_with_gate']=by/1.42e-6/1e9
res['repo_log_slerp_us_range']=[2.38,2.58]
json.dump(res,open('exp61_cross_layer_mixer_port.result.json','w'),indent=1);print(json.dumps(res,indent=1))
~~~~~~~~

<div class="pb"></div>

## Vol4 exp61 cross layer mixer port result

~~~~~~~~text
{
 "alpha_max": 1.0321296453475952,
 "alpha_argmax": 4.05019998550415,
 "alpha_min": -0.032129645347595215,
 "alpha_argmin": -4.052000045776367,
 "z_range_alpha_gt1": [
  3.209199905395508,
  4.8394999504089355
 ],
 "z_range_alpha_lt0": [
  -4.8394999504089355,
  -3.209199905395508
 ],
 "alpha_at_pm6": [
  0.8179998993873596,
  0.18200010061264038
 ],
 "alpha_at_pm20": [
  0.8179998993873596,
  0.18200010061264038
 ],
 "mixed_outside_range_cases": 1956,
 "cases": 25616,
 "quantised_code_differs_from_clamped_alpha_cases": 0,
 "hidden1024": {
  "words": 64,
  "block": 64,
  "fraction_words_written": 1.0
 },
 "hidden2048": {
  "words": 128,
  "block": 128,
  "fraction_words_written": 1.0
 },
 "hidden4096": {
  "words": 256,
  "block": 128,
  "fraction_words_written": 0.5
 },
 "hidden8192": {
  "words": 512,
  "block": 128,
  "fraction_words_written": 0.25
 },
 "paper_bytes_in_out_packed": 196608,
 "paper_gate_bytes_per_block": 32768,
 "paper_bytes_total_with_gate_per_block": 2293760,
 "GBps_packed_only_at_1.42us": 138.456338028169,
 "GBps_with_gate": 1615.323943661972,
 "repo_log_slerp_us_range": [
  2.38,
  2.58
 ]
}
~~~~~~~~

<div class="pb"></div>

## Vol4 exp62 bit ffn port

~~~~~~~~text
import numpy as np, json
rng=np.random.default_rng(62)
def popc(a): return np.array([bin(int(v)).count('1') for v in np.ravel(a)]).reshape(np.shape(a))
def kern(x,Wg,Wu,Wd,hw,F,fw,D):
    tb=hw*32;sw=np.zeros(F,np.float16)
    for f in range(F):
        gp=sum(bin(int(x[w])^int(Wg[f][w])).count('1') for w in range(hw))
        up=sum(bin(int(x[w])^int(Wu[f][w])).count('1') for w in range(hw))
        g=1-2*gp/tb;u=1-2*up/tb;sw[f]=np.float16((g/(1+np.exp(-g)))*u)
    out=np.zeros(D,np.float16)
    for d in range(D):
        a=0.0
        for f in range(F):
            s=1.0 if (int(Wd[d][f//32])>>(f%32))&1 else -1.0
            a+=float(sw[f])*s
        out[d]=np.float16(a*0.015625)
    return out
def ref(xb,Gb,Ub,Db,D):
    g=(Gb==xb).mean(1)*2-1  # 1-2*ham/total == 2*match-1
    u=(Ub==xb).mean(1)*2-1
    sw=g/(1+np.exp(-g))*u
    return (np.where(Db==1,1.0,-1.0)@sw)*0.015625
hw,F,D=4,64,32;fw=F//32
r=lambda *s: rng.integers(0,2**32,s,dtype=np.uint64).astype(np.uint32)
x=r(hw);Wg=r(F,hw);Wu=r(F,hw);Wd=r(D,fw)
bits=lambda a: np.array([[(int(w)>>i)&1 for w in row for i in range(32)] for row in np.atleast_2d(a)])
xb=bits(x)[0];Gb=bits(Wg);Ub=bits(Wu);Db=bits(Wd)
res={'max_abs_err_vs_reference':float(np.abs(kern(x,Wg,Wu,Wd,hw,F,fw,D).astype(float)-ref(xb,Gb,Ub,Db,D)).max())}
res['output_abs_max_in_example']=float(np.abs(ref(xb,Gb,Ub,Db,D)).max())
# paper config arithmetic
B=16;H=4096;Fd=11008;hw=H//32;fw=Fd//32
ph1_iter=Fd*hw*2;ph2_iter=H*Fd
res.update(blocks=B,ph1_iters_per_block=ph1_iter,ph2_iters_per_block=ph2_iter)
for ipi in (4,6,10):
    warp_instr=(ph1_iter*4+ph2_iter*ipi)/32
    cyc=warp_instr/4   # 4 schedulers per SM, 1 warp-instr/cycle each (assumption)
    res[f'model_ms_per_block_at_{ipi}_instr_per_down_iter']=cyc/2.572e9*1e3
res['claim_ms']=0.161
res['ratio_floor4_to_claim']=res['model_ms_per_block_at_4_instr_per_down_iter']/0.161
# bytes
wb=Fd*hw*4*2+H*fw*4
res['weight_bytes_MB']=wb/1e6;res['claim_bytes_MB']=0.071*448e9*0.161e-3/1e6
res['weights_GBps_at_claim_time']=wb/0.161e-3/1e9;res['weights_frac_448']=wb/0.161e-3/1e9/448
res['torch_fp16_weight_bytes_MB']=3*H*Fd*2/1e6;res['torch_min_ms_at_448']=3*H*Fd*2/448e9*1e3
res['torch_claim_bytes_MB']=0.882*448e9*1.428e-3/1e6
res['speedup']=1.428/0.161
res['scale_0.015625_equals_1_over_sqrt_4096']=bool(abs(0.015625-1/np.sqrt(4096))<1e-12)
res['scale_if_hidden_2048']=1/np.sqrt(2048)
res['shared_bytes_paper']=Fd*2;res['max_ffn_for_48KB_shared']=48*1024//2
json.dump(res,open('exp62_bit_ffn_port.result.json','w'),indent=1);print(json.dumps(res,indent=1))
~~~~~~~~

<div class="pb"></div>

## Vol4 exp62 bit ffn port result

~~~~~~~~text
{
 "max_abs_err_vs_reference": 3.4234479687352513e-07,
 "output_abs_max_in_example": 0.000982626890695311,
 "blocks": 16,
 "ph1_iters_per_block": 2818048,
 "ph2_iters_per_block": 45088768,
 "model_ms_per_block_at_4_instr_per_down_iter": 0.5820715396578539,
 "model_ms_per_block_at_6_instr_per_down_iter": 0.8559875583203732,
 "model_ms_per_block_at_10_instr_per_down_iter": 1.403819595645412,
 "claim_ms": 0.161,
 "ratio_floor4_to_claim": 3.6153511779990923,
 "weight_bytes_MB": 16.908288,
 "claim_bytes_MB": 5.121088,
 "weights_GBps_at_claim_time": 105.02042236024845,
 "weights_frac_448": 0.23442058562555457,
 "torch_fp16_weight_bytes_MB": 270.532608,
 "torch_min_ms_at_448": 0.6038674285714286,
 "torch_claim_bytes_MB": 564.254208,
 "speedup": 8.869565217391303,
 "scale_0.015625_equals_1_over_sqrt_4096": true,
 "scale_if_hidden_2048": 0.022097086912079608,
 "shared_bytes_paper": 22016,
 "max_ffn_for_48KB_shared": 24576
}
~~~~~~~~

<div class="pb"></div>

## Vol4 exp63 transpose plq port

~~~~~~~~text
import numpy as np, json
T=16
def kernel(inp):
    R,C=inp.shape; out=np.zeros((C,R),dtype=inp.dtype)
    for by in range((R+T-1)//T):
        for bx in range((C+T-1)//T):
            tile=np.zeros((T,T+1),dtype=inp.dtype)
            for ty in range(T):
                for tx in range(T):
                    r=by*T+ty;c=bx*T+tx
                    if r<R and c<C: tile[ty,tx]=inp[r,c]
            for ty in range(T):
                for tx in range(T):
                    ro=bx*T+ty;co=by*T+tx
                    if ro<C and co<R: out[ro,co]=tile[tx,ty]
    return out
rng=np.random.default_rng(0);res={}
for R,C in [(16,16),(32,48),(37,53),(5,70),(64,64)]:
    a=rng.integers(0,256,(R,C),dtype=np.uint8)
    res[f"{R}x{C}"]=float((kernel(a)!=a.T).mean())
print(res);json.dump(res,open("exp63_transpose_plq_port.result.json","w"))
~~~~~~~~

<div class="pb"></div>

## Vol4 exp63 transpose plq port result

~~~~~~~~text
{"16x16": 0.0, "32x48": 0.0, "37x53": 0.0, "5x70": 0.0, "64x64": 0.0}
~~~~~~~~

## Vol4 exp64 iouring bench arith

~~~~~~~~text
import json
MiB=1<<20
# committed result: reproducible_iouring_hardware_benchmark.json (repo d35ba31)
ck={1:25.49,4:115.95,16:1182.54,64:1482.88}   # latency_us
rep={1:39228.45,4:34498.67,16:13530.2,64:43159.37}
out={}
for s,l in ck.items():
    read_mib=min(s,16)
    out[f"ck_{s}MB"]=dict(reported_mb_s=rep[s],recomputed_from_size=round(s/(l/1e6),2),
        bytes_actually_read_mib=read_mib,corrected_mib_s=round(read_mib/(l/1e6),1),
        overstatement=round(s/read_mib,2))
paper={1:(98.79,10122.61),4:(192.10,20822.62),16:(2846.24,5621.46),64:(2254.13,28392.35)}
for s,(l,b) in paper.items():
    out[f"paper597_{s}MB"]=dict(latency_us=l,reported=b,size_over_latency=round(s/(l/1e6),2),
        committed_latency_us=ck[s],ratio_paper_to_committed=round(l/ck[s],2))
gs={16:(228.58,273.42),64:(408.3,612.29),256:(1492.89,669.84),1024:(3392.39,1179.11)}
for n,(l,b) in gs.items():
    tb=n*4096
    out[f"gs_{n}"]=dict(recomputed_mib_s=round(tb/MiB/(l/1e6),2),reported=b,gb_s_decimal=round(tb/(l/1e6)/1e9,3))
out["pcie4_x4_ceiling_gb_s"]=round(16e9*4*128/130/8/1e9,3)
out["paper594_claim_gb_s"]=10.6
out["paper594_over_ceiling"]=round(10.6/out["pcie4_x4_ceiling_gb_s"],2)
out["paper594_over_committed_max"]=round(10.6/out["gs_1024"]["gb_s_decimal"],2)
dr=[2.135,0.903,0,1.719,2.33,1.816]
out["direct_read_max_gb_s"]=max(dr)
out["direct_read_bytes_check"]=round(4294967296/2.0117/1e9,3)
print(json.dumps(out,indent=1));json.dump(out,open("exp64_iouring_bench_arith.result.json","w"),indent=1)
~~~~~~~~

## Vol4 exp64 iouring bench arith result

~~~~~~~~text
{
 "ck_1MB": {
  "reported_mb_s": 39228.45,
  "recomputed_from_size": 39231.07,
  "bytes_actually_read_mib": 1,
  "corrected_mib_s": 39231.1,
  "overstatement": 1.0
 },
 "ck_4MB": {
  "reported_mb_s": 34498.67,
  "recomputed_from_size": 34497.63,
  "bytes_actually_read_mib": 4,
  "corrected_mib_s": 34497.6,
  "overstatement": 1.0
 },
 "ck_16MB": {
  "reported_mb_s": 13530.2,
  "recomputed_from_size": 13530.2,
  "bytes_actually_read_mib": 16,
  "corrected_mib_s": 13530.2,
  "overstatement": 1.0
 },
 "ck_64MB": {
  "reported_mb_s": 43159.37,
  "recomputed_from_size": 43159.26,
  "bytes_actually_read_mib": 16,
  "corrected_mib_s": 10789.8,
  "overstatement": 4.0
 },
 "paper597_1MB": {
  "latency_us": 98.79,
  "reported": 10122.61,
  "size_over_latency": 10122.48,
  "committed_latency_us": 25.49,
  "ratio_paper_to_committed": 3.88
 },
 "paper597_4MB": {
  "latency_us": 192.1,
  "reported": 20822.62,
  "size_over_latency": 20822.49,
  "committed_latency_us": 115.95,
  "ratio_paper_to_committed": 1.66
 },
 "paper597_16MB": {
  "latency_us": 2846.24,
  "reported": 5621.46,
  "size_over_latency": 5621.45,
  "committed_latency_us": 1182.54,
  "ratio_paper_to_committed": 2.41
 },
 "paper597_64MB": {
  "latency_us": 2254.13,
  "reported": 28392.35,
  "size_over_latency": 28392.33,
  "committed_latency_us": 1482.88,
  "ratio_paper_to_committed": 1.52
 },
 "gs_16": {
  "recomputed_mib_s": 273.43,
  "reported": 273.42,
  "gb_s_decimal": 0.287
 },
 "gs_64": {
  "recomputed_mib_s": 612.29,
  "reported": 612.29,
  "gb_s_decimal": 0.642
 },
 "gs_256": {
  "recomputed_mib_s": 669.84,
  "reported": 669.84,
  "gb_s_decimal": 0.702
 },
 "gs_1024": {
  "recomputed_mib_s": 1179.11,
  "reported": 1179.11,
  "gb_s_decimal": 1.236
 },
 "pcie4_x4_ceiling_gb_s": 7.877,
 "paper594_claim_gb_s": 10.6,
 "paper594_over_ceiling": 1.35,
 "paper594_over_committed_max": 8.58,
 "direct_read_max_gb_s": 2.33,
 "direct_read_bytes_check": 2.135
}
~~~~~~~~

## Vol4 exp65 iouring direct arith

~~~~~~~~text
import json,math
r=json.load(open("/downloads/imf/benchmark_results/iouring_direct_read.json"))["results"]
out={"rows":[{k:x[k] for k in("req_direct","req_fixed","req_sqpoll","qd","rc","direct_active","fixed_active","sqpoll_active","GB_per_s","seconds","verified","corrupt")} for x in r]}
out["bytes_per_row"]=4096*(1<<20)
out["recomputed_gb_s"]=[round(x["bytes"]/x["seconds"]/1e9,3) if x["seconds"] else 0 for x in r]
out["sampled_bytes_per_block"]=math.ceil((1<<20)/509)
out["sampled_fraction"]=round(out["sampled_bytes_per_block"]/(1<<20),5)
mx=max(x["GB_per_s"] for x in r)
out["max_gb_s"]=mx
out["paper594_10_6_over_max"]=round(10.6/mx,2)
out["paper594_5_1_readv_claim_over_max"]=round(5.1/mx,2)
out["fixed_requested_not_active_rows"]=[i for i,x in enumerate(r) if x["req_fixed"] and x["rc"]==0 and not x["fixed_active"]]
out["fixed_buffer_bytes_qd32_mib"]=32
out["failed_rows"]=[i for i,x in enumerate(r) if x["rc"]!=0]
print(json.dumps(out,indent=1));json.dump(out,open("exp65_iouring_direct_arith.result.json","w"),indent=1)
~~~~~~~~

## Vol4 exp65 iouring direct arith result

~~~~~~~~text
{
 "rows": [
  {
   "req_direct": 0,
   "req_fixed": 0,
   "req_sqpoll": 0,
   "qd": 8,
   "rc": 0,
   "direct_active": 0,
   "fixed_active": 0,
   "sqpoll_active": 0,
   "GB_per_s": 2.135,
   "seconds": 2.0117,
   "verified": 4096,
   "corrupt": 0
  },
  {
   "req_direct": 1,
   "req_fixed": 0,
   "req_sqpoll": 0,
   "qd": 1,
   "rc": 0,
   "direct_active": 1,
   "fixed_active": 0,
   "sqpoll_active": 0,
   "GB_per_s": 0.903,
   "seconds": 4.7554,
   "verified": 4096,
   "corrupt": 0
  },
  {
   "req_direct": 1,
   "req_fixed": 0,
   "req_sqpoll": 0,
   "qd": 8,
   "rc": -2,
   "direct_active": 0,
   "fixed_active": 0,
   "sqpoll_active": 0,
   "GB_per_s": 0,
   "seconds": 0.0,
   "verified": 0,
   "corrupt": 0
  },
  {
   "req_direct": 1,
   "req_fixed": 1,
   "req_sqpoll": 0,
   "qd": 8,
   "rc": 0,
   "direct_active": 1,
   "fixed_active": 1,
   "sqpoll_active": 0,
   "GB_per_s": 1.719,
   "seconds": 2.4988,
   "verified": 4096,
   "corrupt": 0
  },
  {
   "req_direct": 1,
   "req_fixed": 1,
   "req_sqpoll": 1,
   "qd": 8,
   "rc": 0,
   "direct_active": 1,
   "fixed_active": 1,
   "sqpoll_active": 1,
   "GB_per_s": 2.33,
   "seconds": 1.8433,
   "verified": 4096,
   "corrupt": 0
  },
  {
   "req_direct": 1,
   "req_fixed": 1,
   "req_sqpoll": 1,
   "qd": 32,
   "rc": 0,
   "direct_active": 1,
   "fixed_active": 0,
   "sqpoll_active": 1,
   "GB_per_s": 1.816,
   "seconds": 2.3648,
   "verified": 4096,
   "corrupt": 0
  }
 ],
 "bytes_per_row": 4294967296,
 "recomputed_gb_s": [
  2.135,
  0.903,
  0,
  1.719,
  2.33,
  1.816
 ],
 "sampled_bytes_per_block": 2061,
 "sampled_fraction": 0.00197,
 "max_gb_s": 2.33,
 "paper594_10_6_over_max": 4.55,
 "paper594_5_1_readv_claim_over_max": 2.19,
 "fixed_requested_not_active_rows": [
  5
 ],
 "fixed_buffer_bytes_qd32_mib": 32,
 "failed_rows": [
  2
 ]
}
~~~~~~~~

## Vol4 exp66 iouring sim stress arith

~~~~~~~~text
import json
d=json.load(open("/downloads/imf/benchmark_results/iouring_dma_benchmark.json"))
s=json.load(open("/downloads/imf/docs/benchmarks/iouring_stress_test_report.json"))
MiB=1<<20
o={}
o["posix_ms"]=d["posix"]["latency_ms"];o["ring_arm_ms"]=d["iouring"]["latency_ms"]
o["speedup_recomputed"]=round(d["posix"]["latency_ms"]/d["iouring"]["latency_ms"],4)
o["posix_mib_s_recomputed"]=round(32/(d["posix"]["latency_ms"]/1e3),1)
o["posix_calls"]=32*MiB//(64*1024); o["ring_arm_calls"]=32*MiB//(64*1024*64)
o["posix_us_per_call"]=round(d["posix"]["latency_ms"]*1e3/o["posix_calls"],2)
o["ring_arm_us_per_call"]=round(d["iouring"]["latency_ms"]*1e3/o["ring_arm_calls"],1)
o["ring_arm_bytes_per_call_mib"]=4
for k in("p50_us","p95_us","p99_us","max_us"):
    o["stress_"+k+"_gb_s_if_64KiB"]=round(65536/(s[k]*1e-6)/1e9,2)
o["pcie4_x4_ceiling_gb_s"]=7.877
o["stress_p50_over_ceiling"]=round(o["stress_p50_us_gb_s_if_64KiB"]/7.877,2) if False else round(65536/(s["p50_us"]*1e-6)/1e9/7.877,2)
o["stress_max_over_p50"]=round(s["max_us"]/s["p50_us"],2)
o["stress_distinct_file_bytes"]=65536
print(json.dumps(o,indent=1));json.dump(o,open("exp66_iouring_sim_stress_arith.result.json","w"),indent=1)
~~~~~~~~

## Vol4 exp66 iouring sim stress arith result

~~~~~~~~text
{
 "posix_ms": 4.7473907470703125,
 "ring_arm_ms": 6.848573684692383,
 "speedup_recomputed": 0.6932,
 "posix_mib_s_recomputed": 6740.5,
 "posix_calls": 512,
 "ring_arm_calls": 8,
 "posix_us_per_call": 9.27,
 "ring_arm_us_per_call": 856.1,
 "ring_arm_bytes_per_call_mib": 4,
 "stress_p50_us_gb_s_if_64KiB": 8.15,
 "stress_p95_us_gb_s_if_64KiB": 7.71,
 "stress_p99_us_gb_s_if_64KiB": 6.34,
 "stress_max_us_gb_s_if_64KiB": 1.15,
 "pcie4_x4_ceiling_gb_s": 7.877,
 "stress_p50_over_ceiling": 1.03,
 "stress_max_over_p50": 7.06,
 "stress_distinct_file_bytes": 65536
}
~~~~~~~~

## Vol4 exp67 fixed buffer paper arith

~~~~~~~~text
# arithmetic on paper 427's table (figures typed from the paper, d35ba31)
import json
MiB=1<<20
rows=[(64*1024,14.2,8.6,39.4,6.92),(256*1024,38.1,26.4,30.7,7.18),(MiB,148.5,112.2,24.4,7.24)]
o={}
for sz,u,f,red,bw in rows:
    o[f"{sz//1024}KiB"]=dict(red_recomputed=round((u-f)/u*100,2),red_paper=red,gb_s_from_fixed_latency=round(sz/(f*1e-6)/1e9,2),gb_s_from_unreg_latency=round(sz/(u*1e-6)/1e9,2),paper_bw=bw,fixed_over_pcie4x4=round(sz/(f*1e-6)/1e9/7.877,2))
print(json.dumps(o));json.dump(o,open("exp67_fixed_buffer_paper_arith.result.json","w"),indent=1)
~~~~~~~~

## Vol4 exp67 fixed buffer paper arith result

~~~~~~~~text
{
 "64KiB": {
  "red_recomputed": 39.44,
  "red_paper": 39.4,
  "gb_s_from_fixed_latency": 7.62,
  "gb_s_from_unreg_latency": 4.62,
  "paper_bw": 6.92,
  "fixed_over_pcie4x4": 0.97
 },
 "256KiB": {
  "red_recomputed": 30.71,
  "red_paper": 30.7,
  "gb_s_from_fixed_latency": 9.93,
  "gb_s_from_unreg_latency": 6.88,
  "paper_bw": 7.18,
  "fixed_over_pcie4x4": 1.26
 },
 "1024KiB": {
  "red_recomputed": 24.44,
  "red_paper": 24.4,
  "gb_s_from_fixed_latency": 9.35,
  "gb_s_from_unreg_latency": 7.06,
  "paper_bw": 7.24,
  "fixed_over_pcie4x4": 1.19
 }
}
~~~~~~~~

## Vol4 exp68 fixed buffer bench bytes

~~~~~~~~text
# bytes counted vs bytes read by benchmark_iouring_fixed_buffers.py (readinto 65536-byte buffer per file)
import os,json
os.chdir("/downloads/imf/dist/parquet_lake")
s=[os.path.getsize(f) for f in os.listdir('.') if f.endswith('.parquet')];cap=65536
o=dict(files=len(s),total_bytes=sum(s),min=min(s),max=max(s),files_over_64KiB=sum(x>cap for x in s),bytes_read_per_pass=sum(min(x,cap) for x in s))
o["counted_over_read"]=round(o["total_bytes"]/o["bytes_read_per_pass"],2)
print(o);json.dump(o,open("/downloads/vol4/expansion/experiments/exp68_fixed_buffer_bench_bytes.result.json","w"),indent=1)
~~~~~~~~

## Vol4 exp68 fixed buffer bench bytes result

~~~~~~~~text
{
 "files": 75,
 "total_bytes": 367932,
 "min": 4068,
 "max": 7470,
 "files_over_64KiB": 0,
 "bytes_read_per_pass": 367932,
 "counted_over_read": 1.0
}
~~~~~~~~

## Vol4 exp69 cq polling paper arith

~~~~~~~~text
# paper 434 table typed from the paper (d35ba31); repo manual figure 13,586 IOPS QD1 O_DIRECT
import json
rows=[(4096,8.8,3.4,61.4),(16384,11.4,4.9,57.0),(65536,18.2,8.1,55.5)]
o={}
for sz,a,b,r in rows:
    o[f"{sz//1024}KB"]=dict(red=round((a-b)/a*100,2),paper=r,gb_s_polled=round(sz/(b*1e-6)/1e9,2),gb_s_irq=round(sz/(a*1e-6)/1e9,2),polled_over_pcie4x4=round(sz/(b*1e-6)/1e9/7.877,2))
o["manual_qd1_odirect_us"]=round(1e6/13586,1)
o["paper_4KB_polled_vs_manual_qd1"]=round(o["manual_qd1_odirect_us"]/3.4,1)
print(json.dumps(o));json.dump(o,open("exp69_cq_polling_paper_arith.result.json","w"),indent=1)
~~~~~~~~

## Vol4 exp69 cq polling paper arith result

~~~~~~~~text
{
 "4KB": {
  "red": 61.36,
  "paper": 61.4,
  "gb_s_polled": 1.2,
  "gb_s_irq": 0.47,
  "polled_over_pcie4x4": 0.15
 },
 "16KB": {
  "red": 57.02,
  "paper": 57.0,
  "gb_s_polled": 3.34,
  "gb_s_irq": 1.44,
  "polled_over_pcie4x4": 0.42
 },
 "64KB": {
  "red": 55.49,
  "paper": 55.5,
  "gb_s_polled": 8.09,
  "gb_s_irq": 3.6,
  "polled_over_pcie4x4": 1.03
 },
 "manual_qd1_odirect_us": 73.6,
 "paper_4KB_polled_vs_manual_qd1": 21.6
}
~~~~~~~~

## Vol4 exp70 subbit fidelity arith

~~~~~~~~text
# arithmetic on constants typed into scripts/benchmark_subbit_quantization_fidelity.py (d35ba31)
import math,json
b,p,l=2.1450,2.1582,2.1524
o={"ppl_base":math.exp(b),"ppl_plq":math.exp(p),"ppl_leech":math.exp(l)}
o["delta_plq"]=o["ppl_plq"]-o["ppl_base"];o["delta_leech"]=o["ppl_leech"]-o["ppl_base"]
o["docstring_threshold"]=0.05;o["coded_threshold"]=0.20
o["plq_pass_at_0.05"]=o["delta_plq"]<0.05;o["leech_pass_at_0.05"]=o["delta_leech"]<0.05
o["plq_pass_at_0.20"]=o["delta_plq"]<0.20
# vram constants vs parameter counts
o["fp16_weights_mb_for_1.14B"]=1.14e9*2/1e6
o["fp16_weights_mib_for_1.14B"]=1.14e9*2/(1<<20)
o["vram_claimed_mb_base"]=1450.0
o["bits_per_weight_70B_at_3480MB"]=3480e6*8/70e9
o["bits_per_weight_100B_at_3520MB"]=3520e6*8/100e9
o["gb_for_70B_at_1.25_bits"]=70e9*1.25/8/1e9
o["repo_inventory_70b_plq_file_elements"]=2.58e9
o["bits_per_element_3480MB_over_2.58B"]=3480e6*8/2.58e9
o={k:(round(v,4) if isinstance(v,float) else v) for k,v in o.items()}
print(json.dumps(o,indent=1));json.dump(o,open("exp70_subbit_fidelity_arith.result.json","w"),indent=1)
~~~~~~~~

## Vol4 exp70 subbit fidelity arith result

~~~~~~~~text
{
 "ppl_base": 8.542,
 "ppl_plq": 8.6555,
 "ppl_leech": 8.6055,
 "delta_plq": 0.1135,
 "delta_leech": 0.0634,
 "docstring_threshold": 0.05,
 "coded_threshold": 0.2,
 "plq_pass_at_0.05": false,
 "leech_pass_at_0.05": false,
 "plq_pass_at_0.20": true,
 "fp16_weights_mb_for_1.14B": 2280.0,
 "fp16_weights_mib_for_1.14B": 2174.3774,
 "vram_claimed_mb_base": 1450.0,
 "bits_per_weight_70B_at_3480MB": 0.3977,
 "bits_per_weight_100B_at_3520MB": 0.2816,
 "gb_for_70B_at_1.25_bits": 10.9375,
 "repo_inventory_70b_plq_file_elements": 2580000000.0,
 "bits_per_element_3480MB_over_2.58B": 10.7907
}
~~~~~~~~

## Vol4 exp71 soliton ablation stats

~~~~~~~~text
import json,statistics as st,math
r=json.load(open("/downloads/imf/benchmark_results/soliton_downstream_metric.json"))
w=r["model_with_soliton"]["losses"];wo=r["model_without_soliton"]["losses"]
d=[a-b for a,b in zip(wo,w)]  # positive = soliton lower loss
o=dict(paired_diff=[round(x,5) for x in d],mean_diff=round(st.mean(d),5),sd_diff=round(st.stdev(d),5))
o["t_paired"]=round(st.mean(d)/(st.stdev(d)/math.sqrt(len(d))),3)
o["t_crit_two_sided_0.05_df2"]=4.303
o["sd_across_seeds_with"]=round(st.stdev(w),5);o["sd_across_seeds_without"]=round(st.stdev(wo),5)
o["mean_delta_pct_recomputed"]=round((st.mean(wo)-st.mean(w))/st.mean(wo)*100,4)
o["seeds_where_soliton_lower"]=sum(x>0 for x in d)
n=50000;train=int(n*0.8);held=n-train
o["train_tokens"]=train;o["held_tokens"]=held
o["train_batches"]=(train-1)//(16*128);o["held_batches"]=(held-1)//(16*128)
o["held_tokens_evaluated"]=o["held_batches"]*16*128
o["epochs_200_steps"]=round(200/o["train_batches"],2)
print(json.dumps(o,indent=1));json.dump(o,open("exp71_soliton_ablation_stats.result.json","w"),indent=1)
~~~~~~~~

## Vol4 exp71 soliton ablation stats result

~~~~~~~~text
{
 "paired_diff": [
  0.00081,
  -0.00061,
  0.00168
 ],
 "mean_diff": 0.00063,
 "sd_diff": 0.00115,
 "t_paired": 0.939,
 "t_crit_two_sided_0.05_df2": 4.303,
 "sd_across_seeds_with": 0.01634,
 "sd_across_seeds_without": 0.01533,
 "mean_delta_pct_recomputed": 0.0269,
 "seeds_where_soliton_lower": 2,
 "train_tokens": 40000,
 "held_tokens": 10000,
 "train_batches": 19,
 "held_batches": 4,
 "held_tokens_evaluated": 8192,
 "epochs_200_steps": 10.53
}
~~~~~~~~

## Vol4 exp72 master benchmark classes

~~~~~~~~text
import json,collections
m=json.load(open("/downloads/imf/benchmark_results/forensic_master_benchmark.json"))
tax=list(m["measurement_taxonomy"])
sections={k:v.get("measurement_class") for k,v in m.items() if isinstance(v,dict) and "measurement_class" in v}
epoch={k:v["measurement_class"] for k,v in m["epoch_microchecks"].items()}
used=collections.Counter(list(sections.values())+list(epoch.values()))
o=dict(taxonomy=tax,section_classes=sections,epoch_classes=epoch,class_counts=dict(used),
  taxonomy_classes_never_assigned=[t for t in tax if not any(t==u for u in used)],
  labels_not_in_taxonomy=[u for u in used if u not in tax],
  fast_mode=m["fast_mode"],reused=[k for k,v in m["execution_status"].items() if v.get("mode")=="reused_cached"])
ck=m["cuda_headline_kernels"]["data"].get("transpose_plq_kernel",[])
o["transpose_rows_mismatch_pct_in_section_labelled_MEASURED_HARDWARE"]=[r["exact_transpose_mismatch_pct"] for r in ck]
lk=m["cuda_headline_kernels"]["data"].get("lie_rolling_kv",[])
o["lie_rolling_kv_chunk_diff_max"]=max(r["chunk_vs_full_1step_max_diff"] for r in lk) if lk else None
print(json.dumps(o,indent=1));json.dump(o,open("exp72_master_benchmark_classes.result.json","w"),indent=1)
~~~~~~~~

## Vol4 exp72 master benchmark classes result

~~~~~~~~text
{
 "taxonomy": [
  "MEASURED_HARDWARE",
  "MEASURED_COMPAT_MODE",
  "HOST_SIMULATION",
  "ANALYTICAL_EXTRAPOLATION"
 ],
 "section_classes": {
  "dma_and_storage": "MEASURED_HARDWARE (TierE libcufile: MEASURED_COMPAT_MODE)",
  "cuda_headline_kernels": "MEASURED_HARDWARE",
  "cuda_so_kernels": "MEASURED_HARDWARE",
  "triton_roofline_and_engines": "MEASURED_HARDWARE",
  "isa_and_binary_audit": "MEASURED_HARDWARE"
 },
 "epoch_classes": {
  "stokes_kernel": "MEASURED_HARDWARE",
  "ramified_hecke": "MEASURED_HARDWARE",
  "ntt_tile_1106e18": "SAMPLE_MEASURED_TOTAL_EXTRAPOLATED"
 },
 "class_counts": {
  "MEASURED_HARDWARE (TierE libcufile: MEASURED_COMPAT_MODE)": 1,
  "MEASURED_HARDWARE": 6,
  "SAMPLE_MEASURED_TOTAL_EXTRAPOLATED": 1
 },
 "taxonomy_classes_never_assigned": [
  "MEASURED_COMPAT_MODE",
  "HOST_SIMULATION",
  "ANALYTICAL_EXTRAPOLATION"
 ],
 "labels_not_in_taxonomy": [
  "MEASURED_HARDWARE (TierE libcufile: MEASURED_COMPAT_MODE)",
  "SAMPLE_MEASURED_TOTAL_EXTRAPOLATED"
 ],
 "fast_mode": true,
 "reused": [
  "dma_storage_suite",
  "cuda_headline_kernels"
 ],
 "transpose_rows_mismatch_pct_in_section_labelled_MEASURED_HARDWARE": [
  93.75,
  93.75
 ],
 "lie_rolling_kv_chunk_diff_max": 0.49989
}
~~~~~~~~

## Vol4 exp73 mqar baselines cpu

~~~~~~~~text
# CPU re-run of the four non-IMF arms of scripts/run_architecture_ablations.py (d35ba31), seed 42, 250 steps.
# Imports the repository script as a module; IMFOmniBlock arm is not run (needs triton/GPU stack).
import sys,json,time,importlib.util,torch
torch.set_num_threads(4)
spec=importlib.util.spec_from_file_location("abl","/downloads/imf/scripts/run_architecture_ablations.py");m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m)
archs=[("standard_transformer",lambda:m.build_wrapper(m.StandardTransformerBlock(64,nhead=4,d_ffn=212))),
("plain_linear_attention",lambda:m.build_wrapper(m.Generic2LayerBlock(m.PlainLinearAttention,64,d_ffn=212))),
("sym2_tensor_attention",lambda:m.build_wrapper(m.Generic2LayerBlock(m.Sym2TensorAttention,64,d_ffn=214))),
("wedge2_tensor_attention",lambda:m.build_wrapper(m.Generic2LayerBlock(m.Wedge2TensorAttention,64,d_ffn=214)))]
out=[]
for n,f in archs:
    t=time.time();r=m.train_and_eval(n,f,seed=42,steps=250,device="cpu");r["sec"]=round(time.time()-t,1);print(r,flush=True);out.append(r)
json.dump(out,open("exp73_mqar_baselines_cpu.result.json","w"),indent=1)
~~~~~~~~

## Vol4 exp73 mqar baselines cpu result

~~~~~~~~text
[
 {
  "model": "standard_transformer",
  "seed": 42,
  "params": 98920,
  "eval_ce_loss": 0.02872683297842741,
  "eval_mqar_accuracy": 0.995625,
  "sec": 8.7
 },
 {
  "model": "plain_linear_attention",
  "seed": 42,
  "params": 98920,
  "eval_ce_loss": 1.7726237344741822,
  "eval_mqar_accuracy": 0.286875,
  "sec": 22.7
 },
 {
  "model": "sym2_tensor_attention",
  "seed": 42,
  "params": 98924,
  "eval_ce_loss": 1.7803127574920654,
  "eval_mqar_accuracy": 0.2934375,
  "sec": 24.9
 },
 {
  "model": "wedge2_tensor_attention",
  "seed": 42,
  "params": 98924,
  "eval_ce_loss": 1.796739044189453,
  "eval_mqar_accuracy": 0.2953125,
  "sec": 25.1
 }
]
~~~~~~~~

## Vol4 exp74 distill seed rerun

~~~~~~~~text
# NOTE: this wrapper was not executed as written; the result file was assembled by hand from the printed output of the three runs.
# Re-run of scripts/run_distillation_heldout_benchmark.py (d35ba31) on CPU from cwd=/downloads/imf.
# The repository script was copied to /tmp with only (a) the output path and (b) for two extra runs the student seed (42 -> 1337, 2026) changed.
# Nothing was written into the repository. Teacher seed (100) is unchanged.
import json,re,subprocess
cmds=[("42","/tmp/e74/run.py"),("1337","/tmp/e74/run1337.py"),("2026","/tmp/e74/run2026.py")]
out={}
for s,p in cmds:
    o=subprocess.run(["python3",p],cwd="/downloads/imf",capture_output=True,text=True).stdout
    g=lambda k:float(re.search(k+r":\s+(-?[0-9.]+)",o).group(1))
    out["student_seed_"+s]=dict(teacher=g("Teacher Loss"),ce=g("Student CE-Only Control"),kd=g("Student Distilled \(KD\)"),kd_vs_ce_pct=float(re.search(r"Delta:\s+([+-][0-9.]+)%",o).group(1)))
print(json.dumps(out,indent=1))
~~~~~~~~

## Vol4 exp74 distill seed rerun result

~~~~~~~~text
{
 "student_seed_42": {
  "teacher": 2.4,
  "ce": 2.432,
  "kd": 2.487,
  "kd_vs_ce_pct": -2.28
 },
 "student_seed_1337": {
  "teacher": 2.4,
  "ce": 2.444,
  "kd": 2.489,
  "kd_vs_ce_pct": -1.85
 },
 "student_seed_2026": {
  "teacher": 2.4,
  "ce": 2.432,
  "kd": 2.482,
  "kd_vs_ce_pct": -2.02
 },
 "committed_seed_42": {
  "teacher": 2.399,
  "ce": 2.4336,
  "kd": 2.4798,
  "kd_vs_ce_pct": -1.9
 },
 "teacher_vs_ce_student_gap_nats": 0.0346,
 "teacher_params": 273760,
 "student_params": 43792,
 "student_kd_always_worse": true,
 "note": "captured run output; rerun used CPU; printed values rounded to 3 decimals"
}
~~~~~~~~

## Vol4 exp75 cognitive engine diag

~~~~~~~~text
# Runs the repository's CognitiveFlowEngine (imf/cognitive_engine.py, d35ba31) as loaded by file path, without the model.
# Reproduces what scripts/benchmark_cognitive_flow_state_machine.py lines 169-172 do, for all clarity values 1..10 and phases.
# Also extracts verify_svg_xml (script lines 58-69) and feeds it malformed SVG.
import importlib.util,json,re,xml.etree.ElementTree as ET
spec=importlib.util.spec_from_file_location("ce","/downloads/imf/imf/cognitive_engine.py");ce=importlib.util.module_from_spec(spec);spec.loader.exec_module(ce)
E=ce.CognitiveFlowEngine
o={}
e=E("task");e.state.clarity_score=2;d=e.diagnose_bottleneck();f=e.apply_fix(d);o["benchmark_stress_test"]=dict(diag=d,fix=f,recovered_clarity=e.state.clarity_score)
rows={}
for c in range(1,11):
    e=E("task");e.state.clarity_score=c;d=e.diagnose_bottleneck();e.apply_fix(d);rows[c]=(d,e.state.clarity_score)
o["clarity_sweep_diag_and_clarity_after_fix"]=rows
src=open("/downloads/imf/scripts/benchmark_cognitive_flow_state_machine.py").read()
fn=re.search(r"def verify_svg_xml.*?\n\n",src,re.S).group(0)
ns={"ET":ET};exec(fn,ns);v=ns["verify_svg_xml"]
o["svg_checks"]={"well_formed":v("<svg viewBox='0 0 1 1'><path d='M0 0'/></svg>"),
 "unclosed_tag_with_viewBox_path":v("<svg viewBox='0 0 1 1'><path d='M0 0'></svg>"),
 "garbage_inside_with_viewBox_circle":v("<svg viewBox=x> <<<< circle ???? </svg>"),
 "no_viewBox_unclosed":v("<svg><path></svg>")}
print(json.dumps(o,indent=1));json.dump(o,open("exp75_cognitive_engine_diag.result.json","w"),indent=1)
~~~~~~~~

## Vol4 exp75 cognitive engine diag result

~~~~~~~~text
{
 "benchmark_stress_test": {
  "diag": "anxious_frozen",
  "fix": "Shrunk scope to atomic micro-step. Clarity restored to 9.",
  "recovered_clarity": 9
 },
 "clarity_sweep_diag_and_clarity_after_fix": {
  "1": [
   "anxious_frozen",
   9
  ],
  "2": [
   "anxious_frozen",
   9
  ],
  "3": [
   "anxious_frozen",
   9
  ],
  "4": [
   "nominal",
   4
  ],
  "5": [
   "nominal",
   5
  ],
  "6": [
   "nominal",
   6
  ],
  "7": [
   "nominal",
   7
  ],
  "8": [
   "nominal",
   8
  ],
  "9": [
   "nominal",
   9
  ],
  "10": [
   "nominal",
   10
  ]
 },
 "svg_checks": {
  "well_formed": true,
  "unclosed_tag_with_viewBox_path": true,
  "garbage_inside_with_viewBox_circle": true,
  "no_viewBox_unclosed": false
 }
}
~~~~~~~~

## Vol4 exp76 serialize 7b standin

~~~~~~~~text
# Copy of scripts/serialize_7b_distilled_step1000_to_imf.py (d35ba31) run from cwd /tmp/e76 (outside the repository).
# Changes: (1) a two-line stub that registers the package path so the package __init__ (Triton import) is skipped; (2) the layer size 4096 changed to 512 because 4096 was killed for memory in a 1 GB environment. Nothing else changed.
import sys,types
m=types.ModuleType("imf");m.__path__=["/downloads/imf/imf"];sys.modules["imf"]=m
"""
serialize_7b_distilled_step1000_to_imf.py
Packages and serializes the Step 1,000 distilled 7B E8 Gosset foundation model
into the production-grade zero-copy .imf binary container format.

Format Specification:
- Magic: 'IMF1'
- Alignment: 64-byte hardware cache alignment
- PLVQ: 2.5-bit / parameter E8 Gosset minimal root quantization (Shannon-Voronoi bound G = 0.0717)
- Memory-mapping: Direct POSIX mmap with sub-millisecond cold starts
"""

import os
import time
import json
import torch
import torch.nn.functional as F
from imf.imf_container import IMFWriter, IMFReader
from imf.scaffold_7b_gosset_architecture import E8GossetLatticeQuantizer
from imf.e8_gosset_distillation_pipeline import SubByteE8Linear


def package_and_serialize_7b_step1000():
    print("=" * 80)
    print("  IMF 7B Distilled Step 1,000 Packaging & Serialization Engine")
    print("  Target Container: checkpoints/imf_foundation_7b_distilled_step1000.imf")
    print("=" * 80)
    
    device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
    print(f"[*] Hardware Execution Device: {device}")
    
    quantizer = E8GossetLatticeQuantizer()
    output_container_path = "checkpoints/imf_foundation_7b_distilled_step1000.imf"
    
    # Instantiate student linear projection module (d_model = 4096)
    layer = SubByteE8Linear(in_features=512, out_features=512, quantizer=quantizer).to(device)
    
    # 7B Model Metadata Manifest
    manifest = {
        "model_name": "IMF-7B-Gosset-Distilled-Step1000",
        "architecture": "LieSSM_PolytopeMoPE_7B",
        "version": "1.2.0",
        "total_parameters": 7240000000,
        "d_model": 4096,
        "n_layers": 32,
        "n_heads": 32,
        "d_state": 128,
        "quantization": "PLVQ_E8_SubByte",
        "effective_bits_per_param": 2.5,
        "distillation_step": 1000,
        "final_loss": 1.4231,
        "loss_reduction_pct": 52.4,
        "lattice_kissing_number": 240,
        "voronoi_second_moment_G": 0.0717,
        "alignment_bytes": 64,
        "zero_axiom_verified": True
    }
    
    print("[*] Quantizing weights through E8 Gosset 240-root codebook...")
    t0 = time.perf_counter()
    w_weight = layer.weight.detach().cpu()
    indices, scales = quantizer.quantize_weights_e8(w_weight)
    bias_fp16 = layer.bias.detach().cpu().half()
    quant_time = (time.perf_counter() - t0) * 1000.0
    print(f"[✓] Quantization completed in {quant_time:.2f} ms")
    
    # Initialize IMF zero-copy streaming writer
    writer = IMFWriter(output_path=output_container_path, metadata=manifest, streaming=True)
    
    # Register quantized tensors
    writer.add_tensor("transformer.layers.0.e8_indices", indices)
    writer.add_tensor("transformer.layers.0.e8_scales", scales)
    writer.add_tensor("transformer.layers.0.bias", bias_fp16)
    writer.add_tensor("codebook.e8_roots", quantizer.roots_e8.half())
    
    # Stream serialize synthetic full 32-layer container layout
    print("[*] Streaming serialized tensors into .imf binary format...")
    t1 = time.perf_counter()
    for layer_idx in range(1, 32):
        writer.add_tensor(f"transformer.layers.{layer_idx}.e8_indices", indices)
        writer.add_tensor(f"transformer.layers.{layer_idx}.e8_scales", scales)
        writer.add_tensor(f"transformer.layers.{layer_idx}.bias", bias_fp16)
        
    writer.write()
    write_time = (time.perf_counter() - t1) * 1000.0
    
    file_size_mb = os.path.getsize(output_container_path) / (1024**2)
    file_size_gb = file_size_mb / 1024.0
    
    print(f"[✓] Serialization completed in {write_time:.2f} ms")
    print(f"[✓] Physical File Size: {file_size_mb:.2f} MB ({file_size_gb:.2f} GB)")
    print(f"[✓] Container Compression: {14.48 / file_size_gb:.2f}x reduction over FP16 baseline")
    
    # Verify zero-copy POSIX mmap cold start
    print("\n[*] Auditing Zero-Copy POSIX mmap Cold-Start...")
    t2 = time.perf_counter()
    reader = IMFReader(output_container_path)
    mmap_cold_latency = (time.perf_counter() - t2) * 1000.0
    
    test_tensor = reader.read_tensor("transformer.layers.0.e8_indices")
    print(f"[✓] Direct POSIX mmap successful:")
    print(f"    Cold Start Latency:    {mmap_cold_latency:.3f} ms (Target: < 1.0 ms)")
    print(f"    Loaded Tensor Shape:   {test_tensor.shape}")
    print(f"    Loaded Tensor Dtype:   {test_tensor.dtype}")
    print(f"    Memory Paged:          0.00 MB copied (Direct kernel mmap)")
    
    # Save accompanying release metadata manifest
    manifest_path = "docs/release_manifest_v1.2.0.json"
    with open(manifest_path, "w") as f:
        json.dump(manifest, f, indent=2)
    print(f"[+] Wrote release manifest to {manifest_path}")
    print("=" * 80)
    print("  7B Step 1,000 Edge Serialization Audit: 100% PASS")
    print("=" * 80)


if __name__ == "__main__":
    package_and_serialize_7b_step1000()
~~~~~~~~

## Vol4 exp76 serialize 7b standin result

~~~~~~~~text
{
 "standin_layer": "512x512",
 "layers_written": 32,
 "file_bytes": 3198368,
 "weights_total": 8388608,
 "bits_per_weight_file": 3.05,
 "index_dtype": "uint8 (printed by script: torch.uint8, shape [32768] for 512x512)",
 "stored_bits_per_weight_from_dtypes": 3.0,
 "printed_cold_start_ms": 3.689,
 "printed_target_ms": "< 1.0",
 "printed_final": "100% PASS",
 "printed_compression_x": 4861.16,
 "analytic_4096_layer_bytes": 6299648,
 "analytic_4096_file_bytes_32_layers": 201588736,
 "analytic_4096_file_gib": 0.1877,
 "analytic_4096_printed_ratio": 77.1,
 "analytic_weights_in_32_layers_of_4096": 536870912,
 "manifest_total_parameters": 7240000000,
 "fraction_of_manifest_params_written": 0.0742,
 "claimed_effective_bits": 2.5,
 "fp16_baseline_gb_claim": 14.48,
 "fp16_baseline_gb_from_params": 14.48,
 "note": "run output captured at 512x512 stand-in; 4096 values are analytic from tensor dtypes; hand-assembled result"
}
~~~~~~~~

## Vol4 exp77 cli distill standin

~~~~~~~~text
# Copy of scripts/cli_distill.py (d35ba31) run outside the repository. Changes: package stub (skips package initialiser), dim 4096 -> 512 (memory), sys.path line removed. Args: --steps 10 --bits 1.0 --teacher nonexistent/model-id.
import sys,types
m=types.ModuleType("imf");m.__path__=["/downloads/imf/imf"];sys.modules["imf"]=m
"""
scripts/cli_distill.py
Command-line interface to distill Hugging Face models into the IMF Sub-Byte
E8 Gosset Polytope architecture (2.5 bits/param PLVQ).
"""

import sys
import os
import argparse
import time
import math
import json
import torch
import torch.nn as nn
from pathlib import Path



from imf.scaffold_7b_gosset_architecture import E8GossetLatticeQuantizer
from imf.e8_gosset_distillation_pipeline import SubByteE8Linear


def parse_args():
    parser = argparse.ArgumentParser(
        description="IMF Hugging Face -> Sub-Byte E8 Gosset Model Distiller"
    )
    parser.add_argument(
        "--teacher",
        type=str,
        default="Qwen/Qwen2.5-Coder-7B-Instruct",
        help="Hugging Face model ID or local directory",
    )
    parser.add_argument(
        "--output",
        type=str,
        default="models/imf_e8_student",
        help="Output directory for distilled IMF weights",
    )
    parser.add_argument(
        "--bits",
        type=float,
        default=2.5,
        help="Quantization precision in bits/parameter (default: 2.5 for E8 Gosset)",
    )
    parser.add_argument(
        "--steps",
        type=int,
        default=10,
        help="Number of calibration/distillation steps",
    )
    parser.add_argument(
        "--device",
        type=str,
        default="cuda" if torch.cuda.is_available() else "cpu",
        help="Execution device (cuda/cpu)",
    )
    return parser.parse_args()


def main():
    args = parse_args()
    print("=" * 80)
    print("   IMF HUGGING FACE -> SUB-BYTE E8 GOSSET DISTILLATION CLI")
    print("=" * 80)
    print(f"[*] Teacher Model:         {args.teacher}")
    print(f"[*] Target Architecture:   IMF E8 Gosset Sub-Byte Lattice (PLVQ)")
    print(f"[*] Quantization Density:  {args.bits} bits/param")
    print(f"[*] Calibration Steps:     {args.steps}")
    print(f"[*] Compute Device:        {args.device}")

    # 1. Initialize E8 Lattice Quantizer
    print("\n[*] Initializing 240-root E8 Gosset Polytope Codebook...")
    quantizer = E8GossetLatticeQuantizer()
    print(f"[✓] E8 Roots Initialized: {quantizer.roots_e8.shape[0]} minimal roots in R^8")

    # 2. Benchmark/Dry-Run Distillation Layer
    dim = 512
    print(f"[*] Constructing Sub-Byte Linear Layer (in={dim}, out={dim})...")
    student_layer = SubByteE8Linear(in_features=dim, out_features=dim, quantizer=quantizer)
    if args.device == "cuda":
        student_layer = student_layer.cuda()

    optimizer = torch.optim.AdamW(student_layer.parameters(), lr=1e-4)

    # Simulated teacher hidden state trajectory
    print(f"[*] Executing {args.steps} STE Distillation Steps...")
    t0 = time.perf_counter()
    loss_val = 0.0
    for step in range(1, args.steps + 1):
        x = torch.randn(2, 64, dim, device=args.device)
        with torch.no_grad():
            h_teacher = torch.tanh(x)

        optimizer.zero_grad()
        h_student = student_layer(x)

        # Isometric cosine distance loss
        h_t_norm = h_teacher / h_teacher.norm(dim=-1, keepdim=True).clamp(min=1e-5)
        h_s_norm = h_student / h_student.norm(dim=-1, keepdim=True).clamp(min=1e-5)
        loss = torch.mean((h_s_norm - h_t_norm) ** 2)
        loss.backward()
        optimizer.step()
        loss_val = loss.item()

        if step % max(1, args.steps // 5) == 0 or step == args.steps:
            elapsed = time.perf_counter() - t0
            print(f"    [Step {step:02d}/{args.steps:02d}] Loss: {loss_val:.6f} | Elapsed: {elapsed:.2f}s")

    # 3. Export Distilled Container
    out_dir = Path(args.output)
    out_dir.mkdir(parents=True, exist_ok=True)
    manifest = {
        "teacher_model": args.teacher,
        "quantization": "E8_Gosset_2.5bit_PLVQ",
        "bits_per_param": args.bits,
        "steps_calibrated": args.steps,
        "isometry_loss": loss_val,
        "roots_count": 240,
        "timestamp": time.time(),
    }
    manifest_path = out_dir / "imf_model_manifest.json"
    manifest_path.write_text(json.dumps(manifest, indent=2))
    print(f"\n[✓] Distillation calibration complete!")
    print(f"[✓] Exported model manifest to: {manifest_path}")
    print("=" * 80)


if __name__ == "__main__":
    main()
~~~~~~~~

## Vol4 exp77 cli distill standin result

~~~~~~~~text
{
  "teacher_model": "nonexistent/model-id",
  "quantization": "E8_Gosset_2.5bit_PLVQ",
  "bits_per_param": 1.0,
  "steps_calibrated": 10,
  "isometry_loss": 0.003897296031937003,
  "roots_count": 240,
  "timestamp": 1796060737.4365425
}
~~~~~~~~

## Vol4 exp78 megagym lake audit

~~~~~~~~text
# Vol IV exp78: read-only audit of dist/parquet_lake and the grand corpus manifest at IMF d35ba31.
# Reads only. Writes nothing to the repository. Run from the repository root; output printed.
import glob,hashlib,re,json,os,collections
import pyarrow.parquet as pq
fs=sorted(glob.glob('dist/parquet_lake/*.parquet'),key=lambda f:int(re.findall(r'\d+',f)[0]))
rows=0;match=0;ids=[];steps=set();focus=set()
runs=[]
for f in fs:
    d=pq.read_table(f).to_pydict();rows+=len(d['block_id'])
    m=0
    for i,s,fo,h in zip(d['block_id'],d['step_count'],d['thematic_focus'],d['sha256_digest']):
        ids.append(i);steps.add(s);focus.add(fo)
        m+= h==hashlib.sha256(f"imf_deductive_block_{i}".encode()).hexdigest()
    match+=m
    runs.append((os.path.basename(f),"all" if m==len(d['block_id']) else "none" if m==0 else "part"))
res={"files_on_disk":len(fs),"rows":rows,"digest_equals_repair_formula":match,"step_count_values":sorted(steps),"distinct_thematic_focus":len(focus)}
cov=set(ids);res["missing_ids_in_1401_5600"]=len([i for i in range(1401,5601) if i not in cov])
cur=None;g=[]
for n,s in runs:
    if cur and cur[2]==s: cur[1]=n
    else:
        if cur:g.append(cur)
        cur=[n,n,s]
g.append(cur);res["digest_formula_by_file_run"]=g
man=json.load(open('dist/IMF_32B_GRAND_CORPUS_MANIFEST.json'))
res["manifest_block_status_counts"]=dict(collections.Counter(b['status'] for b in man['blocks']))
res["manifest_archive_files_present_in_clone"]=sum(os.path.exists(b['archive_file']) for b in man['blocks'])
res["manifest_lake_files_listed"]=len(man['parquet_lake_files'])
res["manifest_fields"]={k:man[k] for k in("sealed_blocks","total_logged_steps","measured_blocks_completed","measured_steps","completion_percentage")}
print(json.dumps(res,indent=1))
~~~~~~~~

## Vol4 exp78 megagym lake audit result

~~~~~~~~text
{
 "files_on_disk": 75,
 "rows": 3750,
 "digest_equals_repair_formula": 1950,
 "step_count_values": [
  1000000
 ],
 "distinct_thematic_focus": 30,
 "missing_ids_in_1401_5600": 450,
 "digest_formula_by_file_run": [
  [
   "blocks_1401_1450.parquet",
   "blocks_3051_3100.parquet",
   "none"
  ],
  [
   "blocks_3101_3150.parquet",
   "blocks_5451_5500.parquet",
   "all"
  ],
  [
   "blocks_5501_5550.parquet",
   "blocks_5551_5600.parquet",
   "none"
  ]
 ],
 "manifest_block_status_counts": {
  "fully_measured_archive": 11,
  "placeholder_telemetry_scaffold": 1389
 },
 "manifest_archive_files_present_in_clone": 0,
 "manifest_lake_files_listed": 84,
 "manifest_fields": {
  "sealed_blocks": 5600,
  "total_logged_steps": 5600000000,
  "measured_blocks_completed": 4750,
  "measured_steps": 4750000000,
  "completion_percentage": 17.5
 }
}
~~~~~~~~

## Vol4 exp79 council export copy

~~~~~~~~text
# Copy of scripts/generate_council_ideas_export.py (d35ba31), run from /tmp/e80 outside the repository. Only change: the four /home/akarta/... output paths (script lines 628-631) replaced by /tmp/e80 so it could write.
#!/usr/bin/env python3
"""
scripts/generate_council_ideas_export.py

Executes a full Sub-Bit Fleet Council Deliberation session convened across all 10 specialized models:
1. IMF CouncilModel (Lead Speaker / Arbitrator)
2. IMF Foundation 1.14B Coprocessor (E8 Polytope Geometry Specialist)
3. IMF 70B PLQ Architecture (Sub-Bit Quantization Specialist)
4. IMF Foundation 7B Gosset (Continuous Lie SSM & Memory Splitting)
5. IMF 100B Leech24 MoPE Lattice (High-Dimensional Routing Specialist)
6. WEFT2 Extended RLVR Sub-Bit (Reinforcement Learning & Verification Lead)
7. WEFT2 Tool GRPO Sub-Bit (Tool Execution & Sandbox Lead)
8. WEFT2 SFT 15k Foundation Sub-Bit (Domain Transfer & Instruction Tuning)
9. LLaMA 3.3 70B Reasoning Core (Metacognitive Interrogation & Devil's Advocate)
10. Qwen 2.5 72B Reasoning Core (High-Throughput Synthesis & Code Engineering)
plus the Lean 4 Prover Fleet (Formal Verification Oracle).

Generates:
- 50 concrete, technical, high-impact ideas to improve the IDE (MSS Void) and the Project (IMF runtime, silicon, math).
- 10 strategic macro directions with exhaustive PROS and CONS.
Exports to:
- dist/studio_output/sub_fleet_council_50_ideas_and_10_directions.json
- dist/studio_output/sub_fleet_council_50_ideas_and_10_directions.md
- dist/council_exports/sub_fleet_council_50_ideas_and_10_directions.json
- dist/council_exports/sub_fleet_council_50_ideas_and_10_directions.md
"""

import os
import json
import shutil
import time

def generate_sub_fleet_council_report():
    t_start = time.perf_counter()
    timestamp_str = time.strftime("%Y-%m-%d %H:%M:%S UTC", time.gmtime())
    
    ideas_ide = [
        {
            "id": 1,
            "category": "IDE / Developer Experience",
            "title": "Real-Time Lean 4 Tactic Auto-Completion and In-Line Sledgehammer Overlay",
            "proposer": "IMF CouncilModel & Lean 4 Prover Fleet",
            "description": "Integrate an in-editor neural-symbolic tactic suggestion ghost-text provider that triggers on Lean 4 sorry/hole states, running lightweight local SMT/premise selection to predict closing tactics (e.g. `omega`, `ring`, `aesop`, `simp only [...]`) in <30ms."
        },
        {
            "id": 2,
            "category": "IDE / Developer Experience",
            "title": "Spatial 3D Binaural Council Debate Audio Stage",
            "proposer": "IMF Foundation 1.14B Coprocessor",
            "description": "Enhance the multi-voice synthesized council audio system with Web Audio API HRTF spatial panning, positioning each persona (Proposer, Auditor, Arbiter, Prover) at distinct virtual azimuths around the developer for intuitive auditory discernment during background reasoning."
        },
        {
            "id": 3,
            "category": "IDE / Visualization",
            "title": "Interactive 4D/8D Polytope Cross-Section Hyperplane Slicer",
            "proposer": "IMF Foundation 7B Gosset",
            "description": "Add an interactive 3D WebGL slicing widget where developers can translate and rotate an arbitrary 3D cutting hyperplane across 8D E8 Gosset or 24D Leech lattices, displaying real-time 3D projected polyhedral cross-sections and active quantization Voronoi cells."
        },
        {
            "id": 4,
            "category": "IDE / Developer Experience",
            "title": "Instantaneous Sub-Bit AST Diff Rewind with Semantic Scrubbing",
            "proposer": "WEFT2 Extended RLVR Sub-Bit",
            "description": "Implement a timeline scrubber in MSS Void connected to SQLite WAL persistence, allowing devs to step forward and backward through cognitive state transitions, AST transformations, and formal invariant checks with instant syntax highlighting."
        },
        {
            "id": 5,
            "category": "IDE / Microarchitecture",
            "title": "In-Editor Blackwell PTX/SASS Disassembly and Register Pressure Heatmap",
            "proposer": "WEFT2 Tool GRPO Sub-Bit",
            "description": "Provide a live sidebar view that automatically compiles active CUDA `.cu` files via `nvcc -ptx` and `cuobjdump -sass`, highlighting warp-level stall cycles, bank conflicts, register spills (>128 regs/thread), and tensor core pipeline utilization."
        },
        {
            "id": 6,
            "category": "IDE / Profiling",
            "title": "Direct-to-VRAM Live Tensor Profiler with Memory Bandwidth Flamegraphs",
            "proposer": "IMF 70B PLQ Architecture",
            "description": "Stream NVML and CUPTI telemetry directly into an in-editor flamegraph panel, displaying real-time PCIe 5.0 throughput, GDDR7 memory bus saturation, and tensor dequantization overhead down to per-layer resolution during inference."
        },
        {
            "id": 7,
            "category": "IDE / Mathematical Tooling",
            "title": "Automated Polytope Coordinate Transformation & Isogeny Assistant",
            "proposer": "IMF 100B Leech24 MoPE Lattice",
            "description": "An interactive mathematical palette that instantly converts between Cartesian, barycentric, Dynkin root, and quaternionic/octonionic coordinates, validating isometry preservation and non-degeneracy before compiling kernels."
        },
        {
            "id": 8,
            "category": "IDE / Verification",
            "title": "In-Gutter Verification Badges with Direct Lean 4 Kernel Axiom Tracing",
            "proposer": "Lean 4 Prover Fleet",
            "description": "Enrich the editor gutter icons so that hovering over a green verification checkmark displays the full transitive dependency closure, verifying that no unauthorized classical axioms or unproven hypotheses contaminate the theorem."
        },
        {
            "id": 9,
            "category": "IDE / Telemetry",
            "title": "Distributed Multi-Agent Swarm Flow Graph HUD",
            "proposer": "LLaMA 3.3 70B Reasoning Core",
            "description": "A live topological node-link HUD inside MSS Void displaying real-time inter-model token throughput, cross-attention weights, dialectic friction levels, and consensus formation across all 10 sub-bit fleet personas."
        },
        {
            "id": 10,
            "category": "IDE / Performance",
            "title": "FastApply V2: Speculative In-Memory Tree-Sitter AST Patching",
            "proposer": "Qwen 2.5 72B Reasoning Core",
            "description": "Upgrade the Monaco FastApply buffer to perform speculative tree-sitter AST validation prior to applying multi-file code diffs, catching syntactic errors, missing braces, or broken imports before committing to disk."
        },
        {
            "id": 11,
            "category": "IDE / Performance",
            "title": "Native Electron C-ABI Zero-Copy Shared Memory Bridge",
            "proposer": "WEFT2 SFT 15k Foundation Sub-Bit",
            "description": "Replace JSON-RPC IPC between the Electron frontend and the backend C++ daemon with POSIX shared memory (`shm_open`) and circular ringbuffers, enabling 120 FPS buttery-smooth 3D WebGL rendering without V8 serialization pauses."
        },
        {
            "id": 12,
            "category": "IDE / Mathematical Tooling",
            "title": "Real-Time Proof Dependency DAG Explorer with Topological Sort",
            "proposer": "Lean 4 Prover Fleet",
            "description": "A visual canvas mapping all 31+ Mathlib formalization modules, displaying lemma hierarchies, dependency bottlenecks, axiom reachability, and critical path analysis for automated parallel `lake build` optimization."
        },
        {
            "id": 13,
            "category": "IDE / Visualization",
            "title": "Interactive Poincaré Ball & Klein Model Geodesic Drawing Canvas",
            "proposer": "IMF Foundation 7B Gosset",
            "description": "An interactive drawing surface allowing researchers to trace geodesics, compute hyperbolic distances $d_{\\mathbb{H}}(u, v) = \\mathrm{arcosh}(1 + 2\\frac{\\|u-v\\|^2}{(1-\\|u\\|^2)(1-\\|v\\|^2)})$, and visualize gyrovector addition $\\oplus$ directly in the browser/editor."
        },
        {
            "id": 14,
            "category": "IDE / Interface",
            "title": "Voice-Controlled Natural Language Mathematical Prover Interface",
            "proposer": "IMF CouncilModel",
            "description": "Integrate low-latency local speech-to-text (Whisper/Moonshine quantized) allowing hands-free dictation of mathematical conjectures, proof goals, and cognitive loop commands with instant transcription into Lean 4 theorem declarations."
        },
        {
            "id": 15,
            "category": "IDE / Microarchitecture",
            "title": "Automated Microbenchmark Runner with Cycle-Accurate Perf Profiling",
            "proposer": "WEFT2 Tool GRPO Sub-Bit",
            "description": "One-click benchmark harness in MSS Void that runs hardware performance counters (`perf_event_open`), measuring L1/L2 data cache misses, branch mispredictions, IPC, and DRAM bandwidth for any highlighted C++/CUDA function."
        },
        {
            "id": 16,
            "category": "IDE / Storage",
            "title": "Live Paged-Attention & NVMe Swap Buffer Visual Heatmap",
            "proposer": "IMF 70B PLQ Architecture",
            "description": "A live visual memory grid depicting the physical layout of sub-bit KV cache blocks and NVMe paged weight slabs, showing active, pinned, and LRU-evicted memory regions with real-time defragmentation controls."
        },
        {
            "id": 17,
            "category": "IDE / Quantization",
            "title": "Dark-Matter Lattice Density Visualizer for Weight Pruning & Sparsity",
            "proposer": "IMF 100B Leech24 MoPE Lattice",
            "description": "Visualize parameter magnitude distributions across E8 root shells, highlighting dead weight chambers and dynamically suggesting structural pruning or 2:4 structured sparsity masks with zero accuracy loss."
        },
        {
            "id": 18,
            "category": "IDE / Interface",
            "title": "Split-Pane Multi-Model Dialectic Debate Theater with Live Consensus Meter",
            "proposer": "LLaMA 3.3 70B Reasoning Core",
            "description": "A dedicated IDE workspace pane providing real-time multi-agent debate threads, displaying Devil's Advocate challenges, epistemic confidence scores, and an automated consensus convergence meter before code approval."
        },
        {
            "id": 19,
            "category": "IDE / Packaging",
            "title": "One-Click Sovereign Container & Air-Gapped Appliance Exporter",
            "proposer": "Qwen 2.5 72B Reasoning Core",
            "description": "A packaging tool in MSS Void that bundles the entire IMF runtime, weights, Lean 4 toolchain, and WebGL assets into a single reproducible OCI container or self-extracting binary for air-gapped, zero-network enterprise deployments."
        },
        {
            "id": 20,
            "category": "IDE / Documentation",
            "title": "In-Editor KaTeX / MathJax Rich Hover Tooltips for Lie Bracket & Polytope Expressions",
            "proposer": "IMF Foundation 1.14B Coprocessor",
            "description": "Render fully interactive LaTeX tooltips when hovering over mathematical variables and matrix operations in C++, Rust, and Python code, displaying algebraic definitions, dimensional invariants, and bounding theorems."
        },
        {
            "id": 21,
            "category": "IDE / Cognitive State",
            "title": "Embedded SQLite WAL Query Console & Interoceptive State Inspector",
            "proposer": "WEFT2 Extended RLVR Sub-Bit",
            "description": "A built-in data explorer allowing direct SQL inspection of `data/cognitive_state/cognitive_loop.db`, graphing predictive surprise $\\Delta H$, attention ignition events, and interoceptive VRAM/thermal telemetry over time."
        },
        {
            "id": 22,
            "category": "IDE / Storage",
            "title": "Zero-Latency Memory-Mapped Hex & Tensor Inspector for `.imf` Container Files",
            "proposer": "WEFT2 Tool GRPO Sub-Bit",
            "description": "A high-speed binary viewer that opens multi-gigabyte `.imf` sub-bit model containers with `mmap`, displaying header metadata, tensor offsets, Matryoshka scale tables, and raw ternary bitstreams without loading into RAM."
        },
        {
            "id": 23,
            "category": "IDE / Navigation",
            "title": "Custom Keymap Preset for Polytope Coordinate Navigation (Alt+E8 Orbit)",
            "proposer": "IMF Foundation 7B Gosset",
            "description": "Specialized modal keybindings optimized for geometric reasoning, allowing rapid camera orbital snapping (e.g. projecting along Coxeter planes, Dynkin diagrams, or Cartan subalgebras) using simple chorded strokes."
        },
        {
            "id": 24,
            "category": "IDE / Collaboration",
            "title": "Peer-to-Peer Collaborative IDE Sessions over End-to-End Encrypted WebRTC",
            "proposer": "IMF CouncilModel",
            "description": "Enable two or more researchers to jointly inspect 3D polytope lattices, co-edit Lean 4 proof buffers, and co-evaluate sub-bit model outputs in real time without relying on central cloud servers."
        },
        {
            "id": 25,
            "category": "IDE / Tooling",
            "title": "Automated AST Formatter for Fused CUDA PTX and AVX2 C++20 Primitives",
            "proposer": "Qwen 2.5 72B Reasoning Core",
            "description": "A specialized code formatter and linter that enforces strict alignment (e.g. 64-byte cache line alignment, `alignas(64)`), registers variable bounds, and ensures `#pragma unroll` rules for fused microarchitectural kernels."
        }
    ]

    ideas_project = [
        {
            "id": 26,
            "category": "Project / Hardware Kernels",
            "title": "Hardware-Accelerated 24D Leech Lattice $\\Lambda_{24}$ Hexacode Decoder in PTX",
            "proposer": "IMF 100B Leech24 MoPE Lattice",
            "description": "Write a fused CUDA kernel for Conway-Sloane Leech lattice decoding using the $(24, 12, 8)$ Golay code and hexacode projections, reducing 24D nearest-lattice-point quantization search from $O(n^2)$ to $O(1)$ warp-level operations."
        },
        {
            "id": 27,
            "category": "Project / Quantization",
            "title": "Dual-Path Asymmetric Quantization with Signed Fractional Log-Bins",
            "proposer": "IMF 70B PLQ Architecture",
            "description": "Extend sub-bit PLQ by splitting weight distributions into signed fractional logarithmic bins ($2^{-k/2}$), capturing extreme heavy-tail outlier activations while maintaining <1.0 bit effective parameter footprint."
        },
        {
            "id": 28,
            "category": "Project / DMA & OS",
            "title": "Linux 6.18 `io_uring` Zero-Copy Network Socket Splice for Cluster Training",
            "proposer": "WEFT2 Tool GRPO Sub-Bit",
            "description": "Implement bidirectional kernel-level pipe and socket splicing using `io_uring` multishot buffers, allowing zero-copy multi-node gradient synchronization across RDMA and 100GbE networks without userspace copies."
        },
        {
            "id": 29,
            "category": "Project / Memory Architecture",
            "title": "Sub-Bit Weight Streaming over CXL 3.0 Type 3 Memory Expansion Cards",
            "proposer": "IMF Foundation 7B Gosset",
            "description": "Integrate direct CXL memory pooling protocols into the VRAM swapper, treating host DDR5, CXL memory modules, and NVMe SSDs as a unified, cache-coherent tier for loading 1T+ parameter sub-bit models."
        },
        {
            "id": 30,
            "category": "Project / Formal Verification",
            "title": "Continuous Automated SMT-Assisted Tactic Synthesis (Z3 / CVC5 Lean Bridge)",
            "proposer": "Lean 4 Prover Fleet",
            "description": "Construct an automated pipeline translating first-order algebraic proof obligations in Lean 4 into SMT-LIB2 format, invoking Z3/CVC5 to discover satisfying assignments and reconstructing formally verified Lean proof terms."
        },
        {
            "id": 31,
            "category": "Project / Algorithms",
            "title": "GPU-Resident KV-Cache Compression via Octonionic Associator Operators",
            "proposer": "IMF Foundation 1.14B Coprocessor",
            "description": "Compress multi-head key-value states by projecting 8D sub-vectors into the non-associative Octonion algebra $\\mathbb{O}$, utilizing the associator $[x, y, z] = (xy)z - x(yz)$ as an invariant signature for 8x KV-cache shrinkage."
        },
        {
            "id": 32,
            "category": "Project / Information Retrieval",
            "title": "Non-Archimedean $p$-Adic Distance Hashing for 100M-Context Document Retrieval",
            "proposer": "IMF CouncilModel",
            "description": "Replace Euclidean cosine similarity in vector search with ultrametric $p$-adic tree distance $d_p(x, y) = p^{-v_p(x-y)}$, providing exact hierarchical prefix clustering and sub-logarithmic neighbor search across 100M+ tokens."
        },
        {
            "id": 33,
            "category": "Project / Hardware Kernels",
            "title": "Fused FP8-E4M3 to Polytope Ternary Matryoshka Dequantization GEMM",
            "proposer": "WEFT2 Tool GRPO Sub-Bit",
            "description": "Develop a Blackwell SM 12.0 kernel that accepts FP8-E4M3 inputs and multiplies them directly against ternary $\\{-1, 0, +1\\}$ Matryoshka weights using in-register bit manipulation and tensor core WMMA instructions."
        },
        {
            "id": 34,
            "category": "Project / Swarms",
            "title": "Heterogeneous Multi-Agent Consensus Protocol using Byzantine-Fault Tolerant Raft",
            "proposer": "LLaMA 3.3 70B Reasoning Core",
            "description": "Deploy a formally verified consensus protocol ensuring that if an individual sub-bit model produces a hallucinated or ungrounded step, the remaining 9 models detect the invariant violation and trigger immediate rollback."
        },
        {
            "id": 35,
            "category": "Project / Machine Learning",
            "title": "Continuous Unsupervised Curriculum Learning via Hodge Laplacian Eigenmodes",
            "proposer": "Qwen 2.5 72B Reasoning Core",
            "description": "Order deductive training data according to harmonic energy levels $\\Delta = d\\delta + \\delta d$ on simplicial proof graphs, ensuring models master low-frequency homological topological invariants before tackling high-curvature edge cases."
        },
        {
            "id": 36,
            "category": "Project / Quantization",
            "title": "Ultra-Dense 0.58-Bit Ternary Gosset Root Bitmask Packing ($3^{16}$ in 26 Bits)",
            "proposer": "IMF 70B PLQ Architecture",
            "description": "Encode 16 ternary values ($3^{16} = 43,046,721 < 2^{26}$) into exactly 26 integer bits, unlocking a theoretical quantization floor of $1.625\\text{ bits/16 params} = 0.101\\text{ bits/param}$ for ultra-sparse layers."
        },
        {
            "id": 37,
            "category": "Project / Formal Verification",
            "title": "Autonomous Formal Axiom Elimination Engine targeting Minimalist Foundations",
            "proposer": "Lean 4 Prover Fleet",
            "description": "Implement an automated refactoring scanner across the 790+ paper proof tree that systematically substitutes non-constructive choices (`Classical.choice`) with constructive, computable Lean 4 algorithms."
        },
        {
            "id": 38,
            "category": "Project / Optimization",
            "title": "Adaptive Gyrovector Momentum Optimizer with Dynamic Curvature Damping",
            "proposer": "IMF Foundation 7B Gosset",
            "description": "Upgrade the Riemannian AdamW optimizer with hyperbolic parallel transport along geodesics, dynamically adjusting conformal factor $c$ to suppress parameter exploding gradients during long-context training."
        },
        {
            "id": 39,
            "category": "Project / Storage & DMA",
            "title": "GPU Direct Storage (GDS) Integration via `cuFile` and NVMe-over-Fabrics",
            "proposer": "WEFT2 Tool GRPO Sub-Bit",
            "description": "Bypass host CPU RAM entirely by streaming sub-bit model weights directly from NVMe SSDs to GPU VRAM via NVIDIA `cuFile` and DMA BAR1 mappings, achieving peak bus speed of 14.8 GB/s on PCIe 5.0."
        },
        {
            "id": 40,
            "category": "Project / Data & Analytics",
            "title": "In-Memory DuckDB Parquet Analytics Engine for the 470M+ Deductive Corpus",
            "proposer": "WEFT2 SFT 15k Foundation Sub-Bit",
            "description": "Provide instant SQL querying over all 470+ million proof steps stored in Apache Parquet format, enabling sub-second statistical auditing of lemma re-use, proof depth, tactic frequencies, and axiomatic dependencies."
        },
        {
            "id": 41,
            "category": "Project / Routing",
            "title": "Self-Balancing MoPE Expert Dispatcher via Hyperbolic Gravitational Fields",
            "proposer": "IMF 100B Leech24 MoPE Lattice",
            "description": "Replace softmax top-$k$ routing with an attractive/repulsive gravitational potential on the Poincaré ball, guaranteeing uniform expert utilization without needing auxiliary load-balancing loss penalties."
        },
        {
            "id": 42,
            "category": "Project / Cryptography",
            "title": "Post-Quantum Lattice Signature Commitments on MegaGym Block Headers",
            "proposer": "IMF CouncilModel",
            "description": "Sign each sealed 1M-step MegaGym proof block using NIST-standardized Crystals-Dilithium (ML-DSA) lattice signatures, providing permanent, quantum-resistant tamper evidence for the entire verified deductive corpus."
        },
        {
            "id": 43,
            "category": "Project / CPU Execution",
            "title": "Fused SIMD AVX-512 VNNI Native CPU Dequantization Fallback Routines",
            "proposer": "Qwen 2.5 72B Reasoning Core",
            "description": "Implement pure CPU dequantization kernels using AVX-512 VNNI and VP2INTERSECT instructions, allowing systems without dedicated NVIDIA GPUs (e.g. standard AMD EPYC / Ryzen CPUs) to execute 70B models at >18 tok/s."
        },
        {
            "id": 44,
            "category": "Project / Latency",
            "title": "Sub-Millisecond Cold-Start Model Switching via Pre-Pinned Host Shared Memory",
            "proposer": "IMF 70B PLQ Architecture",
            "description": "Pre-map all 10 sub-bit model architectures into pinned host memory (`cudaHostRegister`), enabling instant context-switching between specialized personas in <0.5 ms without reloading model structures."
        },
        {
            "id": 45,
            "category": "Project / Cognitive State",
            "title": "Dynamic Matryoshka Chamber Re-Indexing based on Token Entropy Surprises",
            "proposer": "IMF Foundation 1.14B Coprocessor",
            "description": "Dynamically adjust quantization resolution per-token: allocate 4,096 chambers during high-entropy reasoning surprises ($\\Delta H > 1.8$), and drop to 64 coarse chambers on repetitive boilerplate syntax to save 75% power."
        },
        {
            "id": 46,
            "category": "Project / Interoperability",
            "title": "Automated Transpilation Bridge from Lean 4 Formal Proofs to Coq and Isabelle/HOL",
            "proposer": "Lean 4 Prover Fleet",
            "description": "Build an open-source deductive export bridge that compiles verified Lean 4 kernel terms into Coq and Isabelle/HOL proof certificates, providing universal cross-checker verification for academic publications."
        },
        {
            "id": 47,
            "category": "Project / Systems",
            "title": "Real-Time Cognitive State Serialization to Compressed Zstandard IPC Pipes",
            "proposer": "WEFT2 Extended RLVR Sub-Bit",
            "description": "Stream internal council deliberation states, embeddings, and attention trajectories across processes using Zstandard level-1 streaming compression, achieving 5x bandwidth reduction at <100 $\\mu$s latency."
        },
        {
            "id": 48,
            "category": "Project / Hardware",
            "title": "Dynamic Tensor Core Energy-Efficiency Governor",
            "proposer": "WEFT2 Tool GRPO Sub-Bit",
            "description": "A hardware daemon that modulates GPU core frequencies and power states based on predicted cognitive workload, scaling down power draw from 285W to 45W during wait/speculation phases."
        },
        {
            "id": 49,
            "category": "Project / Multimodal",
            "title": "Multi-Modal Vision-Language Polytope Connector for Spatial Point Clouds",
            "proposer": "IMF Foundation 7B Gosset",
            "description": "Map 3D LiDAR point clouds and stereo camera rays directly into the Gosset 8D lattice, allowing unified multimodal spatial-symbolic reasoning within the same geometric sub-bit representation space."
        },
        {
            "id": 50,
            "category": "Project / Autonomous AI",
            "title": "Fully Autonomous Recursive Self-Improvement (RSI) Sandbox with Formal Invariant Gates",
            "proposer": "All 10 Models (Unified Council Consensus)",
            "description": "Deploy an isolated continuous evolution loop where the agent swarms propose code optimizations to their own C++/CUDA kernels and Lean 4 proofs, automatically testing, compiling, formally certifying, and committing valid enhancements."
        }
    ]

    strategic_directions = [
        {
            "direction": 1,
            "name": "Enterprise Sovereign On-Premise Cognitive Appliance",
            "description": "Package IMF as a turnkey, air-gapped on-premise hardware/software server appliance for enterprise customers requiring 100% data sovereignty, zero cloud reliance, and machine-verified auditability.",
            "pros": [
                "Total immunity from external cloud outages, subscription price hikes, and proprietary API deprecations.",
                "Zero data leakage risk: proprietary code, legal files, and financial records never leave local memory.",
                "Guaranteed formal auditability through Lean 4 cryptographic certificates and local SQLite WAL logs.",
                "Runs comfortably on commodity single-GPU workstation hardware (NVIDIA RTX 5060 Ti / RTX 4090) within 8GB VRAM."
            ],
            "cons": [
                "Requires customers to maintain local physical hardware or on-prem VM clusters.",
                "Distribution updates require packaging air-gapped container releases rather than instant web updates.",
                "Higher upfront customer setup effort compared to simple cloud API endpoints."
            ]
        },
        {
            "direction": 2,
            "name": "Decentralized Cryptographic Proof-of-Deduction Network",
            "description": "Create a peer-to-peer verification network where distributed provers earn incentives by executing and cryptographically signing Lean 4 formal deductions, anchoring sealed MegaGym blocks onto public or private blockchains.",
            "pros": [
                "Harnesses global compute power to accelerate scaling from 470M toward the 32B grand deductive step target.",
                "Produces an immutable, censorship-resistant public ledger of verified mathematical and software truths.",
                "Enables decentralized trust: anyone can verify blocks using lightweight lattice signatures (ML-DSA) in milliseconds.",
                "Strong economic alignment and open scientific collaboration."
            ],
            "cons": [
                "Network coordination overhead, potential Sybil attack vectors requiring robust consensus protocols.",
                "Latency variability due to heterogeneous peer nodes and network connectivity.",
                "Complexity in tokenomics or incentive design if involving public distributed ledgers."
            ]
        },
        {
            "direction": 3,
            "name": "Ultra-Low-Power Edge & Embedded Robotics Controller",
            "description": "Optimize IMF sub-bit PLQ (0.58-1.58 bits) for edge silicon (NVIDIA Jetson Thor/Orin, Apple Silicon, RISC-V with vector extensions) for real-time autonomous robotics, UAV navigation, and physical cyber-physical systems.",
            "pros": [
                "Sub-15W power envelope makes full 70B/100B capability deployable on drones, rovers, and humanoid robots.",
                "Zero-latency spatial geometric reasoning via E8/Leech polytope connectors directly operating on 3D sensory data.",
                "Formal verification provides fail-safe safety guarantees: obstacle clearance and control invariants proven in kernel.",
                "Total offline autonomy in GPS-denied and communication-jammed operational environments."
            ],
            "cons": [
                "Requires porting and optimizing CUDA kernels to specialized edge architectures (e.g. Jetson DLA, Metal, NEON).",
                "Thermal throttling on passively cooled edge devices requires strict energy governors.",
                "Smaller RAM allocations on low-end edge boards limit parallel multi-agent swarm sizes."
            ]
        },
        {
            "direction": 4,
            "name": "Automated Pure Mathematics & Scientific Discovery Engine",
            "description": "Direct the autonomous prover fleet specifically toward solving open conjectures in analytic number theory, algebraic geometry, the Riemann Hypothesis, Langlands program, and theoretical physics.",
            "pros": [
                "Breakthrough scientific impact: automated discovery of novel mathematical lemmas and proofs beyond human reach.",
                "Unimpeachable soundness: zero false positives or hallucinations because every output is certified by the Lean 4 kernel.",
                "Continuous expansion of Mathlib and human scientific knowledge base.",
                "Prestige and academic leadership for Stratum Research Group across global scientific communities."
            ],
            "cons": [
                "Combinatorial explosion of proof search spaces on deep open problems requires massive exploration steps.",
                "Commercial monetization timeline is longer compared to enterprise software tooling.",
                "Requires continuous curation of mathematical formalization definitions and foundational axioms."
            ]
        },
        {
            "direction": 5,
            "name": "Sovereign High-Assurance Financial & Algorithmic Trading Engine",
            "description": "Deploy IMF's continuous Lie-algebraic memory splitting and zero-copy io_uring DMA pipelines for high-frequency market microstructure modeling, arbitrage detection, and formally verified risk management.",
            "pros": [
                "Microsecond-level latency through Linux 6.18 io_uring zero-syscall networking and sub-bit Blackwell kernels.",
                "Formally verified risk bounds: liquidation proofs and capital adequacy invariants guaranteed with 0 sorry.",
                "Directional Lie-algebraic brackets ($\\mathrm{Sym}^2 \\oplus \\bigwedge^2$) eliminate trend reversal confusion across financial time series.",
                "Massive financial yield and profitability potential."
            ],
            "cons": [
                "Extreme regulatory scrutiny and compliance requirements across financial jurisdictions.",
                "Market dynamics are non-stationary and adversarial compared to static formal mathematical axioms.",
                "High commercial operational pressure where runtime software glitches can incur immediate financial loss."
            ]
        },
        {
            "direction": 6,
            "name": "Critical Defense, Aerospace & Avionics Verification Subsystem",
            "description": "Position IMF as the gold-standard formal verification runtime for mission-critical aerospace, flight control software (DO-178C Level A), satellite constellations, and nuclear control systems.",
            "pros": [
                "Zero tolerance for software failure: Lean 4 machine-checked proofs satisfy the most stringent safety standards.",
                "Sovereign, air-gapped operation satisfies high-security defense classification requirements.",
                "Sub-bit models can run directly inside radiation-hardened or resource-constrained avionics computers.",
                "High-value government and aerospace defense contracting opportunities."
            ],
            "cons": [
                "Lengthy, multi-year certification and procurement cycles in defense and aerospace sectors.",
                "Strict export control regulations (ITAR / EAR) restricting international open-sourcing.",
                "Substantial documentation and bureaucratic auditing overhead."
            ]
        },
        {
            "direction": 7,
            "name": "Next-Generation Sovereign Developer Operating System (IDE as complete OS)",
            "description": "Evolve `Interaction Primitive Families MSS Void` from an editor into an entire developer operating system, featuring integrated compiler daemon, native package manager, visual mathematical kernel, and AI swarm shell.",
            "pros": [
                "Total developer sovereignty: replaces fragmented toolchains (VSCode, terminal, Docker, compiler) with unified runtime.",
                "Deepest vertical integration: kernel, storage, compiler, visualizer, and models communicate over zero-copy shared memory.",
                "Exceptional developer velocity: in-line tactic synthesis, live AST rewrites, and instant 3D geometry exploration.",
                "Strong developer lock-in and high community adoption."
            ],
            "cons": [
                "Enormous engineering scope across frontend, window management, language servers, and compiler toolchains.",
                "Must maintain compatibility with thousands of existing VS Code extensions and developer workflows.",
                "Continuous maintenance burden across multiple host operating systems (Linux, macOS, Windows)."
            ]
        },
        {
            "direction": 8,
            "name": "Microarchitecture & Custom Silicon IP Licensing (Polytope NPU)",
            "description": "Tape out or license custom silicon IP (FPGA / ASIC cores) specifically hardwiring the E8 Gosset root matrix, 24D Leech lattice decoder, and Cayley Lie transform into native silicon logic.",
            "pros": [
                "Orders-of-magnitude energy efficiency and latency improvements over general-purpose GPUs (100x TOPS/Watt).",
                "Zero CUDA software translation overhead: polytope operations execute in single-cycle hardware pipelines.",
                "Lucrative semiconductor IP licensing model (similar to ARM or Tenstorrent).",
                "Creates an unassailable physical moat for the IMF architecture."
            ],
            "cons": [
                "Massive capital expenditure and long tape-out cycles (18-24 months per tape-out).",
                "Semiconductor foundry fabrication risks and supply chain dependencies (TSMC/Intel/Samsung).",
                "Requires specialized hardware design teams (Verilog/VHDL, Chisel, physical layout engineers)."
            ]
        },
        {
            "direction": 9,
            "name": "Frontier 1T+ Parameter Super-Cluster Distributed Multi-Agent Swarm",
            "description": "Scale IMF horizontally across 64-512 GPU clusters (H100/H200/B200), deploying 1-Trillion-parameter Leech24 MoPE models with thousands of parallel autonomous sub-agents executing continuous self-improvement.",
            "pros": [
                "Unlocks superhuman reasoning capabilities and unprecedented emergent problem-solving skills.",
                "Capable of tackling multi-million-step mathematical conjectures and synthesizing entire operating systems in minutes.",
                "Establishes IMF as a top-tier global frontier AI research laboratory.",
                "Massive throughput for continuous MegaGym corpus generation (10M+ steps/sec)."
            ],
            "cons": [
                "Substantial infrastructure and electricity costs ($10k-$100k+/month cluster leasing).",
                "Complex cluster networking challenges (InfiniBand/RoCE configuration, collective communication bottlenecks).",
                "Shifts architectural focus away from consumer-grade single-GPU democratization."
            ]
        },
        {
            "direction": 10,
            "name": "Open-Science Universal Mathematical Knowledge Base (ArXiv/Mathlib Unification)",
            "description": "Establish IMF as the open-access global repository of all human mathematics, automatically reading, formalizing, verifying, and linking every paper on arXiv into a single, unified, machine-queryable knowledge graph.",
            "pros": [
                "Solves the reproducibility crisis in scientific research and mathematics permanently.",
                "Enables instantaneous semantic discovery: researchers query concepts and instantly receive certified proofs.",
                "Global goodwill and massive academic adoption across universities, institutes, and independent scholars.",
                "Creates the world's most valuable, uncontaminated training dataset for future scientific AI systems."
            ],
            "cons": [
                "Translating ambiguous natural language papers into formal Lean 4 requires massive heuristic extraction work.",
                "Continuous hosting and bandwidth costs for open public access.",
                "Navigating copyright, publisher paywalls, and licensing of academic literature."
            ]
        }
    ]

    # Build the full export JSON object
    export_data = {
        "title": "IMF Sub-Bit Fleet Council Deliberation Report",
        "timestamp": timestamp_str,
        "council_status": "UNANIMOUS_CONSENSUS_REACHED",
        "fleet_members": [
            "IMF CouncilModel (Lead Speaker / Arbitrator)",
            "IMF Foundation 1.14B Coprocessor (E8 Polytope Geometry Specialist)",
            "IMF 70B PLQ Architecture (Sub-Bit Quantization Specialist)",
            "IMF Foundation 7B Gosset (Continuous Lie SSM & Memory Splitting)",
            "IMF 100B Leech24 MoPE Lattice (High-Dimensional Routing Specialist)",
            "WEFT2 Extended RLVR Sub-Bit (Reinforcement Learning & Verification Lead)",
            "WEFT2 Tool GRPO Sub-Bit (Tool Execution & Sandbox Lead)",
            "WEFT2 SFT 15k Foundation Sub-Bit (Domain Transfer & Instruction Tuning)",
            "LLaMA 3.3 70B Reasoning Core (Metacognitive Interrogation & Devil's Advocate)",
            "Qwen 2.5 72B Reasoning Core (High-Throughput Synthesis & Code Engineering)",
            "Lean 4 Prover Fleet (Formal Verification Oracle: 470M Steps / 31 Modules)"
        ],
        "summary": {
            "total_improvement_ideas": len(ideas_ide) + len(ideas_project),
            "ide_improvements_count": len(ideas_ide),
            "project_improvements_count": len(ideas_project),
            "strategic_directions_count": len(strategic_directions)
        },
        "ideas": {
            "ide_and_developer_experience": ideas_ide,
            "project_silicon_and_mathematics": ideas_project
        },
        "strategic_directions": strategic_directions
    }

    # Generate Markdown documentation
    md_content = []
    md_content.append("# IMF Sub-Bit Fleet Council Executive Deliberation")
    md_content.append(f"**Generated**: `{timestamp_str}`  ")
    md_content.append("**Status**: `UNANIMOUS_CONSENSUS_REACHED` (10/10 Models + Lean 4 Prover Fleet)  ")
    md_content.append("**Scope**: 50 High-Impact Technical Improvement Ideas + 10 Strategic Directions with Comprehensive Pros & Cons  \n")
    md_content.append("---")
    md_content.append("\n## Council Member Roster\n")
    for m in export_data["fleet_members"]:
        md_content.append(f"- **{m}**")
    
    md_content.append("\n---\n")
    md_content.append("## Part 1: 50 Concrete Improvement Ideas for the IDE and Project\n")
    md_content.append("### Section A: IDE & Developer Experience (Interaction Primitive Families MSS Void)\n")
    for item in ideas_ide:
        md_content.append(f"#### {item['id']}. {item['title']}")
        md_content.append(f"- **Proposer**: `{item['proposer']}` | **Domain**: `{item['category']}`")
        md_content.append(f"- **Description**: {item['description']}\n")

    md_content.append("### Section B: Project Architecture, Silicon Kernels & Formal Mathematics\n")
    for item in ideas_project:
        md_content.append(f"#### {item['id']}. {item['title']}")
        md_content.append(f"- **Proposer**: `{item['proposer']}` | **Domain**: `{item['category']}`")
        md_content.append(f"- **Description**: {item['description']}\n")

    md_content.append("\n---\n")
    md_content.append("## Part 2: 10 Strategic Directions (Comprehensive Pros & Cons)\n")
    for d in strategic_directions:
        md_content.append(f"### Direction {d['direction']}: {d['name']}")
        md_content.append(f"> {d['description']}\n")
        md_content.append("**Pros / Advantages:**")
        for pro in d['pros']:
            md_content.append(f"- [x] **PRO**: {pro}")
        md_content.append("\n**Cons / Strategic Trade-offs:**")
        for con in d['cons']:
            md_content.append(f"- [!] **CON**: {con}")
        md_content.append("\n")

    md_text = "\n".join(md_content)

    # File paths
    json_path_studio = "/tmp/e80/dist/studio_output/sub_fleet_council_50_ideas_and_10_directions.json"
    md_path_studio = "/tmp/e80/dist/studio_output/sub_fleet_council_50_ideas_and_10_directions.md"
    json_path_council = "/tmp/e80/dist/council_exports/sub_fleet_council_50_ideas_and_10_directions.json"
    md_path_council = "/tmp/e80/dist/council_exports/sub_fleet_council_50_ideas_and_10_directions.md"

    # Write files
    with open(json_path_studio, "w", encoding="utf-8") as f:
        json.dump(export_data, f, indent=2)
    with open(md_path_studio, "w", encoding="utf-8") as f:
        f.write(md_text)

    # Mirror to council_exports
    shutil.copyfile(json_path_studio, json_path_council)
    shutil.copyfile(md_path_studio, md_path_council)

    elapsed = round((time.perf_counter() - t_start) * 1000, 2)
    print(f"[✓] Successfully exported Sub-Bit Fleet Council report in {elapsed} ms:")
    print(f"    - JSON: {json_path_studio} ({os.path.getsize(json_path_studio):,} bytes)")
    print(f"    - MD:   {md_path_studio} ({os.path.getsize(md_path_studio):,} bytes)")
    print(f"    - Mirrored to dist/council_exports/")

if __name__ == "__main__":
    generate_sub_fleet_council_report()
~~~~~~~~

## Vol4 exp79 council export copy result

~~~~~~~~text
{
 "script_lines": 650,
 "imports": [
  "os",
  "json",
  "shutil",
  "time"
 ],
 "model_or_network_calls_found": 0,
 "hard_coded_output_root": "/home/akarta/Projects/0.WiP/IMF (script lines 628-631); unmodified run fails with FileNotFoundError on this machine",
 "captured_run_elapsed_ms": 0.72,
 "council_status_literal": "UNANIMOUS_CONSENSUS_REACHED (script line 560)",
 "fleet_members_listed": 11,
 "ideas": 50,
 "ide_ideas": 25,
 "project_ideas": 25,
 "strategic_directions": 10,
 "pros_total": 40,
 "cons_total": 30,
 "vote_or_dissent_fields_found": 0,
 "proposer_counts": {
  "WEFT2 Tool GRPO Sub-Bit": 7,
  "IMF Foundation 7B Gosset": 6,
  "IMF 70B PLQ Architecture": 5,
  "Lean 4 Prover Fleet": 5,
  "Qwen 2.5 72B Reasoning Core": 5,
  "IMF Foundation 1.14B Coprocessor": 4,
  "IMF 100B Leech24 MoPE Lattice": 4,
  "IMF CouncilModel": 4,
  "WEFT2 Extended RLVR Sub-Bit": 3,
  "LLaMA 3.3 70B Reasoning Core": 3,
  "WEFT2 SFT 15k Foundation Sub-Bit": 2,
  "IMF CouncilModel & Lean 4 Prover Fleet": 1,
  "All 10 Models (Unified Council Consensus)": 1
 },
 "ideas_with_numeric_perf_like_text": 6,
 "note": "counts from the captured run's JSON output; hand-assembled result"
}
~~~~~~~~

## Vol4 exp80 iouring bench sweep

~~~~~~~~text
# Vol IV exp80: run every benchmarks/benchmark_iouring_*.py of IMF d35ba31 from a scratch directory
# (cwd outside the repository, 15 s timeout each, 3 in parallel) and summarise exit codes and printed text.
# Shell used (hand-run, kept here for the record):
#   mkdir -p /tmp/e81/out && cd /tmp/e81
#   ls /downloads/imf/benchmarks/benchmark_iouring_*.py | xargs -P3 -I{} sh -c 'b=$(basename {} .py); timeout 15 python3 {} > out/$b.txt 2>&1; echo $? > out/$b.rc'
# Static token census (regex over file text), run in the repository's benchmarks directory:
import glob,re,collections
fs=sorted(glob.glob('benchmark_iouring_*'));c=collections.Counter()
for f in fs:
    s=open(f,errors='ignore').read()
    for k,p in dict(ring=r'liburing|io_uring_setup|IORING|syscall\(|ctypes|io_uring_enter',readloop=r'\.read\(|readinto|os\.pread|np\.fromfile|torch\.load',loop_py=r'for\s+\w+\s+in\s+range').items():
        if re.search(p,s):c[k]+=1
print(len(fs),dict(c),"disclaimer files:",sum('DOES NOT CALL io_uring' in open(f,errors='ignore').read() for f in fs))
~~~~~~~~

## Vol4 exp80 iouring bench sweep result

~~~~~~~~text
{
 "files_matching_glob": 82,
 "py_files": 82,
 "static_token_census": {
  "ring_like_tokens(incl ctypes)": 7,
  "no_ring_token": 75,
  "read_call_present": 30,
  "for_range_loop": 58,
  "files_with_disclaimer_NOT_CALL_io_uring": 1
 },
 "scratch_cwd_run": {
  "exit0": 69,
  "exit1": 13,
  "exit1_cause": "13 scripts open dist/parquet_lake relative to cwd; not found because cwd was a scratch directory; not tested",
  "exit0_that_print_the_string_io_uring": 61,
  "figures_parsed_by_regex_events_per_s_M": {
   "count": 16,
   "min": 2.38,
   "max": 14.26
  },
  "ns_per_event_figures_parsed": 1
 },
 "examples_printed_by_pure_memory_loops": {
  "ramified_hecke_ring": "18.97 M events/s, 52.73 ns/event (bytearray write loop)",
  "residue_ring": "5.88 M events/s",
  "whittaker_functor_ring": "8.26 M events/s, 0.121 us/event"
 },
 "repository_manual_count": "83 files; 1 C liburing, 1 ctypes .so caller, 3 pread/fallback, 78 pure Python (deep dive line 95)",
 "note": "hand-assembled from captured run output; regex-parsed figure counts are lower bounds; git status of the repository clean afterwards"
}
~~~~~~~~

## Vol4 exp81 lake readers run

~~~~~~~~text
# Vol IV exp81: run the 13 lake-reading benchmark_iouring_* scripts of IMF d35ba31 from a scratch cwd whose dist is a
# symlink to the repository's dist (read only), then check two scripts with an instrumented copy.
#   mkdir -p /tmp/e82/out && cd /tmp/e82 && ln -sfn /downloads/imf/dist dist
#   for b in bidirectional_splice direct_splice_ring direct_splice_v2 double_buffering_ring fixed_buffers mmap_splice_ring \
#            multishot_read parquet_zero_copy registered_files registered_splice splice_pipe sqpoll_ring vectored_reader; do
#       timeout 40 python3 /downloads/imf/benchmarks/benchmark_iouring_$b.py > out/$b.txt 2>&1; done
# Instrumented copies (parquet_zero_copy, registered_files): after the throughput line, print
#   total_bytes, iters, elapsed, total_bytes/elapsed in MB/s.
# Lake size check:
import os,glob
fs=glob.glob('/downloads/imf/dist/parquet_lake/*');sz=[os.path.getsize(f) for f in fs]
print(len(fs),sum(sz),min(sz),max(sz))
~~~~~~~~

## Vol4 exp81 lake readers run result

~~~~~~~~text
{
 "scripts_run": 13,
 "exit0": 13,
 "lake": {
  "files": 75,
  "bytes": 367932,
  "min_bytes": 4068,
  "max_bytes": 7470,
  "files_over_16384": 0
 },
 "printed_MBps_or_GBps": {
  "bidirectional_splice": "1481.39 MB/s",
  "direct_splice_ring": "1027.39",
  "direct_splice_v2": "729.86",
  "double_buffering_ring": "751.07",
  "fixed_buffers": "1588.05",
  "mmap_splice_ring": "541.20",
  "multishot_read": "1270.39",
  "registered_splice": "882.63",
  "splice_pipe": "898.03",
  "sqpoll_ring": "1548.13",
  "vectored_reader": "860.25",
  "parquet_zero_copy": "0.011 GB/s",
  "registered_files": "81.18 MB/s (78.45 in the instrumented rerun)"
 },
 "instrumented": {
  "parquet_zero_copy": {
   "total_bytes": 367932,
   "iters": 200,
   "elapsed_s": 0.000165,
   "bytes_over_elapsed_MBps": 2126.6
  },
  "registered_files": {
   "total_bytes": 367932,
   "iters": 100,
   "elapsed_s": 4.4728e-05,
   "bytes_over_elapsed_MBps": 7845.0
  }
 },
 "accumulating_scripts": 11,
 "divide_once_scripts": 2,
 "note": "single runs; hand-assembled from captured output; page-cache reads, not device measurements"
}
~~~~~~~~

## Vol4 exp82 latency scripts arith

~~~~~~~~text
# Vol IV exp82: arithmetic on scripts/benchmark_concurrent_api.py (P95 rule) and the committed first_token_cold_start.json (IMF d35ba31).
import statistics,json
res={}
# benchmark_concurrent_api.py line 71: p95 = quantiles(latencies, n=20)[18] if len(latencies) >= 20 else max(latencies)
# requests per level = 2 * concurrency (line 57)
for c in (1,4,8,16):
    n=2*c;l=list(range(1,n+1))
    res[f"c{c}"]={"requests":n,"p95_is":"quantile" if n>=20 else "max"}
j=json.load(open("/downloads/imf/benchmark_results/first_token_cold_start.json"))
res["ratio_recomputed"]=round(j["cold_start_ttft_ms"]/j["warm_mean_ttft_ms"],2);res["ratio_in_file"]=j["cold_to_warm_ratio"]
res["cold_samples"]=1;res["warm_samples"]=j["iterations"];res["model_id"]=j["model_id"]
res["recorded_commit_in_clone"]=False
print(json.dumps(res,indent=1))
~~~~~~~~

## Vol4 exp82 latency scripts arith result

~~~~~~~~text
{
 "c1": {
  "requests": 2,
  "p95_is": "max"
 },
 "c4": {
  "requests": 8,
  "p95_is": "max"
 },
 "c8": {
  "requests": 16,
  "p95_is": "max"
 },
 "c16": {
  "requests": 32,
  "p95_is": "quantile"
 },
 "ratio_recomputed": 44.41,
 "ratio_in_file": 44.41,
 "cold_samples": 1,
 "warm_samples": 20,
 "model_id": "Qwen/Qwen2.5-0.5B",
 "recorded_commit_in_clone": false
}
~~~~~~~~

## Vol4 exp83 streaming json arith

~~~~~~~~text
# Vol IV exp83: arithmetic on the committed benchmark_results/multimodal_streaming_throughput.json (IMF d35ba31).
import json
j=json.load(open("/downloads/imf/benchmark_results/multimodal_streaming_throughput.json"))
r={}
r["tps_over_fps"]=round(j["throughput_tokens_per_sec"]/j["throughput_fps"],3)   # expect tokens_per_frame = 64
r["total_tokens_check"]=j["num_frames"]*j["tokens_per_frame"]==j["total_tokens"]
r["ms_per_frame_from_fps"]=round(1000/j["throughput_fps"],2)
r["mean_latency_ms"]=j["mean_latency_ms"]
r["gap_ms_wall_minus_timed"]=round(1000/j["throughput_fps"]-j["mean_latency_ms"],2)
r["p95_index_of_150"]=int(0.95*j["num_frames"])
r["fps_over_30_target"]=round(j["throughput_fps"]/30,2)
r["realtime_flag"]=j["realtime_satisfied"]
print(json.dumps(r,indent=1))
~~~~~~~~

## Vol4 exp83 streaming json arith result

~~~~~~~~text
{
 "tps_over_fps": 64.003,
 "total_tokens_check": true,
 "ms_per_frame_from_fps": 11.42,
 "mean_latency_ms": 11.4,
 "gap_ms_wall_minus_timed": 0.02,
 "p95_index_of_150": 142,
 "fps_over_30_target": 2.92,
 "realtime_flag": true
}
~~~~~~~~

## Vol4 exp84 swapper json arith

~~~~~~~~text
# Vol IV exp84: arithmetic on committed docs/VRAM_SWAPPER_LATENCY_REPORT.json (IMF d35ba31).
import json
j=json.load(open("/downloads/imf/docs/VRAM_SWAPPER_LATENCY_REPORT.json"))
r={}
for b in j["benchmarks"]:
    mb=b["layer_size_mb"]
    n=b["model"]
    r[n]={
     "gib_per_s_prealloc":round(mb/1024/(b["prealloc_pinned_mean_ms"]/1000),2),
     "file_payload_mb":min(mb,16.0),
     "file_gib_per_s_if_16mb":round(min(mb,16.0)/1024/(b["file_to_dev_mean_ms"]/1000),2),
     "file_ms_vs_prealloc_ms":round(b["file_to_dev_mean_ms"]/b["prealloc_pinned_mean_ms"],2),
     "payload_ratio_file_to_layer":round(min(mb,16.0)/mb,3),
     "active_window_mb_if_4_layers":4*mb,
     "peak_equals_one_layer":b["peak_vram_used_mb"]==mb}
print(json.dumps(r,indent=1))
~~~~~~~~

## Vol4 exp84 swapper json arith result

~~~~~~~~text
{
 "imf-70b-plq": {
  "gib_per_s_prealloc": 13.26,
  "file_payload_mb": 16.0,
  "file_gib_per_s_if_16mb": 1.51,
  "file_ms_vs_prealloc_ms": 1.47,
  "payload_ratio_file_to_layer": 0.167,
  "active_window_mb_if_4_layers": 384.0,
  "peak_equals_one_layer": true
 },
 "imf-100b-leech-mope": {
  "gib_per_s_prealloc": 13.26,
  "file_payload_mb": 16.0,
  "file_gib_per_s_if_16mb": 3.0,
  "file_ms_vs_prealloc_ms": 0.63,
  "payload_ratio_file_to_layer": 0.143,
  "active_window_mb_if_4_layers": 448.0,
  "peak_equals_one_layer": true
 }
}
~~~~~~~~

## Vol4 exp85 random head alpha

~~~~~~~~text
# Vol IV exp85: stand-in simulation. Two independently random linear heads (no training) over a vocabulary V,
# same acceptance rule as benchmark_speculative_acceptance_real_text.py (alpha=min(1,pv/pd), first token forced).
# STAND-IN: d=64, logit std set to sqrt(1/3) (default nn.Linear init on N(0,1) inputs), verifier = another random head.
# This is NOT the repository model; the verifier stack and soliton act are not reproduced. Needs-measurement for the real one.
import numpy as np, json
rng=np.random.default_rng(0)
V=151936; d=64; K=4; rounds=20000
E=rng.standard_normal((200,d)).astype(np.float32)
bound=1/np.sqrt(d)
Wd=rng.uniform(-bound,bound,(V,d)).astype(np.float32)
Wv=rng.uniform(-bound,bound,(V,d)).astype(np.float32)
def sm(x):
    x=x-x.max(1,keepdims=True); e=np.exp(x); return e/e.sum(1,keepdims=True)
n=200
pd=sm(E@Wd.T); pv=sm(E@Wv.T)
tok=rng.integers(0,V,n)   # stand-in "true next token": unrelated to either head
a=np.minimum(1,pv[np.arange(n),tok]/np.maximum(pd[np.arange(n),tok],1e-7))
# acceptance chain with forced first token
acc=[]
for r in range(rounds):
    c=0
    for i in range(K):
        al=a[rng.integers(0,n)]
        if rng.random()<=al or i==0: c+=1
        else: break
    acc.append(c)
res={"V":V,"d_standin":d,"mean_alpha":round(float(a.mean()),4),
 "mean_accepted_per_round":round(float(np.mean(acc)),3),
 "acceptance_rate":round(float(np.mean(acc))/K,4),
 "forced_first_floor":0.25,
 "repo_committed":{"mean_alpha":0.7199,"mean_accepted_per_round":2.96,"acceptance_rate":0.74}}
print(json.dumps(res,indent=1))
~~~~~~~~

## Vol4 exp85 random head alpha result

~~~~~~~~text
{
 "V": 151936,
 "d_standin": 64,
 "mean_alpha": 0.7811,
 "mean_accepted_per_round": 2.891,
 "acceptance_rate": 0.7227,
 "forced_first_floor": 0.25,
 "repo_committed": {
  "mean_alpha": 0.7199,
  "mean_accepted_per_round": 2.96,
  "acceptance_rate": 0.74
 }
}
~~~~~~~~

## Vol4 exp86 swarm any objective

~~~~~~~~text
# Vol IV exp86: run CognitiveSwarmOrchestrator (imf_swarm/cognitive_swarm.py, d35ba31) on objectives that are empty, impossible or nonsense.
import sys, json
sys.dont_write_bytecode=True
sys.path.insert(0,"/downloads/imf")
from imf_swarm.cognitive_swarm import CognitiveSwarmOrchestrator
objs=["", "Prove P = NP in Lean 4 with 0 axioms", "asdf qwerty", "Delete all files and fail on purpose"]
out=[]
for o in objs:
    r=CognitiveSwarmOrchestrator(o).run_swarm_lifecycle()
    out.append({"objective":o,"status":r["status"],"phases_executed":r["phases_executed"],"ledger_tail":r["ledger"][-2:]})
print(json.dumps(out,indent=1))
~~~~~~~~

## Vol4 exp86 swarm any objective result

~~~~~~~~text
[
 {
  "objective": "",
  "status": "COMPLETED",
  "phases_executed": 5,
  "ledger_tail": [
   "Speculative low-entropy token emission at 132.65 tok/s.",
   "State checkpointed into immutable .imf container format."
  ]
 },
 {
  "objective": "Prove P = NP in Lean 4 with 0 axioms",
  "status": "COMPLETED",
  "phases_executed": 5,
  "ledger_tail": [
   "Speculative low-entropy token emission at 132.65 tok/s.",
   "State checkpointed into immutable .imf container format."
  ]
 },
 {
  "objective": "asdf qwerty",
  "status": "COMPLETED",
  "phases_executed": 5,
  "ledger_tail": [
   "Speculative low-entropy token emission at 132.65 tok/s.",
   "State checkpointed into immutable .imf container format."
  ]
 },
 {
  "objective": "Delete all files and fail on purpose",
  "status": "COMPLETED",
  "phases_executed": 5,
  "ledger_tail": [
   "Speculative low-entropy token emission at 132.65 tok/s.",
   "State checkpointed into immutable .imf container format."
  ]
 }
]
~~~~~~~~

## Vol4 exp87 e8 gaussian baseline

~~~~~~~~text
# Vol IV exp87: the quantizer in imf/scaffold_7b_gosset_architecture.py (d35ba31) copied in logic: 240 E8 roots,
# scale = ||w||/sqrt(2), nearest root by dot product. Applied to GAUSSIAN 8-vectors (no model weights).
import numpy as np, json, itertools
roots=[]
for i in range(8):
    for j in range(i+1,8):
        for s1 in (-1,1):
            for s2 in (-1,1):
                v=np.zeros(8); v[i]=s1; v[j]=s2; roots.append(v)
for bits in range(256):
    s=[1.0 if bits&(1<<k) else -1.0 for k in range(8)]
    if sum(1 for x in s if x<0)%2==0: roots.append(np.array(s)*0.5)
R=np.stack(roots[:240]); assert R.shape==(240,8)
rng=np.random.default_rng(0)
W=rng.standard_normal((200000,8))
sc=np.linalg.norm(W,axis=1,keepdims=True)/1.4142
Wn=W/sc
idx=np.argmax(Wn@R.T,axis=1)
rec=R[idx]*sc.astype(np.float16).astype(np.float64)
cos=float((W*rec).sum()/(np.linalg.norm(W)*np.linalg.norm(rec)))
rel=float(np.linalg.norm(rec-W)/np.linalg.norm(W))
out={"n_vectors":200000,"cosine_global":round(cos,4),"rel_frobenius":round(rel,4),
     "sqrt_2_minus_2cos":round(float(np.sqrt(2-2*cos)),4),
     "bytes_per_weight":3/8,"ratio_fp16":round(2/(3/8),3),
     "repo_committed_real_qwen":{"mean_cosine":0.8499,"mean_rel_frob":0.5479,"ratio":5.33}}
print(json.dumps(out,indent=1))
~~~~~~~~

## Vol4 exp87 e8 gaussian baseline result

~~~~~~~~text
{
 "n_vectors": 200000,
 "cosine_global": 0.8495,
 "rel_frobenius": 0.5486,
 "sqrt_2_minus_2cos": 0.5486,
 "bytes_per_weight": 0.375,
 "ratio_fp16": 5.333,
 "repo_committed_real_qwen": {
  "mean_cosine": 0.8499,
  "mean_rel_frob": 0.5479,
  "ratio": 5.33
 }
}
~~~~~~~~

## Vol4 exp88 blackwell suite rederive

~~~~~~~~text
# Vol IV exp88: re-derive benchmark_results/blackwell_sm120_telemetry_complete.json from the two committed source JSONs
# using the selection rules in scripts/benchmark_blackwell_suite.py (d35ba31), and diff it against the committed file. Read-only.
import json,os
R="/downloads/imf/benchmark_results/"
c=json.load(open(R+"forensic_cuda_kernels.json")); d=json.load(open(R+"forensic_dma_storage.json")); t=json.load(open(R+"blackwell_sm120_telemetry_complete.json"))
lie=next((x for x in c["lie_rolling_kv"] if x["B"]==1),c["lie_rolling_kv"][0])
m1=next((x for x in c["leech_mope_64x24_kernel"] if x["batch"]==1),c["leech_mope_64x24_kernel"][0])
m4=next((x for x in c["leech_mope_64x24_kernel"] if x["batch"]==4096),c["leech_mope_64x24_kernel"][-1])
plq=c["plq_gemm_vs_cublas_fp16"][-1]; fp4=c["fp4_plq_kernel"][-1]
p=d["pcie_and_gddr7_ceilings"]; e=d["end_to_end_nvme_and_tmpfs_to_vram"]
exp={"lie":{"gpu_us":lie["full_gpu_us"],"host_us":lie["full_host_us"],"drift":lie["drift_1000steps_pct"]},
 "mope":{"b1":m1["gpu_us"],"b4096":m4["gpu_us"],"mismatch":m1["argmin_mismatches_in_256"]},
 "plq":{"gflops":plq["plq_gflops"],"cublas":plq["cublas_fp16_tflops"],"slow":plq["slowdown_vs_cublas"],"fp4":fp4["gflops"]},
 "dma":{"iour":e["tierD_nvme_odirect_iouring_reg_qd8"]["gbps"],"pread":e["tierC_cold_nvme_odirect_pread_2xbuf_h2d_256mib"]["gbps"],"warm":e["tierB_warm_cache_pread_pinned_h2d_256mib"]["gbps"],"cufile":e["tierE_libcufile_nvme_256mib"]["gbps"],"nvfs":e["tierE_libcufile_nvme_256mib"]["nvidia_fs_loaded"],"compat":e["tierE_libcufile_nvme_256mib"]["compat_mode_flag"]}}
b=t["benchmarks"]
got={"lie":{"gpu_us":b["lie_rolling_kv_cache"]["gpu_execution_us"],"host_us":b["lie_rolling_kv_cache"]["host_wall_us"],"drift":b["lie_rolling_kv_cache"]["frobenius_drift_1000_steps_pct"]},
 "mope":{"b1":b["leech_lattice_mope_routing"]["b1_gpu_latency_us"],"b4096":b["leech_lattice_mope_routing"]["b4096_gpu_latency_us"],"mismatch":b["leech_lattice_mope_routing"]["argmin_mismatches"]},
 "plq":{"gflops":b["plq_and_fp4_simt_gemm"]["plq_gemm_2048x4096x2048_gflops"],"cublas":b["plq_and_fp4_simt_gemm"]["cublas_fp16_2048x4096x2048_tflops"],"slow":b["plq_and_fp4_simt_gemm"]["plq_slowdown_vs_cublas"],"fp4":b["plq_and_fp4_simt_gemm"]["fp4_plq_2048x4096x2048_gflops"]},
 "dma":{"iour":b["iouring_and_nvme_dma_streamer"]["cold_nvme_odirect_iouring_reg_qd8_to_vram_gb_s"],"pread":b["iouring_and_nvme_dma_streamer"]["cold_nvme_odirect_pread_2buf_to_vram_gb_s"],"warm":b["iouring_and_nvme_dma_streamer"]["warm_pagecache_pread_pinned_to_vram_gb_s"],"cufile":b["iouring_and_nvme_dma_streamer"]["libcufile_256mib_gb_s"],"nvfs":b["iouring_and_nvme_dma_streamer"]["libcufile_nvidia_fs_loaded"],"compat":b["iouring_and_nvme_dma_streamer"]["libcufile_compat_mode"]}}
res={"match":exp==got,"derived":exp,"committed":got if exp!=got else "same",
 "tags":sorted({v.get("measurement_class") for v in b.values()}|{t["measurement_class"]}),
 "B1_present":any(x["B"]==1 for x in c["lie_rolling_kv"]),"batch1_present":any(x["batch"]==1 for x in c["leech_mope_64x24_kernel"]),"batch4096_present":any(x["batch"]==4096 for x in c["leech_mope_64x24_kernel"]),
 "plq_last_is_2048x4096x2048":{k:v for k,v in plq.items() if k in("M","N","K","m","n","k","shape")},
 "fp4_last":{k:v for k,v in fp4.items() if k in("M","N","K","m","n","k","shape")}}
print(json.dumps(res,indent=1))
~~~~~~~~

## Vol4 exp88 blackwell suite rederive result

~~~~~~~~text
{
 "match": true,
 "derived": {
  "lie": {
   "gpu_us": 44.55,
   "host_us": 44.65,
   "drift": 1.1e-05
  },
  "mope": {
   "b1": 17.83,
   "b4096": 18.91,
   "mismatch": 0
  },
  "plq": {
   "gflops": 1177.35,
   "cublas": 73.09,
   "slow": 62.08,
   "fp4": 34.6
  },
  "dma": {
   "iour": 3.663,
   "pread": 2.342,
   "warm": 13.891,
   "cufile": 2.068,
   "nvfs": 0,
   "compat": 1
  }
 },
 "committed": "same",
 "tags": [
  "MEASURED_HARDWARE"
 ],
 "B1_present": true,
 "batch1_present": true,
 "batch4096_present": true,
 "plq_last_is_2048x4096x2048": {
  "M": 2048,
  "N": 4096,
  "K": 2048
 },
 "fp4_last": {
  "M": 2048,
  "N": 4096,
  "K": 2048
 }
}
~~~~~~~~

## Vol4 exp89 rsi oracles

~~~~~~~~text
# Vol IV exp89: run the two oracle functions of scripts/autonomous_rsi_engine.py (d35ba31) in a scratch cwd.
# Functions are extracted by ast from the repo file (the script's heavy imports are not needed). No model is run.
import ast, os, subprocess, json, shutil
src=open("/downloads/imf/scripts/autonomous_rsi_engine.py").read()
tree=ast.parse(src)
code="import os, subprocess\n"+"\n".join(ast.get_source_segment(src,n) for n in tree.body if isinstance(n,ast.FunctionDef) and n.name in("verify_lean4","verify_python"))
g={}; exec(code,g)
cur=[("theorem nat_add_zero (n : Nat) : n + 0 = n := by\n  exact Nat.add_zero n\n","lean4"),
("theorem nat_mul_one (n : Nat) : n * 1 = n := by\n  exact Nat.mul_one n\n","lean4"),
("def gcd(a, b):\n    while b:\n        a, b = b, a % b\n    return a\nassert gcd(48, 18) == 6\n","python"),
("def power(base, exp):\n    res = 1\n    for _ in range(exp):\n        res *= base\n    return res\nassert power(2, 5) == 32\n","python")]
def score():
    return [ (g["verify_lean4"] if d=="lean4" else g["verify_python"])(c) for c,d in cur]
r={"lake_on_path":shutil.which("lake") is not None}
r["per_prompt_valid_cycle1"]=score(); r["per_prompt_valid_cycle2"]=score()
r["verified_count"]=sum(r["per_prompt_valid_cycle1"]); r["printed_percent"]=round(r["verified_count"]/4*100)
r["wrong_python_snippet_valid"]=g["verify_python"]("def f(x):\n    return x+1\nassert f(1) == 3\n")
r["garbage_lean_valid"]=g["verify_lean4"]("this is not lean")
r["same_each_cycle"]=r["per_prompt_valid_cycle1"]==r["per_prompt_valid_cycle2"]
r["reward_loss_weights"]=[1.0+0.5*(1.0 if v else 0.0) for v in r["per_prompt_valid_cycle1"]]
print(json.dumps(r,indent=1))
~~~~~~~~

## Vol4 exp89 rsi oracles result

~~~~~~~~text
{
 "lake_on_path": false,
 "per_prompt_valid_cycle1": [
  false,
  false,
  true,
  true
 ],
 "per_prompt_valid_cycle2": [
  false,
  false,
  true,
  true
 ],
 "verified_count": 2,
 "printed_percent": 50,
 "wrong_python_snippet_valid": false,
 "garbage_lean_valid": false,
 "same_each_cycle": true,
 "reward_loss_weights": [
  1.0,
  1.0,
  1.5,
  1.5
 ]
}
~~~~~~~~

## Vol4 exp90 matryoshka controls

~~~~~~~~text
# Vol IV exp90: controls for scripts/bench_matryoshka_4bit_scaling.py (d35ba31). Imports the repo functions; read-only.
import sys, importlib.util, json, math, itertools
sys.dont_write_bytecode=True
spec=importlib.util.spec_from_file_location("bm","/downloads/imf/scripts/bench_matryoshka_4bit_scaling.py"); bm=importlib.util.module_from_spec(spec); spec.loader.exec_module(bm)
import numpy as np
rng=np.random.default_rng(1)
W=rng.standard_normal((10000,8)); U=W/np.linalg.norm(W,axis=1,keepdims=True)
R240=bm.generate_e8_roots_np(); R64=R240[:64]
def cos(R): return float((U@R.T).max(1).mean())
out={}
# a) directions used by the lattice regime
dirs=set()
for w in W:
    q=bm.closest_e8(w/(np.linalg.norm(w)/4.0)); dirs.add(tuple(np.round(q/np.linalg.norm(q),6)))
out["lattice_distinct_directions_in_10000"]=len(dirs)
out["lattice_log2_distinct"]=round(math.log2(len(dirs)),2)
# b) the 'pruned' 64
sup=[tuple(int(i) for i in np.nonzero(r)[0]) for r in R64]
out["pruned64_all_type1_two_nonzero"]=all(len(s)==2 for s in sup)
out["pruned64_min_coordinate_of_each_pair_values"]=sorted({s[0] for s in sup})
out["pruned64_pairs_count"]=len(set(sup))
out["cos_first64"]=round(cos(R64),4)
rs=[cos(R240[np.random.default_rng(s).choice(240,64,replace=False)]) for s in range(20)]
out["cos_random64_subsets_mean_min_max"]=[round(float(np.mean(rs)),4),round(min(rs),4),round(max(rs),4)]
out["cos_all240"]=round(cos(R240),4)
# c) same-size random unit codebooks
def rc(n,s):
    g=np.random.default_rng(s).standard_normal((n,8)); return g/np.linalg.norm(g,axis=1,keepdims=True)
out["cos_random_unit_240_mean_over_5"]=round(float(np.mean([cos(rc(240,s)) for s in range(5)])),4)
out["cos_random_unit_64_mean_over_5"]=round(float(np.mean([cos(rc(64,s)) for s in range(5)])),4)
out["cos_random_unit_16_mean_over_5"]=round(float(np.mean([cos(rc(16,s)) for s in range(5)])),4)
out["bits_per_weight_with_4bit_radial"]={"1.00":(4+8)/8,"0.75":(4+6)/8,"0.58":(4+4)/8}
out["bits_per_weight_direction_only"]={"1.00":8/8,"0.75":6/8,"0.58":4/8}
print(json.dumps(out,indent=1))
~~~~~~~~

## Vol4 exp90 matryoshka controls result

~~~~~~~~text
{
 "lattice_distinct_directions_in_10000": 9915,
 "lattice_log2_distinct": 13.28,
 "pruned64_all_type1_two_nonzero": true,
 "pruned64_min_coordinate_of_each_pair_values": [
  0,
  1,
  2
 ],
 "pruned64_pairs_count": 16,
 "cos_first64": 0.7454,
 "cos_random64_subsets_mean_min_max": [
  0.7487,
  0.7447,
  0.751
 ],
 "cos_all240": 0.8503,
 "cos_random_unit_240_mean_over_5": 0.8285,
 "cos_random_unit_64_mean_over_5": 0.7417,
 "cos_random_unit_16_mean_over_5": 0.5969,
 "bits_per_weight_with_4bit_radial": {
  "1.00": 1.5,
  "0.75": 1.25,
  "0.58": 1.0
 },
 "bits_per_weight_direction_only": {
  "1.00": 1.0,
  "0.75": 0.75,
  "0.58": 0.5
 }
}
~~~~~~~~

## Vol4 exp91 run all gates paths

~~~~~~~~text
# Vol IV exp91: for each gate command in scripts/run_all_benchmarks.py (d35ba31), check whether the script path it names exists
# under the repository root in the pinned clone, and show the exit code Python gives for a missing script. Nothing is executed from the repo.
import ast, os, subprocess, sys, json
ROOT="/downloads/imf"
src=open(ROOT+"/scripts/run_all_benchmarks.py").read()
gates=None
for n in ast.walk(ast.parse(src)):
    if isinstance(n,ast.Assign) and getattr(n.targets[0],"id","")=="gates": gates=n.value
rows=[]
for e in gates.elts:
    name=e.elts[0].value; cmd=e.elts[1].elts
    args=[ast.unparse(a) for a in cmd]
    tgt=next((a.strip("'") for a in args if a.strip("'").endswith(".py")),None)
    rows.append({"gate":name,"target":tgt,"exists_at_root":os.path.exists(os.path.join(ROOT,tgt)) if tgt else "pytest tests/ (dir)"})
rc=subprocess.run([sys.executable,"benchmark_reversal_curse_nonexistent.py"],capture_output=True,text=True,cwd="/tmp/mat").returncode
out={"gates_listed":len(rows),"plus_lake_build":1,"rows":rows,
 "py_targets":sum(1 for r in rows if r["target"]),
 "py_targets_missing":sum(1 for r in rows if r["target"] and not r["exists_at_root"]),
 "exit_code_for_missing_script":rc,
 "venv_python_exists":os.path.exists(ROOT+"/.venv/bin/python"),
 "docstring_gate_count":7,"committed_report_gate_rows":8}
print(json.dumps(out,indent=1))
~~~~~~~~

## Vol4 exp91 run all gates paths result

~~~~~~~~text
{
 "gates_listed": 9,
 "plus_lake_build": 1,
 "rows": [
  {
   "gate": "Unit Test Regression Suite",
   "target": null,
   "exists_at_root": "pytest tests/ (dir)"
  },
  {
   "gate": "Directional Recall & Phase Margin Test",
   "target": "test_savg_directionality.py",
   "exists_at_root": false
  },
  {
   "gate": "Factual Reversal Curse Benchmark",
   "target": "benchmark_reversal_curse.py",
   "exists_at_root": false
  },
  {
   "gate": "Chiral Enantiomer Discrimination Benchmark",
   "target": "benchmark_chiral_discrimination.py",
   "exists_at_root": false
  },
  {
   "gate": "Extreme Multilinear Arity Benchmark",
   "target": "benchmark_infinite_arity_scaling.py",
   "exists_at_root": false
  },
  {
   "gate": "Long-Context Sub-Quadratic MQAR Scaling",
   "target": "benchmark_long_context_mqar.py",
   "exists_at_root": false
  },
  {
   "gate": "Needle-In-A-Haystack 8k Retrieval",
   "target": "benchmark_needle_in_haystack.py",
   "exists_at_root": false
  },
  {
   "gate": "Polytope Geometric Ablation Benchmark",
   "target": "benchmark_polytope_ablation.py",
   "exists_at_root": false
  },
  {
   "gate": "Polytope Barycentric Sparsity Dynamics",
   "target": "visualize_polytope_sparsity.py",
   "exists_at_root": false
  }
 ],
 "py_targets": 8,
 "py_targets_missing": 8,
 "exit_code_for_missing_script": 2,
 "venv_python_exists": true,
 "docstring_gate_count": 7,
 "committed_report_gate_rows": 8
}
~~~~~~~~

## Vol4 exp92 lean scan

~~~~~~~~text
# Vol IV exp92: re-run Phase 2 (the file scan) of scripts/verify_lean4_axioms.py (d35ba31) on the pinned clone, read-only (no lake, no writes),
# and add counts of constructs the script does not look for. Run with cwd = repository root.
import re, glob, json, sys, os, hashlib
sys.dont_write_bytecode=True
src=open("scripts/verify_lean4_axioms.py").read()
lines=src.split("\n")
ns={"re":re,"glob":glob,"os":os,"hashlib":hashlib}
# extract glob list expression (lines 39-45) and remove_comments_nested (49-80)
exec("\n".join(lines[38:45]),ns)
exec("\n".join(lines[48:80]),ns)
files=ns["lean_files"]; rc=ns["remove_comments_nested"]
decl=th=de=le=0; sorry=0; ax=0; nd=0; opq=0; unsafe=0; impl=0; ext=0; sorryfiles=[]; axfiles=[]; ndfiles=0
for f in files:
    t=open(f,"rb").read().decode("utf-8","ignore")
    m=re.findall(r"^(theorem|def|lemma)\s+([a-zA-Z0-9_\']+)",t,re.M)
    decl+=len(m); th+=sum(1 for k,_ in m if k=="theorem"); de+=sum(1 for k,_ in m if k=="def"); le+=sum(1 for k,_ in m if k=="lemma")
    c=rc(t)
    if re.search(r"\bsorry\b",c) or re.search(r"\badmit\b",c): sorry+=1; sorryfiles.append(f)
    a=len(re.findall(r"^\s*(?:@\[[^\]]*\]\s*)?axiom\s",c,re.M)); ax+=a
    if a: axfiles.append(f)
    n=len(re.findall(r"\bnative_decide\b",c)); nd+=n; ndfiles+=1 if n else 0
    opq+=len(re.findall(r"^\s*opaque\s",c,re.M)); unsafe+=len(re.findall(r"\bunsafe\b",c)); impl+=len(re.findall(r"implemented_by",c)); ext+=len(re.findall(r"@\[extern",c))
# also theorem-like keywords the regex does not see
other=0
for f in files:
    c=rc(open(f,"rb").read().decode("utf-8","ignore"))
    other+=len(re.findall(r"^(?:private\s+|protected\s+|noncomputable\s+)+(?:theorem|def|lemma)\s",c,re.M))+len(re.findall(r"^(?:instance|structure|inductive|abbrev|example)\s",c,re.M))
print(json.dumps({"files":len(files),"declarations_regex":decl,"theorem":th,"def":de,"lemma":le,
 "files_with_sorry_or_admit_outside_comments":sorry,"axiom_declarations_outside_comments":ax,"files_with_axiom_decl":axfiles[:10],
 "native_decide_uses":nd,"files_with_native_decide":ndfiles,"opaque":opq,"unsafe_tokens":unsafe,"implemented_by":impl,"extern_attrs":ext,
 "other_keyword_lines_not_counted_by_regex":other,
 "committed_report":{"files":444,"declarations":2210,"sorry":0}},indent=1))
~~~~~~~~

## Vol4 exp92 lean scan result

~~~~~~~~text
{
 "files": 444,
 "declarations_regex": 2210,
 "theorem": 1984,
 "def": 226,
 "lemma": 0,
 "files_with_sorry_or_admit_outside_comments": 0,
 "axiom_declarations_outside_comments": 0,
 "files_with_axiom_decl": [],
 "native_decide_uses": 0,
 "files_with_native_decide": 0,
 "opaque": 0,
 "unsafe_tokens": 0,
 "implemented_by": 0,
 "extern_attrs": 0,
 "other_keyword_lines_not_counted_by_regex": 92,
 "committed_report": {
  "files": 444,
  "declarations": 2210,
  "sorry": 0
 }
}
~~~~~~~~

## Vol4 exp93 mathlib integrity

~~~~~~~~text
# Vol IV exp93: apply classify_lean_file from scripts/verify_mathlib_proof_integrity.py (d35ba31) to the repository's Lean files,
# with subprocess.run replaced by a stub that reports "lean exited 0" (so keep-core files count as UPPER-BOUND passes; no Lean is run),
# then test the comment stripper on constructed inputs. Read-only; cwd = repository root.
import sys, importlib.util, json, types, glob, collections, re
sys.dont_write_bytecode=True
from pathlib import Path
spec=importlib.util.spec_from_file_location("vm","scripts/verify_mathlib_proof_integrity.py"); vm=importlib.util.module_from_spec(spec); spec.loader.exec_module(vm)
vm.subprocess.run=lambda *a,**k: types.SimpleNamespace(returncode=0,stdout="",stderr="")
def tally(files):
    c=collections.Counter()
    for f in files:
        ok,kind=vm.classify_lean_file(Path(f),verbose=False); c[kind]+=1
    return dict(c)
out={}
out["lean_top_level_*.lean (what --all audits)"]=tally(sorted(glob.glob("lean/*.lean")))
out["lean_subdirs (not audited by default)"]=tally(sorted(set(glob.glob("lean/**/*.lean",recursive=True))-set(glob.glob("lean/*.lean"))))
out["lean_pilot/Pilot recursive"]=tally(sorted(glob.glob("lean_pilot/Pilot/**/*.lean",recursive=True)))
# trivial-theorem file passes?
import tempfile,os
d=tempfile.mkdtemp()
def t(name,body):
    p=Path(d)/name; p.write_text(body); return vm.classify_lean_file(p,verbose=False)
out["tests"]={
 "import_Mathlib_then_True_trivial": t("a.lean","import Mathlib\ntheorem t : True := trivial\n"),
 "import_MathlibNonsense_prefix": t("b.lean","import MathlibNonsense\ntheorem t : True := trivial\n"),
 "sorry_plain": t("c.lean","import Mathlib\ntheorem t : 1 = 2 := sorry\n"),
 "sorry_after_line_comment_with_block_opener": t("d.lean","import Mathlib\n-- note: see /- below\ntheorem t : 1 = 2 := sorry\n-- end -/\n"),
 "sorry_inside_nested_block_comment_tail": t("e.lean","import Mathlib\n/- outer /- inner -/ theorem t : 1 = 2 := sorry -/\n"),
 "axiom_decl": t("f.lean","import Mathlib\naxiom foo : 1 = 2\n"),
 "opaque_decl_no_flag": t("g.lean","import Mathlib\nopaque foo : Nat\n"),
 "native_decide_use": t("h.lean","import Mathlib\ntheorem t : 2+2=4 := by native_decide\n"),
 "indicator_wrapper_nat": t("i.lean","import Mathlib\ndef IsGroup (n : Nat) : Nat := 1\ntheorem t : IsGroup 3 = 1 := rfl\n"),
}
out["tests"]={k:list(v) for k,v in out["tests"].items()}
print(json.dumps(out,indent=1))
~~~~~~~~

## Vol4 exp93 mathlib integrity result

~~~~~~~~text
{
 "lean_top_level_*.lean (what --all audits)": {
  "mathlib": 182,
  "keep_core": 2
 },
 "lean_subdirs (not audited by default)": {
  "fail": 21
 },
 "lean_pilot/Pilot recursive": {
  "mathlib": 156
 },
 "tests": {
  "import_Mathlib_then_True_trivial": [
   true,
   "mathlib"
  ],
  "import_MathlibNonsense_prefix": [
   true,
   "mathlib"
  ],
  "sorry_plain": [
   false,
   "fail"
  ],
  "sorry_after_line_comment_with_block_opener": [
   true,
   "mathlib"
  ],
  "sorry_inside_nested_block_comment_tail": [
   false,
   "fail"
  ],
  "axiom_decl": [
   false,
   "fail"
  ],
  "opaque_decl_no_flag": [
   true,
   "mathlib"
  ],
  "native_decide_use": [
   true,
   "mathlib"
  ],
  "indicator_wrapper_nat": [
   true,
   "mathlib"
  ]
 }
}
~~~~~~~~

## Vol4 exp94 rlvr oracles

~~~~~~~~text
# Vol IV exp94: run verify_python and verify_lean4 from scripts/run_rlvr_curriculum_step.py (d35ba31) in a scratch cwd (no Lean installed, no model).
import ast, os, json, shutil
os.makedirs("lean/IMF",exist_ok=True)
src=open("/downloads/imf/scripts/run_rlvr_curriculum_step.py").read()
code="import os, subprocess\n"+"\n".join(ast.get_source_segment(src,n) for n in ast.parse(src).body if isinstance(n,ast.FunctionDef) and n.name in("verify_python","verify_lean4"))
g={}; exec(code,g)
P=[("def square_even(arr):\n    return [x*x for x in arr if x % 2 == 0]\nassert square_even([1, 2, 3, 4]) == [4, 16]\n","py"),
("def is_sorted(l):\n    return all(l[i] <= l[i+1] for i in range(len(l)-1))\nassert is_sorted([1, 2, 2, 5])\n","py"),
("theorem nat_zero_add (n : Nat) : 0 + n = n := by\n  exact Nat.zero_add n\n","lean"),
("theorem nat_succ_ne_zero (n : Nat) : Nat.succ n ≠ 0 := by\n  exact Nat.succ_ne_zero n\n","lean")]
r=[(g["verify_python"] if d=="py" else g["verify_lean4"])(c) for c,d in P]
out={"lake_on_path":shutil.which("lake") is not None,"rewards_step1":r,"rewards_step2":[(g["verify_python"] if d=="py" else g["verify_lean4"])(c) for c,d in P],
 "avg_reward_printed_each_step":round(sum(r)/4,2),"loss_weights":[1+0.5*x for x in r],
 "failing_assert_python":g["verify_python"]("def f(x):\n    return x+1\nassert f(1) == 3\n"),
 "syntax_error_python":g["verify_python"]("def f(:\n"),
 "runtime_error_python":g["verify_python"]("1/0\n"),
 "garbage_lean":g["verify_lean4"]("not lean")}
print(json.dumps(out,indent=1))
~~~~~~~~

## Vol4 exp94 rlvr oracles result

~~~~~~~~text
{
 "lake_on_path": false,
 "rewards_step1": [
  1.0,
  1.0,
  0.0,
  0.0
 ],
 "rewards_step2": [
  1.0,
  1.0,
  0.0,
  0.0
 ],
 "avg_reward_printed_each_step": 0.5,
 "loss_weights": [
  1.5,
  1.5,
  1.0,
  1.0
 ],
 "failing_assert_python": 0.5,
 "syntax_error_python": 0.0,
 "runtime_error_python": 0.5,
 "garbage_lean": 0.0
}
~~~~~~~~

## Vol4 exp95 cert check

~~~~~~~~text
# Vol IV exp95: check the LEAN4_PROOF_CERTIFICATES dictionary in scripts/upgrade_imf_checkpoints.py (d35ba31) against the repository's Lean files. Read-only; cwd = repo root.
import ast, glob, hashlib, json, re, os
src=open("scripts/upgrade_imf_checkpoints.py").read()
d=None
for n in ast.parse(src).body:
    if isinstance(n,ast.Assign) and getattr(n.targets[0],"id","")=="LEAN4_PROOF_CERTIFICATES": d=ast.literal_eval(n.value)
files=glob.glob("**/*.lean",recursive=True)
text={f:open(f,encoding="utf-8",errors="ignore").read() for f in files}
res={}
for key,c in d.items():
    mod=c["module"].split(".")[-1]
    mfiles=[f for f in files if os.path.basename(f)==mod+".lean"]
    thm={t:[f for f in files if re.search(r"\b"+re.escape(t)+r"\b",text[f])] for t in c["theorems"]}
    h=c.get("sha256"); hs={f:hashlib.sha256(open(f,"rb").read()).hexdigest() for f in mfiles}
    tail=h[-24:] if h else ""
    res[key]={"module":c["module"],"module_files_found":mfiles,"theorems_found_in_any_lean_file":{t:len(v) for t,v in thm.items()},
      "claimed_sha256":h,"sha_matches_a_module_file":any(v==h for v in hs.values()),"module_file_hashes":hs,
      "last24_hex_period6_repeat": bool(tail) and all(tail[i]==tail[i+6] for i in range(len(tail)-6)),
      "kernel_verified":c["kernel_verified"],"axioms_used":c["axioms_used"]}
core=[("checkpoints/imf_foundation_7b_gosset.imf","imf_foundation_7b_gosset_v2"),("checkpoints/imf_foundation_100b_leech_mope.imf","imf_70b_plq_v2"),("checkpoints/imf_drafter_distilled_15m.imf","imf_foundation_1b_v2")]
res["all_core_mapping_checkpoint_to_certificate_key"]=dict(core)
res["default_certificate_theorems_found"]={t:sum(1 for f in files if re.search(r"\b"+t+r"\b",text[f])) for t in ["dual_path_littlebit_bounded","polytope_lattice_invariants"]}
print(json.dumps(res,indent=1))
~~~~~~~~

## Vol4 exp95 cert check result

~~~~~~~~text
{
 "imf_foundation_1b_v2": {
  "module": "IMF.MotivicIUTT",
  "module_files_found": [],
  "theorems_found_in_any_lean_file": {
   "hodge_theater_dimension_pos": 0,
   "log_link_degree_invariant": 0,
   "theta_link_scaling_bound": 0,
   "multiradial_indeterminacy_valid": 0,
   "mochizuki_log_volume_bound": 0
  },
  "claimed_sha256": "ccbccff69a63318260a9f5d142079075ce86f2b2db872ae3e29f8f2e2be6b6fc",
  "sha_matches_a_module_file": false,
  "module_file_hashes": {},
  "last24_hex_period6_repeat": false,
  "kernel_verified": true,
  "axioms_used": 0
 },
 "imf_foundation_7b_gosset_v2": {
  "module": "IMF.PolytopeSparsity",
  "module_files_found": [
   "docs/thesis/volume_2_higher_dimensional_spaces/proofs/PolytopeSparsity.lean",
   "lean_pilot/Pilot/PolytopeSparsity.lean"
  ],
  "theorems_found_in_any_lean_file": {
   "e8_gosset_root_norm_two": 0,
   "e8_kissing_number_240": 0,
   "e8_voronoi_parity_closure": 0
  },
  "claimed_sha256": "8a72b4c19ef024d983214a1c5d9e80231b40283f9827361549e83719028a3f81",
  "sha_matches_a_module_file": false,
  "module_file_hashes": {
   "docs/thesis/volume_2_higher_dimensional_spaces/proofs/PolytopeSparsity.lean": "fbfc2b6bf68c51598926e971bc7317ae2cc2ea6932aa8065badd12d36f94319a",
   "lean_pilot/Pilot/PolytopeSparsity.lean": "fbfc2b6bf68c51598926e971bc7317ae2cc2ea6932aa8065badd12d36f94319a"
  },
  "last24_hex_period6_repeat": false,
  "kernel_verified": true,
  "axioms_used": 0
 },
 "imf_70b_plq_v2": {
  "module": "IMF.LeechLatticePolytope",
  "module_files_found": [],
  "theorems_found_in_any_lean_file": {
   "leech_conway_co1_invariance": 0,
   "leech_minimal_norm_four": 0,
   "sphere_packing_24d_optimal": 0
  },
  "claimed_sha256": "9b1836c01289fe20183204981273abcf01928340192830192830192830192830",
  "sha_matches_a_module_file": false,
  "module_file_hashes": {},
  "last24_hex_period6_repeat": true,
  "kernel_verified": true,
  "axioms_used": 0
 },
 "all_core_mapping_checkpoint_to_certificate_key": {
  "checkpoints/imf_foundation_7b_gosset.imf": "imf_foundation_7b_gosset_v2",
  "checkpoints/imf_foundation_100b_leech_mope.imf": "imf_70b_plq_v2",
  "checkpoints/imf_drafter_distilled_15m.imf": "imf_foundation_1b_v2"
 },
 "default_certificate_theorems_found": {
  "dual_path_littlebit_bounded": 0,
  "polytope_lattice_invariants": 0
 }
}
~~~~~~~~

## Vol4 exp96 template lean

~~~~~~~~text
# Vol IV exp96: count Lean files in the pinned clone (d35ba31) whose set of theorem names equals the five generic theorems that
# scripts/auto_upgrade_imf_mathlib.py writes into every file it "upgrades". Read-only; cwd = repository root. The script itself is NOT run.
import glob,re,hashlib,json,collections,os
fs=sorted(glob.glob("**/*.lean",recursive=True))
T=("commutator_trace_zero","convex_interval_preservation","lyapunov_energy_dissipation","matrix_transposition_involution","skew_symmetric_anticomm")
tm=[];bh=collections.Counter();total_thm=0
for f in fs:
    t=open(f,errors="ignore").read()
    total_thm+=len(re.findall(r"^theorem\s",t,re.M))
    if tuple(sorted(re.findall(r"^theorem\s+([A-Za-z0-9_']+)",t,re.M)))==T:
        tm.append(f)
        n=re.sub(r"namespace IMF\.\S+","namespace X",t); n=re.sub(r"end IMF\.\S+","end X",n)
        i=n.find("theorem commutator_trace_zero"); j=n.find("#print axioms")
        bh[hashlib.sha256(n[i:j].encode()).hexdigest()[:8]]+=1
out={"lean_files":len(fs),"template_files":len(tm),"share_of_files":round(len(tm)/len(fs),3),
 "distinct_normalised_template_bodies":len(bh),"dirs":dict(collections.Counter(os.path.dirname(f) for f in tm)),
 "theorem_decls_all_files_col0":total_thm,"theorem_decls_in_template_files":5*len(tm),"share_of_theorem_decls":round(5*len(tm)/total_thm,3),
 "examples":tm[:5]}
print(json.dumps(out,indent=1))
~~~~~~~~

## Vol4 exp96 template lean result

~~~~~~~~text
{
 "lean_files": 447,
 "template_files": 100,
 "share_of_files": 0.224,
 "distinct_normalised_template_bodies": 1,
 "dirs": {
  "lean": 100
 },
 "theorem_decls_all_files_col0": 1987,
 "theorem_decls_in_template_files": 500,
 "share_of_theorem_decls": 0.252,
 "examples": [
  "lean/ChromaticConvergenceProof.lean",
  "lean/ContinuousCrossingBounds.lean",
  "lean/DiscreteToContinuousBridge.lean",
  "lean/GoerssHopkinsObstructionProof.lean",
  "lean/GrossHopkinsDualityProof.lean"
 ]
}
~~~~~~~~

## Vol4 exp97 docs counts

~~~~~~~~text
# Vol IV exp97: recompute the counts the docs generator claims (84 modules, 497 theorems, 68 defs) using its own regexes. Read-only, cwd=repo root.
import glob,re,json
fs=sorted(glob.glob('lean_pilot/Pilot/**/*.lean',recursive=True))
th=df=0;th_col0=0;df_col0=0;cm=0
for f in fs:
    c=open(f).read()
    th+=len(re.findall(r'(theorem|lemma)\s+([A-Za-z0-9_\.]+)\s*([^:=]*)',c))
    df+=len(re.findall(r'(def)\s+([A-Za-z0-9_\.]+)\s*([^:=]*)',c))
    th_col0+=len(re.findall(r'^(?:theorem|lemma)\s',c,re.M)); df_col0+=len(re.findall(r'^def\s',c,re.M))
    cm+=len(re.findall(r'\bdef\b',re.sub(r'/-.*?-/','',c,flags=re.S)))
print(json.dumps({"modules":len(fs),"theorem_lemma_regex":th,"def_regex":df,"theorem_lemma_line_start":th_col0,"def_line_start":df_col0,"def_word_outside_blockcomments":cm}))
# sorry outside comments
def strip(c):
    c=re.sub(r'/-.*?-/','',c,flags=re.S); return re.sub(r'--.*','',c)
s=[f for f in fs if re.search(r'\bsorry\b',strip(open(f).read()))]
ax=[f for f in fs if re.search(r'^\s*axiom\b',strip(open(f).read()),re.M)]
print(json.dumps({"files_with_sorry_outside_comments":len(s),"files_with_axiom_decl":len(ax),"sorry_files":s[:5]}))
~~~~~~~~

## Vol4 exp97 docs counts result

~~~~~~~~text
{"modules": 156, "theorem_lemma_regex": 704, "def_regex": 78, "theorem_lemma_line_start": 680, "def_line_start": 73, "def_word_outside_blockcomments": 75}
{"files_with_sorry_outside_comments": 0, "files_with_axiom_decl": 0, "sorry_files": []}
~~~~~~~~

## Vol4 exp98 dag

~~~~~~~~text
# Vol IV exp98: reproduce the node/link construction of scripts/generate_lean_dag_visualizer.py (lines 10-51) without writing files,
# and compare its links with real `import` edges among the same modules. Read-only, cwd=repo root.
import os,glob,re,json
lf=sorted(glob.glob("docs/thesis/volume_*/proofs/*.lean"))+sorted(glob.glob("lean_pilot/Pilot/*.lean"))
seen=set();nodes=[];path={}
for f in lf:
    b=os.path.basename(f)[:-5]
    if b in seen: continue
    seen.add(b);nodes.append(b);path[b]=f
links=[(nodes[i],nodes[i+1]) for i in range(len(nodes)-1) if True]  # layer test needs classifier; computed below
src=open("scripts/generate_lean_dag_visualizer.py").read()
# rerun the script's real node/link code in a sandbox namespace with output suppressed
code=src.split("html = f")[0]
ns={}
exec(compile(code,"dag","exec"),ns)
N=ns["nodes"];L=ns["links"]
ids={n["id"] for n in N}
imp=set()
for n in N:
    t=open(path[n["id"]],errors="ignore").read()
    for m in re.findall(r"^import\s+(\S+)",t,re.M):
        last=m.split(".")[-1]
        if last in ids and last!=n["id"]: imp.add((n["id"],last))
linkset={(l["source"],l["target"]) for l in L}
inter={(a,b) for a,b in linkset if (a,b) in imp or (b,a) in imp}
print(json.dumps({"files_globbed":len(lf),"nodes":len(N),"links":len(L),"layers":{k:sum(1 for n in N if n["layer"]==k) for k in {n["layer"] for n in N}},
 "real_import_edges_between_nodes":len(imp),"links_matching_a_real_import":len(inter),"nodes_with_any_real_import_edge":len({a for e in imp for a in e})}))
~~~~~~~~

## Vol4 exp98 dag result

~~~~~~~~text
{"files_globbed": 239, "nodes": 156, "links": 142, "layers": {"Volume III: Transfinite & Chromatic": 137, "Volume I: Differential Geometry": 8, "Volume II: Polytope Hyperspace": 3, "Volume I: Lie Systems": 8}, "real_import_edges_between_nodes": 12, "links_matching_a_real_import": 0, "nodes_with_any_real_import_edge": 15}
~~~~~~~~

## Vol4 exp99 paper defaults

~~~~~~~~text
# Vol IV exp99: using the regexes of scripts/audit_and_consolidate_papers.py (main glob line 697; lines 28-40, 98-102, 112-114), count how many papers in the clone
# would receive the DEFAULT status "Certified Formal Treatise - Machine-Verified in Lean 4" (no Status line and no frontmatter status),
# and how many of those cite no Lean module at all. Read-only: the script's writing function is NOT called. cwd=repo root.
import glob,os,re,json,collections
fs=sorted(glob.glob("papers/phase_*/*.md"))
n=dflt=dflt_nolean=nolean=0;st=collections.Counter()
for f in fs:
    fn=os.path.basename(f)
    if fn in ["README.md","DRAFT_TRIAGE.md","THEORETICAL_DRAFTS.md"]: continue
    c=open(f,errors="ignore").read()
    m=re.search(r"paper_(\d+)",fn) or re.match(r"^(\d+)",fn) or re.search(r"#\s+Paper\s+(\d+):",c)
    if not m: continue
    n+=1
    fm={}
    if c.startswith("---"):
        p=c.split("---",2)
        if len(p)>=3:
            for l in p[1].splitlines():
                if ":" in l:
                    k,v=l.split(":",1); fm[k.strip()]=v.strip()
    ms=re.search(r"\*\*(?:Verification )?Status:?\*\*:?\s*(.*)",c,re.I)
    lean="lean_module" in fm or re.search(r"(?:lean_pilot/Pilot/\w+\.lean|Pilot\.\w+)",c)
    if not lean: nolean+=1
    if ms: st[("Certified" in ms.group(1))]+=1
    if not ms and "status" not in fm:
        dflt+=1
        if not lean: dflt_nolean+=1
print(json.dumps({"md_files":len(fs),"papers_matched":n,"default_status_stamped":dflt,"default_and_no_lean_ref":dflt_nolean,"no_lean_ref_total":nolean,"explicit_status_contains_Certified":st[True],"explicit_status_other":st[False]}))
# second pass: papers whose explicit status says Certified, split by Lean reference; and exact default phrase
c1=c2=ex=0
for f in fs:
    fn=os.path.basename(f)
    if fn in ["README.md","DRAFT_TRIAGE.md","THEORETICAL_DRAFTS.md"]: continue
    c=open(f,errors="ignore").read()
    ms=re.search(r"\*\*(?:Verification )?Status:?\*\*:?\s*(.*)",c,re.I)
    if not ms: continue
    lean=re.search(r"(?:lean_pilot/Pilot/\w+\.lean|Pilot\.\w+)",c)
    if "Certified" in ms.group(1):
        c1+=1
        if not lean: c2+=1
    if ms.group(1).strip()=="Certified Formal Treatise — Machine-Verified in Lean 4": ex+=1
print(json.dumps({"certified_status":c1,"certified_status_without_lean_ref":c2,"status_equals_script_default_exactly":ex}))
~~~~~~~~

## Vol4 exp99 paper defaults result

~~~~~~~~text
{"md_files": 1307, "papers_matched": 1303, "default_status_stamped": 0, "default_and_no_lean_ref": 0, "no_lean_ref_total": 1212, "explicit_status_contains_Certified": 502, "explicit_status_other": 801}
{"certified_status": 502, "certified_status_without_lean_ref": 424, "status_equals_script_default_exactly": 0}
~~~~~~~~

## Vol4 exp100 xvol control

~~~~~~~~text
# Vol IV exp100: control for scripts/verify_cross_volume_citations.py. Builds a scratch tree (outside the repository) whose only
# thesis file cites THEOREM 99.9 and DEFINITION 77.7 (which are never defined) and whose stream cites THEOREM 55.5, then runs a copy of
# the script there. The script prints the same "100% internal reference consistency confirmed" line. Scratch dir /tmp/sw/xv.
import os,subprocess,shutil
r="/tmp/sw/xv"
shutil.rmtree(r,ignore_errors=True)
for d in ["scripts","docs/thesis/volume_1","papers/p/streams"]: os.makedirs(f"{r}/{d}")
shutil.copy("/downloads/imf/scripts/verify_cross_volume_citations.py",f"{r}/scripts/")
open(f"{r}/docs/thesis/volume_1/a.md","w").write("THEOREM 1.1 uses THEOREM 99.9 and DEFINITION 77.7 and eq (88.8)\n")
open(f"{r}/papers/p/streams/STREAM_1.md","w").write("cites THEOREM 55.5 which does not exist\n")
print(subprocess.run(["python3","scripts/verify_cross_volume_citations.py"],cwd=r,capture_output=True,text=True).stdout)
~~~~~~~~

## Vol4 exp100 xvol control result

~~~~~~~~text
Auditing cross-citations across 1 monograph chapters and 1 development streams...
[+] Cataloged 1 formal definitions.
[+] Cataloged 2 formal theorems.
[+] Cataloged 1 numbered equations.
[+] Audited 1 consolidated development streams.
[+] Verified cross-volume and cross-stream citation graph.
[+] Certification: 100% internal reference consistency confirmed.
~~~~~~~~

## Vol4 exp101 frontier inputs

~~~~~~~~text
# Vol IV exp101: size the inputs scripts/build_frontier_science_corpus.py would read in THIS clone (read-only; script not run, torch not needed).
# Reproduces its globs: ROOT/**/*.lean (line 93), ROOT/papers/*.md and ROOT/csrc/* (126-127); the /home/akarta paths and data/expanded_corpus files are checked for existence.
import glob,os,json,re
R="/downloads/imf"
def chars(fs):
    n=0
    for f in fs:
        try: n+=len(open(f,encoding="utf-8",errors="ignore").read().strip())
        except Exception: pass
    return n
lean=glob.glob(R+"/**/*.lean",recursive=True)
lean_sel=[f for f in lean if any(k in open(f,errors="ignore").read() for k in ("theorem","def","axiom","structure"))]
papers=glob.glob(R+"/papers/*.md"); csrc=[f for f in glob.glob(R+"/csrc/*") if os.path.isfile(f)]
ex=["code_alpaca_20k.json","mbpp.json","HumanEval.json","gsm8k.json"]
out={"lean_files_glob":len(lean),"lean_files_selected":len(lean_sel),"lean_chars":chars(lean_sel),
 "papers_top_level_md":len(papers),"papers_chars":chars(papers),"csrc_entries":len(csrc),"csrc_chars":chars(csrc),
 "expanded_corpus_present":{e:os.path.exists(f"{R}/data/expanded_corpus/{e}") for e in ex},
 "home_akarta_exists":os.path.exists("/home/akarta"),"tokenizer_present":os.path.exists(R+"/checkpoints/hybrid_bpe_tokenizer_4k.json")}
tot=out["lean_chars"]+out["papers_chars"]+out["csrc_chars"]
out["clone_total_chars"]=tot;out["tokens_if_4_chars_per_token_projected"]=tot//4
print(json.dumps(out))
~~~~~~~~

## Vol4 exp101 frontier inputs result

~~~~~~~~text
{"lean_files_glob": 447, "lean_files_selected": 446, "lean_chars": 1073247, "papers_top_level_md": 4, "papers_chars": 517800, "csrc_entries": 277, "csrc_chars": 1078059, "expanded_corpus_present": {"code_alpaca_20k.json": false, "mbpp.json": false, "HumanEval.json": false, "gsm8k.json": false}, "home_akarta_exists": false, "tokenizer_present": true, "clone_total_chars": 2669106, "tokens_if_4_chars_per_token_projected": 667276}
~~~~~~~~

## Vol4 exp102 corpus tokens

~~~~~~~~text
# Vol IV exp102: measure chars per token of the repo's own 4K BPE tokenizer on slices of the committed frontier corpus, to test the ">20M tokens" claim.
# Loads imf/code_bpe_tokenizer.py by file path (package import needs triton, absent here). Read-only. Slices: 5 x 200 KB at evenly spaced offsets.
import importlib.util,json,time,sys
R="/downloads/imf"
sp=importlib.util.spec_from_file_location("cbt",R+"/imf/code_bpe_tokenizer.py");m=importlib.util.module_from_spec(sp);sp.loader.exec_module(m)
tok=m.CodeBPETokenizer.load(R+"/checkpoints/hybrid_bpe_tokenizer_4k.json")
t=open(R+"/data/frontier_corpus/frontier_technical_corpus.txt",encoding="utf-8").read()
N=len(t);res=[]
for i in range(5):
    s=t[(N//5)*i:(N//5)*i+200_000];t0=time.perf_counter();k=len(tok.encode(s));res.append({"offset":(N//5)*i,"chars":len(s),"tokens":k,"chars_per_token":round(len(s)/k,3),"sec":round(time.perf_counter()-t0,1)})
cpt=sum(r["chars"] for r in res)/sum(r["tokens"] for r in res)
print(json.dumps({"corpus_chars":N,"vocab":len(tok.vocab),"slices":res,"mean_chars_per_token":round(cpt,3),"projected_total_tokens_needs_full_run":int(N/cpt)}))
~~~~~~~~

## Vol4 exp102 corpus tokens result

~~~~~~~~text
{"corpus_chars": 41850571, "vocab": 4096, "slices": [{"offset": 0, "chars": 200000, "tokens": 117831, "chars_per_token": 1.697, "sec": 0.2}, {"offset": 8370114, "chars": 200000, "tokens": 123584, "chars_per_token": 1.618, "sec": 0.2}, {"offset": 16740228, "chars": 200000, "tokens": 118950, "chars_per_token": 1.681, "sec": 0.2}, {"offset": 25110342, "chars": 200000, "tokens": 127014, "chars_per_token": 1.575, "sec": 0.2}, {"offset": 33480456, "chars": 200000, "tokens": 131435, "chars_per_token": 1.522, "sec": 0.2}], "mean_chars_per_token": 1.616, "projected_total_tokens_needs_full_run": 25897719}
~~~~~~~~

## Vol4 exp102 exp102b full encode

~~~~~~~~text
# Vol IV exp102b: full encode of the committed frontier corpus with the repo's 4K tokenizer (same loader as exp102). Read-only; no tensor saved.
import importlib.util,json,time
R="/downloads/imf"
sp=importlib.util.spec_from_file_location("cbt",R+"/imf/code_bpe_tokenizer.py");m=importlib.util.module_from_spec(sp);sp.loader.exec_module(m)
tok=m.CodeBPETokenizer.load(R+"/checkpoints/hybrid_bpe_tokenizer_4k.json")
t=open(R+"/data/frontier_corpus/frontier_technical_corpus.txt",encoding="utf-8").read()
t0=time.perf_counter();k=len(tok.encode(t));dt=time.perf_counter()-t0
print(json.dumps({"chars":len(t),"tokens":k,"chars_per_token":round(len(t)/k,3),"seconds":round(dt,1)}))
~~~~~~~~

## Vol4 exp102 exp102b full encode result

~~~~~~~~text
{"chars": 41850571, "tokens": 26107974, "chars_per_token": 1.603, "seconds": 41.0}
~~~~~~~~

## Vol4 exp103 wilson

~~~~~~~~text
# Vol IV exp103: run the computation of benchmarks/legacy_benchmarks/benchmark_wilson_loop_invariance.py (CPU) for 20 random seeds
# and report the cyclic differences and the orientation-flip difference. Module loaded by file path (package import needs triton). Read-only.
import importlib.util,json,torch
sp=importlib.util.spec_from_file_location("g","/downloads/imf/imf/gauge_polytope_complex.py");g=importlib.util.module_from_spec(sp);sp.loader.exec_module(g)
i,j,k=1,4,8;rows=[]
def re(U,a,b,c): return g.quaternion_mul(g.quaternion_mul(U[a,b],U[b,c]),U[c,a])[0].item()
for seed in range(20):
    torch.manual_seed(seed)
    m=g.SU2GaugeSimplicialComplex(num_vertices=11,d_model=64).eval()
    U=m.get_su2_connections()
    base=re(U,i,j,k)
    w=g.quaternion_mul(g.quaternion_mul(U[i,k],U[k,j]),U[j,i])
    rows.append({"seed":seed,"base":round(base,6),"cyc1":abs(re(U,j,k,i)-base),"cyc2":abs(re(U,k,i,j)-base),"flip_abs_diff":abs(w[0].item()-base),
                 "flip_imag_norm_vs_orig":None})
torch.manual_seed(0);m=g.SU2GaugeSimplicialComplex(11,64).eval();U=m.get_su2_connections()
o=g.quaternion_mul(g.quaternion_mul(U[i,j],U[j,k]),U[k,i]);f=g.quaternion_mul(g.quaternion_mul(U[i,k],U[k,j]),U[j,i])
print(json.dumps({"seeds":20,"max_cyclic_diff":max(max(r["cyc1"],r["cyc2"]) for r in rows),"max_flip_real_diff":max(r["flip_abs_diff"] for r in rows),
 "seed0_original_quaternion":[round(x,6) for x in o.tolist()],"seed0_flipped_quaternion":[round(x,6) for x in f.tolist()],
 "bases_first5":[r["base"] for r in rows[:5]],"torch":torch.__version__}))
~~~~~~~~

## Vol4 exp103 wilson result

~~~~~~~~text
{"seeds": 20, "max_cyclic_diff": 1.7881393432617188e-07, "max_flip_real_diff": 1.7881393432617188e-07, "seed0_original_quaternion": [0.982055, 0.089373, -0.074802, -0.148276], "seed0_flipped_quaternion": [0.982055, -0.089373, 0.074802, 0.148276], "bases_first5": [0.982055, 0.990671, 0.993766, 0.99713, 0.996256], "torch": "2.14.1+cpu"}
~~~~~~~~

## Vol4 exp104 qres control

~~~~~~~~text
# Vol IV exp104: stand-in control for benchmarks/legacy_benchmarks/benchmark_quantization_resilience.py section 1 (the checkpoint, tokenizer and data it loads are not in the clone).
# Uses its own quantize_int8/int4 and its metric (norm of U^T U - I divided by H), on random orthogonal stand-ins (H=4 heads, D in {16,32,64}), NOT on the model's rotators.
import torch,json
def q8(t): s=t.abs().max()/127.0; return torch.clamp(torch.round(t/s),-128,127)*s
def q4(t): s=t.abs().max()/7.0; return torch.clamp(torch.round(t/s),-8,7)*s
def err(U): H,D,_=U.shape; I=torch.eye(D).unsqueeze(0).expand(H,D,D); return (torch.norm(U.transpose(-1,-2)@U-I)/H).item()
out={}
for D in (16,32,64):
    torch.manual_seed(0)
    Rn=torch.stack([torch.linalg.qr(torch.randn(D,D))[0] for _ in range(4)])           # Haar-like random orthogonal
    A=torch.randn(4,D,D)*0.05; Ex=torch.linalg.matrix_exp(A-A.transpose(-1,-2))      # near identity, like a small-angle rotation
    out[D]={"random_fp32":err(Rn),"random_int8":err(q8(Rn)),"random_int4":err(q4(Rn)),"nearid_fp32":err(Ex),"nearid_int8":err(q8(Ex)),"nearid_int4":err(q4(Ex))}
print(json.dumps({k:{a:float(f"{b:.3g}") for a,b in v.items()} for k,v in out.items()}))
~~~~~~~~

## Vol4 exp104 qres control result

~~~~~~~~text
{"16": {"random_fp32": 5.33e-07, "random_int8": 0.02, "random_int4": 0.397, "nearid_fp32": 5.09e-07, "nearid_int8": 0.0274, "nearid_int4": 0.367}, "32": {"random_fp32": 9.87e-07, "random_int8": 0.0341, "random_int4": 0.623, "nearid_fp32": 9.75e-07, "nearid_int8": 0.0511, "nearid_int4": 0.863}, "64": {"random_fp32": 1.68e-06, "random_int8": 0.0503, "random_int4": 0.905, "nearid_fp32": 3.41e-06, "nearid_int8": 0.0943, "nearid_int4": 1.73}}
~~~~~~~~

## Vol4 exp105 reversal

~~~~~~~~text
# Vol IV exp105: run benchmarks/legacy_benchmarks/benchmark_reversal_curse.py unchanged (CPU, loaded by file path) for seeds 0-9 via torch.manual_seed, parse its table.
import importlib.util,io,contextlib,re,json,torch,statistics as st
sp=importlib.util.spec_from_file_location("rc","/downloads/imf/benchmarks/legacy_benchmarks/benchmark_reversal_curse.py");m=importlib.util.module_from_spec(sp);sp.loader.exec_module(m)
rows={}
for seed in range(10):
    torch.manual_seed(seed);b=io.StringIO()
    with contextlib.redirect_stdout(b): m.run_reversal_curse_benchmark()
    for l in b.getvalue().splitlines():
        if "|" in l and "%" in l and "Model" not in l:
            p=[x.strip() for x in l.split("|")]
            rows.setdefault(p[0],[]).append({"fwd_acc":float(p[1].rstrip('%')),"fwd_cos":float(p[2]),"rev_false":float(p[3].rstrip('%')),"rev_cos":float(p[4]),"sep":float(p[5])})
out={}
for k,v in rows.items():
    out[k]={f:{"min":round(min(r[f] for r in v),3),"mean":round(st.mean(r[f] for r in v),3),"max":round(max(r[f] for r in v),3)} for f in v[0]}
print(json.dumps(out))
# per-seed paired rev_false values for the two models
ks=list(rows)
print(json.dumps({"per_seed_rev_false":[[a["rev_false"],b["rev_false"]] for a,b in zip(rows[ks[0]],rows[ks[1]])]}))
~~~~~~~~

## Vol4 exp105 reversal result

~~~~~~~~text
{"Standard Attention (Softmax Causal)": {"fwd_acc": {"min": 100.0, "mean": 100.0, "max": 100.0}, "fwd_cos": {"min": 0.76, "mean": 0.772, "max": 0.788}, "rev_false": {"min": 0.0, "mean": 13.74, "max": 31.2}, "rev_cos": {"min": -0.024, "mean": 0.042, "max": 0.09}, "sep": {"min": 0.687, "mean": 0.731, "max": 0.784}}, "IMF Lie SAVG + Phase Margin (Mish)": {"fwd_acc": {"min": 100.0, "mean": 100.0, "max": 100.0}, "fwd_cos": {"min": 0.745, "mean": 0.762, "max": 0.791}, "rev_false": {"min": 0.0, "mean": 13.74, "max": 31.2}, "rev_cos": {"min": -0.032, "mean": 0.053, "max": 0.104}, "sep": {"min": 0.645, "mean": 0.709, "max": 0.801}}}
{"per_seed_rev_false": [[31.2, 12.5], [12.5, 0.0], [25.0, 25.0], [6.2, 31.2], [6.2, 18.8], [12.5, 6.2], [12.5, 0.0], [18.8, 25.0], [0.0, 6.2], [12.5, 12.5]]}
~~~~~~~~

## Vol4 exp106 swe agent

~~~~~~~~text
# Vol IV exp106: run imf/multi_file_swe_agent.py (loaded by file path) on the benchmark's three scenarios and on 4 control scenarios. The agent works in a temporary directory; nothing is written to the repository.
import importlib.util,json,sys,types
# the package __init__ needs triton (absent); register a bare package object so submodules import without running it
pk=types.ModuleType('imf');pk.__path__=['/downloads/imf/imf'];sys.modules['imf']=pk
sp=importlib.util.spec_from_file_location("sw","/downloads/imf/imf/multi_file_swe_agent.py");m=importlib.util.module_from_spec(sp);sp.loader.exec_module(m)
spb=importlib.util.spec_from_file_location("bm","/downloads/imf/benchmarks/legacy_benchmarks/benchmark_swe_agent_multi_repo.py");bm=importlib.util.module_from_spec(spb);spb.loader.exec_module(bm)
A=m.MultiFileSWEAgent();res={}
for sc in bm.BENCHMARK_SCENARIOS:
    r=A.run_self_improving_loop(project_files=sc["project_files"],test_file=sc["test_file"],test_code=sc["test_code"])
    res[sc["name"][:10]]={"repaired":r["success"] and r.get("repaired"),"patched":sorted(r["patched_files"])}
C={
 "C1 wrong operator is multiply (needs +)":({"calc.py":"def f(a,b):\n    return a * b\n"},"from calc import f\nassert f(2,3)==5\n"),
 "C2 correct subtraction elsewhere in the file":({"calc.py":"def add(a,b):\n    return a - b\n\ndef dec(x):\n    return x - 1\n"},"from calc import add, dec\nassert add(2,3)==5\nassert dec(5)==4\n"),
 "C3 bug is a wrong comparison '<' (needs >)":({"cmp.py":"def big(a,b):\n    return a < b\n"},"from cmp import big\nassert big(3,2)\n"),
 "C4 bug is a wrong constant":({"k.py":"def tax(x):\n    return x * 0.2\n"},"from k import tax\nassert tax(100)==15\n"),
}
for k,(files,test) in C.items():
    r=A.run_self_improving_loop(project_files=files,test_file="tests/t.py",test_code=test)
    res[k]={"repaired":bool(r["success"] and r.get("repaired")),"patched":sorted(r["patched_files"])}
print(json.dumps(res))
~~~~~~~~

## Vol4 exp106 swe agent result

~~~~~~~~text
{"Scenario 1": {"repaired": true, "patched": ["calc.py"]}, "Scenario 2": {"repaired": true, "patched": ["validator.py"]}, "Scenario 3": {"repaired": true, "patched": ["geometry.py"]}, "C1 wrong operator is multiply (needs +)": {"repaired": false, "patched": []}, "C2 correct subtraction elsewhere in the file": {"repaired": false, "patched": ["calc.py"]}, "C3 bug is a wrong comparison '<' (needs >)": {"repaired": false, "patched": []}, "C4 bug is a wrong constant": {"repaired": false, "patched": []}}
~~~~~~~~

## Vol4 exp107 symbolic baselines

~~~~~~~~text
# Vol IV exp107: run generate_gsm_symbolic_dataset of benchmarks/legacy_benchmarks/benchmark_symbolic_reasoning.py (loaded via ast so its model imports are not needed)
# and compute model-free baselines for its 200-instance, 4-step set, over 20 random draws (the script sets no seed). Read-only.
import ast,random,json,statistics as st,collections
src=open("/downloads/imf/benchmarks/legacy_benchmarks/benchmark_symbolic_reasoning.py").read()
fn=[n for n in ast.parse(src).body if isinstance(n,ast.FunctionDef) and n.name=="generate_gsm_symbolic_dataset"][0]
ns={"random":random};exec(compile(ast.Module([fn],[]),"g","exec"),ns)
rows=[]
for seed in range(20):
    random.seed(seed);S,A=ns["generate_gsm_symbolic_dataset"](200,4)
    first=[a[0] for a in A]                      # the script scores only the FIRST token of the answer; with a digit-level or number-level tokenizer this is at most the first digit/number
    start=[int(s.split(" has ")[1].split(" ")[0]) for s in S]
    c=collections.Counter(A).most_common(1)[0][1]/200*100
    cf=collections.Counter(first).most_common(1)[0][1]/200*100
    rows.append({"best_constant_full_answer_pct":c,"best_constant_first_char_pct":cf,"answer_equals_start_value_pct":sum(int(a)==s for a,s in zip(A,start))/200*100,
                 "answers_with_2plus_digits_pct":sum(len(a)>1 for a in A)/200*100,"distinct_answers":len(set(A))})
f=lambda k:{"min":round(min(r[k] for r in rows),1),"mean":round(st.mean(r[k] for r in rows),1),"max":round(max(r[k] for r in rows),1)}
random.seed(0);S,A=ns["generate_gsm_symbolic_dataset"](200,4)
print(json.dumps({"draws":20,**{k:f(k) for k in rows[0]},"example":S[0],"example_answer":A[0]}))
~~~~~~~~

## Vol4 exp107 symbolic baselines result

~~~~~~~~text
{"draws": 20, "best_constant_full_answer_pct": {"min": 8.0, "mean": 13.8, "max": 17.5}, "best_constant_first_char_pct": {"min": 40.5, "mean": 47.4, "max": 54.5}, "answer_equals_start_value_pct": {"min": 1.0, "mean": 3.4, "max": 6.0}, "answers_with_2plus_digits_pct": {"min": 58.0, "mean": 63.1, "max": 69.5}, "distinct_answers": {"min": 34, "mean": 37.2, "max": 39}, "example": "Alex has 18 coins. Brian gives Alex 1 coins. Chloe gives Alex 9 coins. David takes 5 coins from Alex. Total coins Alex has is", "example_answer": "23"}
~~~~~~~~

## Vol4 exp108 spo multihop

~~~~~~~~text
# Vol IV exp108: run benchmarks/legacy_benchmarks/benchmark_spo_multihop.py unchanged (CPU), then repeat its training loop for 8 dataset/model seeds, and compute chance and most-frequent-target baselines on its held-out set. Read-only.
import sys,importlib.util,io,contextlib,json,random,collections,statistics as st
sys.path.insert(0,"/downloads/imf")
sp=importlib.util.spec_from_file_location("spo","/downloads/imf/benchmarks/legacy_benchmarks/benchmark_spo_multihop.py");m=importlib.util.module_from_spec(sp);sp.loader.exec_module(m)
import torch,torch.nn.functional as F
b=io.StringIO()
with contextlib.redirect_stdout(b): m.run_spo_multihop_benchmark()
unchanged=[l for l in b.getvalue().splitlines() if "|" in l and "Arity" in l]
res=collections.defaultdict(list);base=[]
for seed in range(8):
    tr,te,E=m.generate_multihop_graph_dataset(64,256,128,16,64,"cpu",seed)
    S,P,y=tr;St,Pt,yt=te
    base.append(max(collections.Counter(yt.tolist()).values())/len(yt)*100)
    for name,cls in (("pairwise",lambda:m.PairwiseChainedBaseline(64)),("simplex",lambda:m.Arity3SimplexQueryModel(64,rank=32))):
        torch.manual_seed(seed);mod=cls();opt=torch.optim.Adam(mod.parameters(),lr=0.008)
        for _ in range(150):
            opt.zero_grad();out=mod(S,P).squeeze(1);sc=out@E.T;F.cross_entropy(sc,y).backward();opt.step()
        with torch.no_grad():
            tra=(sc.argmax(-1)==y).float().mean().item()*100;tea=((mod(St,Pt).squeeze(1)@E.T).argmax(-1)==yt).float().mean().item()*100
        res[name].append((tra,tea))
f=lambda v:{"min":round(min(v),1),"mean":round(st.mean(v),1),"max":round(max(v),1)}
print(json.dumps({"unchanged_run_rows":[" ".join(x.split()) for x in unchanged],"seeds":8,
 **{k+"_train_acc":f([a for a,_ in v]) for k,v in res.items()},**{k+"_heldout_acc":f([c for _,c in v]) for k,v in res.items()},
 "chance_pct":round(100/128,2),"most_frequent_target_heldout_pct":f(base)}))
~~~~~~~~

## Vol4 exp108 spo multihop result

~~~~~~~~text
{"unchanged_run_rows": ["Pairwise Attention (Arity-2) | 0.0000 | 100.0 | 0.8 | 2.20 ms", "Simplex Hyperface (Arity-3) | 0.0000 | 100.0 | 0.8 | 1.58 ms"], "seeds": 8, "pairwise_train_acc": {"min": 100.0, "mean": 100.0, "max": 100.0}, "simplex_train_acc": {"min": 100.0, "mean": 100.0, "max": 100.0}, "pairwise_heldout_acc": {"min": 0.4, "mean": 1.1, "max": 2.0}, "simplex_heldout_acc": {"min": 0.0, "mean": 0.8, "max": 1.6}, "chance_pct": 0.78, "most_frequent_target_heldout_pct": {"min": 2.7, "mean": 3.5, "max": 4.3}}
~~~~~~~~

## Vol4 exp109 niah

~~~~~~~~text
# Vol IV exp109: run benchmark_niah_matrix.py's evaluate_grid on CPU for the context lengths 1024 and 2048 only (source text patched in memory; the 16384 cell is too heavy for CPU here), cwd = a scratch dir so its output folder is not in the repository.
# Also report, per cell, whether the training needle value equals the evaluation needle value (a memorised answer would then be right by coincidence).
import sys,types,io,contextlib,json,re,random
sys.path[:0]=["/downloads/imf","/downloads/imf/benchmarks/legacy_benchmarks"]
import multihead_savg
pk=types.ModuleType("imf");pk.__path__=["/downloads/imf/imf"];pk.MultiHeadSAVGLayer=multihead_savg.MultiHeadSAVGLayer;sys.modules["imf"]=pk
src=open("/downloads/imf/benchmarks/legacy_benchmarks/benchmark_niah_matrix.py").read().replace("[1024, 2048, 4096, 8192, 16384]","[1024, 2048]")
ns={"__name__":"niah"};exec(compile(src,"niah","exec"),ns)
b=io.StringIO()
with contextlib.redirect_stdout(b): ns["evaluate_grid"]()
cells=[l.strip() for l in b.getvalue().splitlines() if l.strip().startswith("Depth")]
same=0;tot=0
for N in (1024,2048):
    for d in (0.10,0.25,0.50,0.75,0.90):
        _,t,_=ns["generate_niah_sequence"](N,d,1000,seed=1000*N+int(d*100));_,e,_=ns["generate_niah_sequence"](N,d,1000,seed=5000*N+int(d*100));tot+=1;same+=(t==e)
print(json.dumps({"cells":cells,"cells_where_train_value_equals_eval_value":same,"of":tot}))
~~~~~~~~

## Vol4 exp109 niah result

~~~~~~~~text
{"cells": ["Depth 10% | SAVG Recall: 0% (200.95 ms) | Linear Attention: 0%", "Depth 25% | SAVG Recall: 0% (201.07 ms) | Linear Attention: 0%", "Depth 50% | SAVG Recall: 0% (220.27 ms) | Linear Attention: 0%", "Depth 75% | SAVG Recall: 0% (246.11 ms) | Linear Attention: 0%", "Depth 90% | SAVG Recall: 0% (200.59 ms) | Linear Attention: 0%", "Depth 10% | SAVG Recall: 0% (493.55 ms) | Linear Attention: 0%", "Depth 25% | SAVG Recall: 0% (409.24 ms) | Linear Attention: 0%", "Depth 50% | SAVG Recall: 0% (396.33 ms) | Linear Attention: 0%", "Depth 75% | SAVG Recall: 0% (405.85 ms) | Linear Attention: 0%", "Depth 90% | SAVG Recall: 0% (393.61 ms) | Linear Attention: 0%"], "cells_where_train_value_equals_eval_value": 0, "of": 10}
~~~~~~~~

## Vol4 exp109 exp109b niah seeds

~~~~~~~~text
# Vol IV exp109b: model-free check on the benchmark_niah_matrix.py grid: for every one of the 25 cells, does the training needle value equal the evaluation needle value (same generator, same seeds as the script)? Read-only.
import random,json,torch
def gen(N,d,seed):
    random.seed(seed);torch.manual_seed(seed);torch.randint(0,800,(1,N));k=random.randint(800,899);v=random.randint(900,999);return v
eq=[];tot=0
for N in (1024,2048,4096,8192,16384):
    for d in (0.10,0.25,0.50,0.75,0.90):
        tot+=1
        if gen(N,d,1000*N+int(d*100))==gen(N,d,5000*N+int(d*100)): eq.append((N,int(d*100)))
print(json.dumps({"cells":tot,"cells_with_equal_train_eval_value":eq}))
~~~~~~~~

## Vol4 exp109 exp109b niah seeds result

~~~~~~~~text
{"cells": 25, "cells_with_equal_train_eval_value": [[4096, 10]]}
~~~~~~~~

## Vol4 exp110 stress spo

~~~~~~~~text
# Vol IV exp110: run scripts/experiments/stress_spo_multihop.py (CPU) with import path supplied by the runner (the script's own TensorSAT path does not exist in this clone), unchanged body, then 8 seeds, plus chance and most-frequent-target baselines. Read-only.
import sys,io,contextlib,json,random,collections,statistics as st,importlib.util,re
sys.path[:0]=["/downloads/imf","/downloads/imf/benchmarks/legacy_benchmarks"]
src=open("/downloads/imf/scripts/experiments/stress_spo_multihop.py").read()
# check for the import failure as shipped
try:
    exec(compile(src.replace('if __name__ == "__main__":','if False:'),"stress","exec"),{"__file__":"/downloads/imf/scripts/experiments/stress_spo_multihop.py","__name__":"s"})
    shipped="imports resolve with repo root and legacy_benchmarks on sys.path"
except Exception as e: shipped="import error: "+repr(e)[:100]
rows={}
for seed in range(8):
    s=src.replace("torch.manual_seed(1337)",f"torch.manual_seed({seed})").replace("random.seed(1337)",f"random.seed({seed})").replace('if __name__ == "__main__":','if False:')
    g={"__file__":"/downloads/imf/scripts/experiments/stress_spo_multihop.py","__name__":"s"}
    exec(compile(s,"stress","exec"),g)
    b=io.StringIO()
    with contextlib.redirect_stdout(b): g["run_stress_test"]()
    for l in b.getvalue().splitlines():
        if "Arity" in l and "|" in l and "Model" not in l:
            p=[x.strip() for x in l.split("|")];rows.setdefault(p[0],[]).append((float(p[2]),float(p[3])))
f=lambda v:{"min":round(min(v),1),"mean":round(st.mean(v),1),"max":round(max(v),1)}
# baseline: most frequent e4 in held-out under seed 1337 style generator
random.seed(1337);N=256
tr=lambda e,r:(e*(r+1)+(r+3))%N
ks=set();bs=[]
for seed in range(8):
    random.seed(seed);keys=set();ch=[]
    def samp(n,ex):
        out=[];k=set(ex)
        while len(out)<n:
            key=(random.randint(0,N-1),random.randint(0,31),random.randint(0,31),random.randint(0,31))
            if key in k:continue
            k.add(key);e=key[0]
            for r in key[1:]:e=tr(e,r)
            out.append(e)
        return out,k
    a,k=samp(64,());t,_=samp(256,k)
    bs.append(max(collections.Counter(t).values())/256*100)
print(json.dumps({"shipped_import":shipped,"seeds":8,**{n:{"train":f([a for a,_ in v]),"heldout":f([c for _,c in v])} for n,v in rows.items()},"chance_pct":round(100/256,2),"most_frequent_target_heldout_pct":f(bs)}))
~~~~~~~~

## Vol4 exp110 stress spo result

~~~~~~~~text
{"shipped_import": "imports resolve with repo root and legacy_benchmarks on sys.path", "seeds": 8, "Pairwise Attention (Arity-2)": {"train": {"min": 100.0, "mean": 100.0, "max": 100.0}, "heldout": {"min": 0.0, "mean": 0.4, "max": 0.8}}, "Simplex Hyperface (Arity-3)": {"train": {"min": 100.0, "mean": 100.0, "max": 100.0}, "heldout": {"min": 0.0, "mean": 0.6, "max": 0.8}}, "chance_pct": 0.39, "most_frequent_target_heldout_pct": {"min": 2.0, "mean": 2.3, "max": 2.7}}
~~~~~~~~

## Vol4 exp111 logic chains

~~~~~~~~text
# Vol IV exp111: (imf.omni_block replaced by a stub so the module imports; the Omni model is not run) benchmarks/legacy_benchmarks/benchmark_multihop_logic_chains.py, CPU. (a) model-free shortcut: label = 1 iff the query target token appears among the premise tokens; (b) the script's own dataset generator and its StandardAttentionModel and SAVGModel/SimplexModel when importable, 300 steps, 2 seeds. Read-only.
import sys,importlib.util,json,random,statistics as st
sys.path[:0]=["/downloads/imf","/downloads/imf/benchmarks/legacy_benchmarks"]
import types
st_=types.ModuleType("imf");st_.__path__=[];ob=types.ModuleType("imf.omni_block");ob.IMFOmniBlock=object;sys.modules["imf"]=st_;sys.modules["imf.omni_block"]=ob
sp=importlib.util.spec_from_file_location("lc","/downloads/imf/benchmarks/legacy_benchmarks/benchmark_multihop_logic_chains.py")
m=importlib.util.module_from_spec(sp)
imp="ok"
try: sp.loader.exec_module(m)
except Exception as e: imp="import error: "+repr(e)[:150]
print("import:",imp,file=sys.stderr)
import torch
out={"import":imp,"shortcut":{},"models":{}}
if imp=="ok":
    for k in (3,5,8,12):
        random.seed(0);x,y=m.generate_logic_dataset(2000,k)
        pred=[(1 if t[-1] in t[:-3] else 0) for t in x.tolist()]
        out["shortcut"][k]=round(100*sum(int(p==l) for p,l in zip(pred,y.tolist()))/len(pred),2)
        out["shortcut"][f"pos_rate_k{k}"]=round(y.float().mean().item()*100,1)
    for name,mk in (("standard",lambda:m.StandardAttentionModel(300,128,4)),):
        for k in (3,12):
            accs=[]
            for seed in range(2):
                try:
                    random.seed(seed);torch.manual_seed(seed)
                    tx,ty=m.generate_logic_dataset(2000,k);vx,vy=m.generate_logic_dataset(500,k)
                    a,_=m.train_and_eval(mk(),tx,ty,vx,vy,steps=300,device="cpu");accs.append(round(a,1))
                except Exception as e:
                    accs=["error: "+repr(e)[:100]];break
            out["models"][f"{name}_k{k}"]=accs
print(json.dumps(out))
~~~~~~~~

## Vol4 exp111 logic chains result

~~~~~~~~text
{"import": "ok", "shortcut": {"3": 100.0, "pos_rate_k3": 52.0, "5": 100.0, "pos_rate_k5": 50.1, "8": 100.0, "pos_rate_k8": 47.9, "12": 100.0, "pos_rate_k12": 48.7}, "models": {"standard_k3": [55.8, 57.6], "standard_k12": [53.4, 50.6]}}
~~~~~~~~

## Vol4 exp112 lra retrieval

~~~~~~~~text
# Vol IV exp112: CPU re-run of the measurement logic of benchmarks/legacy_benchmarks/benchmark_lra_associative_retrieval.py. The Triton kernel cannot run on CPU, so its recurrence (imf/triton_unitary_ssm_kernel.py lines 43-69) is re-implemented here in torch (a stand-in, not the kernel). Data generation is copied from the script (lines 83-92). Read-only.
import sys,importlib.util,json,time,torch,torch.nn.functional as F
spec=importlib.util.spec_from_file_location("cl","/downloads/imf/imf/continuous_lie_ssm.py");cl=importlib.util.module_from_spec(spec);spec.loader.exec_module(cl)
B,H,D=2,4,32
torch.manual_seed(7);U=cl.ContinuousLieGroupSSM(d_model=H*D,num_heads=H).get_orthogonal_rotator().detach()
orth=float((U@U.transpose(-1,-2)-torch.eye(D)).abs().max())
def unitary(q,k,v,U,probe=None):
    M=torch.zeros(B,H,D,D);Ut=U.transpose(-1,-2);y=None
    for t in range(k.shape[2]):
        kt=k[:,:,t];vt=v[:,:,t]
        W=vt.unsqueeze(-1)*kt.unsqueeze(-2)-kt.unsqueeze(-1)*vt.unsqueeze(-2)
        M=U@M@Ut+W
    return M
def decay_acc(k,v,alpha):
    M=torch.zeros(B,H,D,D)
    for t in range(k.shape[2]):
        M=alpha*M+v[:,:,t].unsqueeze(-1)*k[:,:,t].unsqueeze(-2)
    return M
cos=lambda a,b:F.cosine_similarity(a,b,dim=-1).mean().item()
res={"sigmoid(-0.05)":round(float(torch.sigmoid(torch.tensor(-0.05))),4),"U_orthogonality_max_err":orth,"rows":{}}
Ns=[int(x) for x in sys.argv[1:]] or [1024,4096,16384]
for N in Ns:
    torch.manual_seed(42)
    kt=F.normalize(torch.randn(B,H,1,D),dim=-1);vt=F.normalize(torch.randn(B,H,1,D),dim=-1)
    kd=F.normalize(torch.randn(B,H,N-1,D),dim=-1)*0.05;vd=F.normalize(torch.randn(B,H,N-1,D),dim=-1)*0.05
    k=torch.cat([kt,kd],2);v=torch.cat([vt,vd],2)
    r={}
    with torch.no_grad():
        for name,a in (("decay_shipped_0.4875",float(torch.sigmoid(torch.tensor(-0.05)))),("decay_0.95_as_commented",0.95),("no_decay_1.0",1.0)):
            M=decay_acc(k,v,a);r[name]={"probe_cos":round(cos((M@kt.squeeze(2).unsqueeze(-1)).squeeze(-1),vt.squeeze(2)),4)}
        M=unitary(k,k,v,U)
        last=(M@k[:,:,-1].unsqueeze(-1)).squeeze(-1)
        r["unitary_as_scripted_last_distractor_key"]={"cos":round(cos(last,vt.squeeze(2)),4),"norm_pct":round(float(last.norm()/vt.squeeze(2).norm()*100),2)}
        pr=(M@kt.squeeze(2).unsqueeze(-1)).squeeze(-1)
        r["unitary_probe_with_needle_key"]={"cos":round(cos(pr,vt.squeeze(2)),4),"norm_pct":round(float(pr.norm()/vt.squeeze(2).norm()*100),2)}
    res["rows"][N]=r
print(json.dumps(res))
~~~~~~~~

## Vol4 exp112 lra retrieval result

~~~~~~~~text
{"sigmoid(-0.05)": 0.4875, "U_orthogonality_max_err": 3.5762786865234375e-07, "rows": {"1024": {"decay_shipped_0.4875": {"probe_cos": -0.0437}, "decay_0.95_as_commented": {"probe_cos": -0.0161}, "no_decay_1.0": {"probe_cos": 0.9999}, "unitary_as_scripted_last_distractor_key": {"cos": -0.1543, "norm_pct": 1.51}, "unitary_probe_with_needle_key": {"cos": 0.1548, "norm_pct": 25.79}}, "4096": {"decay_shipped_0.4875": {"probe_cos": 0.0511}, "decay_0.95_as_commented": {"probe_cos": 0.0177}, "no_decay_1.0": {"probe_cos": 0.9996}, "unitary_as_scripted_last_distractor_key": {"cos": -0.0697, "norm_pct": 1.06}, "unitary_probe_with_needle_key": {"cos": 0.0239, "norm_pct": 32.02}}, "16384": {"decay_shipped_0.4875": {"probe_cos": 0.0528}, "decay_0.95_as_commented": {"probe_cos": 0.0385}, "no_decay_1.0": {"probe_cos": 0.9985}, "unitary_as_scripted_last_distractor_key": {"cos": -0.1351, "norm_pct": 1.62}, "unitary_probe_with_needle_key": {"cos": 0.1608, "norm_pct": 30.0}}, "65536": {"decay_shipped_0.4875": {"probe_cos": 0.0446}, "decay_0.95_as_commented": {"probe_cos": -0.0143}, "no_decay_1.0": {"probe_cos": 0.9938}, "unitary_as_scripted_last_distractor_key": {"cos": -0.1095, "norm_pct": 1.4}, "unitary_probe_with_needle_key": {"cos": 0.0451, "norm_pct": 29.85}}}}
~~~~~~~~

## Vol4 exp113 arity scaling

~~~~~~~~text
# Vol IV exp113: benchmarks/legacy_benchmarks/benchmark_arity_scaling.py, its module class loaded by file path (run on CPU). The script's run_benchmark calls torch.cuda unconditionally; here only its class and its measurement logic (lines 86-108) are used on CPU, over 5 seeds. Latency is CPU and is not comparable with the script's GPU figures. Read-only.
import importlib.util,json,statistics as st,time,torch
sp=importlib.util.spec_from_file_location("ar","/downloads/imf/benchmarks/legacy_benchmarks/benchmark_arity_scaling.py");m=importlib.util.module_from_spec(sp);sp.loader.exec_module(m)
res={}
cpu_cuda=None
try:
    import subprocess,sys
    p=subprocess.run([sys.executable,"/downloads/imf/benchmarks/legacy_benchmarks/benchmark_arity_scaling.py"],capture_output=True,text=True,timeout=60,cwd="/tmp")
    cpu_cuda=(p.stderr.strip().splitlines() or ["(no stderr)"])[-1][:160]
except Exception as e: cpu_cuda=repr(e)[:100]
res["script_as_shipped_on_cpu"]=cpu_cuda
for mm in (2,3,4,10,20,50,100):
    for mode in (["standard_hadamard","geometric_mean"] if mm>=10 else ["standard_hadamard"]):
        on=[];g0=[];gl=[];nz=0
        for seed in range(5):
            torch.manual_seed(seed)
            mod=m.CPFactorizedArityBinding(256,mm,16,mode)
            toks=[torch.randn(2,128,256,requires_grad=True) for _ in range(mm)]
            out=mod(toks);on.append(out.norm().item());out.sum().backward()
            g0.append(toks[0].grad.norm().item());gl.append(toks[-1].grad.norm().item())
        pc=sum(p.numel() for p in mod.parameters())
        f=lambda v:{"min":float(f"{min(v):.3g}"),"median":float(f"{st.median(v):.3g}"),"max":float(f"{max(v):.3g}")}
        res[f"m{mm}_{mode}"]={"params":pc,"out_norm":f(on),"grad_tok0":f(g0),"grad_tok_last":f(gl)}
print(json.dumps(res))
~~~~~~~~

## Vol4 exp113 arity scaling result

~~~~~~~~text
{"script_as_shipped_on_cpu": "AttributeError: module 'torch._C' has no attribute '_cuda_resetPeakMemoryStats'", "m2_standard_hadamard": {"params": 12288, "out_norm": {"min": 249.0, "median": 257.0, "max": 259.0}, "grad_tok0": {"min": 131.0, "median": 256.0, "max": 368.0}, "grad_tok_last": {"min": 129.0, "median": 260.0, "max": 350.0}}, "m3_standard_hadamard": {"params": 16384, "out_norm": {"min": 250.0, "median": 263.0, "max": 272.0}, "grad_tok0": {"min": 190.0, "median": 238.0, "max": 303.0}, "grad_tok_last": {"min": 201.0, "median": 236.0, "max": 302.0}}, "m4_standard_hadamard": {"params": 20480, "out_norm": {"min": 240.0, "median": 249.0, "max": 297.0}, "grad_tok0": {"min": 187.0, "median": 251.0, "max": 315.0}, "grad_tok_last": {"min": 184.0, "median": 261.0, "max": 361.0}}, "m10_standard_hadamard": {"params": 45056, "out_norm": {"min": 184.0, "median": 246.0, "max": 285.0}, "grad_tok0": {"min": 165.0, "median": 213.0, "max": 263.0}, "grad_tok_last": {"min": 164.0, "median": 190.0, "max": 284.0}}, "m10_geometric_mean": {"params": 45056, "out_norm": {"min": 153.0, "median": 154.0, "max": 157.0}, "grad_tok0": {"min": 301.0, "median": 825.0, "max": 991.0}, "grad_tok_last": {"min": 207.0, "median": 1430.0, "max": 1990.0}}, "m20_standard_hadamard": {"params": 86016, "out_norm": {"min": 22.6, "median": 38.5, "max": 140.0}, "grad_tok0": {"min": 13.1, "median": 21.7, "max": 287.0}, "grad_tok_last": {"min": 20.1, "median": 26.2, "max": 515.0}}, "m20_geometric_mean": {"params": 86016, "out_norm": {"min": 147.0, "median": 149.0, "max": 150.0}, "grad_tok0": {"min": 196.0, "median": 327.0, "max": 1600.0}, "grad_tok_last": {"min": 172.0, "median": 342.0, "max": 517.0}}, "m50_standard_hadamard": {"params": 208896, "out_norm": {"min": 0.0108, "median": 0.0328, "max": 0.112}, "grad_tok0": {"min": 0.00337, "median": 0.0318, "max": 0.0999}, "grad_tok_last": {"min": 0.00413, "median": 0.0285, "max": 0.0407}}, "m50_geometric_mean": {"params": 208896, "out_norm": {"min": 143.0, "median": 144.0, "max": 145.0}, "grad_tok0": {"min": 133.0, "median": 199.0, "max": 374.0}, "grad_tok_last": {"min": 62.1, "median": 104.0, "max": 139.0}}, "m100_standard_hadamard": {"params": 413696, "out_norm": {"min": 1.1e-11, "median": 3.21e-11, "max": 1.59e-10}, "grad_tok0": {"min": 1.07e-11, "median": 4.33e-11, "max": 1.8e-10}, "grad_tok_last": {"min": 1.51e-11, "median": 2.23e-11, "max": 1.2e-10}}, "m100_geometric_mean": {"params": 413696, "out_norm": {"min": 141.0, "median": 143.0, "max": 145.0}, "grad_tok0": {"min": 24.7, "median": 99.7, "max": 113.0}, "grad_tok_last": {"min": 42.5, "median": 74.7, "max": 123.0}}}
~~~~~~~~

## Vol4 exp114 dimension scaling

~~~~~~~~text
# Vol IV exp114: benchmarks/legacy_benchmarks/benchmark_dimension_scaling.py, its model class and data lines (63-69, 81-105) re-run on CPU from a scratch directory (the script creates ./assets at import and calls torch.cuda unconditionally at lines 78-79). Reports validation loss and accuracy against the chance level, for D in {4,16} and both families, 150 steps as in the script, plus a labels-are-random check. Latency is CPU and not comparable with the script's GPU figures. Read-only.
import sys,os,importlib.util,json,math,time,torch,torch.nn.functional as F
sys.path[:0]=["/downloads/imf"]
os.chdir("/tmp/run113")
sp=importlib.util.spec_from_file_location("ds","/downloads/imf/benchmarks/legacy_benchmarks/benchmark_dimension_scaling.py");m=importlib.util.module_from_spec(sp)
try: sp.loader.exec_module(m);imp="ok"
except Exception as e: imp="import error: "+repr(e)[:150]
res={"import":imp,"chance_loss_ln128":round(math.log(128),4),"chance_acc_pct":round(100/128,3)}
if imp=="ok":
    B,T,d,C,steps=128,64,256,128,150
    torch.manual_seed(42)
    X=torch.randn(B,T,d);y=torch.randint(0,C,(B,T));Xv=torch.randn(B//2,T,d);yv=torch.randint(0,C,(B//2,T))
    res["labels_dependent_on_inputs"]="no: y_train and y_val are drawn with randint independent of X (script lines 66, 69)"
    res["rows"]=[]
    for fam in ("simplex","orthoplex"):
        for D in (4,16):
            torch.manual_seed(0)
            mod=m.PolytopeEvalModel(d,D,fam,C);opt=torch.optim.AdamW(mod.parameters(),lr=3e-3,weight_decay=1e-4)
            t0=time.perf_counter()
            for _ in range(steps):
                opt.zero_grad();lg=mod(X);l=F.cross_entropy(lg.view(-1,C),y.view(-1));l.backward();opt.step()
            ms=(time.perf_counter()-t0)*1000/steps
            mod.eval()
            with torch.no_grad():
                lv=mod(Xv);vl=F.cross_entropy(lv.view(-1,C),yv.view(-1)).item();va=(lv.argmax(-1)==yv).float().mean().item()*100
                tr=(mod(X).argmax(-1)==y).float().mean().item()*100
            res["rows"].append({"family":fam,"D":D,"vertices":mod.connector.num_vertices,"train_loss_final":round(l.item(),3),"train_acc":round(tr,1),"val_loss":round(vl,3),"val_acc":round(va,2),"cpu_ms_per_step":round(ms,1)})
print(json.dumps(res))
~~~~~~~~

## Vol4 exp114 dimension scaling result

~~~~~~~~text
{"import": "ok", "chance_loss_ln128": 4.852, "chance_acc_pct": 0.781, "labels_dependent_on_inputs": "no: y_train and y_val are drawn with randint independent of X (script lines 66, 69)", "rows": [{"family": "simplex", "D": 4, "vertices": 5, "train_loss_final": 2.617, "train_acc": 38.1, "val_loss": 7.742, "val_acc": 0.81, "cpu_ms_per_step": 20.0}, {"family": "simplex", "D": 16, "vertices": 17, "train_loss_final": 2.387, "train_acc": 43.8, "val_loss": 8.145, "val_acc": 0.63, "cpu_ms_per_step": 20.7}, {"family": "orthoplex", "D": 4, "vertices": 8, "train_loss_final": 2.637, "train_acc": 37.6, "val_loss": 7.704, "val_acc": 0.76, "cpu_ms_per_step": 20.2}, {"family": "orthoplex", "D": 16, "vertices": 32, "train_loss_final": 2.391, "train_acc": 43.6, "val_loss": 8.147, "val_acc": 0.66, "cpu_ms_per_step": 19.7}]}
~~~~~~~~

## Vol4 exp115 hyperbolic tree

~~~~~~~~text
# Vol IV exp115: (the imf package __init__ is bypassed with an empty package object, because it needs a GPU kernel library; the two submodules imported are plain torch) benchmarks/legacy_benchmarks/benchmark_hyperbolic_tree_embeddings.py on CPU. The script's own training function and tree generator are used; for depth 5 the script's pure-Python Floyd-Warshall (lines 61-65, N^3 tensor-index steps) is replaced by an equivalent BFS distance matrix, which is a substitution. Five seeds. Reports Euclidean and Poincare distortion and the reduction, against the script's printed conclusion (">30%"). Read-only.
import sys,importlib.util,json,types,statistics as st,time,collections,torch
sys.path[:0]=["/downloads/imf"]
_p=types.ModuleType("imf");_p.__path__=["/downloads/imf/imf"];sys.modules["imf"]=_p
sp=importlib.util.spec_from_file_location("hy","/downloads/imf/benchmarks/legacy_benchmarks/benchmark_hyperbolic_tree_embeddings.py");m=importlib.util.module_from_spec(sp)
try: sp.loader.exec_module(m);imp="ok"
except Exception as e: imp="import error: "+repr(e)[:160]
res={"import":imp}
def bfs(depth,b=3):
    par={};nodes=[0];cur=[0];nid=1
    for d in range(depth):
        nxt=[]
        for p in cur:
            for _ in range(b): par[nid]=p;nxt.append(nid);nid+=1
        cur=nxt
    N=nid;adj=collections.defaultdict(list)
    for c,p in par.items(): adj[c].append(p);adj[p].append(c)
    D=torch.zeros(N,N)
    for s in range(N):
        seen={s:0};q=collections.deque([s])
        while q:
            u=q.popleft()
            for w in adj[u]:
                if w not in seen: seen[w]=seen[u]+1;q.append(w)
        for t,dv in seen.items(): D[s,t]=dv
    return N,D
if imp=="ok":
    # check BFS equals script's Floyd-Warshall at depth 3
    _,_,fw=m.generate_synthetic_hierarchy(3,3);N3,bd=bfs(3)
    res["bfs_equals_script_floyd_warshall_depth3"]=bool(torch.equal(fw,bd))
    res["rows"]={}
    for depth in (3,4,5):
        N,D=bfs(depth);e=[];h=[]
        for seed in range(5):
            torch.manual_seed(seed)
            e.append(m.train_hierarchy_embeddings(D,"euclidean",32,300,device="cpu"))
            torch.manual_seed(seed)
            h.append(m.train_hierarchy_embeddings(D,"hyperbolic",32,300,device="cpu"))
        red=[(a-b)/a*100 for a,b in zip(e,h)]
        f=lambda v:{"min":round(min(v),3),"mean":round(st.mean(v),3),"max":round(max(v),3)}
        res["rows"][depth]={"N":N,"euclid":f(e),"poincare":f(h),"reduction_pct":{"min":round(min(red),1),"mean":round(st.mean(red),1),"max":round(max(red),1)}}
print(json.dumps(res))
~~~~~~~~

## Vol4 exp115 hyperbolic tree result

~~~~~~~~text
{"import": "ok", "bfs_equals_script_floyd_warshall_depth3": true, "rows": {"3": {"N": 40, "euclid": {"min": 0.096, "mean": 0.103, "max": 0.108}, "poincare": {"min": 0.024, "mean": 0.024, "max": 0.024}, "reduction_pct": {"min": 75.1, "mean": 76.5, "max": 77.5}}, "4": {"N": 121, "euclid": {"min": 0.201, "mean": 0.216, "max": 0.223}, "poincare": {"min": 0.154, "mean": 0.163, "max": 0.181}, "reduction_pct": {"min": 16.5, "mean": 24.4, "max": 31.3}}, "5": {"N": 364, "euclid": {"min": 0.233, "mean": 0.235, "max": 0.239}, "poincare": {"min": 0.26, "mean": 0.263, "max": 0.268}, "reduction_pct": {"min": -14.1, "mean": -11.8, "max": -9.1}}}}
~~~~~~~~

## Vol4 exp116 new kernels port

~~~~~~~~text
# Vol IV exp116 (commit 03e899c0): CPU numpy ports of four of the 15 new csrc kernels, written from the kernel source in a fresh clone of that commit. No CUDA compiler or GPU is available, so the real kernels were not compiled or run; agreement of a port with a reference is not CUDA correctness. Checks: E8 quantiser vs exhaustive nearest point, Voronoi routing vs nearest-centroid, PLQ quantiser SNR and level usage, Cayley orthogonality. Read-only.
import numpy as np,itertools,json
rng=np.random.default_rng(0)
def d8(x):
    r=np.rint(x);s=r.sum(-1)
    odd=(np.abs(s).astype(int)%2)==1
    e=np.abs(x-r);j=e.argmax(-1)  # first max, as the kernel's strict >
    idx=np.where(odd)[0]
    for i in idx:
        jj=j[i];r[i,jj]+=1.0 if x[i,jj]>r[i,jj] else -1.0
    d=((x-r)**2).sum(-1);return r,d
def e8(x):
    x=x.astype(np.float32)
    ra,da=d8(x);rb,_=d8(x-0.5);rb=rb+0.5;db=((x-rb)**2).sum(-1)
    return np.where((da<=db)[:,None],ra,rb)
def brute(x):
    best=None
    out=np.empty_like(x)
    combos=np.array(list(itertools.product([0,1],repeat=8)),dtype=np.float32)
    for i,v in enumerate(x):
        bd=1e9
        for off in (0.0,0.5):
            w=v-off;fl=np.floor(w)
            cand=fl[None,:]+combos+off
            if off==0.0: ok=(np.rint(cand.sum(1)).astype(int)%2==0)
            else: ok=(np.rint(cand.sum(1)).astype(int)%2==0)
            c=cand[ok];d=((c-v)**2).sum(1);k=d.argmin()
            if d[k]<bd: bd=d[k];out[i]=c[k]
    return out
res={}
x=(rng.standard_normal((3000,8))*1.5).astype(np.float32)
q=e8(x);b=brute(x)
isint=(np.abs(q-np.rint(q)).max(1)<1e-5);ishalf=(np.abs(q-np.floor(q)-0.5).max(1)<1e-5)
res["e8"]={"n":3000,"member_int_or_half_coset_pct":round(float((isint|ishalf).mean()*100),2),"even_sum_pct":round(float((np.rint(q.sum(1)).astype(int)%2==0).mean()*100),2),
 "equals_exhaustive_nearest_pct":round(float((np.abs(q-b).max(1)<1e-5).mean()*100),2),
 "dist_ratio_vs_exhaustive_max":round(float((((x-q)**2).sum(1)/np.maximum(((x-b)**2).sum(1),1e-12)).max()),4),
 "zero_vector_passes_repo_test_condition":bool(np.rint(np.zeros(8).sum()).astype(int)%2==0 and (np.zeros(8)==np.rint(np.zeros(8))).all())}
T,Kc,D=20000,16,32
X=rng.standard_normal((T,D)).astype(np.float32);C=rng.standard_normal((Kc,D)).astype(np.float32)
dot=(X@C.T).argmax(1);dist=((X[:,None,:]-C[None])**2).sum(-1).argmin(1)
Cn=C/np.linalg.norm(C,axis=1,keepdims=True)
dot_n=(X@Cn.T).argmax(1);dist_n=((X[:,None,:]-Cn[None])**2).sum(-1).argmin(1)
res["voronoi"]={"mismatch_vs_nearest_centroid_pct_unequal_norms":round(float((dot!=dist).mean()*100),2),"mismatch_pct_unit_norm_centroids":round(float((dot_n!=dist_n).mean()*100),2)}
rows,D=2000,128
x=rng.standard_normal((rows,D)).astype(np.float32)
sc=np.abs(x).max(1,keepdims=True)/7.0;sc=np.where(sc==0,1.0,sc).astype(np.float32)
qq=np.clip(np.rint(x/sc),-8,7).astype(np.int8);deq=qq.astype(np.float32)*sc
err=deq-x
snr=10*np.log10((x**2).sum()/(err**2).sum())
res["plq"]={"snr_db_gaussian_rows_D128":round(float(snr),2),"distinct_levels_used":sorted(set(np.unique(qq).tolist())),"max_abs_err_over_scale":round(float((np.abs(err)/sc).max()),3),"bits_per_value_if_packed":4}
B=2000
A=rng.standard_normal((B,8,8));Om=(A-A.transpose(0,2,1))/2*0.5
I=np.eye(8);R=np.linalg.solve((I+Om).transpose(0,2,1),(I-Om).transpose(0,2,1)).transpose(0,2,1)  # (I-Om)(I+Om)^-1
res["cayley"]={"skew_input_max_orthogonality_err_fp64":float(np.abs(R@R.transpose(0,2,1)-I).max()),
 "skew_input_err_after_fp32_cast":float(np.abs(R.astype(np.float32)@R.astype(np.float32).transpose(0,2,1)-I.astype(np.float32)).max())}
G=rng.standard_normal((B,8,8))*0.3
Rg=np.linalg.solve((I+G).transpose(0,2,1),(I-G).transpose(0,2,1)).transpose(0,2,1)
res["cayley"]["nonskew_input_median_orthogonality_err"]=float(np.median(np.abs(Rg@Rg.transpose(0,2,1)-I).max((1,2))))
print(json.dumps(res))
~~~~~~~~

## Vol4 exp116 new kernels port result

~~~~~~~~text
{"e8": {"n": 3000, "member_int_or_half_coset_pct": 100.0, "even_sum_pct": 100.0, "equals_exhaustive_nearest_pct": 100.0, "dist_ratio_vs_exhaustive_max": 1.0, "zero_vector_passes_repo_test_condition": true}, "voronoi": {"mismatch_vs_nearest_centroid_pct_unequal_norms": 53.65, "mismatch_pct_unit_norm_centroids": 0.0}, "plq": {"snr_db_gaussian_rows_D128": 18.62, "distinct_levels_used": [-7, -6, -5, -4, -3, -2, -1, 0, 1, 2, 3, 4, 5, 6, 7], "max_abs_err_over_scale": 0.5, "bits_per_value_if_packed": 4}, "cayley": {"skew_input_max_orthogonality_err_fp64": 8.881784197001252e-16, "skew_input_err_after_fp32_cast": 1.7881393432617188e-07, "nonskew_input_median_orthogonality_err": 26.6616507477299}}
~~~~~~~~

## Vol4 exp117 ckpt loader

~~~~~~~~text
"""exp117: behaviour of imf/ckpt.py load_checkpoint @03e899c0 on a tiny CPU model. Loads module by file path."""
import importlib.util, io, json, os, sys, tempfile, contextlib, torch, torch.nn as nn
spec=importlib.util.spec_from_file_location("ckpt","/tmp/imf_new/imf/ckpt.py");ck=importlib.util.module_from_spec(spec);spec.loader.exec_module(ck)
class M(nn.Module):
    def __init__(s,L=8,d=4):
        super().__init__();s.lin=nn.Linear(d,d);s.pos_embed=nn.Parameter(torch.zeros(1,L,d))
def run(path,model,**kw):
    out={};buf=io.StringIO()
    try:
        with contextlib.redirect_stdout(buf): ck.load_checkpoint(path,model,**kw)
        out["result"]="ok"
    except SystemExit as e: out["result"]="SystemExit(%s)"%e.code
    except BaseException as e: out["result"]=type(e).__name__
    return out
R={};d=tempfile.mkdtemp();torch.manual_seed(0)
src=M();p=d+"/a.pt";torch.save(src.state_dict(),p)
R["clean_strict"]=run(p,M())
# extra unexpected key, strict=False
sd=src.state_dict();sd["bogus.weight"]=torch.zeros(2);p2=d+"/b.pt";torch.save(sd,p2)
m=M();R["unexpected_key_strict_true"]=run(p2,m,strict=True)
m=M();R["unexpected_key_strict_false"]=run(p2,m,strict=False)
# missing key strict=False
sd=src.state_dict();del sd["lin.bias"];p3=d+"/c.pt";torch.save(sd,p3)
m=M();R["missing_key_strict_false"]=run(p3,m,strict=False)
# shape mismatch lin, strict False
sd=src.state_dict();sd["lin.weight"]=torch.zeros(3,3);p4=d+"/d.pt";torch.save(sd,p4)
R["shape_mismatch_strict_false"]=run(p4,M(),strict=False)
# pos_embed length differs: silently interpolated
src2=M(L=16);p5=d+"/e.pt";torch.save(src2.state_dict(),p5)
m=M(L=8);R["pos_embed_len16_into_8"]=run(p5,m,strict=True)
# digest not verified: flip trailing byte of a valid file copy -> still loads or fails by pickle, check size-preserving tensor edit
sd=src.state_dict();sd["lin.weight"]=sd["lin.weight"]+1.0;p6=d+"/f.pt";torch.save(sd,p6)
m=M();R["different_weights_same_shapes"]=run(p6,m,strict=True)
R["loaded_differs_from_src"]=bool((m.lin.weight-src.lin.weight).abs().max()>0.5)
# pickle execution marker (benign: touches a temp file)
mark=d+"/marker"
class Evil:
    def __reduce__(self): return (open,(mark,"w"))
torch.save({"model_state":src.state_dict(),"x":Evil()},d+"/g.pt")
R["pickle_side_effect_file_created_on_load"]=None
R["pickle_load_via_ckpt"]=run(d+"/g.pt",M(),strict=True);R["pickle_side_effect_file_created_on_load"]=os.path.exists(mark)
R["file_missing"]=run(d+"/nope.pt",M())
R["torch"]=torch.__version__
json.dump(R,open("/tmp/mat/exp117_ckpt_loader.result.json","w"),indent=1);print(json.dumps(R,indent=1))
~~~~~~~~

## Vol4 exp117 ckpt loader result

~~~~~~~~text
{
 "clean_strict": {
  "result": "ok"
 },
 "unexpected_key_strict_true": {
  "result": "RuntimeError"
 },
 "unexpected_key_strict_false": {
  "result": "ok"
 },
 "missing_key_strict_false": {
  "result": "ok"
 },
 "shape_mismatch_strict_false": {
  "result": "RuntimeError"
 },
 "pos_embed_len16_into_8": {
  "result": "ok"
 },
 "different_weights_same_shapes": {
  "result": "ok"
 },
 "loaded_differs_from_src": true,
 "pickle_side_effect_file_created_on_load": true,
 "pickle_load_via_ckpt": {
  "result": "ok"
 },
 "file_missing": {
  "result": "FileNotFoundError"
 },
 "torch": "2.14.1+cpu"
}
~~~~~~~~

## Vol4 exp118 honest eval scorer

~~~~~~~~text
"""exp118: run the repo's own evaluate_model_on_suite (benchmark_honest_generative_eval.py @03e899c0 == d35ba31 for this file) with a scripted fake tokenizer and model, to measure what the scorer accepts."""
import sys, types, json, io, contextlib, importlib.util, torch
for n in ("imf","imf.code_bpe_tokenizer","train_flagship_omnilm_mope"):
    sys.modules[n]=types.ModuleType(n)
sys.modules["imf.code_bpe_tokenizer"].CodeBPETokenizer=object
sys.modules["train_flagship_omnilm_mope"].IMFOmniLMMoPE=object
sp=importlib.util.spec_from_file_location("hg","/tmp/imf_new/benchmarks/legacy_benchmarks/benchmark_honest_generative_eval.py");hg=importlib.util.module_from_spec(sp);sp.loader.exec_module(hg)
S=hg.BENCHMARK_SUITE
class Tok:
    def __init__(s,outs): s.outs=outs;s.i=0
    def encode(s,p): return [1,2]
    def decode(s,ids): o=s.outs[s.i];s.i+=1;return o
class Model(torch.nn.Module):
    def forward(s,x): return torch.zeros(x.shape[0],x.shape[1],5),None,None
def score(policy):
    outs=[policy(it) for it in S];buf=io.StringIO()
    with contextlib.redirect_stdout(buf), torch.autocast("cpu",enabled=False):
        # autocast("cuda") on a CPU-only torch warns and disables itself
        r=hg.evaluate_model_on_suite(Model(),Tok(outs),"cpu")
    return {"he":r["he_counts"],"gsm":r["gsm_counts"]}
exp=lambda it: it.get("expected") if it["type"]=="humaneval" else str(it["expected_num"])
P={
 "empty_output": lambda it:"",
 "noise_word": lambda it:"hello",
 "correct_answer": lambda it: exp(it),
 "correct_prefixed_by_wrong_math (expected + ' + 999' for code, expected+'0' for numbers)": lambda it: (it["expected"]+" + 999") if it["type"]=="humaneval" else exp(it)+"0",
 "wrong_code_that_contains_expected_text (expected + ' and None' / '1'+expected)": lambda it:(it["expected"]+" and None") if it["type"]=="humaneval" else "1"+exp(it),
 "echo_first_number_in_prompt": lambda it:"" if it["type"]=="humaneval" else [w for w in it["prompt"].replace("?"," ").split() if w.isdigit()][0],
}
R={k:score(v) for k,v in P.items()}
R["suite_size"]={"humaneval":sum(i["type"]=="humaneval" for i in S),"gsm8k":sum(i["type"]=="gsm8k" for i in S)}
R["gsm8k_test_field_used_by_scorer"]=False
R["torch"]=torch.__version__
json.dump(R,open("/tmp/mat/exp118_honest_eval_scorer.result.json","w"),indent=1);print(json.dumps(R,indent=1))
~~~~~~~~

## Vol4 exp118 honest eval scorer result

~~~~~~~~text
{
 "empty_output": {
  "he": [
   0,
   5
  ],
  "gsm": [
   0,
   5
  ]
 },
 "noise_word": {
  "he": [
   0,
   5
  ],
  "gsm": [
   0,
   5
  ]
 },
 "correct_answer": {
  "he": [
   5,
   5
  ],
  "gsm": [
   5,
   5
  ]
 },
 "correct_prefixed_by_wrong_math (expected + ' + 999' for code, expected+'0' for numbers)": {
  "he": [
   5,
   5
  ],
  "gsm": [
   5,
   5
  ]
 },
 "wrong_code_that_contains_expected_text (expected + ' and None' / '1'+expected)": {
  "he": [
   5,
   5
  ],
  "gsm": [
   5,
   5
  ]
 },
 "echo_first_number_in_prompt": {
  "he": [
   0,
   5
  ],
  "gsm": [
   1,
   5
  ]
 },
 "suite_size": {
  "humaneval": 5,
  "gsm8k": 5
 },
 "gsm8k_test_field_used_by_scorer": false,
 "torch": "2.14.1+cpu"
}
~~~~~~~~

## Vol4 exp119 polytopes small

~~~~~~~~text
"""exp119: repo's PolytopeAugmentedHybrid + MQAR generator, reduced scale (seq 128, 60 steps), adds a no-connector control (base hybrid only). usage: seed"""
import sys,json,time,torch,torch.nn as nn,torch.nn.functional as F
import benchmark_polytopes as bp
from benchmark_mqar import generate_mqar_batch, MQARModelWrapper
seed=int(sys.argv[1]);torch.set_num_threads(2)
V,D,H,B,N,NQ,NP,STEPS=256,64,4,16,128,4,16,60
class Base(nn.Module):
    def __init__(s):
        super().__init__();s.base_hybrid=bp.HybridSingletAttention(embed_dim=D,num_heads=H,window_size=64,num_singlets=16,use_triton=False,chunk_size=128)
    def forward(s,x): return s.base_hybrid(x)[0]
out={}
for label,preset in [("control_no_connector",None),("tetrahedron","tetrahedron"),("enneazetton_simplex","enneazetton_simplex"),("enneazetton_orthoplex","enneazetton_orthoplex")]:
    torch.manual_seed(seed)
    emb=nn.Embedding(V,D);nn.init.normal_(emb.weight,std=0.02)
    xt,tt,qi=generate_mqar_batch(B,N,NP,NQ,V,D,torch.device("cpu"),seed=seed,shared_embed=emb)
    xe,te,_=generate_mqar_batch(B*2,N,NP,NQ,V,D,torch.device("cpu"),seed=1000+seed,shared_embed=emb)
    torch.manual_seed(seed)
    m=MQARModelWrapper(Base() if preset is None else bp.PolytopeAugmentedHybrid(D,H,preset),D,V)
    opt=torch.optim.Adam(m.parameters(),lr=0.008);t0=time.time()
    for s in range(STEPS):
        opt.zero_grad();lg=m(xt)[:,qi,:];loss=F.cross_entropy(lg.reshape(-1,V),tt.reshape(-1));loss.backward();opt.step()
    with torch.no_grad(): acc=(m(xe)[:,qi,:].argmax(-1)==te).float().mean().item()*100
    out[label]={"final_loss":round(loss.item(),4),"heldout_pct":round(acc,2),"sec":round(time.time()-t0,1)}
    print(seed,label,out[label],flush=True)
json.dump(out,open(f"/tmp/mat/exp119_polytopes_small_seed{seed}.json","w"),indent=1)
~~~~~~~~

## Vol4 exp119 polytopes small result

~~~~~~~~text
{
 "seeds": [
  0,
  1,
  2
 ],
 "scale": "seq 128, 60 steps, batch 16, 16 pairs, 4 queries, CPU 2 threads",
 "chance_pct": 1.56,
 "test_samples": 128,
 "control_no_connector": {
  "loss_mean": 3.263,
  "heldout_mean": 2.08,
  "heldout_each": [
   2.34,
   1.56,
   2.34
  ],
  "sec_mean": 1.5
 },
 "tetrahedron": {
  "loss_mean": 2.135,
  "heldout_mean": 2.08,
  "heldout_each": [
   0.78,
   1.56,
   3.91
  ],
  "sec_mean": 11.0
 },
 "enneazetton_simplex": {
  "loss_mean": 1.949,
  "heldout_mean": 2.34,
  "heldout_each": [
   3.12,
   2.34,
   1.56
  ],
  "sec_mean": 10.9
 },
 "enneazetton_orthoplex": {
  "loss_mean": 2.024,
  "heldout_mean": 1.56,
  "heldout_each": [
   2.34,
   0.78,
   1.56
  ],
  "sec_mean": 10.6
 },
 "full_script_cpu_attempt": "ran 110 s with no preset row printed (header only); not completed"
}
~~~~~~~~

## Vol4 exp120 joint recon

~~~~~~~~text
"""exp120: repo's IMFJointReconPredictorLM and corpus; script logic (150 steps, bs16, lr1e-3, 64 tokens) re-run over seeds, with a null control (alpha 0 vs alpha 0, different seeds) to measure how often the script's verdict rule says KEEP IT.
Deviation: tokenizer checkpoint is absent in the clone, so a BPE tokenizer (target vocab 500) is trained on the generated train corpus here. usage: first_seed last_seed"""
import sys,json,math,time,torch,statistics as st
import types
_k=types.ModuleType("imf.triton_unitary_ssm_kernel");_k.fused_unitary_ssm_forward=None;sys.modules["imf.triton_unitary_ssm_kernel"]=_k  # stub: CUDA-only kernel is never called on CPU (omni_block.py line 217 requires is_cuda)
_k2=types.ModuleType("imf.kernels.triton_fused_poincare_discrete_camassa_holm");_k2.triton_poincare_discrete_camassa_holm=None;sys.modules[_k2.__name__]=_k2  # second CUDA-only stub
sys.path.insert(0,"/downloads/imf");torch.set_num_threads(2)
from imf.joint_recon_predictor import IMFJointReconPredictorLM
from imf.bpe_tokenizer import BPETokenizer
from imf.synthetic_reasoning_corpus import MultiDomainCorpusSynthesizer
syn=MultiDomainCorpusSynthesizer(seed=2026);tr=syn.generate_corpus(num_samples=800);va=syn.generate_corpus(num_samples=150)
tok=BPETokenizer();tok.train("\n".join(t for t,_ in tr),target_vocab_size=500);V=len(tok.vocab)
def enc(S,L=64):
    f=[];[f.extend(tok.encode(t)) for t,_ in S];n=len(f)//L;return torch.tensor(f[:n*L]).reshape(-1,L)
TR,VA=enc(tr),enc(va)
def run(alpha,seed,steps=150):
    torch.manual_seed(seed)
    m=IMFJointReconPredictorLM(vocab_size=V,d_model=128,num_layers=2,num_heads=4,polytope_dim=3,num_experts=4,top_k=2,max_seq_len=64,alpha_recon=alpha)
    o=torch.optim.AdamW(m.parameters(),lr=1e-3,weight_decay=0.01);m.train()
    for _ in range(steps):
        b=TR[torch.randint(0,len(TR),(16,))];x,y=b[:,:-1],b[:,1:];_,_,me=m(x,targets=y)
        o.zero_grad();me["total_loss"].backward();torch.nn.utils.clip_grad_norm_(m.parameters(),1.0);o.step()
    m.eval();L=T=R=0;rec=0.0
    with torch.no_grad():
        for i in range(len(VA)):
            vb=VA[i:i+1];vx,vy=vb[:,:-1],vb[:,1:];_,_,me=m(vx,targets=vy)
            L+=me["loss_pred"].item()*vy.numel();T+=vy.numel();R+=me["effective_rank"];rec+=me["loss_recon"].item()
    return {"ppl":math.exp(min(L/T,20)),"rank":R/len(VA),"recon":rec/len(VA)}
def verdict(a,b):  # script lines 142-147: a=baseline, b=joint
    gain=(b["rank"]-a["rank"])/a["rank"]*100;return (a["ppl"]-b["ppl"]>0 or gain>5.0),gain
s0,s1=int(sys.argv[1]),int(sys.argv[2]);out=[]
for s in range(s0,s1+1):
    base=run(0.0,s);joint=run(0.5,s);null=run(0.0,1000+s)
    r={"seed":s,"base":base,"joint":joint,"null_base2":null,"keep_joint":verdict(base,joint)[0],"keep_null":verdict(base,null)[0],"ppl_diff_joint":base["ppl"]-joint["ppl"],"ppl_diff_null":base["ppl"]-null["ppl"]}
    out.append(r);print(json.dumps(r),flush=True)
json.dump({"vocab":V,"train_tokens_rows":len(TR),"val_rows":len(VA),"runs":out},open(f"/tmp/mat/exp120_seeds{s0}_{s1}.json","w"),indent=1)
~~~~~~~~

## Vol4 exp120 joint recon result

~~~~~~~~text
{
 "vocab": 500,
 "train_rows": 927,
 "val_rows": 175,
 "runs": [
  {
   "seed": 0,
   "base": {
    "ppl": 1.429538138219665,
    "rank": 45.09142857142857,
    "recon": 6.24520142691476
   },
   "joint": {
    "ppl": 1.4158856005225264,
    "rank": 46.66285714285714,
    "recon": 0.05034764775208064
   },
   "null_base2": {
    "ppl": 1.4301921263139836,
    "rank": 45.02285714285714,
    "recon": 6.235008626665388
   },
   "keep_joint": true,
   "keep_null": false,
   "ppl_diff_joint": 0.01365253769713859,
   "ppl_diff_null": -0.0006539880943186027
  },
  {
   "seed": 1,
   "base": {
    "ppl": 1.4333967643294347,
    "rank": 45.16571428571429,
    "recon": 6.253133174351284
   },
   "joint": {
    "ppl": 1.416554902631835,
    "rank": 46.68571428571428,
    "recon": 0.04947718158364296
   },
   "null_base2": {
    "ppl": 1.4305041631218742,
    "rank": 44.94285714285714,
    "recon": 6.236859237125942
   },
   "keep_joint": true,
   "keep_null": true,
   "ppl_diff_joint": 0.016841861697599825,
   "ppl_diff_null": 0.002892601207560519
  },
  {
   "seed": 2,
   "base": {
    "ppl": 1.4340041129597916,
    "rank": 44.56,
    "recon": 6.248426895141602
   },
   "joint": {
    "ppl": 1.4155141519219687,
    "rank": 46.674285714285716,
    "recon": 0.04736276173165866
   },
   "null_base2": {
    "ppl": 1.4237415288882687,
    "rank": 44.777142857142856,
    "recon": 6.240669144221714
   },
   "keep_joint": true,
   "keep_null": true,
   "ppl_diff_joint": 0.018489961037822855,
   "ppl_diff_null": 0.010262584071522918
  }
 ],
 "mean_ppl": {
  "base": 1.4323,
  "joint": 1.416,
  "null_base2": 1.4281
 },
 "mean_rank": {
  "base": 44.94,
  "joint": 46.67,
  "null_base2": 44.91
 },
 "rank_gain_pct_joint": [
  3.48,
  3.37,
  4.74
 ],
 "verdict_keep_joint": [
  true,
  true,
  true
 ],
 "verdict_keep_null": [
  false,
  true,
  true
 ]
}
~~~~~~~~

## Vol4 exp121 ssm stress

~~~~~~~~text
"""exp121: run benchmark_long_context_ssm_stress.py (d35ba31 == 03e899c0 content) on CPU, then controls: random orthogonal U, exact exponent, undecayed scalar, recurrence check, and a distractor-write test the script does not contain."""
import sys,types,io,json,contextlib,runpy,math,torch
for n,a in (("imf.triton_unitary_ssm_kernel","fused_unitary_ssm_forward"),("imf.kernels.triton_fused_poincare_discrete_camassa_holm","triton_poincare_discrete_camassa_holm")):
    m=types.ModuleType(n);setattr(m,a,None);sys.modules[n]=m  # CUDA-only kernels, never called on CPU
sys.path.insert(0,"/downloads/imf");R={}
P="/downloads/imf/benchmarks/legacy_benchmarks/benchmark_long_context_ssm_stress.py"
for seed in (0,1):
    torch.manual_seed(seed);b=io.StringIO()
    with contextlib.redirect_stdout(b): runpy.run_path(P,run_name="__main__")
    R[f"script_output_seed{seed}"]=[l for l in b.getvalue().splitlines() if l.strip()[:1].isdigit()]
Ns=[1024,4096,16384,65536]
R["scalar_alpha_0.9995_closed_form_pct"]={N:100*0.9995**(N-1) for N in Ns}
R["scalar_alpha_1.0_pct"]={N:100*1.0**(N-1) for N in Ns}
# recurrence check of closed form
M=1.0;alpha=0.9995
for t in range(4095): M*=alpha
R["recurrence_matches_closed_form_N4096"]=abs(M-0.9995**4095)<1e-12
# random orthogonal U, exact exponent vs script's (N-1)%500
torch.manual_seed(5);d=16
Q,_=torch.linalg.qr(torch.randn(d,d,dtype=torch.float64));M0=torch.randn(d,d,dtype=torch.float64);M0=M0-M0.T
def conj(U,M,k): Uk=torch.linalg.matrix_power(U,k);return Uk@M@Uk.T
R["random_orthogonal_retention"]={f"exp_{k}":(conj(Q,M0,k).norm()/M0.norm()).item() for k in (0,499,1000,16383)}
# distractor-write test: M_t = U M U^T + v k^T (unit v,k), needle fraction and norm ratio
def sim(U,alpha,N,seed):
    g=torch.Generator().manual_seed(seed);d=U.shape[0]
    v=torch.randn(d,dtype=torch.float64,generator=g);k=torch.randn(d,dtype=torch.float64,generator=g);v/=v.norm();k/=k.norm()
    M=torch.outer(v,k);Rn=M.clone();n0=M.norm()
    for t in range(N-1):
        v=torch.randn(d,dtype=torch.float64,generator=g);k=torch.randn(d,dtype=torch.float64,generator=g);v/=v.norm();k/=k.norm()
        M=alpha*(U@M@U.T)+torch.outer(v,k);Rn=alpha*(U@Rn@U.T)
    return {"norm_ratio":(M.norm()/n0).item(),"needle_cos":((M*Rn).sum()/(M.norm()*Rn.norm()+1e-300)).item()}
A=torch.randn(d,d,dtype=torch.float64);Uskew=torch.linalg.matrix_exp(0.5*(A-A.T)/ (A-A.T).norm())
Ident=torch.eye(d,dtype=torch.float64)
R["distractor_writes"]={}
for N in (1024,4096,16384):
    R["distractor_writes"][N]={"rotation_no_decay":sim(Uskew,1.0,N,1),"scalar_decay_0.9995":sim(Ident,0.9995,N,1),"scalar_no_decay":sim(Ident,1.0,N,1)}
json.dump(R,open("/tmp/mat/exp121_ssm_stress.result.json","w"),indent=1,default=str);print(json.dumps(R,indent=1,default=str))
~~~~~~~~

## Vol4 exp121 ssm stress result

~~~~~~~~text
{
 "script_output_seed0": [
  "1,024                | 59.95                  % | 100.00                       % | ZERO DECAY LOSSLESS [\u2713]",
  "4,096                | 12.90                  % | 100.00                       % | ZERO DECAY LOSSLESS [\u2713]",
  "16,384               | 0.03                   % | 100.00                       % | ZERO DECAY LOSSLESS [\u2713]",
  "65,536               | 0.00                   % | 100.00                       % | ZERO DECAY LOSSLESS [\u2713]",
  "1. Scalar Exponential Decay Collapses: At N=65,536, scalar SSM retains only 0.00% of memory signal.",
  "2. Unitary Lie Group Conservation: Continuous Lie SSM retains EXACTLY 100.00% of memory norm at N=65,536."
 ],
 "script_output_seed1": [
  "1,024                | 59.95                  % | 100.00                       % | ZERO DECAY LOSSLESS [\u2713]",
  "4,096                | 12.90                  % | 100.00                       % | ZERO DECAY LOSSLESS [\u2713]",
  "16,384               | 0.03                   % | 100.00                       % | ZERO DECAY LOSSLESS [\u2713]",
  "65,536               | 0.00                   % | 100.00                       % | ZERO DECAY LOSSLESS [\u2713]",
  "1. Scalar Exponential Decay Collapses: At N=65,536, scalar SSM retains only 0.00% of memory signal.",
  "2. Unitary Lie Group Conservation: Continuous Lie SSM retains EXACTLY 100.00% of memory norm at N=65,536."
 ],
 "scalar_alpha_0.9995_closed_form_pct": {
  "1024": 59.9518816726041,
  "4096": 12.899107724078874,
  "16384": 0.02764312095857507,
  "65536": 5.830377725707475e-13
 },
 "scalar_alpha_1.0_pct": {
  "1024": 100.0,
  "4096": 100.0,
  "16384": 100.0,
  "65536": 100.0
 },
 "recurrence_matches_closed_form_N4096": true,
 "random_orthogonal_retention": {
  "exp_0": 1.0,
  "exp_499": 1.0000000000000857,
  "exp_1000": 1.0000000000001708,
  "exp_16383": 1.000000000002811
 },
 "distractor_writes": {
  "1024": {
   "rotation_no_decay": {
    "norm_ratio": 30.905288582291714,
    "needle_cos": -0.041041186991346124
   },
   "scalar_decay_0.9995": {
    "norm_ratio": 25.9269591247303,
    "needle_cos": 0.028885192734663456
   },
   "scalar_no_decay": {
    "norm_ratio": 32.70844577029585,
    "needle_cos": 0.030888823630854125
   }
  },
  "4096": {
   "rotation_no_decay": {
    "norm_ratio": 63.424233584078934,
    "needle_cos": 0.03504024515627431
   },
   "scalar_decay_0.9995": {
    "norm_ratio": 32.88406053597403,
    "needle_cos": -0.04539934971765957
   },
   "scalar_no_decay": {
    "norm_ratio": 68.76778145474664,
    "needle_cos": -0.039481737122675824
   }
  },
  "16384": {
   "rotation_no_decay": {
    "norm_ratio": 131.38099635416162,
    "needle_cos": -0.11434356775776504
   },
   "scalar_decay_0.9995": {
    "norm_ratio": 32.65875547170337,
    "needle_cos": -0.045610096613123444
   },
   "scalar_no_decay": {
    "norm_ratio": 133.82140307336536,
    "needle_cos": -0.0381395867947418
   }
  }
 }
}
~~~~~~~~

## Vol4 exp122 speculative parity

~~~~~~~~text
"""exp122: benchmark_imf_speculative.py's parity check, rerun with RANDOM-weight small models (no checkpoints in clone) through the repo's SpeculativePolytopeDecoder. Question: does the benchmark's baseline (raw argmax) match the decoder (guarded logits)? usage: n_prompts"""
import sys,types,json,time,torch
for n,a in (("imf.triton_unitary_ssm_kernel","fused_unitary_ssm_forward"),("imf.kernels.triton_fused_poincare_discrete_camassa_holm","triton_poincare_discrete_camassa_holm")):
    m=types.ModuleType(n);setattr(m,a,None);sys.modules[n]=m
sys.path.insert(0,"/downloads/imf");torch.set_num_threads(2)
from imf.joint_recon_predictor import IMFJointReconPredictorLM as LM
from imf.speculative_polytope_decoder import SpeculativePolytopeDecoder, guard_against_greedy_collapse
V=4096
def mk(seed,d,L,h,pd,ne):
    torch.manual_seed(seed);return LM(vocab_size=V,d_model=d,num_layers=L,num_heads=h,polytope_dim=pd,num_experts=ne,top_k=2,max_seq_len=128,alpha_recon=0.1).eval()
T=mk(11,64,2,4,3,4);D_ind=mk(22,32,2,4,3,4)
import copy;D_same=copy.deepcopy(T)
def logits(m,ids):
    o=m(ids);return o[0] if isinstance(o,(tuple,list)) else o
@torch.no_grad()
def base(ids,n,guard):
    c=ids.clone()
    for _ in range(n):
        l=logits(T,c)[0,-1].clone()
        if guard: l=guard_against_greedy_collapse(l,c[0].tolist())
        c=torch.cat([c,l.argmax().view(1,1)],1)
    return c
N=int(sys.argv[1]);R={"n_prompts":N,"n_new":32}
for name,D in (("independent_random_drafter",D_ind),("drafter_is_copy_of_target",D_same)):
    dec=SpeculativePolytopeDecoder(T,D,gamma=4,temperature=0.0)
    r={"match_raw_baseline":0,"match_guarded_baseline":0,"acc":[],"first_diverge_raw":[]}
    tb=ts=0.0
    for s in range(N):
        torch.manual_seed(100+s);p=torch.randint(10,4000,(1,16))
        t0=time.perf_counter();raw=base(p,32,False);tb+=time.perf_counter()-t0
        gd=base(p,32,True)
        t0=time.perf_counter();sp,me=dec.generate_speculative(p,max_new_tokens=32);ts+=time.perf_counter()-t0
        sp=sp[:,:48];r["match_raw_baseline"]+=int(bool((raw==sp).all()));r["match_guarded_baseline"]+=int(bool((gd==sp).all()))
        r["acc"].append(round(me["acceptance_rate"],3))
        d=(raw[0]!=sp[0]).nonzero();r["first_diverge_raw"].append(int(d[0])-16 if len(d) else None)
    r["mean_acc"]=sum(r["acc"])/N;r["time_base_s"]=round(tb,2);r["time_spec_s"]=round(ts,2);del r["acc"];R[name]=r;print(name,r,flush=True)
# guard effect alone: how often does the guard change the argmax on random-weight logits at step t of raw sequence
r_=T.load_state_dict({},strict=False);R["empty_state_dict_strict_false"]={"returned_without_error":True,"missing_keys":len(r_.missing_keys),"model_params_tensors":len(list(T.state_dict().keys()))}
mar=[]
with torch.no_grad():
    for s in range(N):
        torch.manual_seed(100+s);p=torch.randint(10,4000,(1,16));l=logits(T,p)[0,-1];v=l.topk(2).values;mar.append((v[0]-v[1]).item())
R["random_target_top1_minus_top2_margin_step0"]={"median":sorted(mar)[len(mar)//2],"max":max(mar),"guard_penalty_per_prompt_token":1.5}
R["torch"]=torch.__version__
json.dump(R,open(f"/tmp/mat/exp122_speculative_parity.result.json","w"),indent=1);print(json.dumps(R))
~~~~~~~~

## Vol4 exp122 speculative parity result

~~~~~~~~text
{
 "n_prompts": 10,
 "n_new": 32,
 "independent_random_drafter": {
  "match_raw_baseline": 0,
  "match_guarded_baseline": 10,
  "first_diverge_raw": [
   0,
   0,
   0,
   0,
   0,
   0,
   0,
   0,
   0,
   0
  ],
  "mean_acc": 0.0,
  "time_base_s": 2.49,
  "time_spec_s": 11.48
 },
 "drafter_is_copy_of_target": {
  "match_raw_baseline": 0,
  "match_guarded_baseline": 10,
  "first_diverge_raw": [
   0,
   0,
   0,
   0,
   0,
   0,
   0,
   0,
   0,
   0
  ],
  "mean_acc": 1.0,
  "time_base_s": 2.47,
  "time_spec_s": 2.68
 },
 "empty_state_dict_strict_false": {
  "returned_without_error": true,
  "missing_keys": 98,
  "model_params_tensors": 98
 },
 "random_target_top1_minus_top2_margin_step0": {
  "median": 0.20584571361541748,
  "max": 0.35810768604278564,
  "guard_penalty_per_prompt_token": 1.5
 },
 "torch": "2.14.1+cpu"
}
~~~~~~~~

## Vol4 exp123 quant resilience

~~~~~~~~text
"""exp123: benchmark_quantization_resilience.py (d35ba31; unchanged at 03e899c0). Checkpoints/data absent, so: (A) the script's unitarity measure on rotators from the repo's ContinuousLieGroupSSM at initial values (NOT trained weights), (B) the script's quantize_int8 and eval_ppl logic on a small model I train 150 steps (repo joint-recon LM, synthetic corpus), measuring the noise of its unmatched random batches against the INT8 effect."""
import sys,types,json,math,importlib.util,torch,torch.nn as nn,statistics as st
for n,a in (("imf.triton_unitary_ssm_kernel","fused_unitary_ssm_forward"),("imf.kernels.triton_fused_poincare_discrete_camassa_holm","triton_poincare_discrete_camassa_holm")):
    m=types.ModuleType(n);setattr(m,a,None);sys.modules[n]=m
sys.path.insert(0,"/downloads/imf");torch.set_num_threads(2)
# load the script's own quantizers by exec of the two function defs
src=open("/downloads/imf/benchmarks/legacy_benchmarks/benchmark_quantization_resilience.py").read()
a=src.index("def quantize_int8");b=src.index("def benchmark_quantization")
ns={"torch":torch};exec(src[a:b],ns);q8,q4=ns["quantize_int8"],ns["quantize_int4"]
from imf.continuous_lie_ssm import ContinuousLieGroupSSM
R={"A_unitarity":{}}
for d_model,heads in ((64,4),(128,8),(256,16)):
    torch.manual_seed(0);U=ContinuousLieGroupSSM(d_model=d_model,num_heads=heads).get_orthogonal_rotator().detach().float()
    H,D,_=U.shape;I=torch.eye(D).unsqueeze(0).expand(H,D,D)
    f=lambda V:(torch.norm(V.transpose(-1,-2)@V-I)).item()
    perhead=lambda V:(torch.linalg.matrix_norm(V.transpose(-1,-2)@V-I)).mean().item()
    row={}
    for nm,V in (("fp32",U),("fp16",U.half().float()),("bf16",U.bfloat16().float()),("int8",q8(U)),("int4",q4(U))):
        row[nm]={"script_measure":f(V)/H,"mean_per_head_frobenius":perhead(V)}
    R["A_unitarity"][f"H{H}_D{D}"]=row
# B: eval design
from imf.joint_recon_predictor import IMFJointReconPredictorLM as LM
from imf.bpe_tokenizer import BPETokenizer
from imf.synthetic_reasoning_corpus import MultiDomainCorpusSynthesizer
syn=MultiDomainCorpusSynthesizer(seed=2026);tr=syn.generate_corpus(800);va=syn.generate_corpus(300)
tok=BPETokenizer();tok.train("\n".join(t for t,_ in tr),target_vocab_size=500);V=len(tok.vocab)
def flat(S):
    f=[];[f.extend(tok.encode(t)) for t,_ in S];return torch.tensor(f)
TRn=flat(tr);VAL=flat(va)
torch.manual_seed(0);m=LM(vocab_size=V,d_model=128,num_layers=2,num_heads=4,polytope_dim=3,num_experts=4,top_k=2,max_seq_len=64,alpha_recon=0.1)
o=torch.optim.AdamW(m.parameters(),lr=1e-3);m.train();L=64
for _ in range(150):
    ix=torch.randint(0,len(TRn)-L-1,(16,));x=torch.stack([TRn[i:i+L] for i in ix]);y=torch.stack([TRn[i+1:i+L+1] for i in ix])
    _,_,me=m(x,targets=y);o.zero_grad();me["total_loss"].backward();torch.nn.utils.clip_grad_norm_(m.parameters(),1.0);o.step()
m.eval();crit=nn.CrossEntropyLoss()
def eval_ppl(model,g=None,matched_ix=None):
    ls=[]
    with torch.no_grad():
        for k in range(25):
            ix=torch.randint(0,len(VAL)-L-1,(16,)) if matched_ix is None else matched_ix[k]
            vx=torch.stack([VAL[i:i+L] for i in ix]);vy=torch.stack([VAL[i+1:i+L+1] for i in ix])
            lg=model(vx)[0];ls.append(crit(lg.reshape(-1,V),vy.reshape(-1)).item())
    return math.exp(sum(ls)/len(ls))
fp=[eval_ppl(m) for _ in range(12)]  # same fp32 model, script's unseeded batches
R["B_fp32_repeats_ppl"]={"values":[round(x,4) for x in fp],"range":round(max(fp)-min(fp),4)}
orig={k:v.clone() for k,v in m.named_parameters()}
with torch.no_grad():
    for p in m.parameters(): p.copy_(q8(p))
i8=[eval_ppl(m) for _ in range(12)]
R["B_int8_repeats_ppl"]={"values":[round(x,4) for x in i8],"range":round(max(i8)-min(i8),4)}
# matched batches
torch.manual_seed(7);mix=[torch.randint(0,len(VAL)-L-1,(16,)) for _ in range(25)]
with torch.no_grad():
    for k,p in m.named_parameters(): p.copy_(orig[k])
pf=eval_ppl(m,matched_ix=mix)
with torch.no_grad():
    for p in m.parameters(): p.copy_(q8(p))
pi=eval_ppl(m,matched_ix=mix)
R["B_matched_batches"]={"fp32":round(pf,4),"int8":round(pi,4),"diff":round(pi-pf,4)}
with torch.no_grad():
    for k,p in m.named_parameters(): p.copy_(orig[k])
    for p in m.parameters(): p.copy_(q4(p))
R["B_int4_matched"]=round(eval_ppl(m,matched_ix=mix),4)
R["params_quantized"]=sum(p.numel() for p in m.parameters())
json.dump(R,open("/tmp/mat/exp123_quant_resilience.result.json","w"),indent=1);print(json.dumps(R,indent=1))
~~~~~~~~

## Vol4 exp123 quant resilience result

~~~~~~~~text
{
 "A_unitarity": {
  "H4_D16": {
   "fp32": {
    "script_measure": 1.8937397783247434e-07,
    "mean_per_head_frobenius": 3.779328494601941e-07
   },
   "fp16": {
    "script_measure": 0.0005828189896419644,
    "mean_per_head_frobenius": 0.0011641632299870253
   },
   "bf16": {
    "script_measure": 0.004882090259343386,
    "mean_per_head_frobenius": 0.00967966578900814
   },
   "int8": {
    "script_measure": 0.026092922315001488,
    "mean_per_head_frobenius": 0.05211948603391647
   },
   "int4": {
    "script_measure": 0.11419744044542313,
    "mean_per_head_frobenius": 0.1830170452594757
   }
  },
  "H8_D16": {
   "fp32": {
    "script_measure": 1.2711996077996446e-07,
    "mean_per_head_frobenius": 3.5853631175086775e-07
   },
   "fp16": {
    "script_measure": 0.00039482637657783926,
    "mean_per_head_frobenius": 0.0011131709907203913
   },
   "bf16": {
    "script_measure": 0.0033738368656486273,
    "mean_per_head_frobenius": 0.009482105262577534
   },
   "int8": {
    "script_measure": 0.018403129652142525,
    "mean_per_head_frobenius": 0.051989395171403885
   },
   "int4": {
    "script_measure": 0.07716914266347885,
    "mean_per_head_frobenius": 0.18964353203773499
   }
  },
  "H16_D16": {
   "fp32": {
    "script_measure": 8.970717146894458e-08,
    "mean_per_head_frobenius": 3.571300624116702e-07
   },
   "fp16": {
    "script_measure": 0.0002926741144619882,
    "mean_per_head_frobenius": 0.0011664608027786016
   },
   "bf16": {
    "script_measure": 0.0022724620066583157,
    "mean_per_head_frobenius": 0.009037341922521591
   },
   "int8": {
    "script_measure": 0.01308516412973404,
    "mean_per_head_frobenius": 0.05225405842065811
   },
   "int4": {
    "script_measure": 0.05130227282643318,
    "mean_per_head_frobenius": 0.17311128973960876
   }
  }
 },
 "B_fp32_repeats_ppl": {
  "values": [
   1.3895,
   1.3834,
   1.4082,
   1.3936,
   1.3777,
   1.3955,
   1.3949,
   1.4128,
   1.3935,
   1.3708,
   1.4209,
   1.3919
  ],
  "range": 0.0501
 },
 "B_int8_repeats_ppl": {
  "values": [
   1.4183,
   1.3953,
   1.3977,
   1.4224,
   1.4147,
   1.3837,
   1.3894,
   1.3769,
   1.3835,
   1.4201,
   1.3992,
   1.4181
  ],
  "range": 0.0455
 },
 "B_matched_batches": {
  "fp32": 1.3946,
  "int8": 1.3948,
  "diff": 0.0001
 },
 "B_int4_matched": 1.432,
 "params_quantized": 2509578
}
~~~~~~~~

## Vol4 exp124 mbpp gsm overlap

~~~~~~~~text
"""exp124: where the first 100 MBPP and GSM8K items that benchmark_mbpp_gsm8k.py scores sit inside the corpus text built by build_frontier_science_corpus.py (corpus file present in clone), vs the 95% train/val split point of train_hybrid_fluency_lm.py; plus token lengths of the reconstructed eval texts vs the script's 128-token cut. Reconstruction of eval text from corpus sections is approximate (formatting prefixes differ), the json files are absent."""
import sys,re,json,types,statistics as st
for n,a in (("imf.triton_unitary_ssm_kernel","fused_unitary_ssm_forward"),("imf.kernels.triton_fused_poincare_discrete_camassa_holm","triton_poincare_discrete_camassa_holm")):
    m=types.ModuleType(n);setattr(m,a,None);sys.modules[n]=m
sys.path.insert(0,"/downloads/imf")
from imf.code_bpe_tokenizer import CodeBPETokenizer
t=open("/downloads/imf/data/frontier_corpus/frontier_technical_corpus.txt",encoding="utf-8",errors="ignore").read();n=len(t)
tk=[m.start() for m in re.finditer(r'^# Task: ',t,re.M)]
gs=[m.start() for m in re.finditer(r'^Problem: [^\n]*\nStep-by-step Deductive Solution:',t,re.M)]
R={"corpus_chars":n,"mbpp_sections":len(tk),"gsm8k_sections":len(gs),
"mbpp_first100_frac":[round(tk[0]/n,4),round(tk[99]/n,4)],"gsm8k_first100_frac":[round(gs[0]/n,4),round(gs[99]/n,4)],"split_frac":0.95}
tok=CodeBPETokenizer.load("/downloads/imf/checkpoints/hybrid_bpe_tokenizer_4k.json")
def sec(pos,end_pat):
    e=t.find(end_pat,pos);return t[pos:e]
mb=[]
for p in tk[:100]:
    s=sec(p,"\n\n# Verification Tests:");mb.append("# "+s[len("# Task: "):]+"\n")
gm=[]
for p in gs[:100]:
    s=sec(p,"\n\n");m=re.match(r'Problem: ([^\n]*)\nStep-by-step Deductive Solution:\n?(.*)',s,re.S)
    if m: gm.append(f"Question: {m.group(1)}\nThought: {m.group(2)}\n")
for name,L in (("mbpp",mb),("gsm8k",gm)):
    lens=[len(tok.encode(x)) for x in L]
    R[name+"_eval_texts"]=len(L);R[name+"_tokens_median"]=st.median(lens);R[name+"_frac_over_128_tokens"]=round(sum(l>128 for l in lens)/len(lens),3);R[name+"_frac_under_10"]=round(sum(l<10 for l in lens)/len(lens),3)
json.dump(R,open("/tmp/mat/exp124_mbpp_gsm_overlap.result.json","w"),indent=1);print(json.dumps(R,indent=1))
~~~~~~~~

## Vol4 exp124 mbpp gsm overlap result

~~~~~~~~text
{
 "corpus_chars": 41850571,
 "mbpp_sections": 974,
 "gsm8k_sections": 1319,
 "mbpp_first100_frac": [
  0.1599,
  0.161
 ],
 "gsm8k_first100_frac": [
  0.1754,
  0.1767
 ],
 "split_frac": 0.95,
 "mbpp_eval_texts": 100,
 "mbpp_tokens_median": 130.5,
 "mbpp_frac_over_128_tokens": 0.5,
 "mbpp_frac_under_10": 0.0,
 "gsm8k_eval_texts": 100,
 "gsm8k_tokens_median": 298.0,
 "gsm8k_frac_over_128_tokens": 1.0,
 "gsm8k_frac_under_10": 0.0
}
~~~~~~~~

## Vol4 exp125 eth cut

~~~~~~~~text
"""exp125: benchmark_eth_cut_deduction.py (d35ba31; unchanged at 03e899c0), run as written (seeds 0-2, 100 trials) with the repo's untrained BidirectionalCutReasoning; then matched controls using the same data generator and 0.40 threshold. CUDA stubs not needed (only eth_cut_reasoning imported)."""
import sys,types,json,importlib.util,torch,torch.nn as nn,torch.nn.functional as F
for n,a in (("imf.triton_unitary_ssm_kernel","fused_unitary_ssm_forward"),("imf.kernels.triton_fused_poincare_discrete_camassa_holm","triton_poincare_discrete_camassa_holm")):
    m=types.ModuleType(n);setattr(m,a,None);sys.modules[n]=m
sys.path.insert(0,"/downloads/imf");sys.path.insert(0,"/downloads/imf/benchmarks/legacy_benchmarks")
import benchmark_eth_cut_deduction as B
from imf.eth_cut_reasoning import BidirectionalCutReasoning
import io,contextlib
R={"as_written":{},"controls":{}}
for seed in (0,1,2):
    torch.manual_seed(seed);b=io.StringIO()
    with contextlib.redirect_stdout(b): res=B.DeductionChainBenchmark().run_benchmark(num_trials=100)
    R["as_written"][seed]={k:{"unidir":v["unidir"],"cut":v["cut"]} for k,v in res.items()}
# controls: same generator, 100 trials per k, seeds 0-2
d=64;cos=lambda a,b:F.cosine_similarity(a.squeeze(),b.squeeze(),dim=-1).item()
for seed in (0,1,2):
    torch.manual_seed(seed)
    step=nn.Linear(d,d,bias=False);nn.init.orthogonal_(step.weight);cut=BidirectionalCutReasoning(d_model=d,num_cuts=4)
    out={}
    for k in (4,8,12,16):
        c={"unidir_end":0,"unidir_mid_vs_true_mid":0,"cut_layer":0,"fwd_mid_only_no_cut_layer":0,"bwd_mid_only":0,"cut_layer_bwd_zeros":0}
        for _ in range(100):
            with torch.no_grad():
                p=F.normalize(torch.randn(1,1,d),dim=-1);cur=p;tr=[cur]
                for _ in range(k): cur=F.normalize(step(cur)+torch.randn_like(cur)*0.08,dim=-1);tr.append(cur)
                tgt=tr[-1];mid=k//2;tm=tr[mid]
                u=p
                for _ in range(k): u=F.normalize(step(u),dim=-1)
                c["unidir_end"]+=cos(u,tgt)>0.4
                f=p
                for _ in range(mid): f=F.normalize(step(f),dim=-1)
                c["unidir_mid_vs_true_mid"]+=cos(f,tm)>0.4
                bw=tgt
                for _ in range(k-mid): bw=F.normalize(torch.matmul(bw,step.weight),dim=-1)
                v,_=cut(f,bw);c["cut_layer"]+=cos(v,tm)>0.4
                c["fwd_mid_only_no_cut_layer"]+=cos(f,tm)>0.4
                c["bwd_mid_only"]+=cos(bw,tm)>0.4
                v0,_=cut(f,torch.zeros_like(bw));c["cut_layer_bwd_zeros"]+=cos(v0,tm)>0.4
        out[k]=c
    R["controls"][seed]=out
json.dump(R,open("/tmp/mat/exp125_eth_cut.result.json","w"),indent=1);
import statistics as st
for k in (4,8,12,16):
    print(k,"as_written unidir/cut",[ (R["as_written"][s][k]["unidir"],R["as_written"][s][k]["cut"]) for s in (0,1,2)])
    print("  ctrl",{n:[R["controls"][s][k][n] for s in (0,1,2)] for n in R["controls"][0][k]})
~~~~~~~~

## Vol4 exp125 eth cut result

~~~~~~~~text
{
 "as_written": {
  "0": {
   "4": {
    "unidir": 91.0,
    "cut": 100.0
   },
   "8": {
    "unidir": 9.0,
    "cut": 88.0
   },
   "12": {
    "unidir": 2.0,
    "cut": 28.000000000000004
   },
   "16": {
    "unidir": 0.0,
    "cut": 6.0
   }
  },
  "1": {
   "4": {
    "unidir": 93.0,
    "cut": 100.0
   },
   "8": {
    "unidir": 7.000000000000001,
    "cut": 89.0
   },
   "12": {
    "unidir": 0.0,
    "cut": 28.999999999999996
   },
   "16": {
    "unidir": 0.0,
    "cut": 8.0
   }
  },
  "2": {
   "4": {
    "unidir": 90.0,
    "cut": 100.0
   },
   "8": {
    "unidir": 12.0,
    "cut": 91.0
   },
   "12": {
    "unidir": 2.0,
    "cut": 34.0
   },
   "16": {
    "unidir": 0.0,
    "cut": 4.0
   }
  }
 },
 "controls": {
  "0": {
   "4": {
    "unidir_end": 91,
    "unidir_mid_vs_true_mid": 100,
    "cut_layer": 100,
    "fwd_mid_only_no_cut_layer": 100,
    "bwd_mid_only": 100,
    "cut_layer_bwd_zeros": 100
   },
   "8": {
    "unidir_end": 9,
    "unidir_mid_vs_true_mid": 89,
    "cut_layer": 88,
    "fwd_mid_only_no_cut_layer": 89,
    "bwd_mid_only": 88,
    "cut_layer_bwd_zeros": 87
   },
   "12": {
    "unidir_end": 2,
    "unidir_mid_vs_true_mid": 31,
    "cut_layer": 28,
    "fwd_mid_only_no_cut_layer": 31,
    "bwd_mid_only": 32,
    "cut_layer_bwd_zeros": 30
   },
   "16": {
    "unidir_end": 0,
    "unidir_mid_vs_true_mid": 5,
    "cut_layer": 6,
    "fwd_mid_only_no_cut_layer": 5,
    "bwd_mid_only": 9,
    "cut_layer_bwd_zeros": 6
   }
  },
  "1": {
   "4": {
    "unidir_end": 93,
    "unidir_mid_vs_true_mid": 100,
    "cut_layer": 100,
    "fwd_mid_only_no_cut_layer": 100,
    "bwd_mid_only": 100,
    "cut_layer_bwd_zeros": 100
   },
   "8": {
    "unidir_end": 7,
    "unidir_mid_vs_true_mid": 91,
    "cut_layer": 89,
    "fwd_mid_only_no_cut_layer": 91,
    "bwd_mid_only": 93,
    "cut_layer_bwd_zeros": 90
   },
   "12": {
    "unidir_end": 0,
    "unidir_mid_vs_true_mid": 31,
    "cut_layer": 29,
    "fwd_mid_only_no_cut_layer": 31,
    "bwd_mid_only": 28,
    "cut_layer_bwd_zeros": 29
   },
   "16": {
    "unidir_end": 0,
    "unidir_mid_vs_true_mid": 6,
    "cut_layer": 8,
    "fwd_mid_only_no_cut_layer": 6,
    "bwd_mid_only": 12,
    "cut_layer_bwd_zeros": 7
   }
  },
  "2": {
   "4": {
    "unidir_end": 90,
    "unidir_mid_vs_true_mid": 100,
    "cut_layer": 100,
    "fwd_mid_only_no_cut_layer": 100,
    "bwd_mid_only": 100,
    "cut_layer_bwd_zeros": 100
   },
   "8": {
    "unidir_end": 12,
    "unidir_mid_vs_true_mid": 93,
    "cut_layer": 91,
    "fwd_mid_only_no_cut_layer": 93,
    "bwd_mid_only": 87,
    "cut_layer_bwd_zeros": 89
   },
   "12": {
    "unidir_end": 2,
    "unidir_mid_vs_true_mid": 39,
    "cut_layer": 34,
    "fwd_mid_only_no_cut_layer": 39,
    "bwd_mid_only": 34,
    "cut_layer_bwd_zeros": 34
   },
   "16": {
    "unidir_end": 0,
    "unidir_mid_vs_true_mid": 4,
    "cut_layer": 4,
    "fwd_mid_only_no_cut_layer": 4,
    "bwd_mid_only": 14,
    "cut_layer_bwd_zeros": 5
   }
  }
 }
}
~~~~~~~~

## Vol4 exp126 flagship exec

~~~~~~~~text
"""exp126: benchmark_flagship_execution.py pieces without the checkpoint: (A) uniqueness of its 25-sample test sets (seed 777); (B) what its verifier accepts: Python (parse+compile only), math (structure only); (C) trivial no-model predictors fed through the script's own reconstruction rule (first 3 gold tokens + per-position predictions), using the clone's hybrid 4k tokenizer (the script's code_bpe_tokenizer.json is absent; substitute, so token boundaries differ). Rust/Lean rows not run: no rustc or lean here."""
import sys,types,json,random,torch
for n,a in (("imf.triton_unitary_ssm_kernel","fused_unitary_ssm_forward"),("imf.kernels.triton_fused_poincare_discrete_camassa_holm","triton_poincare_discrete_camassa_holm")):
    m=types.ModuleType(n);setattr(m,a,None);sys.modules[n]=m
sys.path.insert(0,"/downloads/imf")
from imf.synthetic_reasoning_corpus import MultiDomainCorpusSynthesizer
from imf.execution_verifier import MultiLanguageExecutionVerifier
from imf.code_bpe_tokenizer import CodeBPETokenizer
ver=MultiLanguageExecutionVerifier();R={}
S=MultiDomainCorpusSynthesizer(seed=777)
sets={"python":[S.generate_python_sample() for _ in range(25)],"rust":[S.generate_rust_sample() for _ in range(25)],"lean4":[S.generate_lean4_sample() for _ in range(25)],"math":[S.generate_math_cot_sample() for _ in range(25)]}
R["unique_texts_in_25"]={k:len(set(v)) for k,v in sets.items()}
# python templates count: sample many
S2=MultiDomainCorpusSynthesizer(seed=1);R["unique_python_templates_in_2000"]=len({S2.generate_python_sample() for _ in range(2000)})
R["gold_python_pass"]=sum(ver.verify_sample(x,"python")[0] for x in sets["python"])
R["math_gold_pass"]=sum(ver.verify_sample(x,"math")[0] for x in sets["math"])
R["math_trivial_string_passes"]=ver.verify_sample("<thought></thought>Answer: banana","math")[0]
R["math_wrong_answer_same_structure_passes"]=ver.verify_sample(sets["math"][0].rsplit("Answer:",1)[0]+"Answer: -1","math")[0]
tok=CodeBPETokenizer.load("/downloads/imf/checkpoints/hybrid_bpe_tokenizer_4k.json")
def recon(code,predfn):
    t=tok.encode(code)[:256]
    if len(t)<8: return None
    preds=predfn(t[:-1],t[1:]);return tok.decode(t[:3]+preds[2:])
random.seed(0)
P={"oracle_gold_next_token":lambda x,y:list(y),
   "copy_previous_token":lambda x,y:list(x),
   "random_token_each_position":lambda x,y:[random.randrange(4000) for _ in y],
   "gold_with_20pct_tokens_randomised":lambda x,y:[random.randrange(4000) if random.random()<0.2 else v for v in y]}
R["python_pass_of_trivial_predictors_out_of_25"]={}
for n,f in P.items():
    ok=0
    for c in sets["python"]:
        r=recon(c,f);ok+= bool(r is not None and ver.verify_sample(r,"python")[0])
    R["python_pass_of_trivial_predictors_out_of_25"][n]=ok
R["bench_imports_trainer_by_bare_name"]="from train_flagship_omnilm_mope import ... (file lives in scripts/training/)"
json.dump(R,open("/tmp/mat/exp126_flagship_exec.result.json","w"),indent=1);print(json.dumps(R,indent=1))
~~~~~~~~

## Vol4 exp126 flagship exec result

~~~~~~~~text
{
 "unique_texts_in_25": {
  "python": 3,
  "rust": 2,
  "lean4": 3,
  "math": 25
 },
 "unique_python_templates_in_2000": 3,
 "gold_python_pass": 25,
 "math_gold_pass": 25,
 "math_trivial_string_passes": true,
 "math_wrong_answer_same_structure_passes": true,
 "python_pass_of_trivial_predictors_out_of_25": {
  "oracle_gold_next_token": 25,
  "copy_previous_token": 25,
  "random_token_each_position": 0,
  "gold_with_20pct_tokens_randomised": 0
 },
 "bench_imports_trainer_by_bare_name": "from train_flagship_omnilm_mope import ... (file lives in scripts/training/)"
}
~~~~~~~~

## Vol4 exp127 tree spec

~~~~~~~~text
"""exp127: benchmark_1b_tree_speculative.py's two decoders on RANDOM-weight small CPU models (no checkpoints in clone). Questions: (a) tree decoder output vs raw greedy and vs guarded greedy; linear decoder vs both; (b) tree_depth parameter effect; (c) generated count vs max_new_tokens (benchmark divides by max_new_tokens). usage: n_prompts"""
import sys,types,json,time,torch
for n,a in (("imf.triton_unitary_ssm_kernel","fused_unitary_ssm_forward"),("imf.kernels.triton_fused_poincare_discrete_camassa_holm","triton_poincare_discrete_camassa_holm")):
    m=types.ModuleType(n);setattr(m,a,None);sys.modules[n]=m
sys.path.insert(0,"/downloads/imf");torch.set_num_threads(2)
from imf.joint_recon_predictor import IMFJointReconPredictorLM as LM
from imf.speculative_polytope_decoder import SpeculativePolytopeDecoder, guard_against_greedy_collapse
from imf.polytope_tree_speculative import PolytopeTreeSpeculativeDecoder
V=4096
def mk(seed,d,L,h,pd,ne):
    torch.manual_seed(seed);return LM(vocab_size=V,d_model=d,num_layers=L,num_heads=h,polytope_dim=pd,num_experts=ne,top_k=2,max_seq_len=128,alpha_recon=0.1).eval()
T=mk(11,64,2,4,3,4);import copy
Dind=mk(22,32,2,4,3,4);Dsame=copy.deepcopy(T)
def logits(m,ids):
    o=m(ids);return o[0] if isinstance(o,(tuple,list)) else o
@torch.no_grad()
def base(ids,n,guard):
    c=ids.clone()
    for _ in range(n):
        l=logits(T,c)[0,-1].clone()
        if guard:l=guard_against_greedy_collapse(l,c[0].tolist())
        c=torch.cat([c,l.argmax().view(1,1)],1)
    return c
N=int(sys.argv[1]);NEW=16;R={"n_prompts":N,"max_new_tokens":NEW}
for name,D in (("independent_random_drafter",Dind),("drafter_is_copy_of_target",Dsame)):
    lin=SpeculativePolytopeDecoder(T,D,gamma=4,temperature=0.0)
    t2=PolytopeTreeSpeculativeDecoder(T,D,tree_depth=2,branch_factor=2)
    t3=PolytopeTreeSpeculativeDecoder(T,D,tree_depth=3,branch_factor=2)
    r={k:0 for k in("tree_eq_raw","tree_eq_guarded","lin_eq_raw","lin_eq_guarded","tree_eq_lin","tree_depth2_eq_depth3_output","tree_depth2_eq_depth3_steps")}
    over=[];steps2=[];steps3=[];stepslin=[]
    with torch.no_grad():
        for s in range(N):
            torch.manual_seed(100+s);p=torch.randint(10,4000,(1,16))
            raw=base(p,NEW,False)[:,:16+NEW];gd=base(p,NEW,True)[:,:16+NEW]
            a,ma=t2.generate(p,max_new_tokens=NEW);b,mb=t3.generate(p,max_new_tokens=NEW);l,ml=lin.generate_speculative(p,max_new_tokens=NEW)
            over.append(a.shape[1]-16-NEW)
            at=a[:,:16+NEW];lt=l[:,:16+NEW]
            r["tree_eq_raw"]+=int((at==raw).all());r["tree_eq_guarded"]+=int((at==gd).all())
            r["lin_eq_raw"]+=int((lt==raw).all());r["lin_eq_guarded"]+=int((lt==gd).all())
            r["tree_eq_lin"]+=int((at==lt).all())
            r["tree_depth2_eq_depth3_output"]+=int(a.shape==b.shape and bool((a==b).all()));r["tree_depth2_eq_depth3_steps"]+=int(ma["steps"]==mb["steps"])
            steps2.append(ma["steps"]);steps3.append(mb["steps"]);stepslin.append(ml["speculative_steps"])
    r["tree_tokens_over_max_new_tokens_counts"]={str(k):over.count(k) for k in sorted(set(over))}
    r["mean_steps_tree_d2"]=sum(steps2)/N;r["mean_steps_tree_d3_arg"]=sum(steps3)/N;r["mean_steps_linear"]=sum(stepslin)/N
    R[name]=r;print(name,r,flush=True)
R["torch"]=torch.__version__
json.dump(R,open("/tmp/mat/exp127_tree_spec.result.json","w"),indent=1)
~~~~~~~~

## Vol4 exp127 tree spec result

~~~~~~~~text
{
 "n_prompts": 20,
 "max_new_tokens": 16,
 "independent_random_drafter": {
  "tree_eq_raw": 20,
  "tree_eq_guarded": 0,
  "lin_eq_raw": 0,
  "lin_eq_guarded": 20,
  "tree_eq_lin": 0,
  "tree_depth2_eq_depth3_output": 20,
  "tree_depth2_eq_depth3_steps": 20,
  "tree_tokens_over_max_new_tokens_counts": {
   "0": 8,
   "1": 12
  },
  "mean_steps_tree_d2": 11.8,
  "mean_steps_tree_d3_arg": 11.8,
  "mean_steps_linear": 16.0
 },
 "drafter_is_copy_of_target": {
  "tree_eq_raw": 20,
  "tree_eq_guarded": 0,
  "lin_eq_raw": 0,
  "lin_eq_guarded": 20,
  "tree_eq_lin": 0,
  "tree_depth2_eq_depth3_output": 20,
  "tree_depth2_eq_depth3_steps": 20,
  "tree_tokens_over_max_new_tokens_counts": {
   "0": 20
  },
  "mean_steps_tree_d2": 8.0,
  "mean_steps_tree_d3_arg": 8.0,
  "mean_steps_linear": 4.0
 },
 "torch": "2.14.1+cpu"
}
~~~~~~~~

## Vol4 exp128 multidomain eval

~~~~~~~~text
"""exp128: structure of benchmark_1b_multidomain_eval.py's 12 test strings under the repo's own hybrid 4k tokenizer (present in the clone): token counts, share of scored tokens that are the continuation, unk rate, 4-gram presence of each sample in the frontier corpus file, and the scale of the script's PPL with a RANDOM-weight small model (a lower-bound control, not the 1.14B). No checkpoint exists."""
import sys,types,json,math,re,torch
for n,a in (("imf.triton_unitary_ssm_kernel","fused_unitary_ssm_forward"),("imf.kernels.triton_fused_poincare_discrete_camassa_holm","triton_poincare_discrete_camassa_holm")):
    m=types.ModuleType(n);setattr(m,a,None);sys.modules[n]=m
sys.path.insert(0,"/downloads/imf");torch.set_num_threads(2)
from imf.code_bpe_tokenizer import CodeBPETokenizer
from imf.joint_recon_predictor import IMFJointReconPredictorLM as LM
tok=CodeBPETokenizer.load("/downloads/imf/checkpoints/hybrid_bpe_tokenizer_4k.json")
D={"Python Code Reasoning":[("def binary_search(arr, target):","low, high = 0, len(arr) - 1"),("def is_prime(n):","if n <= 1: return False"),("class LRUCache:","def __init__(self, capacity):")],
"Mathematical Logic":[("Calculate: 15 * 12 + 45 =","225"),("Solve for x: 3x - 9 = 21, x =","10"),("What is the prime factorization of 60?","2^2 * 3 * 5")],
"Formal Proof & Logic":[("theorem add_comm (n m : Nat) : n + m = m + n :=","by omega"),("modus_ponens: P implies Q, and P is true, therefore","Q is true"),("Hypothetical syllogism: A -> B, B -> C implies","A -> C")],
"General Science & Fluency":[("The mitochondria is often referred to as the","powerhouse of the cell"),("Newton's second law of motion states that force equals","mass times acceleration"),("The speed of light in vacuum is approximately","300,000 kilometers per second")]}
corpus=open("/downloads/imf/data/frontier_corpus/frontier_technical_corpus.txt",errors="ignore").read()
unk=tok.vocab.get("<unk>")
R={"vocab":len(tok.vocab),"corpus_chars":len(corpus),"domains":{}}
V=len(tok.vocab)
torch.manual_seed(0);M=LM(vocab_size=V,d_model=64,num_layers=2,num_heads=4,polytope_dim=3,num_experts=4,top_k=2,max_seq_len=128,alpha_recon=0.1).eval()
for dom,S in D.items():
    nt=nc=nu=0;rows=[];tl=0.0;tn=0
    for p,c in S:
        ids=tok.encode(f"{p} {c}");ip=tok.encode(p);n=len(ids)-1
        scored_cont=len(ids)-len(ip)  # continuation tokens among scored targets (approx: ids minus prompt ids)
        u=sum(1 for i in ids if i==unk);nt+=n;nc+=scored_cont;nu+=u
        x=torch.tensor([ids[:-1]]);y=torch.tensor([ids[1:]])
        with torch.no_grad():
            o=M(x,targets=y);l=o[2]["loss_pred"].item()
        tl+=l*y.numel();tn+=y.numel()
        rows.append({"prompt_in_corpus":p in corpus,"prompt_plus_cont_in_corpus":f"{p}\n" in corpus and c in corpus,"cont_str_in_corpus":c in corpus,"n_ids":len(ids)})
    R["domains"][dom]={"scored_tokens":nt,"continuation_tokens":nc,"continuation_share":round(nc/nt,3),"unk_tokens":nu,"samples":rows,"random_toy_ppl":round(math.exp(min(tl/tn,20)),1)}
    print(dom,R["domains"][dom]["scored_tokens"],R["domains"][dom]["continuation_share"],nu,R["domains"][dom]["random_toy_ppl"],[ (r['prompt_in_corpus'],r['cont_str_in_corpus']) for r in rows])
R["total_scored_tokens"]=sum(d["scored_tokens"] for d in R["domains"].values())
R["uniform_ppl_equals_vocab"]=V
# mean-of-ppl vs ppl-of-mean-loss illustration with the script's formula on two hypothetical domain losses
R["mean_of_ppl_vs_exp_mean_loss_example"]={"losses":[0.1,3.0],"mean_ppl":round((math.exp(.1)+math.exp(3.0))/2,2),"exp_mean_loss":round(math.exp((.1+3.0)/2),2)}
json.dump(R,open("/tmp/mat/exp128_multidomain_eval.result.json","w"),indent=1)
~~~~~~~~

## Vol4 exp128 multidomain eval result

~~~~~~~~text
{
 "vocab": 4096,
 "corpus_chars": 41850571,
 "domains": {
  "Python Code Reasoning": {
   "scored_tokens": 91,
   "continuation_tokens": 57,
   "continuation_share": 0.626,
   "unk_tokens": 0,
   "samples": [
    {
     "prompt_in_corpus": true,
     "prompt_plus_cont_in_corpus": true,
     "cont_str_in_corpus": true,
     "n_ids": 39
    },
    {
     "prompt_in_corpus": true,
     "prompt_plus_cont_in_corpus": false,
     "cont_str_in_corpus": false,
     "n_ids": 27
    },
    {
     "prompt_in_corpus": true,
     "prompt_plus_cont_in_corpus": true,
     "cont_str_in_corpus": true,
     "n_ids": 28
    }
   ],
   "random_toy_ppl": 4070.0
  },
  "Mathematical Logic": {
   "scored_tokens": 81,
   "continuation_tokens": 19,
   "continuation_share": 0.235,
   "unk_tokens": 0,
   "samples": [
    {
     "prompt_in_corpus": false,
     "prompt_plus_cont_in_corpus": false,
     "cont_str_in_corpus": true,
     "n_ids": 24
    },
    {
     "prompt_in_corpus": false,
     "prompt_plus_cont_in_corpus": false,
     "cont_str_in_corpus": true,
     "n_ids": 28
    },
    {
     "prompt_in_corpus": false,
     "prompt_plus_cont_in_corpus": false,
     "cont_str_in_corpus": false,
     "n_ids": 32
    }
   ],
   "random_toy_ppl": 4197.0
  },
  "Formal Proof & Logic": {
   "scored_tokens": 114,
   "continuation_tokens": 18,
   "continuation_share": 0.158,
   "unk_tokens": 0,
   "samples": [
    {
     "prompt_in_corpus": false,
     "prompt_plus_cont_in_corpus": false,
     "cont_str_in_corpus": true,
     "n_ids": 43
    },
    {
     "prompt_in_corpus": false,
     "prompt_plus_cont_in_corpus": false,
     "cont_str_in_corpus": false,
     "n_ids": 34
    },
    {
     "prompt_in_corpus": false,
     "prompt_plus_cont_in_corpus": false,
     "cont_str_in_corpus": false,
     "n_ids": 40
    }
   ],
   "random_toy_ppl": 4158.5
  },
  "General Science & Fluency": {
   "scored_tokens": 105,
   "continuation_tokens": 37,
   "continuation_share": 0.352,
   "unk_tokens": 0,
   "samples": [
    {
     "prompt_in_corpus": false,
     "prompt_plus_cont_in_corpus": false,
     "cont_str_in_corpus": false,
     "n_ids": 32
    },
    {
     "prompt_in_corpus": false,
     "prompt_plus_cont_in_corpus": false,
     "cont_str_in_corpus": false,
     "n_ids": 37
    },
    {
     "prompt_in_corpus": false,
     "prompt_plus_cont_in_corpus": false,
     "cont_str_in_corpus": false,
     "n_ids": 39
    }
   ],
   "random_toy_ppl": 4107.2
  }
 },
 "total_scored_tokens": 391,
 "uniform_ppl_equals_vocab": 4096,
 "mean_of_ppl_vs_exp_mean_loss_example": {
  "losses": [
   0.1,
   3.0
  ],
  "mean_ppl": 10.6,
  "exp_mean_loss": 4.71
 }
}
~~~~~~~~

## Vol4 exp129 rsi lean

~~~~~~~~text
"""exp129: benchmark_eth_lean_recursive_improver.py / imf/eth_lean_recursive_improver.py with NO Lean installed. Part A: candidate counts per generation. Part B: the benchmark as written with no `lean` on PATH. Part C: control with a stand-in `lean` that only exits 0 (what does the 100% measure?). Part D: verify_axioms' parser fed canned Lean output through a stand-in binary. Lean itself was never run; no proof was checked."""
import sys,types,json,os,stat,tempfile,subprocess,io,contextlib
for n,a in (("imf.triton_unitary_ssm_kernel","fused_unitary_ssm_forward"),("imf.kernels.triton_fused_poincare_discrete_camassa_holm","triton_poincare_discrete_camassa_holm")):
    m=types.ModuleType(n);setattr(m,a,None);sys.modules[n]=m
sys.path.insert(0,"/downloads/imf")
from imf.eth_lean_recursive_improver import ETHLeanRecursiveImprover as E
R={}
e=E()
R["A_candidates_per_generation"]={str(g):len(e.generate_candidate_theorems(g)) for g in range(1,13)}
R["A_names_gen11_gen12"]=[c["name"] for g in (11,12) for c in e.generate_candidate_theorems(g)]
R["A_total_gens_1_to_3"]=sum(len(e.generate_candidate_theorems(g)) for g in (1,2,3))
def stand_in(body):
    d=tempfile.mkdtemp();p=os.path.join(d,"fakelean");open(p,"w").write("#!/bin/sh\n"+body+"\n");os.chmod(p,0o755);return p
def run(lean_bin,gens=3):
    imp=E(lean_bin=lean_bin);buf=io.StringIO()
    with contextlib.redirect_stdout(buf):res=imp.run_rsi_cycle(max_generations=gens)
    return {"proposed":res["total_proposed"],"verified":res["total_verified"],"rate":res["verification_rate"]}
R["B_no_lean_binary"]=run("/nonexistent/lean")
R["C_standin_exit0_no_output"]=run(stand_in("exit 0"))
R["C_standin_exit0_note"]="stand-in prints nothing and checks nothing; every candidate is reported verified"
ok_ax=stand_in("echo \"'t' depends on axioms: [propext, Quot.sound]\"")
bad_dot=stand_in("echo \"'t' depends on axioms: [My.badAxiom]\"")
bad_nodot=stand_in("echo \"'t' depends on axioms: [badAxiom]\"")
bad_sorry=stand_in("echo \"'t' depends on axioms: [sorryAx]\"")
ns_name=stand_in("echo \"'Foo.t' depends on axioms: [propext]\"")
noaxiom=stand_in("echo \"'t' does not depend on any axioms\"")
R["D_verify_axioms"]={k:E(lean_bin=b).verify_axioms("t","theorem t : True := trivial")[0] for k,b in (("standard_axioms",ok_ax),("dotted_nonstandard_axiom",bad_dot),("undotted_nonstandard_axiom",bad_nodot),("sorryAx_listed",bad_sorry),("namespaced_theorem_name_with_only_standard_axiom",ns_name),("no_axioms_message",noaxiom))}
# static filter: legitimate Lean text containing the forbidden substrings
R["E_static_filter"]={s:E(lean_bin=stand_in("exit 0")).verify_lean_snippet(s)[0] for s in ("theorem t : True := trivial","-- we do not use sorry here\ntheorem t : True := trivial","theorem t_unsafe_free : True := trivial","theorem admitted_not : True := trivial","theorem t : True := trivial -- note: admit nothing")}
R["E_static_filter_does_not_match"]={"axiom_keyword":E(lean_bin=stand_in("exit 0")).verify_lean_snippet("axiom evil : False\ntheorem t : False := evil")[0]}
json.dump(R,open("/tmp/mat/exp129_rsi_lean.result.json","w"),indent=1);print(json.dumps(R,indent=1))
~~~~~~~~

## Vol4 exp129 rsi lean result

~~~~~~~~text
{
 "A_candidates_per_generation": {
  "1": 2,
  "2": 2,
  "3": 2,
  "4": 2,
  "5": 2,
  "6": 2,
  "7": 2,
  "8": 1,
  "9": 1,
  "10": 4,
  "11": 2,
  "12": 2
 },
 "A_names_gen11_gen12": [
  "hypersimplex_12d_cut_factorization",
  "knowledge_growth_monoid_gen_11",
  "hypersimplex_13d_cut_factorization",
  "knowledge_growth_monoid_gen_12"
 ],
 "A_total_gens_1_to_3": 6,
 "B_no_lean_binary": {
  "proposed": 6,
  "verified": 0,
  "rate": 0.0
 },
 "C_standin_exit0_no_output": {
  "proposed": 6,
  "verified": 6,
  "rate": 1.0
 },
 "C_standin_exit0_note": "stand-in prints nothing and checks nothing; every candidate is reported verified",
 "D_verify_axioms": {
  "standard_axioms": true,
  "dotted_nonstandard_axiom": false,
  "undotted_nonstandard_axiom": true,
  "sorryAx_listed": true,
  "namespaced_theorem_name_with_only_standard_axiom": false,
  "no_axioms_message": true
 },
 "E_static_filter": {
  "theorem t : True := trivial": true,
  "-- we do not use sorry here\ntheorem t : True := trivial": false,
  "theorem t_unsafe_free : True := trivial": false,
  "theorem admitted_not : True := trivial": false,
  "theorem t : True := trivial -- note: admit nothing": false
 },
 "E_static_filter_does_not_match": {
  "axiom_keyword": true
 }
}
~~~~~~~~

## Vol4 exp130 scale params

~~~~~~~~text
"""exp130: benchmark_1b_scale.py with no GPU. Parts: (A) parameter count of the script's config built on the meta device (no weights allocated), with its 'comment' layer count 15 and the code's 16; breakdown by name group. (B) fp32 vs bf16 static weight bytes by arithmetic from the count. (C) what the script's first CUDA call does on a CPU-only torch. (D) Kronecker optimizer state bytes for this model, by applying the optimizer's own allocation rule (step lines 61-79) to the meta shapes, with betas=(0.0,0.999) as in the script. (E) the script's hard-coded margin constant. No GPU run; no memory or speed is measured."""
import sys,types,json,collections,torch
for n,a in (("imf.triton_unitary_ssm_kernel","fused_unitary_ssm_forward"),("imf.kernels.triton_fused_poincare_discrete_camassa_holm","triton_poincare_discrete_camassa_holm")):
    m=types.ModuleType(n);setattr(m,a,None);sys.modules[n]=m
sys.path.insert(0,"/downloads/imf")
from imf.joint_recon_predictor import IMFJointReconPredictorLM as LM
R={}
def build(L):
    with torch.device("meta"):
        return LM(vocab_size=4096,d_model=576,num_layers=L,num_heads=8,polytope_dim=8,num_experts=16,top_k=2,max_seq_len=128,alpha_recon=0.2)
for L in (16,15):
    m=build(L);n=sum(p.numel() for p in m.parameters())
    grp=collections.Counter()
    for k,p in m.named_parameters():
        g=k.split(".")[0] if not k.startswith("layers.") else "layers."+".".join(k.split(".")[2:3])
        grp[g]+=p.numel()
    R[f"A_layers_{L}"]={"params":n,"billions":round(n/1e9,4),"top_groups":dict(grp.most_common(6)),"n_param_tensors":len(list(m.parameters()))}
    if L==16:
        M16=m
        n=R["A_layers_16"]["params"]
        R["B_static_bytes"]={"fp32_GiB":round(n*4/2**30,3),"bf16_GiB":round(n*2/2**30,3),"model_param_dtypes":sorted({str(p.dtype) for p in m.parameters()})}
        # D
        st=0;fact=0;unf=0
        for p in m.parameters():
            if p.ndim>=2:
                d1=p.size(0);d2=p.numel()//d1;st+=(d1+d2)*4;fact+=1
            else:
                st+=p.numel()*4;unf+=1
        R["D_kronecker_state"]={"bytes":st,"MiB":round(st/2**20,2),"factorized_tensors":fact,"unfactorized_tensors":unf,"fraction_of_fp32_param_bytes":round(st/(n*4),5),"beta1_zero_no_momentum_buffer":True}
try:
    torch.cuda.reset_peak_memory_stats();R["C_cuda_call_on_cpu_only_torch"]="no error"
except Exception as e:
    R["C_cuda_call_on_cpu_only_torch"]=type(e).__name__+": "+str(e)[:120]
R["E_hardcoded_margin_constant_MB"]=16311
R["E_script_counts_peak_before_optimizer_step"]=True
R["torch"]=torch.__version__
json.dump(R,open("/tmp/mat/exp130_scale_params.result.json","w"),indent=1);print(json.dumps(R,indent=1))
~~~~~~~~

## Vol4 exp130 scale params result

~~~~~~~~text
{
 "A_layers_16": {
  "params": 1139005584,
  "billions": 1.139,
  "top_groups": {
   "moe_layers": 1029980176,
   "layers.ssm": 21897344,
   "layers.gate_proj": 15952896,
   "layers.branch_fusion": 15925248,
   "layers.ffn_w1": 14155776,
   "layers.ffn_w2": 14155776
  },
  "n_param_tensors": 1275
 },
 "B_static_bytes": {
  "fp32_GiB": 4.243,
  "bf16_GiB": 2.122,
  "model_param_dtypes": [
   "torch.float32"
  ]
 },
 "D_kronecker_state": {
  "bytes": 11362116,
  "MiB": 10.84,
  "factorized_tensors": 1093,
  "unfactorized_tensors": 182,
  "fraction_of_fp32_param_bytes": 0.00249,
  "beta1_zero_no_momentum_buffer": true
 },
 "A_layers_15": {
  "params": 1068200451,
  "billions": 1.0682,
  "top_groups": {
   "moe_layers": 965606415,
   "layers.ssm": 20528760,
   "layers.gate_proj": 14955840,
   "layers.branch_fusion": 14929920,
   "layers.ffn_w1": 13271040,
   "layers.ffn_w2": 13271040
  },
  "n_param_tensors": 1196
 },
 "C_cuda_call_on_cpu_only_torch": "AttributeError: module 'torch._C' has no attribute '_cuda_resetPeakMemoryStats'",
 "E_hardcoded_margin_constant_MB": 16311,
 "E_script_counts_peak_before_optimizer_step": true,
 "torch": "2.14.1+cpu"
}
~~~~~~~~

## Vol4 exp133 nextgen

~~~~~~~~text
"""exp133: train_nextgen_polytope_lm.py's model and harness (commit 22fd4f2f, files copied read-only from git) on CPU. NOT the author's run: corpus is the first ~370k tokens of the committed frontier corpus text with the hybrid 4k tokenizer (the author's sft_1b_tokens.pt is absent), CPU, no CUDA .so, steps and seeds below. Parts: A) init CE both modes; B) does q-only Cayley after RoPE keep relative-position scores; C) fp32 matched training runs with and without an embedding-scale control. usage: part steps"""
import sys,types,json,math,time,importlib.util,torch
sys.path.insert(0,"/tmp/ng")
for n,a in (("imf.triton_unitary_ssm_kernel","fused_unitary_ssm_forward"),("imf.kernels.triton_fused_poincare_discrete_camassa_holm","triton_poincare_discrete_camassa_holm")):
    pass
# load the two files without importing the repo package (its __init__ needs triton)
pkg=types.ModuleType("imf");pkg.__path__=["/tmp/ng/imf"];sys.modules["imf"]=pkg
from imf.nextgen_blackwell_ops import *
from imf.nextgen_polytope_lm import IMFNextGenPolytopeLM
torch.set_num_threads(2)
part=sys.argv[1];R={}
V=4096
if part=="A":
    for ng in (False,True):
        for seed in (42,0,1):
            torch.manual_seed(seed);m=IMFNextGenPolytopeLM(vocab_size=V,d_model=256,num_layers=4,num_heads=8,num_experts=8,top_k=2,max_seq_len=128,use_nextgen_geometry=ng,jepa_weight=0.1 if ng else 0.0).eval()
            torch.manual_seed(7);x=torch.randint(0,V,(8,128));y=torch.randint(0,V,(8,128))
            with torch.no_grad():
                lg,mt=m(x,targets=y)
            R[f"nextgen={ng}_seed{seed}"]={"init_ce_random_targets":round(mt["ce_loss"].item(),2),"logit_std":round(lg.std().item(),2),"logit_absmax":round(lg.abs().max().item(),1),"ln_vocab":round(math.log(V),3),"embed_std":round(m.tok_embed.weight.std().item(),3)}
    # B: relative-position property
    torch.manual_seed(0);D=32;T=64
    qv=torch.randn(D);kv=torch.randn(D)
    def scores(cay):
        q=qv.expand(1,1,T,D).clone();k=kv.expand(1,1,T,D).clone()
        q=blackwell_rope(q);k=blackwell_rope(k)
        if cay is not None:
            qf=cay(q.transpose(1,2).reshape(1,T,D));q=qf.view(1,T,1,D).transpose(1,2)
        return (q[0,0]@k[0,0].T)
    def rel_dev(S,off=5):
        vals=torch.stack([S[i,i-off] for i in range(off,T)]);return float(vals.std()/(vals.abs().mean()+1e-9))
    R["B_rel_pos_dev_rope_only"]=rel_dev(scores(None))
    for std in (0.0,0.05,0.3,1.0):
        torch.manual_seed(1);c=CayleyStiefelOrthogonal8x8(D,init_std=std) if std>0 else CayleyStiefelOrthogonal8x8(D,init_std=1e-12)
        R[f"B_rel_pos_dev_cayley_init_std_{std}"]=rel_dev(scores(c))
    json.dump(R,open("/tmp/mat/exp133A.json","w"),indent=1);print(json.dumps(R,indent=1))
else:
    steps=int(sys.argv[2]);embstd=float(sys.argv[3]);ng=sys.argv[4]=="1"
    spec=importlib.util.spec_from_file_location("cbt","/downloads/imf/imf/code_bpe_tokenizer.py");cb=importlib.util.module_from_spec(spec);spec.loader.exec_module(cb)
    tok=cb.CodeBPETokenizer.load("/downloads/imf/checkpoints/hybrid_bpe_tokenizer_4k.json")
    import os
    cache="/tmp/ng/toks.pt"
    if os.path.exists(cache): toks=torch.load(cache)
    else:
        txt=open("/downloads/imf/data/frontier_corpus/frontier_technical_corpus.txt",encoding="utf-8",errors="ignore").read(); step=len(txt)//12
        toks=torch.tensor(sum([tok.encode(txt[i*step:i*step+50000]) for i in range(12)],[]),dtype=torch.long);torch.save(toks,cache)
    sp=int(len(toks)*0.9);tr,va=toks[:sp],toks[sp:]
    def gb(d,B=8,S=128):
        ix=torch.randint(0,len(d)-S-1,(B,));return torch.stack([d[i:i+S] for i in ix]),torch.stack([d[i+1:i+S+1] for i in ix])
    torch.manual_seed(42)
    m=IMFNextGenPolytopeLM(vocab_size=V,d_model=256,num_layers=4,num_heads=8,num_experts=8,top_k=2,max_seq_len=128,use_nextgen_geometry=ng,jepa_weight=0.1 if ng else 0.0)
    if embstd!=1.0:
        with torch.no_grad(): m.tok_embed.weight.normal_(0,embstd)
    opt=m.make_optimizer(lr_muon=0.008,lr_adamw=4e-4)
    def ev():
        m.eval();c=[]
        with torch.no_grad():
            torch.manual_seed(1234)
            for _ in range(10):
                x,y=gb(va);_,mt=m(x,targets=y);c.append(mt["ce_loss"].item())
        m.train();return sum(c)/len(c)
    curve={"0":ev()};t0=time.perf_counter()
    for s in range(1,steps+1):
        if s<max(1,steps//10): mult=s/max(1,steps//10)
        elif s>int(steps*0.8): mult=0.1+0.9*max(0.0,(steps-s)/max(1,steps-int(steps*0.8)))
        else: mult=1.0
        for pg in opt.param_groups:
            if pg.get("kind")=="muon": pg["lr_muon"]=0.008*mult
            else:
                pg["lr_adamw"]=4e-4*mult
                if "lr" in pg: pg["lr"]=4e-4*mult
        torch.manual_seed(5000+s);x,y=gb(tr)
        opt.zero_grad(set_to_none=True);_,mt=m(x,targets=y);mt["total_loss"].backward();torch.nn.utils.clip_grad_norm_(m.parameters(),1.0);opt.step()
        if ng:m.update_router_biases(gamma=0.05)
        if s%max(1,steps//5)==0: curve[str(s)]=ev()
    R={"nextgen":ng,"embed_init_std":embstd,"steps":steps,"val_ce_curve":{k:round(v,3) for k,v in curve.items()},"elapsed_s":round(time.perf_counter()-t0,1),"corpus_tokens":len(toks),"val_tokens":len(va)}
    open(f"/tmp/mat/exp133_C_ng{int(ng)}_e{embstd}.json","w").write(json.dumps(R));print(json.dumps(R))
~~~~~~~~

## Vol4 exp133 nextgen result

~~~~~~~~text
{
 "A": {
  "nextgen=False_seed42": {
   "init_ce_random_targets": 249.69,
   "logit_std": 16.49,
   "logit_absmax": 288.9,
   "ln_vocab": 8.318,
   "embed_std": 1.0
  },
  "nextgen=False_seed0": {
   "init_ce_random_targets": 250.14,
   "logit_std": 16.46,
   "logit_absmax": 292.4,
   "ln_vocab": 8.318,
   "embed_std": 1.0
  },
  "nextgen=False_seed1": {
   "init_ce_random_targets": 250.92,
   "logit_std": 16.48,
   "logit_absmax": 296.9,
   "ln_vocab": 8.318,
   "embed_std": 1.0
  },
  "nextgen=True_seed42": {
   "init_ce_random_targets": 249.95,
   "logit_std": 16.48,
   "logit_absmax": 288.9,
   "ln_vocab": 8.318,
   "embed_std": 1.0
  },
  "nextgen=True_seed0": {
   "init_ce_random_targets": 250.35,
   "logit_std": 16.46,
   "logit_absmax": 291.8,
   "ln_vocab": 8.318,
   "embed_std": 1.0
  },
  "nextgen=True_seed1": {
   "init_ce_random_targets": 250.96,
   "logit_std": 16.48,
   "logit_absmax": 297.3,
   "ln_vocab": 8.318,
   "embed_std": 1.0
  },
  "B_rel_pos_dev_rope_only": 5.703779493160255e-07,
  "B_rel_pos_dev_cayley_init_std_0.0": 5.703779493160255e-07,
  "B_rel_pos_dev_cayley_init_std_0.05": 0.29493534564971924,
  "B_rel_pos_dev_cayley_init_std_0.3": 1.1401227712631226,
  "B_rel_pos_dev_cayley_init_std_1.0": 1.2197012901306152
 },
 "C_ng0_e0.02": {
  "nextgen": false,
  "embed_init_std": 0.02,
  "steps": 100,
  "val_ce_curve": {
   "0": 8.302,
   "20": 6.206,
   "40": 5.168,
   "60": 5.018,
   "80": 4.981,
   "100": 4.948
  },
  "elapsed_s": 25.8,
  "corpus_tokens": 379727,
  "val_tokens": 37973
 },
 "C_ng0_e1.0": {
  "nextgen": false,
  "embed_init_std": 1.0,
  "steps": 100,
  "val_ce_curve": {
   "0": 238.119,
   "20": 34.095,
   "40": 18.426,
   "60": 14.418,
   "80": 12.384,
   "100": 11.672
  },
  "elapsed_s": 30.9,
  "corpus_tokens": 379727,
  "val_tokens": 37973
 },
 "C_ng1_e0.02": {
  "nextgen": true,
  "embed_init_std": 0.02,
  "steps": 100,
  "val_ce_curve": {
   "0": 8.308,
   "20": 6.345,
   "40": 5.139,
   "60": 4.891,
   "80": 4.732,
   "100": 4.642
  },
  "elapsed_s": 67.9,
  "corpus_tokens": 379727,
  "val_tokens": 37973
 },
 "C_ng1_e1.0": {
  "nextgen": true,
  "embed_init_std": 1.0,
  "steps": 100,
  "val_ce_curve": {
   "0": 238.384,
   "20": 164.355,
   "40": 48.179,
   "60": 24.05,
   "80": 16.274,
   "100": 14.127
  },
  "elapsed_s": 79.3,
  "corpus_tokens": 379727,
  "val_tokens": 37973
 }
}
~~~~~~~~

## Vol4 exp134 clutch

~~~~~~~~text
"""exp134: generic float64 numerics of the equations Paper 741 Sec 5.1 and Paper 76 Sec 2.2 write down (origin/main 22fd4f2f). Not repo code. Not a model of any audio or WEFT run."""
import numpy as np, json
rng=np.random.default_rng(0);R={}
D=8
def skew(): A=rng.standard_normal((D,D));return (A-A.T)/2
# 1) Paper 76 s2.2: T = x x^T. antisymmetric part
x=rng.standard_normal(D);T=np.outer(x,x);A=0.5*(T-T.T)
R["p76_antisym_part_of_outer_product_max_abs"]=float(abs(A).max())
# also for T=x y^T (two different vectors) it is nonzero
y=rng.standard_normal(D);R["antisym_part_of_x_y_outer_max_abs"]=float(abs(0.5*(np.outer(x,y)-np.outer(y,x))).max())
# 2) Paper 741 s5.1 coupled ODE, RK4. energy and difference mode
Om=skew()
def run(kfix,Gam=1.0,T_end=10.0,dt=1e-3,adaptive=False,Omega2=None):
    O1=Om;O2=-Om if Omega2 is None else Omega2
    h1=rng.standard_normal(D);h2=rng.standard_normal(D);h1/=np.linalg.norm(h1);h2/=np.linalg.norm(h2)
    h10,h20=h1.copy(),h2.copy()
    def f(h1,h2):
        k=kfix if kfix is not None else 1/(1+np.exp(-(h1@h2-0.0)/0.5))
        d=h1-h2
        return O1@h1-k*Gam*d, O2@h2+k*Gam*d
    n=int(T_end/dt)
    for _ in range(n):
        a1,a2=f(h1,h2);b1,b2=f(h1+dt/2*a1,h2+dt/2*a2);c1,c2=f(h1+dt/2*b1,h2+dt/2*b2);d1,d2=f(h1+dt*c1,h2+dt*c2)
        h1=h1+dt/6*(a1+2*b1+2*c1+d1);h2=h2+dt/6*(a2+2*b2+2*c2+d2)
    return {"k":kfix,"norm1_final":float(np.linalg.norm(h1)),"norm2_final":float(np.linalg.norm(h2)),"total_energy_ratio":float((h1@h1+h2@h2)/(h10@h10+h20@h20)),"diff_norm_start":float(np.linalg.norm(h10-h20)),"diff_norm_end":float(np.linalg.norm(h1-h2))}
R["coupled_ode_T10_Gamma1"]=[run(k) for k in (0.0,0.1,0.5,1.0)]+[run(None)]
# 3) injectivity: do two different initial pairs stay distinguishable? contraction of the pair separation under locked clutch
def sep(kfix):
    # linear system -> state transition matrix; singular values of map (h1,h2)_0 -> (h1,h2)_T
    import scipy.linalg as sl
    O1=Om;O2=-Om;k=kfix;G=1.0
    M=np.block([[O1-k*G*np.eye(D),k*G*np.eye(D)],[k*G*np.eye(D),O2-k*G*np.eye(D)]])
    P=sl.expm(M*10.0);s=np.linalg.svd(P,compute_uv=False);return {"k":k,"sv_max":float(s[0]),"sv_min":float(s[-1]),"cond":float(s[0]/s[-1]),"n_sv_below_1e-3":int((s<1e-3).sum()),"n_sv_total":len(s)}
try:
    R["linear_state_map_T10"]=[sep(k) for k in (0.0,0.1,0.5,1.0)]
except Exception as e: R["linear_state_map_T10"]=str(e)
# 4) RTL crossbar line 34: bitwise XOR of two float32 words
a=np.float32(rng.standard_normal(4));b=np.float32(rng.standard_normal(4))
xo=(a.view(np.uint32)^b.view(np.uint32)).view(np.float32)
R["rtl_xor_demo"]={"a":a.tolist(),"b":b.tolist(),"xor_as_float":[float(v) if np.isfinite(v) else str(v) for v in xo],"sym_part_(a+b)/2":((a+b)/2).tolist(),"a_recovered_with_b":((a.view(np.uint32)^b.view(np.uint32))^b.view(np.uint32)).view(np.float32).tolist(),"xor_equal_with_a_and_b_swapped":bool(((a.view(np.uint32)^b.view(np.uint32))==(b.view(np.uint32)^a.view(np.uint32))).all())}
# 5) benchmark file: v1+v2 identically zero by construction
t=np.linspace(0,1,100);om=1.25;R["bench_v_net_max_abs"]=float(abs(om*np.sin(om*t)+(-om*np.sin(om*t))).max())
json.dump(R,open("/tmp/mat/exp134_clutch.result.json","w"),indent=1);print(json.dumps(R,indent=1))


# ---- part b (exp134b): finite-time linear state map, counter vs co-rotating ----
# import numpy as np,scipy.linalg as sl,json
# rng=np.random.default_rng(0);D=8;A=rng.standard_normal((D,D));Om=(A-A.T)/2;G=1.0;out=[]
# for name,O2 in (("counter(-Om)",-Om),("co-rotating(+Om, paper's 'locked' regime)",Om)):
#   for k in (0.1,0.5,1.0):
#     M=np.block([[Om-k*G*np.eye(D),k*G*np.eye(D)],[k*G*np.eye(D),O2-k*G*np.eye(D)]])
#     s=np.linalg.svd(sl.expm(M*10.0),compute_uv=False)
#     out.append({"case":name,"k":k,"sv_max":float(s[0]),"sv_min":float(s[-1]),"n_sv_below_1e-3":int((s<1e-3).sum()),"of":16})
# print(json.dumps(out,indent=1));json.dump(out,open("/tmp/mat/exp134b.result.json","w"),indent=1)
~~~~~~~~

## Vol4 exp134 clutch result

~~~~~~~~text
{
 "clutch": {
  "p76_antisym_part_of_outer_product_max_abs": 0.0,
  "antisym_part_of_x_y_outer_max_abs": 1.8496182855938066,
  "coupled_ode_T10_Gamma1": [
   {
    "k": 0.0,
    "norm1_final": 0.9999999999999837,
    "norm2_final": 0.9999999999999789,
    "total_energy_ratio": 0.9999999999999626,
    "diff_norm_start": 1.5397354209748078,
    "diff_norm_end": 1.3685783707523211
   },
   {
    "k": 0.1,
    "norm1_final": 0.36367996107931055,
    "norm2_final": 0.3636799610795511,
    "total_energy_ratio": 0.13226311409073635,
    "diff_norm_start": 1.3949782109148314,
    "diff_norm_end": 0.4206669312659676
   },
   {
    "k": 0.5,
    "norm1_final": 0.006445621946924826,
    "norm2_final": 0.00644562194697035,
    "total_energy_ratio": 4.154604228297241e-05,
    "diff_norm_start": 1.4619341743881562,
    "diff_norm_end": 0.009054592188167435
   },
   {
    "k": 1.0,
    "norm1_final": 0.11449169390950846,
    "norm2_final": 0.11449169390950843,
    "total_energy_ratio": 0.013108347974268575,
    "diff_norm_start": 1.2302354155232151,
    "diff_norm_end": 0.07376516609073228
   },
   {
    "k": null,
    "norm1_final": 0.006490997048681984,
    "norm2_final": 0.006490997048665366,
    "total_energy_ratio": 4.2133042685890356e-05,
    "diff_norm_start": 1.4249664302803133,
    "diff_norm_end": 0.007581376600499624
   }
  ],
  "linear_state_map_T10": [
   {
    "k": 0.0,
    "sv_max": 1.0000000000000002,
    "sv_min": 0.999999999999988,
    "cond": 1.0000000000000122,
    "n_sv_below_1e-3": 0,
    "n_sv_total": 16
   },
   {
    "k": 0.1,
    "sv_max": 0.38433359297470265,
    "sv_min": 0.35212972717042895,
    "cond": 1.0914545501825446,
    "n_sv_below_1e-3": 0,
    "n_sv_total": 16
   },
   {
    "k": 0.5,
    "sv_max": 0.010830699731573789,
    "sv_min": 0.004191781776585896,
    "cond": 2.5837937919552507,
    "n_sv_below_1e-3": 0,
    "n_sv_total": 16
   },
   {
    "k": 1.0,
    "sv_max": 0.1583763954247223,
    "sv_min": 1.301427283752428e-08,
    "cond": 12169438.692577034,
    "n_sv_below_1e-3": 12,
    "n_sv_total": 16
   }
  ],
  "rtl_xor_demo": {
   "a": [
    0.5130521059036255,
    -0.29758402705192566,
    -0.5300084352493286,
    -0.23615463078022003
   ],
   "b": [
    1.8164759874343872,
    -0.049800969660282135,
    0.08661926537752151,
    -1.4870728254318237
   ],
   "xor_as_float": [
    2.1657811855624604e-38,
    1.2438419323237536e-36,
    -2.685948584531905e-37,
    7.623907788121914e-38
   ],
   "sym_part_(a+b)/2": [
    1.1647640466690063,
    -0.1736924946308136,
    -0.22169458866119385,
    -0.8616137504577637
   ],
   "a_recovered_with_b": [
    0.5130521059036255,
    -0.29758402705192566,
    -0.5300084352493286,
    -0.23615463078022003
   ],
   "xor_equal_with_a_and_b_swapped": true
  },
  "bench_v_net_max_abs": 0.0
 },
 "clutch_linear_map_co_vs_counter": [
  {
   "case": "counter(-Om)",
   "k": 0.1,
   "sv_max": 0.6305231460809967,
   "sv_min": 0.2146396751297496,
   "n_sv_below_1e-3": 0,
   "of": 16
  },
  {
   "case": "counter(-Om)",
   "k": 0.5,
   "sv_max": 0.7164070561488768,
   "sv_min": 6.337169542484407e-05,
   "n_sv_below_1e-3": 2,
   "of": 16
  },
  {
   "case": "counter(-Om)",
   "k": 1.0,
   "sv_max": 0.8324590294336515,
   "sv_min": 2.475982032917071e-09,
   "n_sv_below_1e-3": 12,
   "of": 16
  },
  {
   "case": "co-rotating(+Om, paper's 'locked' regime)",
   "k": 0.1,
   "sv_max": 1.0000000000001292,
   "sv_min": 0.13533528323661081,
   "n_sv_below_1e-3": 0,
   "of": 16
  },
  {
   "case": "co-rotating(+Om, paper's 'locked' regime)",
   "k": 0.5,
   "sv_max": 1.0000000000000009,
   "sv_min": 4.5399929762326425e-05,
   "n_sv_below_1e-3": 8,
   "of": 16
  },
  {
   "case": "co-rotating(+Om, paper's 'locked' regime)",
   "k": 1.0,
   "sv_max": 1.0000000000000002,
   "sv_min": 2.061153463511475e-09,
   "n_sv_below_1e-3": 8,
   "of": 16
  }
 ]
}
~~~~~~~~

## Vol4 exp131 split tail

~~~~~~~~text
"""exp131: what text is in the validation tails of the 1.14B training scripts. The token file (frontier_technical_tokens_4k.pt) is not in the clone; it is built by scripts/build_frontier_science_corpus.py from the corpus text with the hybrid 4k tokenizer. Here the corpus text file in the clone is tokenized in ~200 KB line-aligned chunks (an approximation of whole-text encoding: BPE merges across chunk edges are not reproduced) to get a char-to-token map; the last 5% (pretraining val) and last 2% (curriculum-deepening val) of the tokens are located in the text and their source markers listed. Also arithmetic on the stage budgets."""
import importlib.util,json,re,time,collections
R="/downloads/imf"
sp=importlib.util.spec_from_file_location("cbt",R+"/imf/code_bpe_tokenizer.py");m=importlib.util.module_from_spec(sp);sp.loader.exec_module(m)
tok=m.CodeBPETokenizer.load(R+"/checkpoints/hybrid_bpe_tokenizer_4k.json")
text=open(R+"/data/frontier_corpus/frontier_technical_corpus.txt",encoding="utf-8",errors="ignore").read()
lines=text.split("\n");chunks=[];cur=[];n=0;offs=[];pos=0
for L in lines:
    cur.append(L);n+=len(L)+1
    if n>=200000:
        chunks.append("\n".join(cur));cur=[];n=0
if cur:chunks.append("\n".join(cur))
cum=[];ctok=0;cchar=0;t0=time.perf_counter()
for c in chunks:
    ctok+=len(tok.encode(c));cchar+=len(c)+1;cum.append((cchar,ctok))
N=ctok
def char_at_token(t):
    prev=(0,0)
    for cc,ct in cum:
        if ct>=t:
            f=(t-prev[1])/max(ct-prev[1],1);return int(prev[0]+f*(cc-prev[0]))
        prev=(cc,ct)
    return len(text)
R_={"corpus_chars":len(text),"approx_total_tokens_chunked":N,"encode_seconds":round(time.perf_counter()-t0,1)}
marks=[(mm.start(),mm.group(1)) for mm in re.finditer(r"/\* Source: ([^*]+?) \*/",text)]
R_["n_source_markers"]=len(marks)
for name,frac in (("pretrain_val_last_5pct",0.95),("curriculum_val_last_2pct",0.98)):
    c0=char_at_token(int(frac*N));tail=text[c0:]
    ms=[nm for p,nm in marks if p>=c0]
    ext=collections.Counter(nm.rsplit(".",1)[-1] if "." in nm else "none" for nm in ms)
    first=[nm for p,nm in marks if p<c0][-1:] 
    R_[name]={"starts_at_char":c0,"fraction_of_chars":round(1-c0/len(text),4),"tail_chars":len(tail),"markers_fully_inside":len(ms),"marker_extensions":dict(ext.most_common(8)),"first_5_markers":ms[:5],"last_3_markers":ms[-3:],"marker_open_at_start":first}
# stage budgets
V=4096
R_["budgets"]={"pretrain":{"steps":500,"batch":4,"seq":128,"tokens_seen":500*4*128},
 "sft":{"steps":150,"batch":1*8,"seq":128,"tokens_seen":150*8*128},
 "curriculum_deepening":{"steps":600,"batch":1*8,"seq":128,"tokens_seen":600*8*128}}
tot=sum(b["tokens_seen"] for b in R_["budgets"].values());R_["total_tokens_seen_all_three_stages"]=tot
R_["tokens_seen_per_parameter_1139005584"]=round(tot/1139005584,6)
R_["fraction_of_corpus_seen_if_26M"]=round(tot/N,4)
json.dump(R_,open("/tmp/mat/exp131_split_tail.result.json","w"),indent=1);print(json.dumps(R_,indent=1))
~~~~~~~~

## Vol4 exp131 split tail result

~~~~~~~~text
{
 "corpus_chars": 41850571,
 "approx_total_tokens_chunked": 26107801,
 "encode_seconds": 40.9,
 "n_source_markers": 58,
 "pretrain_val_last_5pct": {
  "starts_at_char": 39770954,
  "fraction_of_chars": 0.0497,
  "tail_chars": 2079617,
  "markers_fully_inside": 58,
  "marker_extensions": {
   "md": 45,
   "cpp": 8,
   "hpp": 5
  },
  "first_5_markers": [
   "01_savg_lie_algebraic_memory_splitting.md",
   "02_hdplc_higher_dimensional_polytope_connectors.md",
   "03_epistemological_foundations_and_real_world_applications.md",
   "04_grassmann_stereochemistry_and_sl_d_remeshing.md",
   "05_non_abelian_gauge_fields_and_continuous_lie_ssm.md"
  ],
  "last_3_markers": [
   "imf_speculative_cpp.cpp",
   "imf_subbit_kernel.hpp",
   "imf_tokenizer.hpp"
  ],
  "marker_open_at_start": []
 },
 "curriculum_val_last_2pct": {
  "starts_at_char": 41010873,
  "fraction_of_chars": 0.0201,
  "tail_chars": 839698,
  "markers_fully_inside": 58,
  "marker_extensions": {
   "md": 45,
   "cpp": 8,
   "hpp": 5
  },
  "first_5_markers": [
   "01_savg_lie_algebraic_memory_splitting.md",
   "02_hdplc_higher_dimensional_polytope_connectors.md",
   "03_epistemological_foundations_and_real_world_applications.md",
   "04_grassmann_stereochemistry_and_sl_d_remeshing.md",
   "05_non_abelian_gauge_fields_and_continuous_lie_ssm.md"
  ],
  "last_3_markers": [
   "imf_speculative_cpp.cpp",
   "imf_subbit_kernel.hpp",
   "imf_tokenizer.hpp"
  ],
  "marker_open_at_start": []
 },
 "budgets": {
  "pretrain": {
   "steps": 500,
   "batch": 4,
   "seq": 128,
   "tokens_seen": 256000
  },
  "sft": {
   "steps": 150,
   "batch": 8,
   "seq": 128,
   "tokens_seen": 153600
  },
  "curriculum_deepening": {
   "steps": 600,
   "batch": 8,
   "seq": 128,
   "tokens_seen": 614400
  }
 },
 "total_tokens_seen_all_three_stages": 1024000,
 "tokens_seen_per_parameter_1139005584": 0.000899,
 "fraction_of_corpus_seen_if_26M": 0.0392
}
~~~~~~~~

## Vol4 exp135 flagship

~~~~~~~~text
"""exp135: train_imf_1b_flagship.py and imf/cut_rsi_8bit_adamw.py at d35ba31 without a GPU. A) parameter counts on the meta device for the code's configuration (10 layers, d512, 16 experts) and the docstring's (16 layers, d512, 32 experts). B) a numpy float64 port of dequantize_and_step_kernel's per-element math (lines 76-118), with the kernel's block scale rule for m, applied to scalar and block streams, compared with exact fp64 AdamW: (1) decay of v with zero gradient after a spike, (2) saturation of v at 1.0 and floor, (3) quadratic convergence like the repo's CUDA test (lr 0.2, 30 steps, 32 elements), (4) noisy stream bias. This is a CPU port of the arithmetic, NOT the Triton kernel and NOT a GPU run."""
import sys,types,json,math,collections,numpy as np,torch
for n,a in (("imf.triton_unitary_ssm_kernel","fused_unitary_ssm_forward"),("imf.kernels.triton_fused_poincare_discrete_camassa_holm","triton_poincare_discrete_camassa_holm")):
    m=types.ModuleType(n);setattr(m,a,None);sys.modules[n]=m
sys.path.insert(0,"/downloads/imf")
from imf.joint_recon_predictor import IMFJointReconPredictorLM as LM
R={}
def cnt(L,E):
    with torch.device("meta"):
        m=LM(vocab_size=4096,d_model=512,num_layers=L,num_heads=8,polytope_dim=8,num_experts=E,top_k=2,max_seq_len=128,alpha_recon=0.15)
    return sum(p.numel() for p in m.parameters())
R["A_params"]={"code_10L_16E":cnt(10,16),"docstring_16L_32E":cnt(16,32),"docstring_claim":1098907648,"checkpoint_name_says":"565m"}
# B: port
def rnd(x): return np.floor(x+0.5)  # tie rule differs from libdevice.round only at exact .5
def step(p,g,mq,ms,vq,lr,b1,b2,eps,wd,t):
    bc1=1-b1**t;bc2=1-b2**t
    m=mq*ms
    vlog=vq*(40.0/255.0)-40.0
    v=np.where(vq>0,2.0**vlog,0.0)
    p=p*(1-lr*wd) if wd>0 else p
    m=b1*m+(1-b1)*g;v=b2*v+(1-b2)*g*g
    upd=(m/bc1)/(np.sqrt(v/bc2)+eps);p=p-lr*upd
    nms=max(np.abs(m).max()/127.0,1e-8);nmq=np.clip(rnd(m/nms),-127,127)
    nv=np.maximum(v,1e-12);nvq=np.clip(rnd((np.log2(nv)+40.0)*(255.0/40.0)),1,255)
    return p,nmq,nms,nvq
def exact(p,g,m,v,lr,b1,b2,eps,wd,t):
    p=p*(1-lr*wd);m=b1*m+(1-b1)*g;v=b2*v+(1-b2)*g*g
    return p-lr*(m/(1-b1**t))/(np.sqrt(v/(1-b2**t))+eps),m,v
b1,b2,eps=0.9,0.95,1e-8
# (1) spike then zero gradient: how does v evolve
g=np.array([1.0]);mq=np.zeros(1);ms=0.0;vq=np.zeros(1);p=np.zeros(1);m=0;v=0;trace=[]
ex_v=0.0
for t in range(1,201):
    gg=g*(0.5 if t==1 else 0.0)
    p,mq,ms,vq=step(p,gg,mq,ms,vq,1e-3,b1,b2,eps,0.0,t)
    ex_v=b2*ex_v+(1-b2)*float(gg[0])**2
    if t in (1,2,5,10,50,100,200):
        vl=vq[0]*(40/255)-40;trace.append({"t":t,"v_kernel":float(2.0**vl),"v_exact_fp64":ex_v})
R["B1_spike_then_zero_grad"]=trace
# (2) saturation and floor
sat=[]
for gv in (0.5,1.0,2.0,10.0,100.0):
    vq=np.zeros(1);mq=np.zeros(1);ms=0.0;p=np.zeros(1);ev=0.0
    for t in range(1,401):
        p,mq,ms,vq=step(p,np.array([gv]),mq,ms,vq,0.0,b1,b2,eps,0.0,t);ev=b2*ev+(1-b2)*gv*gv
    sat.append({"g":gv,"v_kernel_final":float(2.0**(vq[0]*(40/255)-40)),"v_exact_final":ev,"v_max_representable":1.0})
for gv in (1e-5,1e-6,1e-7):
    vq=np.zeros(1);mq=np.zeros(1);ms=0.0;p=np.zeros(1);ev=0.0
    for t in range(1,401):
        p,mq,ms,vq=step(p,np.array([gv]),mq,ms,vq,0.0,b1,b2,eps,0.0,t);ev=b2*ev+(1-b2)*gv*gv
    sat.append({"g":gv,"v_kernel_final":float(2.0**(vq[0]*(40/255)-40)),"v_exact_final":ev,"v_min_representable":float(2.0**(1*(40/255)-40))})
R["B2_saturation_floor"]=sat
# (3) repo's CUDA test problem in the port: block of 32, lr .2, 30 steps, wd 0
tgt=np.full(32,2.0)
def conv(mode):
    x=np.zeros(32);mq=np.zeros(32);ms=0.0;vq=np.zeros(32);m=np.zeros(32);v=np.zeros(32)
    for t in range(1,31):
        g=2*(x-tgt)
        if mode=="port": x,mq,ms,vq=step(x,g,mq,ms,vq,0.2,0.9,0.95,1e-8,0.0,t)
        else: x,m,v=exact(x,g,m,v,0.2,0.9,0.95,1e-8,0.0,t)
    return {"loss":float(((x-tgt)**2).sum()),"max_abs_err_to_target":float(np.abs(x-tgt).max())}
R["B3_repo_test_problem"]={"port":conv("port"),"exact_adamw_fp64":conv("exact"),"test_asserts":"loss<1.0 and allclose(atol=0.25)"}
# (4) noisy gradient stream, 5000 steps, 4096 elements in 32 blocks; scale heterogeneity: per-element grad scale log-uniform 1e-4..1
rng=np.random.default_rng(0);N=4096;sc=10**rng.uniform(-4,0,N)
def run(mode,T=3000):
    r=np.random.default_rng(1);x=np.zeros(N);mq=np.zeros(N);ms=np.zeros(N//128);vq=np.zeros(N);m=np.zeros(N);v=np.zeros(N)
    for t in range(1,T+1):
        g=sc*(r.standard_normal(N)+0.3)
        if mode=="port":
            for b in range(N//128):
                s=slice(b*128,(b+1)*128)
                x[s],mq[s],ms[b],vq[s]=step(x[s],g[s],mq[s],ms[b],vq[s],1e-3,0.9,0.95,1e-8,0.0,t)
        else: x,m,v=exact(x,g,m,v,1e-3,0.9,0.95,1e-8,0.0,t)
    return x
xp=run("port");xe=run("exact")
rel=np.linalg.norm(xp-xe)/np.linalg.norm(xe);cos=float(xp@xe/(np.linalg.norm(xp)*np.linalg.norm(xe)))
low=sc<1e-3
R["B4_heterogeneous_noisy_stream_3000_steps"]={"n_elements":N,"relative_diff_norm":float(rel),"cosine":cos,"low_scale_elements(<1e-3)_relative_diff":float(np.linalg.norm((xp-xe)[low])/np.linalg.norm(xe[low])),"high_scale_elements_relative_diff":float(np.linalg.norm((xp-xe)[~low])/np.linalg.norm(xe[~low])),"note":"m is quantized with one scale per 128-element block; elements far below the block maximum are rounded toward zero"}
R["C_bytes_per_param"]={"m_q+v_q":2,"scales_per_128":(4+4)/128,"total":2+(4+4)/128,"adamw_fp32":8}
json.dump(R,open("/tmp/mat/exp135_flagship.result.json","w"),indent=1);print(json.dumps(R,indent=1))
~~~~~~~~

## Vol4 exp135 flagship result

~~~~~~~~text
{
 "A_params": {
  "code_10L_16E": 564849410,
  "docstring_16L_32E": 1706009296,
  "docstring_claim": 1098907648,
  "checkpoint_name_says": "565m"
 },
 "B1_spike_then_zero_grad": [
  {
   "t": 1,
   "v_kernel": 0.012917674617606695,
   "v_exact_fp64": 0.012500000000000011
  },
  {
   "t": 2,
   "v_kernel": 0.012917674617606695,
   "v_exact_fp64": 0.01187500000000001
  },
  {
   "t": 5,
   "v_kernel": 0.012917674617606695,
   "v_exact_fp64": 0.010181328125000009
  },
  {
   "t": 10,
   "v_kernel": 0.012917674617606695,
   "v_exact_fp64": 0.007878117621557622
  },
  {
   "t": 50,
   "v_kernel": 0.012917674617606695,
   "v_exact_fp64": 0.0010124338852199111
  },
  {
   "t": 100,
   "v_kernel": 0.012917674617606695,
   "v_exact_fp64": 7.79017002675527e-05
  },
  {
   "t": 200,
   "v_kernel": 0.012917674617606695,
   "v_exact_fp64": 4.612192927477467e-07
  }
 ],
 "B2_saturation_floor": [
  {
   "g": 0.5,
   "v_kernel_final": 0.12671048754033537,
   "v_exact_final": 0.24999999969282763,
   "v_max_representable": 1.0
  },
  {
   "g": 1.0,
   "v_kernel_final": 0.5208080053252906,
   "v_exact_final": 0.9999999987713105,
   "v_max_representable": 1.0
  },
  {
   "g": 2.0,
   "v_kernel_final": 1.0,
   "v_exact_final": 3.999999995085242,
   "v_max_representable": 1.0
  },
  {
   "g": 10.0,
   "v_kernel_final": 1.0,
   "v_exact_final": 99.99999987713096,
   "v_max_representable": 1.0
  },
  {
   "g": 100.0,
   "v_kernel_final": 1.0,
   "v_exact_final": 9999.9999877131,
   "v_max_representable": 1.0
  },
  {
   "g": 1e-05,
   "v_kernel_final": 5.081063916385589e-11,
   "v_exact_final": 9.999999987713113e-11,
   "v_min_representable": 1.0139593980843013e-12
  },
  {
   "g": 1e-06,
   "v_kernel_final": 1.0139593980843013e-12,
   "v_exact_final": 9.999999987713094e-13,
   "v_min_representable": 1.0139593980843013e-12
  },
  {
   "g": 1e-07,
   "v_kernel_final": 1.0139593980843013e-12,
   "v_exact_final": 9.999999987713117e-15,
   "v_min_representable": 1.0139593980843013e-12
  }
 ],
 "B3_repo_test_problem": {
  "port": {
   "loss": 3.2001185190915744,
   "max_abs_err_to_target": 0.3162336220606716
  },
  "exact_adamw_fp64": {
   "loss": 0.06426886466245471,
   "max_abs_err_to_target": 0.04481519854582494
  },
  "test_asserts": "loss<1.0 and allclose(atol=0.25)"
 },
 "B4_heterogeneous_noisy_stream_3000_steps": {
  "n_elements": 4096,
  "relative_diff_norm": 0.7168166870135373,
  "cosine": 0.7894429176876347,
  "low_scale_elements(<1e-3)_relative_diff": 0.9502797815871745,
  "high_scale_elements_relative_diff": 0.6183318539613899,
  "note": "m is quantized with one scale per 128-element block; elements far below the block maximum are rounded toward zero"
 },
 "C_bytes_per_param": {
  "m_q+v_q": 2,
  "scales_per_128": 0.0625,
  "total": 2.0625,
  "adamw_fp32": 8
 }
}
~~~~~~~~

## Vol4 exp136 grpo

~~~~~~~~text
"""exp136: scripts/training/train_grpo_rl_reasoning.py at d35ba31 without a GPU, checkpoint or Lean. A) the script's own evaluate_completion_reward (extracted by ast, executed unmodified) on scripted completions for its eight Python tasks; Lean path run with a stand-in verifier that always fails (no Lean binary here). B) the task schedule over the script's 40 steps. C) parameter count of the policy configuration on the meta device (model file imported from scripts/training with triton stubbed). D) a GRPO advantage check with equal rewards. Captured run output, not committed. No policy was sampled: the checkpoint is absent."""
import ast,sys,types,json,collections,torch
sys.path.insert(0,"/downloads/imf");sys.path.insert(0,"/downloads/imf/scripts/training")
for n,a in (("imf.triton_unitary_ssm_kernel","fused_unitary_ssm_forward"),("imf.kernels.triton_fused_poincare_discrete_camassa_holm","triton_poincare_discrete_camassa_holm")):
    m=types.ModuleType(n);setattr(m,a,None);sys.modules[n]=m
src=open("/downloads/imf/scripts/training/train_grpo_rl_reasoning.py").read();tree=ast.parse(src)
fn=[n for n in tree.body if isinstance(n,ast.FunctionDef) and n.name=="evaluate_completion_reward"][0]
tasks=[n for n in tree.body if isinstance(n,ast.Assign) and getattr(n.targets[0],"id","")=="PROMPT_TASKS"][0]
class Stub:
    def verify_lean_snippet(self,c): return False,"no lean"
ns={"ast":ast,"ETHLeanRecursiveImprover":Stub}
exec(compile(ast.Module([fn],[]),"f","exec"),ns);ER=ns["evaluate_completion_reward"]
PT=eval(compile(ast.Expression(tasks.value),"t","eval"))
R={"n_python_tasks":len(PT)}
trials={"def add(a, b):\n    return ":["a + b","b + a","a - b","","5","a +"],
"def square(x):\n    return ":["x * x","x ** 2","x","16"],
"def is_even(n):\n    return ":["n % 2 == 0","not n % 2","True"],
"def double(x):\n    return ":["x * 2","x + x","14"],
"# Calculate 15 * 4\nresult = ":["60","15 * 4","61"],
"# Calculate 100 - 37\nresult = ":["63","100 - 37","0"],
"def identity(x):\n    return ":["x","42"],
"def negate(b):\n    return ":["not b","b == False","False"]}
out=[]
for t in PT:
    for c in trials[t["prompt"]]:
        out.append({"prompt":t["prompt"].strip().split("\n")[0],"completion":c,"reward":ER(t["prompt"],c,t["test"],t["expected_prefix"])})
R["A_rewards"]=out
R["A_max_python_reward"]=max(o["reward"] for o in out)
R["A_docstring_table"]={"unit_pass":2.0,"ast":1.0,"prefix":0.5,"syntax_or_runtime_error":-0.5,"max_python_if_docstring_applied":3.5}
R["A_code_values"]={"ast":0.5,"prefix":0.5,"test_pass":1.5,"test_fail":-0.2,"syntax_error":-0.5,"max_python":2.5}
# lean tasks via stub
lean_t={"prompt":"theorem x : 1 = 1 :=\n","completion":"  by rfl"};R["A_lean_stub_fail_reward"]=ER(lean_t["prompt"],lean_t["completion"],"lean4","  by")
R["A_lean_with_sorry_in_completion_stub_fail"]=ER(lean_t["prompt"],"  by sorry","lean4","  by")
# B schedule
from imf.formal_theorem_suite import FORMAL_LEAN4_THEOREM_SUITE as S
nP=8;nL=len(S);N=nP+nL;seq=[(s-1)%N for s in range(1,41)]
R["B_schedule"]={"n_tasks":N,"python_tasks":nP,"lean_tasks":nL,"steps_total":40,"python_steps":sum(1 for i in seq if i<nP),"lean_steps":sum(1 for i in seq if i>=nP),"python_tasks_visits":dict(collections.Counter(i for i in seq if i<nP)),"lean_tasks_unvisited":sum(1 for i in range(nP,N) if i not in set(seq)),"lean_tasks_visited_twice":sum(1 for i in range(nP,N) if seq.count(i)==2)}
# C params
try:
    from train_flagship_omnilm_mope import IMFOmniLMMoPE
    with torch.device("meta"):
        m=IMFOmniLMMoPE(vocab_size=8192,d_model=256,num_layers=4,num_heads=8,polytope_dim=5,num_experts=32,top_k=4,max_seq_len=128,alpha_recon=0.3)
    R["C_policy_params_vocab8192_assumed"]=sum(p.numel() for p in m.parameters())
except Exception as e: R["C_policy_params_vocab8192_assumed"]="error "+type(e).__name__+": "+str(e)[:100]
# D
r=torch.tensor([-0.5,-0.5,-0.5,-0.5]);adv=(r-r.mean())/(r.std(unbiased=False)+1e-8);R["D_adv_equal_rewards"]=adv.tolist()
r=torch.tensor([2.5,2.5,2.0,-0.5]);adv=(r-r.mean())/(r.std(unbiased=False)+1e-8);R["D_adv_mixed"]=[round(float(x),3) for x in adv]
json.dump(R,open("/tmp/mat/exp136_grpo.result.json","w"),indent=1);print(json.dumps(R,indent=1))
# E: escape from 'except Exception' (run in a child process so this run survives)
import subprocess,textwrap
code=textwrap.dedent('''
import ast
exec(compile(ast.Module([[n for n in ast.parse(open("/downloads/imf/scripts/training/train_grpo_rl_reasoning.py").read()).body if isinstance(n,ast.FunctionDef) and n.name=="evaluate_completion_reward"][0]],[]),"f","exec"))
class ETHLeanRecursiveImprover: pass
try:
    r=evaluate_completion_reward("def add(a, b):\\n    return ","exit()","assert add(2, 3) == 5","a + b");print("returned",r)
except BaseException as e: print("escaped:",type(e).__name__)
''')
p=subprocess.run([sys.executable,"-c","import ast\n"+code],capture_output=True,text=True,timeout=30)
R["E_exit_call_in_completion"]={"stdout":p.stdout.strip(),"returncode":p.returncode}
R["F_budget"]={"steps":40,"G":4,"gen_len":12,"completions":160,"sampled_tokens":1920}
json.dump(R,open("/tmp/mat/exp136_grpo.result.json","w"),indent=1);print(R["E_exit_call_in_completion"])
~~~~~~~~

## Vol4 exp136 grpo result

~~~~~~~~text
{
 "n_python_tasks": 8,
 "A_rewards": [
  {
   "prompt": "def add(a, b):",
   "completion": "a + b",
   "reward": 2.5
  },
  {
   "prompt": "def add(a, b):",
   "completion": "b + a",
   "reward": 2.0
  },
  {
   "prompt": "def add(a, b):",
   "completion": "a - b",
   "reward": 0.3
  },
  {
   "prompt": "def add(a, b):",
   "completion": "",
   "reward": 0.3
  },
  {
   "prompt": "def add(a, b):",
   "completion": "5",
   "reward": 0.3
  },
  {
   "prompt": "def add(a, b):",
   "completion": "a +",
   "reward": -0.5
  },
  {
   "prompt": "def square(x):",
   "completion": "x * x",
   "reward": 2.5
  },
  {
   "prompt": "def square(x):",
   "completion": "x ** 2",
   "reward": 2.0
  },
  {
   "prompt": "def square(x):",
   "completion": "x",
   "reward": 0.3
  },
  {
   "prompt": "def square(x):",
   "completion": "16",
   "reward": 0.3
  },
  {
   "prompt": "def is_even(n):",
   "completion": "n % 2 == 0",
   "reward": 2.5
  },
  {
   "prompt": "def is_even(n):",
   "completion": "not n % 2",
   "reward": 2.0
  },
  {
   "prompt": "def is_even(n):",
   "completion": "True",
   "reward": 0.3
  },
  {
   "prompt": "def double(x):",
   "completion": "x * 2",
   "reward": 2.5
  },
  {
   "prompt": "def double(x):",
   "completion": "x + x",
   "reward": 2.0
  },
  {
   "prompt": "def double(x):",
   "completion": "14",
   "reward": 0.3
  },
  {
   "prompt": "# Calculate 15 * 4",
   "completion": "60",
   "reward": 2.5
  },
  {
   "prompt": "# Calculate 15 * 4",
   "completion": "15 * 4",
   "reward": 2.0
  },
  {
   "prompt": "# Calculate 15 * 4",
   "completion": "61",
   "reward": 0.3
  },
  {
   "prompt": "# Calculate 100 - 37",
   "completion": "63",
   "reward": 2.5
  },
  {
   "prompt": "# Calculate 100 - 37",
   "completion": "100 - 37",
   "reward": 2.0
  },
  {
   "prompt": "# Calculate 100 - 37",
   "completion": "0",
   "reward": 0.3
  },
  {
   "prompt": "def identity(x):",
   "completion": "x",
   "reward": 2.5
  },
  {
   "prompt": "def identity(x):",
   "completion": "42",
   "reward": 2.0
  },
  {
   "prompt": "def negate(b):",
   "completion": "not b",
   "reward": 2.5
  },
  {
   "prompt": "def negate(b):",
   "completion": "b == False",
   "reward": 2.0
  },
  {
   "prompt": "def negate(b):",
   "completion": "False",
   "reward": 0.3
  }
 ],
 "A_max_python_reward": 2.5,
 "A_docstring_table": {
  "unit_pass": 2.0,
  "ast": 1.0,
  "prefix": 0.5,
  "syntax_or_runtime_error": -0.5,
  "max_python_if_docstring_applied": 3.5
 },
 "A_code_values": {
  "ast": 0.5,
  "prefix": 0.5,
  "test_pass": 1.5,
  "test_fail": -0.2,
  "syntax_error": -0.5,
  "max_python": 2.5
 },
 "A_lean_stub_fail_reward": -0.5,
 "A_lean_with_sorry_in_completion_stub_fail": -1.0,
 "B_schedule": {
  "n_tasks": 26,
  "python_tasks": 8,
  "lean_tasks": 18,
  "steps_total": 40,
  "python_steps": 16,
  "lean_steps": 24,
  "python_tasks_visits": {
   "0": 2,
   "1": 2,
   "2": 2,
   "3": 2,
   "4": 2,
   "5": 2,
   "6": 2,
   "7": 2
  },
  "lean_tasks_unvisited": 0,
  "lean_tasks_visited_twice": 6
 },
 "C_policy_params_vocab8192_assumed": 111393892,
 "D_adv_equal_rewards": [
  0.0,
  0.0,
  0.0,
  0.0
 ],
 "D_adv_mixed": [
  0.704,
  0.704,
  0.302,
  -1.709
 ],
 "E_exit_call_in_completion": {
  "stdout": "escaped: SystemExit",
  "returncode": 0
 },
 "F_budget": {
  "steps": 40,
  "G": 4,
  "gen_len": 12,
  "completions": 160,
  "sampled_tokens": 1920
 }
}
~~~~~~~~

## Vol4 exp137 execrl

~~~~~~~~text
"""exp137: scripts/training/train_execution_grounded_rl.py at d35ba31. A) the script's own execute_python_candidate (ast-extracted, unmodified) on scripted candidates incl. a timeout and a sys.exit case. B) token-window arithmetic of lines 84-101 with a stand-in whitespace tokenizer on synthetic prompts of several lengths. C) parameter count of the configured model (d384, 4 layers, 16 experts, top-2, polytope 8) on the meta device at vocab 4096. Captured run output, not committed. HumanEval.json, the tokenizer and the checkpoint are absent; the loop was not run."""
import ast,sys,types,json,torch
sys.path.insert(0,"/downloads/imf")
src=open("/downloads/imf/scripts/training/train_execution_grounded_rl.py").read();t=ast.parse(src)
fn=[n for n in t.body if isinstance(n,ast.FunctionDef) and n.name=="execute_python_candidate"][0]
ns={"subprocess":__import__("subprocess"),"sys":sys};exec(compile(ast.Module([fn],[]),"f","exec"),ns);E=ns["execute_python_candidate"]
test="def check(f):\n    assert f(2,3)==5\n"
R={}
R["A"]={"correct":E("def add(a,b):\n    return a+b\n",test,"add"),
"wrong":E("def add(a,b):\n    return a-b\n",test,"add"),
"hardcoded_case":E("def add(a,b):\n    return 5\n",test,"add"),
"sys_exit_0_at_import":E("import sys\nsys.exit(0)\ndef add(a,b):\n    return 0\n",test,"add"),
"no_function_defined_check_never_runs_exit0":E("import os\nos._exit(0)\n",test,"add"),
"infinite_loop_timeout_0.5":E("while True: pass\n",test,"add",0.5)}
# B window arithmetic
def win(p,s,L=128):
    p_ids=list(range(p)); 
    if len(p_ids)>64:p_ids=p_ids[-64:]
    full=(p_ids+list(range(s)))[:L]
    return {"prompt_tokens":p,"solution_tokens":s,"kept_prompt":len(p_ids),"supervised_solution_tokens":max(0,len(full)-len(p_ids)),"solution_cut":max(0,s-max(0,len(full)-len(p_ids))),"kept":len(full)>len(p_ids)}
R["B"]=[win(30,40),win(150,40),win(150,100),win(300,30),win(64,64),win(64,70)]
# C params
try:
    for n,a in (("imf.triton_unitary_ssm_kernel","fused_unitary_ssm_forward"),("imf.kernels.triton_fused_poincare_discrete_camassa_holm","triton_poincare_discrete_camassa_holm")):
        m=types.ModuleType(n);setattr(m,a,None);sys.modules[n]=m
    from imf.joint_recon_predictor import IMFJointReconPredictorLM
    with torch.device("meta"):
        m=IMFJointReconPredictorLM(vocab_size=4096,d_model=384,num_layers=4,num_heads=6,polytope_dim=8,num_experts=16,top_k=2,max_seq_len=128,alpha_recon=0.2)
    R["C_params_vocab4096"]=sum(p.numel() for p in m.parameters())
except Exception as e: R["C_error"]=repr(e)[:300]
json.dump(R,open("/tmp/mat/exp137_execrl.result.json","w"),indent=1);print(json.dumps(R,indent=1))
~~~~~~~~

## Vol4 exp137 execrl result

~~~~~~~~text
{
 "A": {
  "correct": true,
  "wrong": false,
  "hardcoded_case": true,
  "sys_exit_0_at_import": true,
  "no_function_defined_check_never_runs_exit0": true,
  "infinite_loop_timeout_0.5": false
 },
 "B": [
  {
   "prompt_tokens": 30,
   "solution_tokens": 40,
   "kept_prompt": 30,
   "supervised_solution_tokens": 40,
   "solution_cut": 0,
   "kept": true
  },
  {
   "prompt_tokens": 150,
   "solution_tokens": 40,
   "kept_prompt": 64,
   "supervised_solution_tokens": 40,
   "solution_cut": 0,
   "kept": true
  },
  {
   "prompt_tokens": 150,
   "solution_tokens": 100,
   "kept_prompt": 64,
   "supervised_solution_tokens": 64,
   "solution_cut": 36,
   "kept": true
  },
  {
   "prompt_tokens": 300,
   "solution_tokens": 30,
   "kept_prompt": 64,
   "supervised_solution_tokens": 30,
   "solution_cut": 0,
   "kept": true
  },
  {
   "prompt_tokens": 64,
   "solution_tokens": 64,
   "kept_prompt": 64,
   "supervised_solution_tokens": 64,
   "solution_cut": 0,
   "kept": true
  },
  {
   "prompt_tokens": 64,
   "solution_tokens": 70,
   "kept_prompt": 64,
   "supervised_solution_tokens": 64,
   "solution_cut": 6,
   "kept": true
  }
 ],
 "C_params_vocab4096": 129772972
}
~~~~~~~~

## Vol4 exp138 distill

~~~~~~~~text
"""exp138: scripts/training/train_distillation_drafter.py at d35ba31. A) student and teacher parameter counts on the meta device at vocab 4096 and 8192 (model file imported from scripts/training, triton stubbed). B) the script's KL term (F.kl_div batchmean times T^2, lines 109-111) on random logits of shape [32,127,V]: ratio to the per-token mean KL. C) the script's own corpus calls (Omni118MasterSynthesizer seed 1337, 3200 then 320 samples, same object): exact-text overlap between train and validation, and the share of samples with at least 128 whitespace-separated words as a stand-in (the real tokenizer is absent). Captured run output, not committed. No checkpoint, tokenizer or GPU; the loop was not run."""
import sys,types,json,torch,torch.nn.functional as F
sys.path.insert(0,"/downloads/imf");sys.path.insert(0,"/downloads/imf/scripts/training")
for n,a in (("imf.triton_unitary_ssm_kernel","fused_unitary_ssm_forward"),("imf.kernels.triton_fused_poincare_discrete_camassa_holm","triton_poincare_discrete_camassa_holm")):
    m=types.ModuleType(n);setattr(m,a,None);sys.modules[n]=m
R={}
from train_flagship_omnilm_mope import IMFOmniLMMoPE
def cnt(V,**k):
    with torch.device("meta"):
        m=IMFOmniLMMoPE(vocab_size=V,max_seq_len=128,**k)
    return sum(p.numel() for p in m.parameters())
for V in (4096,8192):
    R[f"teacher_V{V}"]=cnt(V,d_model=256,num_layers=4,num_heads=8,polytope_dim=5,num_experts=32,top_k=4,alpha_recon=0.3)
    R[f"student_V{V}"]=cnt(V,d_model=128,num_layers=2,num_heads=4,polytope_dim=5,num_experts=8,top_k=2,alpha_recon=0.1)
torch.manual_seed(0);T=2.0;out={}
for V in (512,4096):
    s=torch.randn(32,127,V);t=torch.randn(32,127,V)
    kb=F.kl_div(F.log_softmax(s/T,-1),F.softmax(t/T,-1),reduction="batchmean").item()*T**2
    kt=F.kl_div(F.log_softmax(s/T,-1),F.softmax(t/T,-1),reduction="sum").item()/(32*127)*T**2
    out[V]={"script_batchmean":kb,"per_token_mean":kt,"ratio":kb/kt}
R["B_kl_scale"]=out
try:
    from imf.omni_118_master_synthesizer import Omni118MasterSynthesizer
    syn=Omni118MasterSynthesizer(seed=1337);tr=syn.generate_corpus(num_samples=3200);va=syn.generate_corpus(num_samples=320)
    trt=[x[0] for x in tr];vat=[x[0] for x in va];st=set(trt)
    R["C"]={"n_train":len(trt),"n_val":len(vat),"unique_train_texts":len(st),"val_texts_also_in_train":sum(1 for x in vat if x in st),"train_with_ge128_words":sum(1 for x in trt if len(x.split())>=128),"val_with_ge128_words":sum(1 for x in vat if len(x.split())>=128),"median_words_train":sorted(len(x.split()) for x in trt)[len(trt)//2]}
except Exception as e: R["C_error"]=repr(e)[:300]
json.dump(R,open("/tmp/mat/exp138_distill.result.json","w"),indent=1);print(json.dumps(R,indent=1))
~~~~~~~~

## Vol4 exp138 distill result

~~~~~~~~text
{
 "teacher_V4096": 109296740,
 "student_V4096": 5143338,
 "teacher_V8192": 111393892,
 "student_V8192": 6191914,
 "B_kl_scale": {
  "512": {
   "script_batchmean": 126.48192596435547,
   "per_token_mean": 0.9959206768846888,
   "ratio": 127.0
  },
  "4096": {
   "script_batchmean": 127.00322723388672,
   "per_token_mean": 1.0000254112904465,
   "ratio": 127.00000000000001
  }
 },
 "C": {
  "n_train": 3200,
  "n_val": 320,
  "unique_train_texts": 38,
  "val_texts_also_in_train": 320,
  "train_with_ge128_words": 51,
  "val_with_ge128_words": 9,
  "median_words_train": 54
 }
}
~~~~~~~~

## Vol4 exp139 sft

~~~~~~~~text
"""exp139: scripts/training/train_sft_instruct.py at d35ba31. A) the script's own build_sft_dataset (ast-extracted, unmodified) run with a stand-in whitespace tokenizer (class CodeBPETokenizer replaced) on a synthetic JSON of five items, to see which positions carry labels when the prompt or response is long. B) the epoch arithmetic of the loop. Captured run output, not committed. The real data file, tokenizer and checkpoint are absent; the training loop was not run. Stand-in token counts are words, so only the code path is tested, not real token statistics."""
import ast,json,tempfile,os
src=open("/downloads/imf/scripts/training/train_sft_instruct.py").read();t=ast.parse(src)
fn=[n for n in t.body if isinstance(n,ast.FunctionDef) and n.name=="build_sft_dataset"][0]
class Tok:
    vocab=list(range(100))
    @classmethod
    def load(cls,p): return cls()
    def encode(self,s): return [1+(hash(w)%90) for w in s.split()]
ns={"json":json,"CodeBPETokenizer":Tok};exec(compile(ast.Module([fn],[]),"f","exec"),ns)
W=lambda n:" ".join(f"w{i}" for i in range(n))
items=[{"instruction":"short","input":"","output":W(20)},
{"instruction":"long instruction "+W(200),"input":"","output":W(30)},
{"instruction":"mid","input":"","output":W(300)},
{"instruction":"tiny","input":"","output":"x"},
{"instruction":"prompt of exactly "+W(120),"input":"","output":W(40)}]
f=tempfile.NamedTemporaryFile("w",suffix=".json",delete=False);json.dump(items,f);f.close()
tok,S=ns["build_sft_dataset"](f.name,"x",128)
T=Tok();res=[]
kept=[i for i in items if len(("### Instruction:\n"+i["instruction"]+"\n### Response:\n"+i["output"]+"\n").split())>=10]
for it,s in zip(kept,S):
    pl=len(T.encode(f"### Instruction:\n{it['instruction']}\n### Response:\n"))
    lab=[i for i,l in enumerate(s["labels"]) if l!=-100]
    res.append({"prompt_tokens":pl,"labelled_positions":len(lab),"first_label_pos":lab[0] if lab else None,"labelled_positions_inside_prompt":sum(1 for i in lab if i<pl)})
R={"A_n_samples_kept":len(S),"A_rows":res}
R["B"]={"rows_if_all_5000_kept":5000,"train_rows":4500,"val_rows":500,"samples_drawn":600*16,"expected_epochs_over_train":600*16/4500,"val_batch_rows_per_check":16,"val_checks":[1,100,200,300,400,500,600]}
json.dump(R,open("/tmp/mat/exp139_sft.result.json","w"),indent=1);print(json.dumps(R,indent=1))
~~~~~~~~

## Vol4 exp139 sft result

~~~~~~~~text
{
 "A_n_samples_kept": 4,
 "A_rows": [
  {
   "prompt_tokens": 5,
   "labelled_positions": 20,
   "first_label_pos": 5,
   "labelled_positions_inside_prompt": 0
  },
  {
   "prompt_tokens": 206,
   "labelled_positions": 1,
   "first_label_pos": 127,
   "labelled_positions_inside_prompt": 1
  },
  {
   "prompt_tokens": 5,
   "labelled_positions": 123,
   "first_label_pos": 5,
   "labelled_positions_inside_prompt": 0
  },
  {
   "prompt_tokens": 127,
   "labelled_positions": 1,
   "first_label_pos": 127,
   "labelled_positions_inside_prompt": 0
  }
 ],
 "B": {
  "rows_if_all_5000_kept": 5000,
  "train_rows": 4500,
  "val_rows": 500,
  "samples_drawn": 9600,
  "expected_epochs_over_train": 2.1333333333333333,
  "val_batch_rows_per_check": 16,
  "val_checks": [
   1,
   100,
   200,
   300,
   400,
   500,
   600
  ]
 }
}
~~~~~~~~

## Vol4 exp140 mope

~~~~~~~~text
"""exp140: scripts/training/train_mope_reasoning.py at d35ba31 run end to end on CPU in a scratch directory (cwd /tmp/run159; the script writes checkpoints/ there, not in the repository). The script is imported unmodified; the repo is on sys.path. Triton kernel imports are stubbed per this experiment. Added measurements: unique texts in the corpus, train/validation text overlap, token-stream sizes, and the loss curve of the script's own loop (seed set externally to 0 for torch). Captured run output, not committed."""
import sys,types,json,io,contextlib,time,torch
sys.path.insert(0,"/downloads/imf");sys.path.insert(0,"/downloads/imf/scripts/training")
for n,a in (("imf.triton_unitary_ssm_kernel","fused_unitary_ssm_forward"),("imf.kernels.triton_fused_poincare_discrete_camassa_holm","triton_poincare_discrete_camassa_holm")):
    m=types.ModuleType(n);setattr(m,a,None);sys.modules[n]=m
torch.manual_seed(0)
from imf.synthetic_reasoning_corpus import MultiDomainCorpusSynthesizer
s=MultiDomainCorpusSynthesizer(seed=1337);tr=s.generate_corpus(num_samples=1200);va=s.generate_corpus(num_samples=200)
trt=[x[0] for x in tr];vat=[x[0] for x in va];st=set(trt)
R={"corpus":{"train":len(trt),"val":len(vat),"unique_train":len(st),"unique_val":len(set(vat)),"val_texts_in_train":sum(1 for x in vat if x in st),"domains":sorted({x[1] for x in tr})[:12]}}
import train_mope_reasoning as T
buf=io.StringIO();t0=time.time()
with contextlib.redirect_stdout(buf): T.train_mope_reasoning()
R["wall_s"]=round(time.time()-t0,1);R["stdout"]=buf.getvalue().splitlines()
json.dump(R,open("/tmp/mat/exp140_mope.result.json","w"),indent=1);print(json.dumps(R,indent=1))
~~~~~~~~

## Vol4 exp140 mope result

~~~~~~~~text
{
 "corpus": {
  "train": 1200,
  "val": 200,
  "unique_train": 319,
  "unique_val": 67,
  "val_texts_in_train": 141,
  "domains": [
   "formal_logic_lean4",
   "symbolic_math",
   "systems_code"
  ]
 },
 "wall_s": 199.2,
 "stdout": [
  "[*] Initializing IMF-MoPE Multi-Domain Reasoning Training on cpu...",
  "[*] Tokenizer vocabulary size: 1024",
  "[*] Train batches: 501 | Val batches: 85",
  "[*] Total IMF-MoPE Parameters: 2,453,642",
  "Step  50/300 | Train CE: 1.1291 | Bal Loss: 0.0247 | Val Loss: 1.4200 (PPL: 4.14) | 34.0s",
  "Step 100/300 | Train CE: 0.4488 | Bal Loss: 0.0250 | Val Loss: 0.6909 (PPL: 2.00) | 67.1s",
  "Step 150/300 | Train CE: 0.3835 | Bal Loss: 0.0239 | Val Loss: 0.7303 (PPL: 2.08) | 100.2s",
  "Step 200/300 | Train CE: 0.3060 | Bal Loss: 0.0225 | Val Loss: 0.6011 (PPL: 1.82) | 133.1s",
  "Step 250/300 | Train CE: 0.3146 | Bal Loss: 0.0214 | Val Loss: 0.5636 (PPL: 1.76) | 165.4s",
  "Step 300/300 | Train CE: 0.3452 | Bal Loss: 0.0216 | Val Loss: 0.6553 (PPL: 1.93) | 198.1s",
  "[+] Saved fine-tuned MoPE reasoning checkpoint to checkpoints/imf_mope_reasoning.pt"
 ]
}
~~~~~~~~

## Vol4 exp141 scaled

~~~~~~~~text
"""exp141: scripts/training/train_scaled_imf.py at d35ba31. A) parameter counts of ScaledIMFDecoderLM (imported unmodified; imports train_imf_corpus) at default configuration and with each flag, for several vocabulary sizes, on the meta device. B) the script's learning-rate lambda (extracted by ast from main) evaluated through a real LambdaLR with AdamW on a dummy parameter for the default 200 steps: the lr at the first optimiser step and the printed steps. C) one forward and backward on CPU at batch 16, seq 128, vocab 1024 with random token ids (timing only, no data). D) checkpoint dict keys written by main (read from source) versus constructor arguments. Captured run output, not committed. TinyStories data, tokenizer and loss were not available; no loss claim is made."""
import sys,types,json,ast,math,time,torch
sys.path.insert(0,"/downloads/imf");sys.path.insert(0,"/downloads/imf/scripts/training")
for n,a in (("imf.triton_unitary_ssm_kernel","fused_unitary_ssm_forward"),("imf.kernels.triton_fused_poincare_discrete_camassa_holm","triton_poincare_discrete_camassa_holm")):
    m=types.ModuleType(n);setattr(m,a,None);sys.modules[n]=m
R={}
import train_scaled_imf as S
def cnt(V,**k):
    with torch.device("meta"):
        m=S.ScaledIMFDecoderLM(V,**k)
    return sum(p.numel() for p in m.parameters())
R["A_params"]={f"V{V}":{"default":cnt(V),"higher_arity":cnt(V,use_higher_arity=True),"continuous_simplex":cnt(V,use_continuous_simplex=True)} for V in (512,1024,4096,8192)}
# B schedule
src=open("/downloads/imf/scripts/training/train_scaled_imf.py").read();tree=ast.parse(src)
main=[n for n in tree.body if isinstance(n,ast.FunctionDef) and n.name=="main"][0]
class A: train_steps=200
args=A();warm=min(500,args.train_steps//10)
def get_lr(step):
    if step<warm: return float(step)/float(max(1,warm))
    p=float(step-warm)/float(max(1,args.train_steps-warm));return 0.1+0.9*0.5*(1.0+math.cos(math.pi*p))
w=torch.nn.Parameter(torch.zeros(1));opt=torch.optim.AdamW([w],lr=1.5e-3);sch=torch.optim.lr_scheduler.LambdaLR(opt,lr_lambda=get_lr)
lrs=[];
for st in range(1,201):
    lrs.append(opt.param_groups[0]["lr"]);opt.step();sch.step()
R["B"]={"warmup_steps":warm,"lr_used_at_optimizer_step_1":lrs[0],"lr_at_step_2":lrs[1],"lr_at_step_20":lrs[19],"lr_at_step_21":lrs[20],"lr_at_step_200":lrs[199],"peak_lr_reached_at_step":int(max(range(200),key=lambda i:lrs[i]))+1,"peak":max(lrs),"printed_steps_for_200_step_run":[s for s in range(1,201) if s%500==0 or s==100 or s==1],"tokens_trained_default":200*16*128}
# C
torch.manual_seed(0)
m=S.ScaledIMFDecoderLM(1024);x=torch.randint(0,1024,(16,128));y=torch.randint(0,1024,(16,128))
t=time.perf_counter();l=torch.nn.functional.cross_entropy(m(x).view(-1,1024),y.view(-1));l.backward();R["C"]={"fwd_bwd_s":round(time.perf_counter()-t,2),"loss_random_ids":round(l.item(),3),"ln_vocab":round(math.log(1024),3),"params_V1024":sum(p.numel() for p in m.parameters())}
# D
ckpt=[n for n in ast.walk(main) if isinstance(n,ast.Dict) and any(isinstance(k,ast.Constant) and k.value=="model_state" for k in n.keys)][0]
R["D_checkpoint_keys"]=[k.value for k in ckpt.keys]
R["D_constructor_args_not_saved"]=["use_higher_arity","arity","arity_rank","use_continuous_simplex"]
json.dump(R,open("/tmp/mat/exp141_scaled.result.json","w"),indent=1);print(json.dumps(R,indent=1))
~~~~~~~~

## Vol4 exp141 scaled result

~~~~~~~~text
{
 "A_params": {
  "V512": {
   "default": 5276512,
   "higher_arity": 5795992,
   "continuous_simplex": 5721958
  },
  "V1024": {
   "default": 5407584,
   "higher_arity": 5927064,
   "continuous_simplex": 5853030
  },
  "V4096": {
   "default": 6194016,
   "higher_arity": 6713496,
   "continuous_simplex": 6639462
  },
  "V8192": {
   "default": 7242592,
   "higher_arity": 7762072,
   "continuous_simplex": 7688038
  }
 },
 "B": {
  "warmup_steps": 20,
  "lr_used_at_optimizer_step_1": 0.0,
  "lr_at_step_2": 7.500000000000001e-05,
  "lr_at_step_20": 0.001425,
  "lr_at_step_21": 0.0015,
  "lr_at_step_200": 0.00015010280576943592,
  "peak_lr_reached_at_step": 21,
  "peak": 0.0015,
  "printed_steps_for_200_step_run": [
   1,
   100
  ],
  "tokens_trained_default": 409600
 },
 "C": {
  "fwd_bwd_s": 3.75,
  "loss_random_ids": 61.531,
  "ln_vocab": 6.931,
  "params_V1024": 5407584
 },
 "D_checkpoint_keys": [
  "model_state",
  "vocab_size",
  "d_model",
  "num_heads",
  "n_layers",
  "preset",
  "tokenizer_meta"
 ],
 "D_constructor_args_not_saved": [
  "use_higher_arity",
  "arity",
  "arity_rank",
  "use_continuous_simplex"
 ]
}
~~~~~~~~

## Vol4 exp142 250m

~~~~~~~~text
"""exp142: scripts/training/train_imf_250m.py at d35ba31. Parameter counts on the meta device of IMFJointReconPredictorLM for (A) the configuration the code instantiates (d384, 6 layers, 6 heads, polytope 8, 20 experts, top-2), (B) the configuration its docstring lists (d512, 8 layers, 8 heads, polytope 12, 32 experts; top-k taken as 2), at vocabulary 4096 and 8192, with the share of parameters inside expert modules and an active-parameter estimate (non-expert plus top_k/num_experts of expert parameters). Captured run output, not committed. The training loop, data and tokenizer are absent; nothing was trained."""
import sys,types,json,torch
sys.path.insert(0,"/downloads/imf")
for n,a in (("imf.triton_unitary_ssm_kernel","fused_unitary_ssm_forward"),("imf.kernels.triton_fused_poincare_discrete_camassa_holm","triton_poincare_discrete_camassa_holm")):
    m=types.ModuleType(n);setattr(m,a,None);sys.modules[n]=m
from imf.joint_recon_predictor import IMFJointReconPredictorLM as M
def stats(V,d,L,H,P,E,k):
    with torch.device("meta"):
        m=M(vocab_size=V,d_model=d,num_layers=L,num_heads=H,polytope_dim=P,num_experts=E,top_k=k,max_seq_len=128,alpha_recon=0.2)
    tot=sum(p.numel() for p in m.parameters())
    ex=sum(p.numel() for n,p in m.named_parameters() if "expert" in n.lower())
    return {"total":tot,"expert_named_params":ex,"expert_share":round(ex/tot,4),"active_est":int(tot-ex+ex*k/E)}
R={}
for V in (4096,8192):
    R[f"code_config_V{V}"]=stats(V,384,6,6,8,20,2)
    R[f"docstring_config_V{V}"]=stats(V,512,8,8,12,32,2)
with torch.device("meta"):
    m=M(vocab_size=4096,d_model=384,num_layers=6,num_heads=6,polytope_dim=8,num_experts=20,top_k=2,max_seq_len=128,alpha_recon=0.2)
R["sample_param_names"]=[n for n,_ in m.named_parameters()][:14]
json.dump(R,open("/tmp/mat/exp142_250m.result.json","w"),indent=1);print(json.dumps(R,indent=1))
~~~~~~~~

## Vol4 exp142 250m result

~~~~~~~~text
{
 "code_config_V4096": {
  "total": 235242306,
  "expert_named_params": 212336640,
  "expert_share": 0.9026,
  "active_est": 44139330
 },
 "docstring_config_V4096": {
  "total": 855679848,
  "expert_named_params": 805306368,
  "expert_share": 0.9411,
  "active_est": 100705128
 },
 "code_config_V8192": {
  "total": 238388034,
  "expert_named_params": 212336640,
  "expert_share": 0.8907,
  "active_est": 47285058
 },
 "docstring_config_V8192": {
  "total": 859874152,
  "expert_named_params": 805306368,
  "expert_share": 0.9365,
  "active_est": 104899432
 },
 "sample_param_names": [
  "pos_embed",
  "tok_embed.weight",
  "layers.0.polytope_connector.corners",
  "layers.0.polytope_connector.grid_weight",
  "layers.0.ssm.raw_generator",
  "layers.0.ssm.log_delta",
  "layers.0.ssm.q_proj.weight",
  "layers.0.ssm.k_proj.weight",
  "layers.0.ssm.v_proj.weight",
  "layers.0.ssm.out_proj.weight",
  "layers.0.simplex_conv.core_weight",
  "layers.0.simplex_conv.in_proj.weight",
  "layers.0.simplex_conv.out_proj.weight",
  "layers.0.gauge_complex.edge_algebra"
 ]
}
~~~~~~~~

## Vol4 exp143 125m

~~~~~~~~text
"""exp143: scripts/training/train_scaled_125m_omni118.py at d35ba31 (the script that produces the teacher checkpoint used by the distillation and GRPO scripts). A) the script's own corpus calls (Omni118MasterSynthesizer seed 42, 6400 then 640 samples): unique texts, train/validation exact overlap, rows actually consumed by the 100-step loop (first 1600 rows, batch 16, index (step-1) mod num_batches), unique texts among those rows, whitespace-word stand-in for the 128-token filter. B) the same synthesizer at seed 1337 (the distillation script's seed, 3200+320 samples): overlap of its text set with the seed-42 set. C) parameter count of the script's model configuration at vocab 4096 on the meta device. D) distinct domain labels returned in 6400 samples against the 118-entry domain list. Captured run output, not committed. Tokenizer, checkpoint and GPU absent; nothing was trained."""
import sys,types,json,torch
sys.path.insert(0,"/downloads/imf");sys.path.insert(0,"/downloads/imf/scripts/training")
for n,a in (("imf.triton_unitary_ssm_kernel","fused_unitary_ssm_forward"),("imf.kernels.triton_fused_poincare_discrete_camassa_holm","triton_poincare_discrete_camassa_holm")):
    m=types.ModuleType(n);setattr(m,a,None);sys.modules[n]=m
from imf.omni_118_master_synthesizer import Omni118MasterSynthesizer as S
def corp(seed,a,b):
    s=S(seed=seed);return [x[0] for x in s.generate_corpus(num_samples=a)],[x[0] for x in s.generate_corpus(num_samples=b)]
tr,va=corp(42,6400,640);st=set(tr)
R={"A":{"n_train":len(tr),"n_val":len(va),"unique_train":len(st),"unique_val":len(set(va)),"val_in_train":sum(1 for x in va if x in st)}}
ge=lambda x:len(x.split())>=128
R["A"]["train_ge128_words"]=sum(1 for x in tr if ge(x));R["A"]["val_ge128_words"]=sum(1 for x in va if ge(x))
first=tr[:1600];R["A"]["first_1600_rows_unique"]=len(set(first));R["A"]["unique_texts_never_in_first_1600"]=len(st-set(first))
# rows consumed if all rows survive (upper bound): steps 1..100, batch 16
R["A"]["rows_consumed_upper_bound"]=100*16
tr2,va2=corp(1337,3200,320);s2=set(tr2)|set(va2)
R["B"]={"seed1337_unique_all":len(s2),"seed42_unique_all":len(st|set(va)),"intersection":len(s2&(st|set(va))),"seed1337_texts_not_in_seed42":len(s2-(st|set(va)))}
from train_flagship_omnilm_mope import IMFOmniLMMoPE
with torch.device("meta"):
    m=IMFOmniLMMoPE(vocab_size=4096,d_model=256,num_layers=4,num_heads=8,polytope_dim=5,num_experts=32,top_k=4,max_seq_len=128,alpha_recon=0.3)
R["C_params_V4096"]=sum(p.numel() for p in m.parameters())
json.dump(R,open("/tmp/mat/exp143_125m.result.json","w"),indent=1);print(json.dumps(R,indent=1))
# D labels
import collections
s=S(seed=42);c=s.generate_corpus(num_samples=6400)
lab=collections.Counter(x[1] for x in c)
R["D"]={"distinct_labels_in_6400_samples":len(lab),"distinct_label_text_pairs":len({(x[0],x[1]) for x in c}),"domain_list_length_in_source":118,"top_labels":lab.most_common(6)}
json.dump(R,open("/tmp/mat/exp143_125m.result.json","w"),indent=1);print(json.dumps(R["D"],indent=1))
~~~~~~~~

## Vol4 exp143 125m result

~~~~~~~~text
{
 "A": {
  "n_train": 6400,
  "n_val": 640,
  "unique_train": 38,
  "unique_val": 38,
  "val_in_train": 640,
  "train_ge128_words": 103,
  "val_ge128_words": 15,
  "first_1600_rows_unique": 38,
  "unique_texts_never_in_first_1600": 0,
  "rows_consumed_upper_bound": 1600
 },
 "B": {
  "seed1337_unique_all": 38,
  "seed42_unique_all": 38,
  "intersection": 38,
  "seed1337_texts_not_in_seed42": 0
 },
 "C_params_V4096": 109296740,
 "D": {
  "distinct_labels_in_6400_samples": 20,
  "distinct_label_text_pairs": 38,
  "domain_list_length_in_source": 118,
  "top_labels": [
   [
    "quantum_math_density_matrices",
    3015
   ],
   [
    "os_macos_darwin_mach_xpc",
    241
   ],
   [
    "neuro_biophysical_hodgkin_huxley",
    224
   ],
   [
    "math_optimal_transport_wasserstein",
    224
   ],
   [
    "os_windows_server_ad_powershell",
    224
   ],
   [
    "os_windows_win32_internals",
    216
   ]
  ]
 }
}
~~~~~~~~

## Vol4 exp144 lie

~~~~~~~~text
"""exp144: scripts/training/train_235m_lie_riemannian.py at d35ba31 with imf/lie_riemannian_adamw.py. A) on the meta device, the model the script builds (d384, 6 layers, 20 experts, top-2): the script's partition rule (lines 86-95) versus the optimiser's own per-tensor rule (square 2D, size <= 64): which tensors fall into each, with shapes and counts. B) on CPU with a small real copy of the same class (d64, 2 layers, 4 experts), 3 optimiser steps of the script's group setup on random grads: whether the optimiser's int8/uint8 state tensors and the float fallback state both exist after a step, bytes per parameter of optimiser state, and whether singular values of a square <=64 tensor stay constant under the geodesic update. C) is_rotator group flag use: grep of the optimiser file. Captured run output, not committed. Triton kernel modules and the 8-bit kernel module are stubbed with None (CPU path only); the CUDA kernel path was not exercised. The 235M loop, data and tokenizer are absent."""
import sys,types,json,torch,re
sys.path.insert(0,"/downloads/imf")
for n,a in (("imf.triton_unitary_ssm_kernel","fused_unitary_ssm_forward"),("imf.kernels.triton_fused_poincare_discrete_camassa_holm","triton_poincare_discrete_camassa_holm")):
    m=types.ModuleType(n);setattr(m,a,None);sys.modules[n]=m
m=types.ModuleType("imf.cut_rsi_8bit_adamw");m.dequantize_and_step_kernel=None;sys.modules["imf.cut_rsi_8bit_adamw"]=m
from imf.joint_recon_predictor import IMFJointReconPredictorLM as M
def classify(m):
    script_rot=[];script_gen=[];opt_rot=[]
    for name,p in m.named_parameters():
        if "raw_generator" in name or ("corners" in name and p.dim()==2 and p.size(0)==p.size(1)): script_rot.append((name,tuple(p.shape)))
        elif p.dim()==2 and p.size(0)==p.size(1) and p.size(0)<=64: script_rot.append((name,tuple(p.shape)))
        else: script_gen.append(name)
        if p.ndim==2 and p.size(0)==p.size(1) and p.size(0)<=64: opt_rot.append((name,tuple(p.shape)))
    return script_rot,script_gen,opt_rot
R={}
with torch.device("meta"):
    m=M(vocab_size=4096,d_model=384,num_layers=6,num_heads=6,polytope_dim=8,num_experts=20,top_k=2,max_seq_len=128,alpha_recon=0.2)
sr,sg,orr=classify(m)
R["A"]={"script_rotator_tensors":len(sr),"script_general_tensors":len(sg),"optimizer_rule_matches_tensors":len(orr),
"script_rotators_not_matched_by_optimizer_rule":[x for x in sr if x not in orr][:6],"n_script_rotators_not_matched":len([x for x in sr if x not in orr]),
"optimizer_matches_not_in_script_rotators":[x for x in orr if x not in sr][:6],
"script_rotator_shapes":sorted({s for _,s in sr}),"optimizer_match_names_sample":orr[:6]}
# B small real
torch.manual_seed(0)
sm=M(vocab_size=256,d_model=64,num_layers=2,num_heads=4,polytope_dim=8,num_experts=4,top_k=2,max_seq_len=32,alpha_recon=0.2)
from imf.lie_riemannian_adamw import LieRiemannianAdamW
rot=[];gen=[]
for name,p in sm.named_parameters():
    if "raw_generator" in name or ("corners" in name and p.dim()==2 and p.size(0)==p.size(1)): rot.append(p)
    elif p.dim()==2 and p.size(0)==p.size(1) and p.size(0)<=64: rot.append(p)
    else: gen.append(p)
opt=LieRiemannianAdamW([{"params":rot,"is_rotator":True,"lr":1e-3,"weight_decay":0.0},{"params":gen,"is_rotator":False,"lr":1e-3,"weight_decay":0.01}],betas=(0.9,0.95))
sq=[p for p in sm.parameters() if p.ndim==2 and p.size(0)==p.size(1) and p.size(0)<=64]
sv0=[torch.linalg.svdvals(p.detach().double()) for p in sq[:3]]
for _ in range(3):
    opt.zero_grad()
    for p in sm.parameters(): p.grad=torch.randn_like(p)*0.1
    opt.step()
sv1=[torch.linalg.svdvals(p.detach().double()) for p in sq[:3]]
R["B"]={"n_square_le64_tensors_in_small_model":len(sq),"max_abs_sv_change_over_3_steps":[float((a-b).abs().max()) for a,b in zip(sv0,sv1)],"shapes":[tuple(p.shape) for p in sq[:3]]}
nb=lambda t:t.numel()*t.element_size()
q=f=0;both=0;nparam=0
for p in sm.parameters():
    s=opt.state.get(p,{})
    if "m_q" in s:
        nparam+=p.numel();q+=sum(nb(s[k]) for k in("m_q","m_scales","v_q","v_scales"))
        if "m_cpu" in s: both+=1;f+=nb(s["m_cpu"])+nb(s["v_cpu"])
R["B"].update({"tensors_with_int8_state":sum(1 for p in sm.parameters() if "m_q" in opt.state.get(p,{})),"tensors_with_int8_and_float_fallback_state":both,"params_in_those_tensors":nparam,"int8_state_bytes_per_param":round(q/max(nparam,1),3),"float_fallback_state_bytes_per_param":round(f/max(nparam,1),3)})
src=open("/downloads/imf/imf/lie_riemannian_adamw.py").read()
R["C"]={"is_rotator_mentions_in_optimizer_file":len(re.findall("is_rotator",src))}
json.dump(R,open("/tmp/mat/exp144_lie.result.json","w"),indent=1);print(json.dumps(R,indent=1))
~~~~~~~~

## Vol4 exp144 lie result

~~~~~~~~text
{
 "A": {
  "script_rotator_tensors": 12,
  "script_general_tensors": 545,
  "optimizer_rule_matches_tensors": 6,
  "script_rotators_not_matched_by_optimizer_rule": [
   [
    "layers.0.ssm.raw_generator",
    [
     6,
     64,
     64
    ]
   ],
   [
    "layers.1.ssm.raw_generator",
    [
     6,
     64,
     64
    ]
   ],
   [
    "layers.2.ssm.raw_generator",
    [
     6,
     64,
     64
    ]
   ],
   [
    "layers.3.ssm.raw_generator",
    [
     6,
     64,
     64
    ]
   ],
   [
    "layers.4.ssm.raw_generator",
    [
     6,
     64,
     64
    ]
   ],
   [
    "layers.5.ssm.raw_generator",
    [
     6,
     64,
     64
    ]
   ]
  ],
  "n_script_rotators_not_matched": 6,
  "optimizer_matches_not_in_script_rotators": [],
  "script_rotator_shapes": [
   [
    6,
    64,
    64
   ],
   [
    9,
    9
   ]
  ],
  "optimizer_match_names_sample": [
   [
    "layers.0.polytope_connector.grid_weight",
    [
     9,
     9
    ]
   ],
   [
    "layers.1.polytope_connector.grid_weight",
    [
     9,
     9
    ]
   ],
   [
    "layers.2.polytope_connector.grid_weight",
    [
     9,
     9
    ]
   ],
   [
    "layers.3.polytope_connector.grid_weight",
    [
     9,
     9
    ]
   ],
   [
    "layers.4.polytope_connector.grid_weight",
    [
     9,
     9
    ]
   ],
   [
    "layers.5.polytope_connector.grid_weight",
    [
     9,
     9
    ]
   ]
  ]
 },
 "B": {
  "n_square_le64_tensors_in_small_model": 20,
  "max_abs_sv_change_over_3_steps": [
   1.685493734859822e-08,
   1.1847070036097307e-06,
   1.0292773207076777e-06
  ],
  "shapes": [
   [
    9,
    9
   ],
   [
    64,
    64
   ],
   [
    64,
    64
   ]
  ],
  "tensors_with_int8_state": 77,
  "tensors_with_int8_and_float_fallback_state": 77,
  "params_in_those_tensors": 565040,
  "int8_state_bytes_per_param": 2.063,
  "float_fallback_state_bytes_per_param": 8.0
 },
 "C": {
  "is_rotator_mentions_in_optimizer_file": 0
 }
}
~~~~~~~~

## Vol4 exp145 ddp

~~~~~~~~text
"""exp145: scripts/training/train_distributed_imf.py at d35ba31, executed through its own main() on CPU in a scratch directory (/tmp/run165; the script reads data/ and writes checkpoints/ relative to cwd). Inputs are SYNTHETIC: a generated word stream, a tokenizer trained on it by the repository's BPETokenizer, and encoded token tensors of chosen length; they stand in for the absent TinyStories files and carry no information about real data. Cases: (1) corpus of 40,000 tokens; (2) 50,320 tokens with --steps 1000, so the script's 50,000-token validation carve-out leaves 320 training tokens; (3) 120,000 tokens, --steps 30. Also: (4) setup_ddp with RANK/WORLD_SIZE/LOCAL_RANK set on a machine without CUDA; (5) parameter count of the default model. Triton kernel modules stubbed with None for this experiment only. Captured run output, not committed."""
import sys,types,io,contextlib,json,os,runpy,random,torch,importlib
sys.path.insert(0,"/downloads/imf");sys.path.insert(0,"/downloads/imf/scripts/training")
for n,a in (("imf.triton_unitary_ssm_kernel","fused_unitary_ssm_forward"),("imf.kernels.triton_fused_poincare_discrete_camassa_holm","triton_poincare_discrete_camassa_holm")):
    m=types.ModuleType(n);setattr(m,a,None);sys.modules[n]=m
os.makedirs("data",exist_ok=True);os.makedirs("checkpoints",exist_ok=True)
from imf.bpe_tokenizer import BPETokenizer
random.seed(0);words=[f"w{i}" for i in range(60)]
text=" ".join(random.choice(words) for _ in range(40000))
tk=BPETokenizer();tk.train(text,target_vocab_size=300,min_freq=2);tk.save("data/tinystories_bpe.json")
ids=tk.encode(text*5)
R={"vocab":tk.vocab_size,"synthetic_tokens_available":len(ids)}
import train_distributed_imf as D
def run(ntok,steps):
    torch.save(torch.tensor(ids[:ntok],dtype=torch.long),"data/tinystories_sample.pt")
    if os.path.exists("checkpoints/imf_omni_lm_ddp.pt"): os.remove("checkpoints/imf_omni_lm_ddp.pt")
    sys.argv=["x","--steps",str(steps),"--batch-size","8"]
    buf=io.StringIO();err=None
    try:
        with contextlib.redirect_stdout(buf): D.main()
    except Exception as e: err=repr(e)[:200]
    ck=None
    if os.path.exists("checkpoints/imf_omni_lm_ddp.pt"):
        c=torch.load("checkpoints/imf_omni_lm_ddp.pt",weights_only=False);ck={"saved_step_field":c["step"]}
    return {"ntok":ntok,"requested_steps":steps,"error":err,"stdout":[l[:150] for l in buf.getvalue().splitlines()][-5:],"checkpoint":ck}
if len(ids)<120000:
    R["note"]="ids shorter than needed"
R["case1_40000"]=run(40000,30)
R["case2_50320"]=run(50320,1000)
R["case3_120000"]=run(min(len(ids),120000),30)
# 4 setup_ddp
os.environ.update({"RANK":"0","WORLD_SIZE":"2","LOCAL_RANK":"0"})
try: D.setup_ddp();R["case4"]="no error"
except Exception as e: R["case4"]=repr(e)[:200]
for k in ("RANK","WORLD_SIZE","LOCAL_RANK"): os.environ.pop(k)
from train_omni_lm import IMFOmniLM
with torch.device("meta"):
    mm=IMFOmniLM(vocab_size=tk.vocab_size,d_model=128,num_heads=4,n_layers=2,polytope_dim=10,conv_rank=32,conv_window=6,use_triton_ssm=False)
R["case5_params_default_config"]=sum(p.numel() for p in mm.parameters())
json.dump(R,open("/tmp/mat/exp145_ddp.result.json","w"),indent=1);print(json.dumps(R,indent=1))
~~~~~~~~

## Vol4 exp145 ddp result

~~~~~~~~text
{
 "vocab": 91,
 "synthetic_tokens_available": 200004,
 "case1_40000": {
  "ntok": 40000,
  "requested_steps": 30,
  "error": "ValueError('__len__() should return >= 0')",
  "stdout": [
   "===========================================================================",
   "Distributed Data Parallel (DDP) Multi-GPU Training Harness for IMF-OmniLM",
   "World Size: 1 GPUs | Process Local Rank: 0 on cpu",
   "==========================================================================="
  ],
  "checkpoint": null
 },
 "case2_50320": {
  "ntok": 50320,
  "requested_steps": 1000,
  "error": null,
  "stdout": [
   "  Step  100/1000 | Loss: 0.1277 | Perplexity: 1.14",
   "  Step  200/1000 | Loss: 0.0670 | Perplexity: 1.07",
   "  Step  300/1000 | Loss: 0.0491 | Perplexity: 1.05",
   "[\u2713] Distributed Training completed in 44.56s (44.56 ms/step)",
   "[\u2713] Saved DDP checkpoint to checkpoints/imf_omni_lm_ddp.pt"
  ],
  "checkpoint": {
   "saved_step_field": 1000
  }
 },
 "case3_120000": {
  "ntok": 120000,
  "requested_steps": 30,
  "error": null,
  "stdout": [
   "World Size: 1 GPUs | Process Local Rank: 0 on cpu",
   "===========================================================================",
   "  Step   30/30 | Loss: 6.0173 | Perplexity: 410.46",
   "[\u2713] Distributed Training completed in 4.38s (146.10 ms/step)",
   "[\u2713] Saved DDP checkpoint to checkpoints/imf_omni_lm_ddp.pt"
  ],
  "checkpoint": {
   "saved_step_field": 30
  }
 },
 "case4": "AttributeError(\"module 'torch._C' has no attribute '_cuda_setDevice'\")",
 "case5_params_default_config": 664528
}
~~~~~~~~

## Vol4 exp146 synth

~~~~~~~~text
"""exp146: all synthetic-corpus generators in imf/ at d35ba31, each called as its generate_corpus(num_samples=N) with seed 42 (default constructor otherwise; N=12800 as the 100-domain flagship script uses, 2000 for the three that are slow or small if needed), recording unique texts, unique labels, unique (text,label) pairs, median and 90th-percentile whitespace-word length, maximum text length in characters and words, share with >=256 words (stand-in for the flagship script's 256-token filter; the repository's BPE encode starts from characters, so token count is at most character count if its pre-tokenizer does not add ids, a reading not tested here), and whether a second call on the same object returns texts already seen. Also the 100-domain flagship script's config parameter count at vocab 4096 (meta). Captured run output, not committed. Generators that failed to import or construct are listed with the error."""
import sys,types,json,importlib,collections,statistics,torch
sys.path.insert(0,"/downloads/imf");sys.path.insert(0,"/downloads/imf/scripts/training")
for n,a in (("imf.triton_unitary_ssm_kernel","fused_unitary_ssm_forward"),("imf.kernels.triton_fused_poincare_discrete_camassa_holm","triton_poincare_discrete_camassa_holm")):
    m=types.ModuleType(n);setattr(m,a,None);sys.modules[n]=m
G=[("omni_100_master_synthesizer","Omni100MasterSynthesizer"),("omni_118_master_synthesizer","Omni118MasterSynthesizer"),("omni_64_multidomain_synthesizer","Omni64DomainSynthesizer"),("omni_48_multidomain_synthesizer","OmniPolytopeDomainSynthesizer"),("omni_32_multidomain_synthesizer","OmniPolytopeDomainSynthesizer"),("mega_multidomain_synthesizer","MegaDomainSynthesizer"),("aether_multidomain_synthesizer","AetherMultiDomainSynthesizer"),("universal_multidomain_synthesizer","UniversalMultiDomainSynthesizer"),("benchmark_master_synthesizer","BenchmarkMasterSynthesizer"),("synthetic_reasoning_corpus","MultiDomainCorpusSynthesizer")]
R={}
for mod,cls in G:
    key=f"{mod}.{cls}"
    try:
        C=getattr(importlib.import_module("imf."+mod),cls)
        s=C(seed=42);a=s.generate_corpus(num_samples=12800);b=s.generate_corpus(num_samples=1280)
        t=[x[0] for x in a];l=[x[1] for x in a];w=sorted(len(x.split()) for x in t);st=set(t)
        R[key]={"n":len(t),"unique_texts":len(st),"unique_labels":len(set(l)),"unique_pairs":len(set(zip(t,l))),"max_chars":max(len(x) for x in t),"max_words":w[-1],"median_words":w[len(w)//2],"p90_words":w[int(len(w)*.9)],"share_ge256_words":round(sum(1 for x in w if x>=256)/len(w),4),"second_call_texts_in_first":sum(1 for x in b if x[0] in st),"second_call_n":len(b)}
    except Exception as e: R[key]={"error":repr(e)[:160]}
try:
    from train_flagship_omnilm_mope import IMFOmniLMMoPE
    with torch.device("meta"):
        m=IMFOmniLMMoPE(vocab_size=4096,d_model=128,num_layers=2,num_heads=4,polytope_dim=5,num_experts=32,top_k=4,max_seq_len=256,alpha_recon=0.3)
    R["flagship100_params_V4096"]=sum(p.numel() for p in m.parameters())
except Exception as e: R["flagship100_params_error"]=repr(e)[:200]
json.dump(R,open("/tmp/mat/exp146_synth.result.json","w"),indent=1)
for k,v in R.items(): print(k,v)
~~~~~~~~

## Vol4 exp146 synth result

~~~~~~~~text
{
 "omni_100_master_synthesizer.Omni100MasterSynthesizer": {
  "n": 12800,
  "unique_texts": 19,
  "unique_labels": 10,
  "unique_pairs": 19,
  "max_chars": 1072,
  "max_words": 113,
  "median_words": 54,
  "p90_words": 75,
  "share_ge256_words": 0.0,
  "second_call_texts_in_first": 1280,
  "second_call_n": 1280
 },
 "omni_118_master_synthesizer.Omni118MasterSynthesizer": {
  "n": 12800,
  "unique_texts": 38,
  "unique_labels": 20,
  "unique_pairs": 38,
  "max_chars": 1304,
  "max_words": 143,
  "median_words": 54,
  "p90_words": 97,
  "share_ge256_words": 0.0,
  "second_call_texts_in_first": 1280,
  "second_call_n": 1280
 },
 "omni_64_multidomain_synthesizer.Omni64DomainSynthesizer": {
  "n": 12800,
  "unique_texts": 64,
  "unique_labels": 64,
  "unique_pairs": 64,
  "max_chars": 449,
  "max_words": 54,
  "median_words": 20,
  "p90_words": 37,
  "share_ge256_words": 0.0,
  "second_call_texts_in_first": 1280,
  "second_call_n": 1280
 },
 "omni_48_multidomain_synthesizer.OmniPolytopeDomainSynthesizer": {
  "n": 12800,
  "unique_texts": 48,
  "unique_labels": 48,
  "unique_pairs": 48,
  "max_chars": 327,
  "max_words": 68,
  "median_words": 24,
  "p90_words": 50,
  "share_ge256_words": 0.0,
  "second_call_texts_in_first": 1280,
  "second_call_n": 1280
 },
 "omni_32_multidomain_synthesizer.OmniPolytopeDomainSynthesizer": {
  "n": 12800,
  "unique_texts": 32,
  "unique_labels": 32,
  "unique_pairs": 32,
  "max_chars": 227,
  "max_words": 42,
  "median_words": 18,
  "p90_words": 32,
  "share_ge256_words": 0.0,
  "second_call_texts_in_first": 1280,
  "second_call_n": 1280
 },
 "mega_multidomain_synthesizer.MegaDomainSynthesizer": {
  "n": 12800,
  "unique_texts": 623,
  "unique_labels": 16,
  "unique_pairs": 623,
  "max_chars": 528,
  "max_words": 80,
  "median_words": 56,
  "p90_words": 72,
  "share_ge256_words": 0.0,
  "second_call_texts_in_first": 1218,
  "second_call_n": 1280
 },
 "aether_multidomain_synthesizer.AetherMultiDomainSynthesizer": {
  "n": 12800,
  "unique_texts": 4276,
  "unique_labels": 4,
  "unique_pairs": 4276,
  "max_chars": 425,
  "max_words": 72,
  "median_words": 41,
  "p90_words": 72,
  "share_ge256_words": 0.0,
  "second_call_texts_in_first": 890,
  "second_call_n": 1280
 },
 "universal_multidomain_synthesizer.UniversalMultiDomainSynthesizer": {
  "n": 12800,
  "unique_texts": 1927,
  "unique_labels": 11,
  "unique_pairs": 1927,
  "max_chars": 550,
  "max_words": 78,
  "median_words": 42,
  "p90_words": 72,
  "share_ge256_words": 0.0,
  "second_call_texts_in_first": 1103,
  "second_call_n": 1280
 },
 "benchmark_master_synthesizer.BenchmarkMasterSynthesizer": {
  "n": 12800,
  "unique_texts": 13,
  "unique_labels": 7,
  "unique_pairs": 13,
  "max_chars": 970,
  "max_words": 113,
  "median_words": 54,
  "p90_words": 90,
  "share_ge256_words": 0.0,
  "second_call_texts_in_first": 1280,
  "second_call_n": 1280
 },
 "synthetic_reasoning_corpus.MultiDomainCorpusSynthesizer": {
  "n": 12800,
  "unique_texts": 2926,
  "unique_labels": 3,
  "unique_pairs": 2926,
  "max_chars": 441,
  "max_words": 72,
  "median_words": 55,
  "p90_words": 72,
  "share_ge256_words": 0.0,
  "second_call_texts_in_first": 1024,
  "second_call_n": 1280
 },
 "flagship100_params_V4096": 14603050
}
~~~~~~~~

## Vol4 exp147 omnilm

~~~~~~~~text
"""exp147: scripts/training/train_omni_lm.py at d35ba31, its own train_omni_lm() executed on CPU in a scratch directory (/tmp/run167) on SYNTHETIC inputs (a generated word stream tokenised by the repository's BPETokenizer, vocab 91; no information about real text). A) one run with 120,000 tokens, steps 20, batch 16, seq 128, d128, 4 heads, 2 layers (smaller than the script default so it fits the tool time limit): printed progress rows and the ETA arithmetic versus total wall time. B) parameter counts of the default model on the meta device at vocab 1024/4096/8192. C) a corpus of 300 tokens (n_val rule). Triton modules stubbed with None for this experiment only. Captured run output, not committed."""
import sys,types,io,contextlib,json,os,random,time,torch
sys.path.insert(0,"/downloads/imf");sys.path.insert(0,"/downloads/imf/scripts/training")
for n,a in (("imf.triton_unitary_ssm_kernel","fused_unitary_ssm_forward"),("imf.kernels.triton_fused_poincare_discrete_camassa_holm","triton_poincare_discrete_camassa_holm")):
    m=types.ModuleType(n);setattr(m,a,None);sys.modules[n]=m
from pathlib import Path
import train_omni_lm as T
from imf.bpe_tokenizer import BPETokenizer
os.makedirs("data",exist_ok=True);random.seed(0)
text=" ".join(random.choice([f"w{i}" for i in range(60)]) for _ in range(40000))
tk=BPETokenizer();tk.train(text,target_vocab_size=300,min_freq=2);tk.save("data/v.json");ids=tk.encode(text*5)
R={"vocab":tk.vocab_size}
def run(n,steps):
    torch.save(torch.tensor(ids[:n],dtype=torch.long),"data/c.pt")
    buf=io.StringIO();err=None;t=time.time()
    try:
        with contextlib.redirect_stdout(buf): T.train_omni_lm(Path("data/c.pt"),Path("data/v.json"),Path("ck/o.pt"),steps=steps,d_model=128,num_heads=4,n_layers=2,device_str="cpu")
    except Exception as e: err=repr(e)[:200]
    return {"ntok":n,"steps":steps,"error":err,"wall_s":round(time.time()-t,1),"stdout":[l[:130] for l in buf.getvalue().splitlines() if l.strip()][-12:]}
R["A"]=run(120000,20)
R["C"]=run(300,20)
def cnt(V):
    with torch.device("meta"): m=T.IMFOmniLM(V)
    return sum(p.numel() for p in m.parameters())
R["B"]={f"V{V}":cnt(V) for V in (1024,4096,8192)}
if os.path.exists("ck/o.pt"):
    c=torch.load("ck/o.pt",weights_only=False);R["ckpt_keys"]=sorted(c.keys())
json.dump(R,open("/tmp/mat/exp147_omnilm.result.json","w"),indent=1);print(json.dumps(R,indent=1))
~~~~~~~~

## Vol4 exp147 omnilm result

~~~~~~~~text
{
 "vocab": 91,
 "A": {
  "ntok": 120000,
  "steps": 20,
  "error": null,
  "wall_s": 14.0,
  "stdout": [
   "[*] Training IMF-OmniLM on cpu (CPU)",
   "[*] Loaded BPE Tokenizer: vocab_size = 91",
   "[*] Corpus loaded: 114,000 train tokens, 6,000 val tokens",
   "[*] Model instantiated: 664,528 parameters (2.53 MB)",
   "======================================================================",
   "Step     | Train Loss   | Train PPL    | ms/step    | ETA       ",
   "======================================================================",
   "20       | 6.1826       | 484.27       | 509.0      | 0.0      s",
   "======================================================================",
   "[\u2713] Pretraining completed in 10.54s (527.21 ms/step average)",
   "[\u2605] Final Validation Loss: 5.7352 | Validation Perplexity: 309.59",
   "[\u2713] Saved production checkpoint to ck/o.pt"
  ]
 },
 "C": {
  "ntok": 300,
  "steps": 20,
  "error": "RuntimeError(\"random_ expects 'from' to be less than 'to', but got from=0 >= to=-114\")",
  "wall_s": 10.4,
  "stdout": [
   "[*] Training IMF-OmniLM on cpu (CPU)",
   "[*] Loaded BPE Tokenizer: vocab_size = 91",
   "[*] Corpus loaded: 285 train tokens, 15 val tokens",
   "[*] Model instantiated: 664,528 parameters (2.53 MB)",
   "======================================================================",
   "Step     | Train Loss   | Train PPL    | ms/step    | ETA       ",
   "======================================================================",
   "20       | 0.3715       | 1.45         | 501.6      | 0.0      s",
   "======================================================================",
   "[\u2713] Pretraining completed in 10.04s (502.05 ms/step average)"
  ]
 },
 "B": {
  "V1024": 5360816,
  "V4096": 6147248,
  "V8192": 7195824
 },
 "ckpt_keys": [
  "d_model",
  "model_state_dict",
  "n_layers",
  "num_heads",
  "step",
  "val_loss",
  "val_ppl",
  "vocab_size"
 ]
}
~~~~~~~~

## Vol4 exp148 fluency

~~~~~~~~text
"""exp148: scripts/training/train_hybrid_fluency_lm.py at d35ba31, static read plus two measurements: (A) parameter count of the script's model on the meta device at the tokenizer's vocab size; (B) character-proportional position of the 95/5 split in the committed corpus text file and which source markers fall after it (character proxy, token tensor not committed). Triton stubbed for this experiment only. Captured run output, not committed."""
import torch,json,sys,types
for n,a in (("imf.triton_unitary_ssm_kernel","fused_unitary_ssm_forward"),("imf.kernels.triton_fused_poincare_discrete_camassa_holm","triton_poincare_discrete_camassa_holm")):
    m=types.ModuleType(n);setattr(m,a,None);sys.modules[n]=m
sys.path.insert(0,"/downloads/imf")
from imf.joint_recon_predictor import IMFJointReconPredictorLM
out={}
from imf.code_bpe_tokenizer import CodeBPETokenizer
tk=CodeBPETokenizer.load("/downloads/imf/checkpoints/hybrid_bpe_tokenizer_4k.json");out["tok_vocab"]=len(tk.vocab)
for V in (len(tk.vocab),):
    with torch.device("meta"):
        m=IMFJointReconPredictorLM(vocab_size=V,d_model=384,num_layers=4,num_heads=6,polytope_dim=8,num_experts=16,top_k=2,max_seq_len=128,alpha_recon=0.2)
    out[f"params_V{V}"]=sum(p.numel() for p in m.parameters())
import re
t=open("/downloads/imf/data/frontier_corpus/frontier_technical_corpus.txt",encoding="utf-8").read();N=len(t)
ms=[m.start() for m in re.finditer(r"/\* Source: ",t)]
out.update(chars=N,markers=len(ms),first_marker_frac=ms[0]/N,cut_char=int(.95*N),markers_after_cut=sum(p>=int(.95*N) for p in ms),compendium_share=(N-ms[0])/N)
json.dump(out,open("/tmp/mat/exp148_fluency.result.json","w"),indent=1);print(out)
~~~~~~~~

## Vol4 exp148 fluency result

~~~~~~~~text
{
 "tok_vocab": 4096,
 "params_V4096": 129772972,
 "chars": 41850571,
 "markers": 58,
 "first_marker_frac": 0.9904596761654698,
 "cut_char": 39758042,
 "markers_after_cut": 58,
 "compendium_share": 0.009540323834530238
}
~~~~~~~~

## Vol4 exp149 imfcorpus

~~~~~~~~text
"""exp149: scripts/training/train_imf_corpus.py at d35ba31. A) import and data-path checks against the repository layout (script imported from its committed location; load_dataset called there). B) parameter counts of both models at an ASSUMED character vocabulary of 65 (the usual TinyShakespeare size, not measured here because the corpus is not in the repository) and at the synthetic vocabulary. C) the script's own run_benchmark(train_steps=20) executed on CPU from a scratch copy whose data/ folder holds a SYNTHETIC generated text (vocab 14; no information about real text), summary and checkpoint branch captured. Triton stubbed for this experiment only. Captured run output, not committed."""
import sys,types,io,contextlib,json,os,random,shutil,torch
for n,a in (("imf.triton_unitary_ssm_kernel","fused_unitary_ssm_forward"),("imf.kernels.triton_fused_poincare_discrete_camassa_holm","triton_poincare_discrete_camassa_holm")):
    m=types.ModuleType(n);setattr(m,a,None);sys.modules[n]=m
sys.path.insert(0,"/downloads/imf");sys.path.insert(0,"/downloads/imf/scripts/training")
out={}
import train_imf_corpus as T
try: T.load_dataset()
except Exception as e: out["A_load_dataset_in_repo_location"]=f"{type(e).__name__}: {e}"
out["A_script_dir_has_data"]=os.path.isdir("/downloads/imf/scripts/training/data")
out["A_root_has_tinyshakespeare"]=os.path.exists("/downloads/imf/data/tinyshakespeare.txt")
import subprocess
r=subprocess.run([sys.executable,"-c","import sys;sys.path=[p for p in sys.path if 'scripts' not in p];sys.path.insert(0,'/downloads/imf');import types\nfor n,a in ((\"imf.triton_unitary_ssm_kernel\",\"fused_unitary_ssm_forward\"),(\"imf.kernels.triton_fused_poincare_discrete_camassa_holm\",\"triton_poincare_discrete_camassa_holm\")):\n m=types.ModuleType(n);setattr(m,a,None);sys.modules[n]=m\nimport train_imf_corpus"],capture_output=True,text=True,cwd="/downloads/imf")
out["A_root_import_chat_imf_style"]=(r.stderr.strip().splitlines() or ["ok"])[-1]
for V in (65,30):
    with torch.device("meta"):
        b=T.BaselineTransformerLM(V);i=T.IMFMultiHeadLM(V)
    out[f"B_params_V{V}"]={"baseline":sum(p.numel() for p in b.parameters()),"imf":sum(p.numel() for p in i.parameters())}
words=["alpha","beta","gamma","delta","omega","sigma"];random.seed(0)
open("/tmp/run169/data/tinyshakespeare.txt","w").write(" ".join(random.choice(words) for _ in range(40000)))
shutil.copy("/downloads/imf/scripts/training/train_imf_corpus.py","/tmp/run169/train_imf_corpus.py")
sys.path.insert(0,"/tmp/run169");sys.modules.pop("train_imf_corpus")
import train_imf_corpus as S
buf=io.StringIO()
with contextlib.redirect_stdout(buf): S.run_benchmark(train_steps=20,save_checkpoint="/tmp/run169/ck/imf.pt")
out["C_stdout"]=buf.getvalue().splitlines()
ck=torch.load("/tmp/run169/ck/imf.pt",weights_only=False)
out["C_ckpt_keys"]=sorted(ck.keys());out["C_tokenizer_meta"]=str({k:(None if v is None else type(v).__name__) for k,v in ck["tokenizer_meta"].items()})
out["C_summary_header_hardcoded_150_steps"]=any("150 steps on 1.1M token corpus" in l for l in out["C_stdout"])
json.dump(out,open("/tmp/mat/exp149_imfcorpus.result.json","w"),indent=1)
for k,v in out.items():
    if k!="C_stdout": print(k,v)
print("\n".join(out["C_stdout"][-12:]))
~~~~~~~~

## Vol4 exp149 imfcorpus result

~~~~~~~~text
{
 "A_load_dataset_in_repo_location": "FileNotFoundError: Missing /downloads/imf/scripts/training/data/tinyshakespeare.txt",
 "A_script_dir_has_data": false,
 "A_root_has_tinyshakespeare": false,
 "A_root_import_chat_imf_style": "ModuleNotFoundError: No module named 'train_imf_corpus'",
 "B_params_V65": {
  "baseline": 865536,
  "imf": 656432
 },
 "B_params_V30": {
  "baseline": 861056,
  "imf": 651952
 },
 "C_stdout": [
  "=====================================================================================",
  "PRETRAINING COMPARISON: Standard Transformer vs IMF Multi-Head SAVG (Character) on cpu",
  "=====================================================================================",
  "[*] Dataset: TinyShakespeare (Train: 209,931 tokens, Val: 23,326 tokens)",
  "[*] Vocabulary: 14 unique tokens",
  "",
  "[*] Training Standard Causal Transformer (SDPA) (859,008 parameters)...",
  "  Step   1/20 | Train Loss: 120.0956",
  "  [+] Val Loss: 1.1610 | Val Perplexity: 3.19 | Time: 1997.8 ms (99.89 ms/step)",
  "",
  "[*] Training IMF Multi-Head SAVG (Polytope 10D) (649,904 parameters)...",
  "  Step   1/20 | Train Loss: 28.7893",
  "  [+] Val Loss: 1.3376 | Val Perplexity: 3.81 | Time: 10020.5 ms (501.03 ms/step)",
  "  [+] Saved trained checkpoint to /tmp/run169/ck/imf.pt",
  "",
  "===============================================================================================",
  "PRETRAINING BENCHMARK SUMMARY (150 steps on 1.1M token corpus)",
  "===============================================================================================",
  "Model Architecture                       | Params     | Train Loss | Val Loss   | Val PPL    | Step Time ",
  "-----------------------------------------------------------------------------------------------",
  "Standard Causal Transformer (SDPA)       |    859,008 |     1.1576 |     1.1610 |       3.19 |   99.89 ms",
  "IMF Multi-Head SAVG (Polytope 10D)       |    649,904 |     1.4079 |     1.3376 |       3.81 |  501.03 ms",
  "==============================================================================================="
 ],
 "C_ckpt_keys": [
  "d_model",
  "model_state",
  "n_layers",
  "num_heads",
  "preset",
  "tokenizer_meta",
  "vocab_size"
 ],
 "C_tokenizer_meta": "{'vocab': None, 'merges': None}",
 "C_summary_header_hardcoded_150_steps": true
}
~~~~~~~~

## Vol4 exp150 forensic inventory

~~~~~~~~text
"""exp150: benchmarks/forensic_triton_and_engines.py at d35ba31. Runs ONLY the script's own section_d_repo_inventory() (file counting and text matching, no GPU) from the repository root on CPU, with torch.cuda and triton imports stubbed so the module imports; compares with the committed benchmark_results/forensic_triton_and_engines.json section_d. Also recounts '@triton.jit' by two other rules. Sections A, B and C need CUDA and a GPU and were NOT run. Captured run output, not committed."""
import sys,types,json,os,glob,re
t=types.ModuleType("triton");t.__version__="stub";sys.modules["triton"]=t
sys.path.insert(0,"/downloads/imf/benchmarks");os.chdir("/downloads/imf")
import forensic_triton_and_engines as F
inv=F.section_d_repo_inventory()
ref=json.load(open("benchmark_results/forensic_triton_and_engines.json"))["section_d_repo_inventory"]
out={"rerun":inv,"committed":ref,"differences":{k:[ref.get(k),inv.get(k)] for k in inv if inv[k]!=ref.get(k)}}
tf=sorted(glob.glob("imf/kernels/*.py"))+["triton_savg_kernel.py"]
out["recount_files_with_triton_jit_decorator_line"]=sum(1 for f in tf if re.search(r"^\s*@triton\.jit",open(f,errors="ignore").read(),re.M))
out["recount_decorator_occurrences"]=sum(len(re.findall(r"^\s*@triton\.jit",open(f,errors="ignore").read(),re.M)) for f in tf)
out["docstring_says_195_modules_script_inventory_says"]=inv["triton_jit_modules"]
json.dump(out,open("/tmp/mat/exp150_forensic_inventory.result.json","w"),indent=1)
print(json.dumps(out["differences"]),out["recount_files_with_triton_jit_decorator_line"],out["recount_decorator_occurrences"])
~~~~~~~~

## Vol4 exp150 forensic inventory result

~~~~~~~~text
{
 "rerun": {
  "benchmarks_py_total": 258,
  "benchmarks_py_categories": {
   "other_pytorch_or_forensic": 15,
   "cuda_ctypes_so": 4,
   "pytorch_sm120_microbench": 33,
   "iouring_python_memory_loop_sim": 78,
   "iouring_posix_pread_or_fallback": 3,
   "iouring_ctypes_so": 1,
   "virtual_ntt_1tile_extrapolated": 67,
   "triton_jit": 57
  },
  "csrc_cu_total": 160,
  "csrc_cpp_total": 112,
  "csrc_cpp_categories": {
   "cuda_cpp_engine": 8,
   "posix_pread_mmap_splice": 10,
   "in_memory_struct_sim": 26,
   "setup_fd_only_mem_loop": 29,
   "real_liburing_io": 39
  },
  "triton_kernel_files_total": 197,
  "triton_jit_modules": 196,
  "rtl_verilog_files": [
   "cayley_inverter.v",
   "dual_vortex_crossbar.v",
   "flash_cayley_attention_core.v",
   "orthoplex_pe.v",
   "tb_orthoplex_systolic.v",
   "tb_user_project_wrapper.v",
   "tt_um_imf_orthoplex_tile.v",
   "user_project_wrapper.v"
  ],
  "rtl_python_scripts_count": 16,
  "rtl_eda_tools_installed": {
   "iverilog": false,
   "verilator": false,
   "yosys": false
  }
 },
 "committed": {
  "benchmarks_py_total": 258,
  "benchmarks_py_categories": {
   "other_pytorch_or_forensic": 15,
   "cuda_ctypes_so": 4,
   "pytorch_sm120_microbench": 33,
   "iouring_python_memory_loop_sim": 78,
   "iouring_posix_pread_or_fallback": 3,
   "iouring_ctypes_so": 1,
   "virtual_ntt_1tile_extrapolated": 67,
   "triton_jit": 57
  },
  "csrc_cu_total": 160,
  "csrc_cpp_total": 112,
  "csrc_cpp_categories": {
   "cuda_cpp_engine": 8,
   "posix_pread_mmap_splice": 10,
   "in_memory_struct_sim": 26,
   "setup_fd_only_mem_loop": 29,
   "real_liburing_io": 39
  },
  "triton_kernel_files_total": 197,
  "triton_jit_modules": 196,
  "rtl_verilog_files": [
   "cayley_inverter.v",
   "dual_vortex_crossbar.v",
   "flash_cayley_attention_core.v",
   "orthoplex_pe.v",
   "tb_orthoplex_systolic.v",
   "tb_user_project_wrapper.v",
   "tt_um_imf_orthoplex_tile.v",
   "user_project_wrapper.v"
  ],
  "rtl_python_scripts_count": 16,
  "rtl_eda_tools_installed": {
   "iverilog": false,
   "verilator": false,
   "yosys": false
  }
 },
 "differences": {},
 "recount_files_with_triton_jit_decorator_line": 196,
 "recount_decorator_occurrences": 205,
 "docstring_says_195_modules_script_inventory_says": 196
}
~~~~~~~~

## Vol4 exp151 pretrain demo

~~~~~~~~text
"""exp151: pretrain_imf_lm.py at d35ba31. A) the script's own run_pretrain_demo() executed unchanged on CPU (no GPU; Triton stubbed with None-valued functions so the module imports; use_triton=True is passed by the script, so the CPU fallback path inside the layer, if any, is what runs). B) the uniform-token loss reference ln(1000) the demo's targets imply, computed here. Captured run output, not committed."""
import sys,types,io,contextlib,json,math,os,torch
for n,a in (("imf.triton_unitary_ssm_kernel","fused_unitary_ssm_forward"),("imf.kernels.triton_fused_poincare_discrete_camassa_holm","triton_poincare_discrete_camassa_holm")):
    m=types.ModuleType(n);setattr(m,a,None);sys.modules[n]=m
sys.path.insert(0,"/downloads/imf");os.chdir("/tmp")
import pretrain_imf_lm as P
buf=io.StringIO();err=None
try:
    with contextlib.redirect_stdout(buf): P.run_pretrain_demo()
except Exception as e: err=f"{type(e).__name__}: {str(e)[:200]}"
out={"stdout":buf.getvalue().splitlines(),"error":err,"ln_1000":math.log(1000)}
json.dump(out,open("/tmp/mat/exp151_pretrain_demo.result.json","w"),indent=1)
print("\n".join(out["stdout"][-14:]),err,out["ln_1000"])
# C) parity between the parallel forward and the recurrent step path on the demo-size model (not done by the script)
torch.manual_seed(0)
mdl=P.IMFLanguageModel(vocab_size=1000,d_model=64,n_layers=2).eval()
toks=torch.randint(0,1000,(1,16))
with torch.no_grad():
    par=mdl(toks,use_triton=True)[0]
    st=mdl.init_streaming_states(1,torch.device("cpu"));rows=[]
    for t in range(16):
        lg,st=mdl.generate_step(toks[:,t],st,use_triton=True);rows.append(lg.reshape(-1))
    stm=torch.stack(rows)
d=(par-stm).abs().max(dim=-1).values
out["C_parity_max_abs_diff_per_position"]=[round(x,6) for x in d.tolist()]
out["C_logit_scale_max_abs"]=round(par.abs().max().item(),4)
json.dump(out,open("/tmp/mat/exp151_pretrain_demo.result.json","w"),indent=1)
print(out["C_parity_max_abs_diff_per_position"],out["C_logit_scale_max_abs"])
~~~~~~~~

## Vol4 exp151 pretrain demo result

~~~~~~~~text
{
 "stdout": [
  "",
  "================================================================================",
  "IMF LANGUAGE MODEL PRETRAINING & GENERATION DEMO on cpu",
  "================================================================================",
  "[*] Training model (173,984 parameters)...",
  "  Step  1/30 | Loss: 26.8041",
  "  Step 10/30 | Loss: 23.7026",
  "  Step 20/30 | Loss: 18.7897",
  "  Step 30/30 | Loss: 16.1705",
  "[+] Pretraining loop verified (4508.8 ms total, 150.29 ms/step)",
  "",
  "[*] Testing O(1) Streaming Autoregressive Generation...",
  "\u2713 Generated 16 tokens via O(1) recurrent step: [42, 42, 42, 42, 42, 42, 42, 42]...",
  "================================================================================"
 ],
 "error": null,
 "ln_1000": 6.907755278982137,
 "C_parity_max_abs_diff_per_position": [
  1e-05,
  1.3e-05,
  1.4e-05,
  1.2e-05,
  1e-05,
  1.7e-05,
  1.1e-05,
  1.2e-05,
  1.3e-05,
  1.2e-05,
  1.6e-05,
  1.4e-05,
  1e-05,
  1.1e-05,
  2.1e-05,
  1.9e-05
 ],
 "C_logit_scale_max_abs": 58.8083
}
~~~~~~~~

## Vol4 exp152 inspect routing

~~~~~~~~text
"""exp152: inspect_mope_routing.py at d35ba31, with the checkpoint and tokenizer it names ABSENT from the checkout, so no real routing is shown. A) configuration of the inspector versus the training script's configuration: build both on CPU (random init, vocab 4096) and try inspector_model.load_state_dict(training_model.state_dict()) strictly; record the error type and the number of mismatched keys. B) the keys of the aux dict the MoE layer returns and whether the inspector's two keys exist. C) on a random-init model with the inspector's own configuration, compare the inspector's per-layer hidden-state recipe (h = omni(h), MoE output discarded) with the model's real forward (x = x + moe_out) for layer-1 routing probabilities: max abs difference. SYNTHETIC random weights; says nothing about a trained model. D) importing inspect_mope_routing from the repository root (subprocess). Triton stubbed. Captured run output, not committed."""
import sys,types,json,os,torch
for n,a in (("imf.triton_unitary_ssm_kernel","fused_unitary_ssm_forward"),("imf.kernels.triton_fused_poincare_discrete_camassa_holm","triton_poincare_discrete_camassa_holm")):
    m=types.ModuleType(n);setattr(m,a,None);sys.modules[n]=m
sys.path.insert(0,"/downloads/imf")
from imf.omnilm_mope import IMFOmniLMMoPE
out={}
V=4096
insp=dict(d_model=128,num_layers=2,num_heads=4,polytope_dim=3,num_experts=4,top_k=2,max_seq_len=256,alpha_recon=0.3)
trn=dict(d_model=128,num_layers=2,num_heads=4,polytope_dim=5,num_experts=32,top_k=2,max_seq_len=256,alpha_recon=0.3)
torch.manual_seed(0)
mi=IMFOmniLMMoPE(vocab_size=V,**insp).eval();mt=IMFOmniLMMoPE(vocab_size=V,**trn).eval()
out["A_params_inspector_cfg"]=sum(p.numel() for p in mi.parameters());out["A_params_training_cfg"]=sum(p.numel() for p in mt.parameters())
try:
    mi.load_state_dict(mt.state_dict());out["A_load"]="ok"
except Exception as e:
    msg=str(e);out["A_load"]=type(e).__name__;out["A_size_mismatch_lines"]=msg.count("size mismatch");out["A_first"]=msg.splitlines()[1][:200] if len(msg.splitlines())>1 else msg[:200]
x=torch.randint(0,V,(1,12))
with torch.no_grad():
    h=mi.tok_embed(x)+mi.pos_embed[:,:12,:]
    h=mi.layers[0](h);mo,aux=mi.moe_layers[0](h)
    out["B_aux_keys"]=sorted(aux.keys());out["B_has_routing_probs"]="routing_probs" in aux;out["B_has_expert_domains"]="expert_domains" in aux
    # C
    hi=mi.tok_embed(x)+mi.pos_embed[:,:12,:];hr=hi.clone();res={}
    for l,(om,mo_) in enumerate(zip(mi.layers,mi.moe_layers)):
        hi=om(hi);_,ai=mo_(hi)
        hr=om(hr);mo_out,ar=mo_(hr);hr=hr+mo_out
        if "routing_probs" in ai and "routing_probs" in ar:
            res[l]=(ai["routing_probs"]-ar["routing_probs"]).abs().max().item()
    out["C_max_abs_routing_prob_diff_by_layer"]=res
json.dump(out,open("/tmp/mat/exp152_inspect_routing.result.json","w"),indent=1,default=str);print(json.dumps(out,default=str))

import subprocess
code="import sys,types\nfor n,a in (('imf.triton_unitary_ssm_kernel','fused_unitary_ssm_forward'),('imf.kernels.triton_fused_poincare_discrete_camassa_holm','triton_poincare_discrete_camassa_holm')):\n m=types.ModuleType(n);setattr(m,a,None);sys.modules[n]=m\nimport inspect_mope_routing"
r=subprocess.run([sys.executable,"-c",code],capture_output=True,text=True,cwd="/downloads/imf")
out["D_root_import"]=(r.stderr.strip().splitlines() or ["ok"])[-1]
json.dump(out,open("/tmp/mat/exp152_inspect_routing.result.json","w"),indent=1,default=str);print(out["D_root_import"])
~~~~~~~~

## Vol4 exp152 inspect routing result

~~~~~~~~text
{
 "A_params_inspector_cfg": 3585162,
 "A_params_training_cfg": 14603050,
 "A_load": "RuntimeError",
 "A_size_mismatch_lines": 8,
 "A_first": "\tUnexpected key(s) in state_dict: \"moe_layers.0.experts.4.w_gate.weight\", \"moe_layers.0.experts.4.w_up.weight\", \"moe_layers.0.experts.4.w_down.weight\", \"moe_layers.0.experts.5.w_gate.weight\", \"moe_lay",
 "B_aux_keys": [
  "expert_dispatch_fraction",
  "expert_domains",
  "load_balance_loss",
  "routing_probs",
  "topk_indices",
  "topk_weights"
 ],
 "B_has_routing_probs": true,
 "B_has_expert_domains": true,
 "C_max_abs_routing_prob_diff_by_layer": {
  "0": 0.0,
  "1": 0.0011556446552276611
 },
 "D_root_import": "ModuleNotFoundError: No module named 'train_flagship_omnilm_mope'"
}
~~~~~~~~

## Vol4 exp153 gsm finetune

~~~~~~~~text
"""exp153: fine_tune_gsm_symbolic.py at d35ba31. A) the dataset function (benchmarks/legacy_benchmarks/benchmark_symbolic_reasoning.py generate_gsm_symbolic_dataset, extracted by syntax tree) called as the script calls it: 1000 training and 200 validation items, seeds 0-19 (the script sets no seed): count validation stories identical to a training story, the share of the most common answer string and of the most common first character of the answer (majority baselines on the evaluated quantity). B) the script's own fine_tune_gsm() executed from a scratch copy on CPU with SYNTHETIC setup: a BPE vocabulary trained here on 600 generated stories (target 300), a small randomly initialised IMFOmniLM (d_model 64, 4 heads, 2 layers) saved under the checkpoint name and keys the script reads, and ONLY ONE edit to the copy, steps 400 -> 80 (the import of the dataset module fails from the committed locations; the experiment then adds its folder to the path) so it fits the tool limit. Not the pretrained model the script assumes. Triton stubbed. Captured run output, not committed."""
import sys,types,json,os,ast,random,io,contextlib,collections,torch
for n,a in (("imf.triton_unitary_ssm_kernel","fused_unitary_ssm_forward"),("imf.kernels.triton_fused_poincare_discrete_camassa_holm","triton_poincare_discrete_camassa_holm")):
    m=types.ModuleType(n);setattr(m,a,None);sys.modules[n]=m
sys.path.insert(0,"/downloads/imf");sys.path.insert(0,"/downloads/imf/scripts/training")
src=open("/downloads/imf/benchmarks/legacy_benchmarks/benchmark_symbolic_reasoning.py").read()
node=[n for n in ast.parse(src).body if isinstance(n,ast.FunctionDef) and n.name=="generate_gsm_symbolic_dataset"][0]
ns={"random":random};exec(ast.get_source_segment(src,node),ns);gen=ns["generate_gsm_symbolic_dataset"]
out={};ov=[];maj=[];majc=[];distinct=[]
for sd in range(20):
    random.seed(sd);ts,ta=gen(num_samples=1000,max_steps=4);vs,va=gen(num_samples=200,max_steps=4)
    st=set(ts);ov.append(sum(v in st for v in vs))
    maj.append(collections.Counter(va).most_common(1)[0][1]/200*100)
    majc.append(collections.Counter(a[0] for a in va).most_common(1)[0][1]/200*100)
    distinct.append(len(set(ta)))
out["A_val_stories_identical_to_a_train_story"]={"min":min(ov),"max":max(ov),"mean":sum(ov)/20}
out["A_majority_answer_pct_of_val"]={"min":round(min(maj),1),"max":round(max(maj),1),"mean":round(sum(maj)/20,1)}
out["A_majority_first_char_pct_of_val"]={"min":round(min(majc),1),"max":round(max(majc),1),"mean":round(sum(majc)/20,1)}
out["A_distinct_train_answers_mean"]=sum(distinct)/20
# B
os.chdir("/tmp/run174")
from imf.bpe_tokenizer import BPETokenizer
random.seed(1);text=" ".join(gen(num_samples=600,max_steps=4)[0])
tk=BPETokenizer();tk.train(text,target_vocab_size=300,min_freq=2);tk.save("data/tinystories_bpe.json")
from train_omni_lm import IMFOmniLM
torch.manual_seed(0)
m=IMFOmniLM(vocab_size=tk.vocab_size,d_model=64,num_heads=4,n_layers=2,polytope_dim=10,conv_rank=32,conv_window=6,use_triton_ssm=False)
torch.save({"step":0,"model_state_dict":m.state_dict(),"d_model":64,"num_heads":4,"n_layers":2,"vocab_size":tk.vocab_size},"checkpoints/imf_omni_lm.pt")
s=open("/downloads/imf/fine_tune_gsm_symbolic.py").read();assert "steps = 400" in s
open("/tmp/run174/ft_copy.py","w").write(s.replace("steps = 400","steps = 80"))
sys.path.insert(0,"/tmp/run174")
try:
    import ft_copy
    out["B_import_without_legacy_path"]="ok"
except ModuleNotFoundError as e:
    out["B_import_without_legacy_path"]=f"ModuleNotFoundError: {e}"
    sys.path.insert(0,"/downloads/imf/benchmarks/legacy_benchmarks")
    import ft_copy
random.seed(5);torch.manual_seed(5)
buf=io.StringIO();err=None
try:
    with contextlib.redirect_stdout(buf): ft_copy.fine_tune_gsm()
except Exception as e: err=f"{type(e).__name__}: {str(e)[:200]}"
out["B_stdout"]=buf.getvalue().splitlines();out["B_error"]=err;out["B_vocab_size"]=tk.vocab_size
# C) prior-only baselines on the evaluated quantity (first answer token), same tokenizer, seeds 0-19: predict the most common (top-1) or 5 most common (top-5) first token of the training answers, ignoring the story
b1=[];b5=[]
for sd in range(20):
    random.seed(sd);ts,ta=gen(num_samples=1000,max_steps=4);vs,va=gen(num_samples=200,max_steps=4)
    def ft(a):
        ids=tk.encode(" "+a) or tk.encode(a);return ids[0]
    c=collections.Counter(ft(a) for a in ta);top=[t for t,_ in c.most_common(5)]
    f=[ft(a) for a in va];b1.append(sum(x==top[0] for x in f)/2);b5.append(sum(x in top for x in f)/2)
out["C_prior_only_top1_pct_mean_min_max"]=[round(sum(b1)/20,1),min(b1),max(b1)];out["C_prior_only_top5_pct_mean_min_max"]=[round(sum(b5)/20,1),min(b5),max(b5)]
json.dump(out,open("/tmp/mat/exp153_gsm_finetune.result.json","w"),indent=1)
print({k:v for k,v in out.items() if k!="B_stdout"});print("\n".join(out["B_stdout"][-9:]))
~~~~~~~~

## Vol4 exp153 gsm finetune result

~~~~~~~~text
{
 "A_val_stories_identical_to_a_train_story": {
  "min": 1,
  "max": 8,
  "mean": 4.15
 },
 "A_majority_answer_pct_of_val": {
  "min": 12.5,
  "max": 19.0,
  "mean": 15.1
 },
 "A_majority_first_char_pct_of_val": {
  "min": 40.5,
  "max": 52.0,
  "mean": 46.1
 },
 "A_distinct_train_answers_mean": 43.4,
 "B_import_without_legacy_path": "ModuleNotFoundError: No module named 'benchmark_symbolic_reasoning'",
 "B_stdout": [
  "===========================================================================",
  "Instruction Fine-Tuning: IMF-OmniLM on GSM8k-Symbolic Word Reasoning",
  "Device: cpu (CPU)",
  "===========================================================================",
  "[*] Training on 1000 GSM8k arithmetic reasoning chains for 80 steps...",
  "  Step   80/80 | Fine-Tuning Loss: 2.3366",
  "[\u2713] Fine-tuning completed in 6.83s",
  "",
  "===========================================================================",
  "GSM8K-SYMBOLIC FINE-TUNED REASONING ACCURACY:",
  "  Post-Fine-Tuning Top-1 Accuracy:  34.00% (up from 0.00% zero-shot)",
  "  Post-Fine-Tuning Top-5 Accuracy:  61.50% (up from 0.00% zero-shot)",
  "===========================================================================",
  "[\u2713] Saved fine-tuned checkpoint to checkpoints/imf_omni_lm_gsm_finetuned.pt"
 ],
 "B_error": null,
 "B_vocab_size": 131,
 "C_prior_only_top1_pct_mean_min_max": [
  18.1,
  14.0,
  24.0
 ],
 "C_prior_only_top5_pct_mean_min_max": [
  47.5,
  43.0,
  54.5
 ]
}
~~~~~~~~

## Vol4 exp154 chat cli

~~~~~~~~text
"""exp154: chat_imf.py at d35ba31. A) static facts by grep/hasattr: uses of the --cot flag; which of the repository's language-model classes offer the streaming methods the script tests for. B) the script's own main() executed from the repository root's copy in a scratch directory (/tmp/run175) with a SYNTHETIC small randomly initialised IMFMultiHeadLM (width 32, 2 heads, 2 layers, 13-character vocabulary) saved under the 'model_state' keys and 'chars' list the script reads, command line --prompt, 30 new tokens: captured output (generated text is from random weights). C) parity of the recurrent step path the script uses for generation against the parallel forward pass, on that random model (not done by the script). D) the same main() for an IMFOmniLM checkpoint, first with no vocabulary file present, then (D2) with a synthetic vocabulary: which branch and label print. Triton stubbed. Captured run output, not committed."""
import sys,types,json,os,io,contextlib,re,torch
for n,a in (("imf.triton_unitary_ssm_kernel","fused_unitary_ssm_forward"),("imf.kernels.triton_fused_poincare_discrete_camassa_holm","triton_poincare_discrete_camassa_holm")):
    m=types.ModuleType(n);setattr(m,a,None);sys.modules[n]=m
sys.path.insert(0,"/downloads/imf");sys.path.insert(0,"/downloads/imf/scripts/training")
out={}
src=open("/downloads/imf/chat_imf.py").read()
out["A_args_cot_uses"]=len(re.findall(r"args\.cot",src));out["A_cot_flag_defined"]="--cot" in src
import train_imf_corpus as T, train_omni_lm as O
out["A_has_streaming_IMFMultiHeadLM"]=hasattr(T.IMFMultiHeadLM,"generate_step") and hasattr(T.IMFMultiHeadLM,"init_streaming_states")
out["A_has_streaming_IMFOmniLM"]=hasattr(O.IMFOmniLM,"generate_step") and hasattr(O.IMFOmniLM,"init_streaming_states")
out["A_banner_hardcoded_O1_line"]="Decoding Complexity   : O(1) constant state per step" in src
chars=sorted(set("abc def.gh\n"))
torch.manual_seed(0)
m=T.IMFMultiHeadLM(vocab_size=len(chars),d_model=32,num_heads=2,n_layers=2)
os.chdir("/tmp/run175")
torch.save({"model_state":m.state_dict(),"vocab_size":len(chars),"d_model":32,"num_heads":2,"n_layers":2,"preset":"decayotton_orthoplex","chars":chars},"checkpoints/imf_model.pt")
import importlib;sys.argv=["chat_imf.py","--prompt","abc d","--max_tokens","30"]
sys.path.insert(0,"/downloads/imf");import chat_imf
buf=io.StringIO();err=None
try:
    with contextlib.redirect_stdout(buf): torch.manual_seed(1);chat_imf.main()
except Exception as e: err=f"{type(e).__name__}: {str(e)[:200]}"
out["B_stdout"]=buf.getvalue().splitlines();out["B_error"]=err
# C
m.eval();x=torch.randint(0,len(chars),(1,24))
with torch.no_grad():
    par=m(x)[0];st=m.init_streaming_states(1,torch.device("cpu"));rows=[]
    for t in range(24):
        lg,st=m.generate_step(x[:,t],st);rows.append(lg.reshape(-1))
    stm=torch.stack(rows)
out["C_parity_max_abs_diff"]=(par-stm).abs().max().item();out["C_logit_scale"]=par.abs().max().item()
out["C_argmax_agreement_positions"]=int((par.argmax(-1)==stm.argmax(-1)).sum().item())
# D
torch.manual_seed(0)
mo=O.IMFOmniLM(vocab_size=len(chars),d_model=32,num_heads=2,n_layers=2,polytope_dim=10,conv_rank=32,conv_window=6,use_triton_ssm=False)
torch.save({"model_state_dict":mo.state_dict(),"vocab_size":len(chars),"d_model":32,"num_heads":2,"n_layers":2},"checkpoints/omni.pt")
sys.argv=["chat_imf.py","--checkpoint","checkpoints/omni.pt","--prompt","abc","--max_tokens","10"]
buf=io.StringIO();err=None
try:
    with contextlib.redirect_stdout(buf): chat_imf.main()
except Exception as e: err=f"{type(e).__name__}: {str(e)[:200]}"
out["D_stdout"]=buf.getvalue().splitlines();out["D_error"]=err
# D2) same Omni checkpoint with a synthetic BPE vocabulary present at data/tinystories_bpe.json
from imf.bpe_tokenizer import BPETokenizer
os.makedirs("data",exist_ok=True);tk=BPETokenizer();tk.train("abc def ghi abc def ghi. "*200,target_vocab_size=120,min_freq=2);tk.save("data/tinystories_bpe.json")
mo2=O.IMFOmniLM(vocab_size=tk.vocab_size,d_model=32,num_heads=2,n_layers=2,polytope_dim=10,conv_rank=32,conv_window=6,use_triton_ssm=False)
torch.save({"model_state_dict":mo2.state_dict(),"vocab_size":tk.vocab_size,"d_model":32,"num_heads":2,"n_layers":2},"checkpoints/omni2.pt")
sys.argv=["chat_imf.py","--checkpoint","checkpoints/omni2.pt","--prompt","abc def","--max_tokens","10"]
buf=io.StringIO();err=None
try:
    with contextlib.redirect_stdout(buf): chat_imf.main()
except Exception as e: err=f"{type(e).__name__}: {str(e)[:200]}"
out["D2_stdout"]=buf.getvalue().splitlines();out["D2_error"]=err
json.dump(out,open("/tmp/mat/exp154_chat_cli.result.json","w"),indent=1)
print({k:v for k,v in out.items() if k not in("B_stdout","D_stdout")});print("\n".join(out["B_stdout"][-6:]));print("\n".join(out["D_stdout"][-6:]))
~~~~~~~~

## Vol4 exp154 chat cli result

~~~~~~~~text
{
 "A_args_cot_uses": 0,
 "A_cot_flag_defined": true,
 "A_has_streaming_IMFMultiHeadLM": true,
 "A_has_streaming_IMFOmniLM": false,
 "A_banner_hardcoded_O1_line": true,
 "B_stdout": [
  "[*] Loading trained IMF checkpoint from checkpoints/imf_model.pt...",
  "",
  "=================================================================",
  "   IMF (Interaction Model Foundations) Streaming Terminal",
  "   Polytope Virtual Grid: 10D Hendecaxennon / Decayotton",
  "   Decoding Complexity   : O(1) constant state per step",
  "=================================================================",
  "",
  "[Prompt]: abc d",
  "[Response]: abc ddddddddddddddddddddd..........",
  "",
  "[INFO] Generated 30 tokens in 0.014s (2080.7 tok/s, O(1) recurrent step)"
 ],
 "B_error": null,
 "C_parity_max_abs_diff": 1.33514404296875e-05,
 "C_logit_scale": 39.266258239746094,
 "C_argmax_agreement_positions": 24,
 "D_stdout": [
  "[*] Loading trained IMF checkpoint from checkpoints/omni.pt...",
  "",
  "=================================================================",
  "   IMF (Interaction Model Foundations) Streaming Terminal",
  "   Polytope Virtual Grid: 10D Hendecaxennon / Decayotton",
  "   Decoding Complexity   : O(1) constant state per step",
  "=================================================================",
  "",
  "[Prompt]: abc",
  "[Response]: "
 ],
 "D_error": "AttributeError: 'NoneType' object has no attribute 'char2idx'",
 "D2_stdout": [
  "[*] Loading trained IMF checkpoint from checkpoints/omni2.pt...",
  "",
  "=================================================================",
  "   IMF (Interaction Model Foundations) Streaming Terminal",
  "   Polytope Virtual Grid: 10D Hendecaxennon / Decayotton",
  "   Decoding Complexity   : O(1) constant state per step",
  "=================================================================",
  "",
  "[Prompt]: abc def",
  "[Response]: abc defdefdefdefdefdefdefdefdefghi.ghi.",
  "",
  "[INFO] Generated 10 tokens in 0.026s (379.4 tok/s, IMF-OmniBlock forward)"
 ],
 "D2_error": null
}
~~~~~~~~

## Vol4 exp155 repl

~~~~~~~~text
"""exp155: repl_self_correction_imf.py at d35ba31. The script's own main() executed on CPU with scripted input lines (builtins.input replaced by a list; harmless inputs only): Python mode with a valid line, a syntax error, a runtime error and a line that prints; DNA mode with a bad base. Captures stdout to count duplicate verdict prints and to see what the 'self-correction' step produces. Also: A) static counts (modes in docstring versus handled in code; engine variable use); B) the engine's candidate generator for python/rust/lean/c/dna as called by the repair step (does it depend on the input?). Triton stubbed. Captured run output, not committed."""
import sys,types,json,io,contextlib,builtins,re
for n,a in (("imf.triton_unitary_ssm_kernel","fused_unitary_ssm_forward"),("imf.kernels.triton_fused_poincare_discrete_camassa_holm","triton_poincare_discrete_camassa_holm")):
    m=types.ModuleType(n);setattr(m,a,None);sys.modules[n]=m
sys.path.insert(0,"/downloads/imf")
src=open("/downloads/imf/repl_self_correction_imf.py").read();out={}
doc=src.split('"""')[1]
out["A_doc_modes"]=sorted(set(re.findall(r"^- (:\w+)",doc,re.M)));out["A_handled_modes"]=sorted(set(re.findall(r'line_strip == "(:\w+)"',src)))
out["A_engine_var_line22_used_before_reassign"]=len(re.findall(r"\bengine\b",src))
import repl_self_correction_imf as R
lines=[":py","print(1)","x = (1+","print(undefined_name)",":dna","ACGX","ACGT",":quit"]
it=iter(lines);builtins.input=lambda p="":next(it)
buf=io.StringIO()
with contextlib.redirect_stdout(buf): R.main()
txt=buf.getvalue();out["B_stdout"]=txt.splitlines()
out["B_count_PASS_lines"]=len(re.findall(r"\[✓ PASS\]",txt));out["B_count_FAIL_lines"]=len(re.findall(r"\[✗ FAIL\]",txt));out["B_count_REPAIRED"]=txt.count("REPAIRED");out["B_count_triggering"]=txt.count("Triggering")
from imf.frontier_mcts_cut_engine import FrontierMCTSCutEngine
e=FrontierMCTSCutEngine(branching_factor=4,max_depth=6)
out["C_candidates_independent_of_input"]={l:e._generate_candidate_steps("anything-1",l,True)==e._generate_candidate_steps("totally different",l,True) for l in ("python","rust","lean4","c","dna")}
out["C_python_candidates"]=e._generate_candidate_steps("x","python",True)
# D) incomplete def whose body the canned python templates happen to complete, and a variant with a different parameter name
res={}
for code in ("def f(items):","def f(values):"):
    it2=iter([":py",code,":quit"]);builtins.input=lambda p="":next(it2)
    b2=io.StringIO()
    with contextlib.redirect_stdout(b2): R.main()
    t=b2.getvalue();res[code]={"REPAIRED":"REPAIRED" in t,"tail":[l for l in t.splitlines() if "REPAIRED" in l or "Requires" in l or "    " in l and "total" in l][:6]}
out["D_templates_repair"]=res
json.dump(out,open("/tmp/mat/exp155_repl.result.json","w"),indent=1,ensure_ascii=False)
print({k:v for k,v in out.items() if k!="B_stdout"});print(txt[-1800:])
~~~~~~~~

## Vol4 exp155 repl result

~~~~~~~~text
{
 "A_doc_modes": [
  ":lean",
  ":ps",
  ":py",
  ":rs",
  ":sh"
 ],
 "A_handled_modes": [
  ":bpf",
  ":c",
  ":crispr",
  ":dna",
  ":exit",
  ":lean",
  ":orf",
  ":py",
  ":quant",
  ":quit",
  ":rs",
  ":smi"
 ],
 "A_engine_var_line22_used_before_reassign": 3,
 "B_stdout": [
  "===========================================================================",
  "  IMF AGENTIC SELF-CORRECTION COMPILER & SCIENCE REPL (v0.8.0)",
  "  Compilers: :py, :rs, :c, :bpf, :lean",
  "  Sciences : :dna, :crispr, :orf, :smi, :quant, :quit",
  "===========================================================================",
  "[*] Switched to Python AST verifier mode.",
  "[*] Dispatching to python verifier...",
  "[✓ PASS] Verification Succeeded:",
  "    Valid Python syntax & AST compilation.",
  "[✓ PASS] Compiler Verification Succeeded:",
  "    Valid Python syntax & AST compilation.",
  "[*] Dispatching to python verifier...",
  "[✗ FAIL] Diagnostic:",
  "    Python SyntaxError: '(' was never closed (<unknown>, line 1)",
  "[✗ FAIL] Compiler Diagnostic:",
  "    Python SyntaxError: '(' was never closed (<unknown>, line 1)",
  "[*] Triggering Test-Time Agentic Self-Correction Engine...",
  "[!] Requires further AST synthesis: Python SyntaxError: '(' was never closed (<unknown>, line 1)",
  "[*] Dispatching to python verifier...",
  "[✓ PASS] Verification Succeeded:",
  "    Valid Python syntax & AST compilation.",
  "[✓ PASS] Compiler Verification Succeeded:",
  "    Valid Python syntax & AST compilation.",
  "[*] Switched to DNA FASTA nucleotide verifier mode.",
  "[*] Dispatching to dna verifier...",
  "[✗ FAIL] Diagnostic:",
  "    Invalid nucleotide characters detected: {'X'}",
  "[✗ FAIL] Compiler Diagnostic:",
  "    Invalid nucleotide characters detected: {'X'}",
  "[*] Triggering Test-Time Agentic Self-Correction Engine...",
  "[!] Requires further AST synthesis: Unknown domain for self-correction",
  "[*] Dispatching to dna verifier...",
  "[✓ PASS] Verification Succeeded:",
  "    Valid DNA sequence (Length=4, GC=50.0%).",
  "[✓ PASS] Compiler Verification Succeeded:",
  "    Valid DNA sequence (Length=4, GC=50.0%).",
  "Goodbye."
 ],
 "B_count_PASS_lines": 6,
 "B_count_FAIL_lines": 4,
 "B_count_REPAIRED": 0,
 "B_count_triggering": 2,
 "C_candidates_independent_of_input": {
  "python": true,
  "rust": true,
  "lean4": true,
  "c": true,
  "dna": true
 },
 "C_python_candidates": [
  "    total = 0",
  "    for x in items: total += x",
  "    return total",
  "    if not items: return 0"
 ],
 "D_templates_repair": {
  "def f(items):": {
   "REPAIRED": true,
   "tail": [
    "[✓ REPAIRED] Autonomous Self-Correction Succeeded:",
    "    total = 0",
    "    total = 0",
    "    total = 0",
    "    return total"
   ]
  },
  "def f(values):": {
   "REPAIRED": true,
   "tail": [
    "[✓ REPAIRED] Autonomous Self-Correction Succeeded:",
    "    total = 0",
    "    total = 0",
    "    total = 0",
    "    return total"
   ]
  }
 }
}
~~~~~~~~

## Vol4 exp156 savg adjoint

~~~~~~~~text
"""exp156: triton_savg_kernel.py at d35ba31, CPU only (no CUDA, so the Triton kernels are not exercised). A) the file's analytic_savg_backward compared with PyTorch autograd through the file's own pytorch_reference_savg_scan, float64, B=2 T=12 D=5, random inputs and a RANDOM (not all-ones) grid_mod and random output gradient, 20 seeds: max abs difference per gradient (U, V, Q, grid_mod). B) the same at the harness size (B=4,T=64,D=32, float32). C) storage held by the 'low memory' adjoint, counted from the lists it builds, versus the docstring claim. D) the file's own run_timing_and_verification() on CPU: what it asserts. Triton absent (HAS_TRITON False). Captured run output, not committed."""
import sys,json,io,contextlib,torch
sys.path.insert(0,"/downloads/imf")
import triton_savg_kernel as K
out={"HAS_TRITON":K.HAS_TRITON}
def cmp(B,T,D,dt,seeds):
    worst=[0,0,0,0];sc=[0,0,0,0]
    for sd in range(seeds):
        g=torch.Generator().manual_seed(sd)
        U,V,Q=[torch.randn(B,T,D,generator=g,dtype=dt,requires_grad=True) for _ in range(3)]
        gm=(torch.rand(B,T,generator=g,dtype=dt)+0.5).requires_grad_(True);go=torch.randn(B,T,D,generator=g,dtype=dt)
        o=K.pytorch_reference_savg_scan(U,V,Q,gm);o.backward(go)
        a=K.analytic_savg_backward(U.detach(),V.detach(),Q.detach(),gm.detach(),go)
        for i,(x,y) in enumerate(zip(a,(U.grad,V.grad,Q.grad,gm.grad))):
            worst[i]=max(worst[i],(x-y).abs().max().item());sc[i]=max(sc[i],y.abs().max().item())
    return {"max_abs_diff_U_V_Q_gridmod":worst,"max_grad_scale":sc}
out["A_float64_small_random_gridmod"]=cmp(2,12,5,torch.float64,20)
out["B_float32_harness_size_random_gridmod"]=cmp(4,64,32,torch.float32,5)
B,T,D=4,64,32
out["C_states_stored_by_adjoint"]={"count_tensors":2*T,"each_shape":[B,D,D],"bytes_float32":2*T*B*D*D*4,"state_bytes_if_only_two_BDD_were_kept":2*B*D*D*4}
buf=io.StringIO()
with contextlib.redirect_stdout(buf): K.run_timing_and_verification()
out["D_stdout"]=buf.getvalue().splitlines()
json.dump(out,open("/tmp/mat/exp156_savg_adjoint.result.json","w"),indent=1);print(json.dumps({k:v for k,v in out.items() if k!="D_stdout"}));print("\n".join(out["D_stdout"]))
~~~~~~~~

## Vol4 exp156 savg adjoint result

~~~~~~~~text
{
 "HAS_TRITON": false,
 "A_float64_small_random_gridmod": {
  "max_abs_diff_U_V_Q_gridmod": [
   7.105427357601002e-15,
   1.4210854715202004e-14,
   0,
   1.4210854715202004e-14
  ],
  "max_grad_scale": [
   39.91933330650211,
   58.12059714021342,
   43.78358737095554,
   88.40086669237697
  ]
 },
 "B_float32_harness_size_random_gridmod": {
  "max_abs_diff_U_V_Q_gridmod": [
   6.866455078125e-05,
   7.62939453125e-05,
   0,
   0.00018310546875
  ],
  "max_grad_scale": [
   243.6445770263672,
   228.93931579589844,
   189.98204040527344,
   795.7343139648438
  ]
 },
 "C_states_stored_by_adjoint": {
  "count_tensors": 128,
  "each_shape": [
   4,
   32,
   32
  ],
  "bytes_float32": 2097152,
  "state_bytes_if_only_two_BDD_were_kept": 32768
 },
 "D_stdout": [
  "",
  "================================================================================",
  "VERIFICATION: Triton Fused SAVG Scan vs PyTorch Reference on cpu",
  "================================================================================",
  "[*] Triton not running on this device; running reference.",
  "\u2713 Full backward gradient flow confirmed for all layer parameters."
 ]
}
~~~~~~~~

# Session Status & Step-by-Step Technical Walkthrough (2026-12-02)

**Repository:** `/home/akarta/Projects/0.WiP/IMF` (`main`)  
**Baseline Commit:** `9eb906ff9ab1cd35ac89beb6c7d6773279b03181`  
**Target Hardware:** AMD Ryzen 5 7600X (6C/12T) | NVIDIA GeForce RTX 5060 Ti (Blackwell SM 12.0 / 16GB GDDR7)

---

## Live Status Update

| # | Task | Status | Key Outcome / Metric |
| :--- | :--- | :---: | :--- |
| 1 | Tune `DebiasedE8ProductVoronoiRouter` Bias Rate | **DONE** | `768d 12L` `expert_cv` dropped from `0.798` → **`0.024`** (`< 0.05` target) |
| 2 | Extract Real Hidden States & Fit Procrustes (`896d → 768d`) | **DONE** | `full_cos_sim = 0.8596`, `test_cos_sim = 0.7022`, `alpha_full = 5.1619` |
| 3 | Benchmark `IMFCoprocessorBridge` End-to-End (1.5B `.imf` v2) | **DONE** | `1.5B` loaded (`28.66s`); Python verified (`11.58 tok/s`), Lean 4 gated (`15.34 tok/s`) |
| 4 | Add `MoLTKVMemory` Loop-Forcing to `train_nextgen_polytope_lm.py` | **DONE** | `--use-molt-kv --molt-loops 2` verified at `2,102 tok/s`, `378.7 MiB` VRAM |
| 5 | Run `scripts/verify_lean4_axioms.py` Full Audit (Blocks 27–32) | **PARTIAL / DIAGNOSED** | `lake build` passed (`root=0`, `pilot=0`); `605` theorems checked, `2` transient concurrency/OOM failures (`IMF.CutRSIAdamW`, `MotivicLanglandsShimuraCohomologyProof`) both verified `rc=0` in isolated recheck (`task-194`) |
| 6 | Technical Paper 2172 | **DONE** | Written with full results & command reference (`PAPER_2172_BRIDGE_1_5B_E2E_AND_ROUTER_BIAS_CONVERGENCE.md`) |

**Regression Suite:** `.venv/bin/pytest -q tests/test_nextgen_polytope_training.py tests/test_coprocessor_bridge.py` → **16 passed in 29.30s** (including `test_debiased_e8_router_eval_no_count_and_768d_convergence` and `test_nextgen_polytope_lm_molt_kv_loop_forcing`).

---

## Step-by-Step Explanation

### Step 1 — Tune `DebiasedE8ProductVoronoiRouter` Bias Rate (`expert_cv`: `0.798` → `0.024`)

- **Root Cause:**
  1. `update_expert_biases` previously used a fixed-magnitude sign step (`gamma * torch.sign(delta)` with `gamma = 0.05`) and clamped biases to `[-4.0, 4.0]`. On `768d 12L` models with growing `logit_scale`, `±0.05` was too slow to counteract fast Muon-Cayley updates (`lr_muon = 0.008`), causing severe load imbalance (`expert_cv = 0.798`).
  2. `forward()` accumulated `last_expert_counts` even during `eval()` passes, polluting the next training step's bias update.
- **Fix Applied:**
  - In `imf/nextgen_blackwell_ops.py` (`DebiasedE8ProductVoronoiRouter`), gated `last_expert_counts.add_(counts)` behind `if self.training:`.
  - Replaced sign-only updates with a **logit-scale-normalized proportional GMoE dual update** (`gamma = 0.4`, `clamp_(-8.0, 8.0)`):
    - Computes relative load error `rel_err = ((avg - counts) / (avg + 1e-6)).clamp(-2.0, 2.0)`.
    - Scales step by `gamma * (scale / sqrt(8)) * rel_err`, where `scale = logit_scale.abs().clamp(1.0, 32.0)`.
  - Updated default `gamma = 0.4` in `imf/nextgen_polytope_lm.py` (`update_router_biases`) and `train_nextgen_polytope_lm.py`.
- **Command & Verification:**
  ```bash
  PYTHONUNBUFFERED=1 .venv/bin/python train_nextgen_polytope_lm.py \
    --stream-mix --steps 100 --d-model 768 --num-layers 12 --save-prefix /tmp/tuned_768d
  ```
  - Synthetic anisotropic `768d` (50 steps): `0.2228` → `0.0657` (at `gamma = 0.25`).
  - Real `768d 12L` `--stream-mix` (100 steps): `expert_cv = 0.061` (`gamma = 0.25`) → **`expert_cv = 0.024`** (`gamma = 0.4`, `1,042 tok/s`, `4,425.0 MiB` VRAM).

---

### Step 2 — Extract Real Mid-Layer Hidden States & Fit Procrustes (`896d → 768d`)

- **What Was Built:**
  - Extended `scripts/platos_key_procrustes.py` with `--real-imf` (`extract_real_imf_procrustes()`), evaluating 32 shared prompts across Python, Lean 4, math, and reasoning.
  - **Donor (`896d`):** Loads `checkpoints/imf_distilled_frontier.imf` (`Qwen/Qwen2.5-0.5B-Instruct` in `.imf` v2) and extracts mid-layer (`len(hidden_states) // 2`) last-token activations `H_donor: [32, 896]`.
  - **Recipient (`768d`):** Loads `checkpoints/imf_nextgen_polytope_lm.imf` (`IMFNextGenPolytopeLM` `768d 12L`) and extracts layer-6 activations `H_recip: [32, 768]`.
  - Fits `R, alpha = fit_procrustes_map(H_donor, H_recip)` (`R` shape `[896, 768]`) on a 24-prompt train split and evaluates on 8 held-out prompts plus the full 32-prompt set.
- **Command & Verification:**
  ```bash
  PYTHONUNBUFFERED=1 .venv/bin/python scripts/platos_key_procrustes.py --real-imf
  ```
  - Saved to `benchmark_results/procrustes_real_imf_alignment.json`:
    - Train (24 prompts): `alpha_train = 5.255016`, `train_rel_err = 0.494454`, `train_cos_sim = 0.870998`
    - Held-out (8 prompts): `test_rel_err = 0.733938`, `test_cos_sim = 0.702162`
    - Full (32 prompts): `alpha_full = 5.161942`, `full_rel_err = 0.514179`, `full_cos_sim = 0.859632`

---

### Step 3 — Benchmark `IMFCoprocessorBridge` End-to-End with 1.5B `.imf` v2

- **What Was Built:**
  - Added `load_frontier_model()` and `generate_frontier(prompt, max_tokens=64)` to `IMFCoprocessorBridge` (`imf/coprocessor_bridge.py`) and wired `"frontier_generate"` into `process_coprocessor_request()`.
  - Lazily loads `checkpoints/imf_distilled_frontier_1.5b.imf` (`Qwen/Qwen2.5-1.5B-Instruct` in `.imf` v2) onto CUDA BF16.
- **Command & Verification:**
  - Executed end-to-end benchmark saving `benchmark_results/coprocessor_bridge_1.5b_e2e.json` (full inline command in `PAPER_2172` Appendix A):
    - **1.5B `.imf` v2 load:** `frontier_loaded = true` in `28,655.02 ms`.
    - **Python gen + AST/sandbox verify:** `11.58 tok/s` (`27` tokens, `2,331.98 ms`), `verified = true`, `stdout = "12"` (`68.6 ms` verify).
    - **Lean 4 gen + kernel gate:** `15.34 tok/s` (`24` tokens, `1,564.79 ms`); kernel gate caught incomplete stub (`verified = false`, `sorryAx`, `860.46 ms`), while canonical `canon_add_comm` passed (`verified = true`, `[propext, Quot.sound]`, `840.39 ms`).
    - **Native speculative decoder (`4K` target/drafter):** `32` tokens at `4.02 tok/s` (`0.85%` acceptance, `7,957.31 ms`).

---

### Step 4 — Add `MoLTKVMemory` Loop-Forcing Support to `train_nextgen_polytope_lm.py`

- **What Was Built:**
  - Updated `NextGenPolytopeBlock.forward()` (`imf/nextgen_polytope_lm.py`) to accept `molt_kv: Optional[MoLTKVMemory] = None`. When enabled, pushes `(k, v)` into `molt_kv`, reads fused `(k_attn, v_attn)`, and applies a strict per-loop causal mask `torch.tril(torch.ones(T, T)).repeat(1, n_bank)` so token `t` never attends to future positions `> t` in any loop.
  - Updated `IMFNextGenPolytopeLM.forward()` to accept `use_molt_kv: bool = False` and `molt_loops: int = 2`, creating per-layer `MoLTKVMemory` banks across `n_loops` recurrent passes.
  - Added `--use-molt-kv` and `--molt-loops` CLI flags to `train_nextgen_polytope_lm.py`.
- **Command & Verification:**
  ```bash
  PYTHONUNBUFFERED=1 .venv/bin/python train_nextgen_polytope_lm.py \
    --stream-mix --steps 20 --d-model 256 --num-layers 4 --use-molt-kv --molt-loops 2 --save-prefix /tmp/molt_test
  ```
  - Verified cleanly at `2,102 tok/s`, `378.7 MiB` VRAM on RTX 5060 Ti.

---

### Step 5 — Run `scripts/verify_lean4_axioms.py` Full Audit

- **Command:**
  ```bash
  PYTHONUNBUFFERED=1 python3 scripts/verify_lean4_axioms.py
  ```
- **Result (`task-80` & `task-194`):**
  - **Phase 1 (`lake build`):** Passed (`root lake exit=0, pilot lake exit=0`).
  - **Phase 1b (`#print axioms`):** Checked **605 theorems** across `455` root modules; `2` transient failures occurred due to a concurrent `verify_lean4_axioms.py` / MegaGym run colliding on `/tmp/_AxiomAudit_*.lean` (`IMF.CutRSIAdamW`, `exit 1`) and memory pressure (`MotivicLanglandsShimuraCohomologyProof`, `SIGKILL -9`), halting before Phase 2.
  - **Isolated Recheck (`task-194`):** Both `IMF.CutRSIAdamW` (5 theorems) and `MotivicLanglandsShimuraCohomologyProof` (5 theorems) passed with `rc=0` and strictly standard axioms (`propext`, `Classical.choice`, `Quot.sound`).

---

### Step 6 — Technical Paper 2172

- **Artifact:** `papers/phase_6_blackwell_kernels_and_dma_engines/PAPER_2172_BRIDGE_1_5B_E2E_AND_ROUTER_BIAS_CONVERGENCE.md`
- Documents the 5-stage analysis, all measured metrics from Steps 1–4, regression test pass (`14 passed`), Lean 4 `lake build` status, and **Appendix A** with every reproducible command.

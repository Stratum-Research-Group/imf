# Session Status & Step-by-Step Technical Walkthrough (2026-12-02)

**Repository:** `/home/akarta/Projects/0.WiP/IMF` (`main`)  
**Baseline Commit:** `9eb906ff9ab1cd35ac89beb6c7d6773279b03181`  
**Target Hardware:** AMD Ryzen 5 7600X (6C/12T) | NVIDIA GeForce RTX 5060 Ti (Blackwell SM 12.0 / 16GB GDDR7)

---

## Live Status Update

| # | Task | Status | Key Outcome / Metric |
| :--- | :--- | :---: | :--- |
| 1 | Tune `DebiasedE8ProductVoronoiRouter` Bias Rate | **SMOKE-TESTED (UNPINNED)** | `768d 12L` `expert_cv = 0.024` observed at superseded `gamma = 0.4`, `±2.0` clamp on 225,288-token `--stream-mix` header openings (`gamma = 0.15`, `±1.0` committed in `1c73920`) |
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
  - Smoke-test `768d 12L` `--stream-mix` (100 steps on unpinned 225,288-token 4k-char openings, superseded parameters): `expert_cv = 0.061` (`gamma = 0.25`) → `expert_cv = 0.024` (`gamma = 0.4`, `±2.0` clamp, `1,042 tok/s`, `4,425.0 MiB` VRAM). Subsequently damped to `gamma = 0.15`, `±1.0` clamp in `1c73920` (see `docs/reports/PAPER_2172_PROVENANCE_AND_BLOCKER_AUDIT.txt`).
  - Reproducible `768d 12L` Three-Point Ablation on `data/expanded_corpus/sft_1b_tokens.pt` (`4,572,473` **SFT** tokens — not general text — `sha256: 6b9729f39e8471fb2c548ffa1f60c5ecf4ad77d026029a2eaa392a651b2dde72`, `checkpoints/hybrid_bpe_tokenizer_4k.json`, `--router-clamp 1.0`, `200` steps; `benchmark_results/router_bias_768d_sft1b_repro.json`):
    - `--router-gamma 0.0` (untuned zero-point): `init_sft_ppl = 4379.59 -> final_sft_ppl = 5.78` (`ce = 1.7544`), **`expert_cv = 1.323`**, `8,086 tok/s`, `7,911.1 MiB` VRAM.
    - `--router-gamma 0.05`: `init_sft_ppl = 4379.59 -> final_sft_ppl = 5.73` (`ce = 1.7457`), `expert_cv = 0.048`, `7,844 tok/s`, `7,917.5 MiB` VRAM.
    - `--router-gamma 0.15` (committed default): `init_sft_ppl = 4379.59 -> final_sft_ppl = 5.64` (`ce = 1.7300`), **`expert_cv = 0.009`**, `8,526 tok/s`, `7,910.9 MiB` VRAM.
  - Reproducible `768d 12L` Three-Point Ablation on `data/frontier_corpus/full_untruncated_36m_tokens_4k.pt` (`42,325,665` frontier technical tokens, `sha256: 23a47e054014db1313be7449064380057f883414c3297056b008aaa54c4b6ae8`, `checkpoints/hybrid_bpe_tokenizer_4k.json`, `--router-clamp 1.0`, `200` steps; `benchmark_results/router_bias_768d_42m_repro.json`):
    - `--router-gamma 0.0` (untuned zero-point): `init_ppl = 4176.47 -> final_ppl = 12.60` (`ce = 2.5336`), **`expert_cv = 1.322`**, `8,430 tok/s`, `7,910.2 MiB` VRAM.
    - `--router-gamma 0.05`: `init_ppl = 4176.47 -> final_ppl = 12.41` (`ce = 2.5187`), `expert_cv = 0.047`, `8,330 tok/s`, `7,919.1 MiB` VRAM.
    - `--router-gamma 0.15` (committed default): `init_ppl = 4176.47 -> final_ppl = 12.28` (`ce = 2.5077`), **`expert_cv = 0.020`**, `8,754 tok/s`, `7,916.9 MiB` VRAM.
  - **2,000-Step Windowed Convergence (`42.3M`-token corpus, `--router-clamp 1.0`, `benchmark_results/router_bias_768d_42m_2k_g005.json` & `g015.json`):**
    - `--router-gamma 0.05`: `final_ppl = 3.04` (`ce = 1.1102`), `7,434 tok/s`, cumulative `expert_cv = 0.0014`, `steps 1000–2000` `win(200)_cv` mean `0.0074` (`0.0016–0.0155`), `steps 1800–2000` mean `0.0053` (`0.0016–0.0088`), per-expert cumulative deviation `-0.182%` to `+0.249%`.
    - `--router-gamma 0.15`: `final_ppl = 3.01` (`ce = 1.1025`), `7,711 tok/s`, cumulative `expert_cv = 0.0005`, `steps 1000–2000` `win(200)_cv` mean `0.0036` (`0.0014–0.0059`), `steps 1800–2000` mean `0.0030` (`0.0018–0.0037`), per-expert cumulative deviation `-0.070%` to `+0.073%`.
  - **Calibrated conclusion:** Measured against the Poisson counting floor ($1/\sqrt{N}$: `0.00057` cumulative at `3.07M`/expert, `0.0018` per `200`-step window at `307k`/expert), **`gamma = 0.15` reaches the cumulative counting floor (`0.0005`)** while `gamma = 0.05` remains `2.4x` above it (`0.0014`, `~0.13%` residual) with real windowed excursions up to `0.0155` (`~8.6x` floor). Neither arm starves any expert; single-run `3.01` vs `3.04` PPL and `7,711` vs `7,434 tok/s` (`1–4%`) establish **no quality or throughput degradation** rather than a loss/speed win.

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

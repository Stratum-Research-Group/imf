# Paper 2172 — `IMFCoprocessorBridge` 1.5B `.imf` v2 End-to-End Verification & `DebiasedE8ProductVoronoiRouter` Bias Convergence

**Author:** Nicholas Charles Mynhardt (Stratum Research Group)  
**Date:** 2026-12-02  
**Credits:** *Grouped Mixture-of-Experts (GMoE)* (`arXiv:2611.36205`); *Mixture-of-Loops Transformer (MoLT)* (`arXiv:2611.34923`); *Plato's Key* Orthogonal Procrustes Alignment  
**Target Hardware:** AMD Ryzen 5 7600X (6C/12T) | NVIDIA GeForce RTX 5060 Ti (Blackwell SM 12.0 / 16GB GDDR7)

---

## Abstract

> [!WARNING]
> **Reproducibility & Smoke-Test Notice (2026-12-23):** The `expert_cv = 0.024` and `--stream-mix` numbers reported in Sections 3.1 and 3.4 below were **smoke-test runs on an unpinned live-tree header corpus** (`161` files truncated to `4,000` characters each, `225,288` tokens total under untracked `checkpoints/code_bpe_tokenizer_v2.json`), executed at a superseded intermediate setting (`gamma = 0.4`, `rel_err.clamp(-2.0, 2.0)`) that was later replaced by `gamma = 0.15`, `rel_err.clamp(-1.0, 1.0)` in commit `1c73920` without CLI flags. See `docs/reports/PAPER_2172_PROVENANCE_AND_BLOCKER_AUDIT.txt`.

We document `IMFCoprocessorBridge` end-to-end verification with `checkpoints/imf_distilled_frontier_1.5b.imf` (verified Python execution at `11.58 tok/s` + Lean 4 kernel gating), real mid-layer cross-width Orthogonal Procrustes alignment (`896d -> 768d`) between `checkpoints/imf_distilled_frontier.imf` and `checkpoints/imf_nextgen_polytope_lm.imf` (`full_cos_sim = 0.8596`, `test_cos_sim = 0.7022`), `MoLTKVMemory` cross-loop KV reuse wiring (`--use-molt-kv --molt-loops`) in `train_nextgen_polytope_lm.py`, and smoke-test router bias-rate experiments (`expert_cv = 0.024` at superseded `gamma = 0.4`, `±2.0` clamp).

---

## Stage 1: Empirical Paradox & 768d Router Collapse

1. **768d Router Bias Convergence:** Under `gamma = 0.05` sign-only updates (`torch.sign(delta)`), `DebiasedE8ProductVoronoiRouter` at `768d 12L` exhibited `expert_cv = 0.798` on `--hf-stream` and `0.2228` on 50-step anisotropic `768d` activations, as fixed `±0.05` steps could not track fast Muon-Cayley updates or scale with `logit_scale`. Eval passes also polluted `last_expert_counts`.
2. **Real-IMF Cross-Width Alignment:** Synthetic QR projections (`rel_err ~ 1e-7`) do not measure how real `896d` (`Qwen2.5-0.5B-Instruct` in `.imf` v2) and `768d` (`IMFNextGenPolytopeLM` in `.imf` v2) mid-layer manifolds align across shared prompts.
3. **1.5B `.imf` v2 Coprocessor Gating:** `IMFCoprocessorBridge` stored `frontier_imf_path` (`checkpoints/imf_distilled_frontier_1.5b.imf`) without a `generate_frontier` execution path wired into `process_coprocessor_request`.

---

## Stage 2: Intermediate Heuristic Hypotheses

- **Hypothesis A (Sign-only bias with larger clamp):** *Refuted.* Fixed-magnitude `sign(delta)` still oscillates near balance and under-corrects dead experts when `logit_scale > 2.83`.
- **Hypothesis B (Logit-scale-normalized proportional dual update + training-only count accumulation):** *Smoke-test observation (unpinned header corpus, superseded parameters).* Updating `expert_bias` proportionally to `(avg - counts) / avg` scaled by `logit_scale / sqrt(8)` with `gamma = 0.4` and `clamp_(-8.0, 8.0)` (`rel_err` clamped to `±2.0`) yielded `expert_cv = 0.024` over 100 steps on the 225,288-token `--stream-mix` header corpus; committed `1c73920` subsequently damped defaults to `gamma = 0.15` and `rel_err.clamp(-1.0, 1.0)` to eliminate synthetic bang-bang oscillation.

---

## Stage 3: Rigorous Mathematical Deduction & Measured Results

### 3.1 Proportional GMoE Dual Bias Convergence (`imf/nextgen_blackwell_ops.py`) — Smoke-Test Runs
For expert counts $c_e$ accumulated strictly during `self.training`, mean load $\bar{c} = \frac{1}{E}\sum_e c_e$, and relative load error $r_e = \mathrm{clip}\!\left(\frac{\bar{c} - c_e}{\bar{c} + \epsilon}, -2, 2\right)$ (subsequently damped to $[-1, 1]$ with $\gamma = 0.15$ in `1c73920`):
$$b_e \leftarrow \mathrm{clip}\!\left(b_e + \gamma \cdot \frac{|\alpha_{\text{logit}}|}{2\sqrt{2}} \cdot r_e,\; -8.0,\; 8.0\right)$$
- **Synthetic anisotropic `768d` (50 steps):** `cumulative_cv` drops from `0.2228` (`gamma = 0.05` sign) to `0.0657` (`gamma = 0.25` proportional).
- **Smoke-test `768d 12L` `--stream-mix` (100 steps on 225,288-token 4k-char openings, not reproducible from `1c73920`):** `expert_cv = 0.061` at `gamma = 0.25` (`1,178 tok/s`, `4,418.2 MiB` VRAM) and `expert_cv = 0.024` at `gamma = 0.4`, `±2.0` clamp (`1,042 tok/s`, `4,425.0 MiB` VRAM).
- **Reproducible `768d 12L` Three-Point Ablation on Real `4.57M`-Token SFT Corpus (`benchmark_results/router_bias_768d_sft1b_repro.json`):** `200` steps on `data/expanded_corpus/sft_1b_tokens.pt` (`4,572,473` **SFT** tokens — not general text — `sha256: 6b9729f39e8471fb2c548ffa1f60c5ecf4ad77d026029a2eaa392a651b2dde72`) with tracked `checkpoints/hybrid_bpe_tokenizer_4k.json` and `--router-clamp 1.0` (replacing the orphan `0.798` `--hf-stream` prior on this corpus with the measured untuned `gamma = 0.0` zero-point):
  - **`--router-gamma 0.0` (untuned zero-point):** `init_sft_ppl = 4379.59 -> final_sft_ppl = 5.78` (`ce = 1.7544`), **`expert_cv = 1.323`**, `8,086 tok/s`, `7,911.1 MiB` VRAM (`3m02s`).
  - **`--router-gamma 0.05` (low-rate proportional):** `init_sft_ppl = 4379.59 -> final_sft_ppl = 5.73` (`ce = 1.7457`), `expert_cv = 0.048`, `7,844 tok/s`, `7,917.5 MiB` VRAM (`3m10s`).
  - **`--router-gamma 0.15` (committed default):** `init_sft_ppl = 4379.59 -> final_sft_ppl = 5.64` (`ce = 1.7300`), **`expert_cv = 0.009`** (**147x** tighter than untuned `1.323`, **5.3x** tighter than `0.048`), `8,526 tok/s`, `7,910.9 MiB` VRAM (`2m57s`).
- **Reproducible `768d 12L` Three-Point Ablation on `42.3M`-Token Frontier Technical Corpus (`benchmark_results/router_bias_768d_42m_repro.json`):** `200` steps on `data/frontier_corpus/full_untruncated_36m_tokens_4k.pt` (`42,325,665` tokens, `sha256: 23a47e054014db1313be7449064380057f883414c3297056b008aaa54c4b6ae8`) with tracked `checkpoints/hybrid_bpe_tokenizer_4k.json` and `--router-clamp 1.0`:
  - **`--router-gamma 0.0` (untuned zero-point):** `init_ppl = 4176.47 -> final_ppl = 12.60` (`ce = 2.5336`), **`expert_cv = 1.322`**, `8,430 tok/s`, `7,910.2 MiB` VRAM.
  - **`--router-gamma 0.05`:** `init_ppl = 4176.47 -> final_ppl = 12.41` (`ce = 2.5187`), `expert_cv = 0.047`, `8,330 tok/s`, `7,919.1 MiB` VRAM.
  - **`--router-gamma 0.15` (committed default):** `init_ppl = 4176.47 -> final_ppl = 12.28` (`ce = 2.5077`), **`expert_cv = 0.020`** (**66.1x** tighter than untuned `1.322`), `8,754 tok/s`, `7,916.9 MiB` VRAM.
- **Calibrated Claim (200-Step Early-Training vs. 2,000-Step Convergence):**
  - At **200 steps**, `--router-gamma 0.15 --router-clamp 1.0` reduces `expert_cv` from `1.323 -> 0.009` (`4.57M` SFT) and `1.322 -> 0.020` (`42.3M` frontier) with a `~2.4%–2.5%` perplexity improvement (`5.78 -> 5.64` SFT, `12.60 -> 12.28` frontier); at 200 steps, `gamma = 0.15` exhibits a `2.2x` corpus shift (`0.009` vs `0.020`) while `gamma = 0.05` sits at `0.048` vs `0.047`.
  - **2,000-Step Windowed Convergence (`benchmark_results/router_bias_768d_42m_2k_g005.json`, `benchmark_results/router_bias_768d_42m_2k_g015.json`):** Running both arms to `2,000` steps on `data/frontier_corpus/full_untruncated_36m_tokens_4k.pt` (`42.3M` tokens) with `200`-step rolling-window CV and per-expert token counts logged every `50` steps shows that **both arms converge to the sub-`0.01` floor** with zero starved experts:
    - **`--router-gamma 0.05`:** `init_ppl = 4176.47 -> final_ppl = 3.04` (`ce = 1.1102`), `7,434 tok/s`, cumulative `expert_cv = 0.0014`; `steps 1000–2000` `win(200)_cv` mean **`0.0074`** (`0.0016–0.0155`), `steps 1800–2000` mean **`0.0053`** (`0.0016–0.0088`). Cumulative per-expert counts sit within **`-0.182%` to `+0.249%`** of uniform (`[3,066,404 .. 3,079,650]`).
    - **`--router-gamma 0.15` (committed default):** `init_ppl = 4176.47 -> final_ppl = 3.01` (`ce = 1.1025`), `7,711 tok/s`, cumulative `expert_cv = 0.0005`; `steps 1000–2000` `win(200)_cv` mean **`0.0036`** (`0.0014–0.0059`), `steps 1800–2000` mean **`0.0030`** (`0.0018–0.0037`). Cumulative per-expert counts sit within **`-0.070%` to `+0.073%`** of uniform (`[3,069,859 .. 3,074,252]`).
    - **Asymptotic takeaway (against Poisson counting floor $1/\sqrt{N}$):** With $N \approx 3.07\times 10^6$ tokens per expert cumulatively (Poisson floor $\approx 0.00057$) and $N \approx 3.07\times 10^5$ per `200`-step window (floor $\approx 0.0018$), **`gamma = 0.15` reaches the cumulative counting floor (`0.0005`)** with `steps 1800–2000` `win(200)_cv` in `0.0018–0.0037` (`1.0–2.1x` floor), whereas **`gamma = 0.05` remains `2.4x` above the cumulative floor (`0.0014`, `~0.13%` residual imbalance)** with real `steps 1000–2000` load fluctuations up to `0.0155` (`~8.6x` windowed floor; `0.0088` or `~4.9x` in `1800–2000`). Neither arm starves any expert. Single-run perplexity (`3.01` vs `3.04`) and throughput (`7,711` vs `7,434 tok/s`) differences (`1–4%`, single seed, no error bars) establish **no loss or throughput degradation**, not a loss or speed advantage for `0.15`.

### 3.2 Real-IMF Orthogonal Procrustes Alignment (`scripts/platos_key_procrustes.py --real-imf`)
Extracting mid-layer last-token activations across 32 shared prompts (`H_donor: [32, 896]` from `checkpoints/imf_distilled_frontier.imf`, `H_recip: [32, 768]` from `checkpoints/imf_nextgen_polytope_lm.imf`) and solving $R \in \mathbb{R}^{896 \times 768}, \alpha \in \mathbb{R}$ via `fit_procrustes_map` (`benchmark_results/procrustes_real_imf_alignment.json`):
- **Train split (24 prompts):** `alpha_train = 5.255016`, `train_rel_err = 0.494454`, `train_cos_sim = 0.870998`.
- **Held-out split (8 prompts):** `test_rel_err = 0.733938`, `test_cos_sim = 0.702162`.
- **Full 32 prompts:** `alpha_full = 5.161942`, `full_rel_err = 0.514179`, `full_cos_sim = 0.859632`.

### 3.3 `IMFCoprocessorBridge` 1.5B `.imf` v2 End-to-End Verification (`benchmark_results/coprocessor_bridge_1.5b_e2e.json`)
- **Frontier 1.5B load (`checkpoints/imf_distilled_frontier_1.5b.imf`):** `frontier_loaded = true`, `28,655.02 ms`.
- **Python generation + AST/sandbox verification:** `11.58 tok/s` (`27` tokens, `2,331.98 ms`), `verified = true`, `stdout = "12"`, `verify_python` latency `68.6 ms`.
- **Lean 4 generation + kernel verification:** `15.34 tok/s` (`24` tokens, `1,564.79 ms`), kernel gate correctly rejected incomplete tactic stub (`verified = false`, `sorryAx` detected in `860.46 ms`), while canonical Lean 4 proof (`canon_add_comm`) passed (`verified = true`, axioms `[propext, Quot.sound]`, `840.39 ms`).
- **Native speculative decoder:** `32` tokens at `4.02 tok/s` (`acceptance_rate = 0.85%`, `7,957.31 ms`).

### 3.4 `MoLTKVMemory` Loop-Forcing Training Support (`imf/nextgen_polytope_lm.py`, `train_nextgen_polytope_lm.py`)
`NextGenPolytopeBlock.forward` and `IMFNextGenPolytopeLM.forward` now accept `use_molt_kv` and `molt_loops`, maintaining per-layer `MoLTKVMemory` banks with block-causal masking `tril(T, T).repeat(1, n_bank)` across recurrent loops (`--use-molt-kv --molt-loops 2` verified at `2,102 tok/s`, `378.7 MiB` VRAM on `256d 4L`).

---

## Stage 4: Critical Bottleneck & Regression Verification

- `pytest -q tests/test_nextgen_polytope_training.py tests/test_coprocessor_bridge.py`: **16 passed** in `29.30s` (including `test_debiased_e8_router_eval_no_count_and_768d_convergence` with damped `gamma = 0.15`, `rel_err.clamp(-1.0, 1.0)` and `test_nextgen_polytope_lm_molt_kv_loop_forcing`).
- Speculative drafter/target `4K` checkpoints (`imf_fluency_lm_4k.pt`, `imf_drafter_fluency_4k.pt`) exhibit low acceptance (`0.85%`) on code prompts, motivating distillation alignment with `1.5B` `.imf` v2 via the Procrustes map above.

---

## Stage 5: Verified Invariant & Formal Kernel Grounding

- `lake build` (root and `lean_pilot`) exited with code `0`.
- `scripts/verify_lean4_axioms.py` Phase 1b checked **605 theorems** across `455` root modules; `2` transient failures (`IMF.CutRSIAdamW` from concurrent `/tmp/_AxiomAudit_*.lean` collision, and `MotivicLanglandsShimuraCohomologyProof` from `SIGKILL -9` under concurrent Lean load) were both rechecked in isolation (`rc=0`, strictly `propext`, `Classical.choice`, `Quot.sound`). Phase 2 manifest regeneration remains open for a clean single-instance run.

---

## Appendix A: Reproducible Command (`cmd`) Reference

All commands below were executed from the repository root (`/home/akarta/Projects/0.WiP/IMF`) using `.venv/bin/python`:

1. **768d Router Bias Tuning & Verification (`DebiasedE8ProductVoronoiRouter`, `gamma = 0.4`):**
   ```bash
   PYTHONUNBUFFERED=1 .venv/bin/python train_nextgen_polytope_lm.py \
     --stream-mix --steps 100 --d-model 768 --num-layers 12 --save-prefix /tmp/tuned_768d
   ```
   *(Synthetic anisotropic 768d microbenchmark:)*
   ```bash
   .venv/bin/python -c "import torch; from imf.nextgen_blackwell_ops import DebiasedE8ProductVoronoiRouter; torch.manual_seed(42); r=DebiasedE8ProductVoronoiRouter(768,8,top_k=2).cuda(); m=torch.randn(1,1,768,device='cuda')*3.0; h=torch.zeros(8,device='cuda'); [ (lambda idx: (r.update_expert_biases(), h.add_(torch.bincount(idx.reshape(-1),minlength=8).float())))(r(m+0.3*torch.randn(8,128,768,device='cuda'))[0]) for _ in range(50) ]; print((h.std()/h.mean()).item())"
   ```

2. **Real Mid-Layer Hidden-State Extraction & Procrustes Alignment (`896d -> 768d`):**
   ```bash
   PYTHONUNBUFFERED=1 .venv/bin/python scripts/platos_key_procrustes.py --real-imf
   ```
   Output artifact: `benchmark_results/procrustes_real_imf_alignment.json`.

3. **`IMFCoprocessorBridge` 1.5B `.imf` v2 End-to-End Verification (Speculative + Python + Lean 4):**
   ```bash
   PYTHONUNBUFFERED=1 .venv/bin/python -c "
   import json, os, time, torch
   from imf.coprocessor_bridge import IMFCoprocessorBridge
   bridge = IMFCoprocessorBridge(device='cuda' if torch.cuda.is_available() else 'cpu')
   t0 = time.perf_counter(); loaded = bridge.load_frontier_model(); load_ms = round((time.perf_counter()-t0)*1000, 2)
   spec_res = bridge.process_coprocessor_request({'task':'speculative_generate','prompt':'def add(a, b):\n    return ','max_tokens':32})
   py_gen = bridge.process_coprocessor_request({'task':'frontier_generate','prompt':'Write a Python function add_two(a, b) that returns a + b, then print(add_two(7, 5)). Only output valid Python code, no markdown:\n','max_tokens':48})
   py_code = '\n'.join(ln for ln in py_gen.get('completion','').splitlines() if not ln.strip().startswith('\`\`\`'))
   py_ver = bridge.process_coprocessor_request({'task':'verify_python','code':py_code,'expected_output':'12'})
   lean_gen = bridge.process_coprocessor_request({'task':'frontier_generate','prompt':'Complete this Lean 4 theorem with a valid tactic proof (no sorry, no markdown):\ntheorem add_zero_id (n : Nat) : n + 0 = n := by\n  ','max_tokens':24})
   first_line = lean_gen.get('completion','').splitlines()[0] if lean_gen.get('completion','').strip() else 'rfl'
   lean_ver = bridge.process_coprocessor_request({'task':'verify_lean','code':'theorem add_zero_id (n : Nat) : n + 0 = n := by\n  '+first_line.strip().strip('\`')})
   canon_lean = bridge.verify_lean4_code('theorem canon_add_comm (a b : Nat) : a + b = b + a := by omega')
   canon_py = bridge.verify_python_execution('def mul(x, y):\n    return x * y\nprint(mul(6, 7))', expected_output='42')
   "
   ```
   Output artifact: `benchmark_results/coprocessor_bridge_1.5b_e2e.json`.

4. **`MoLTKVMemory` Loop-Forcing Training:**
   ```bash
   PYTHONUNBUFFERED=1 .venv/bin/python train_nextgen_polytope_lm.py \
     --stream-mix --steps 20 --d-model 256 --num-layers 4 --use-molt-kv --molt-loops 2 --save-prefix /tmp/molt_test
   ```

5. **Regression Test Suite:**
   ```bash
   .venv/bin/pytest -q tests/test_nextgen_polytope_training.py tests/test_coprocessor_bridge.py
   ```

6. **Full Lean 4 Kernel & Axiom Audit (Blocks 27–32):**
   ```bash
   PYTHONUNBUFFERED=1 python3 scripts/verify_lean4_axioms.py
   ```
   Output manifest: `docs/thesis/proofs/LEAN4_KERNEL_AXIOM_VERIFICATION_REPORT.md`.

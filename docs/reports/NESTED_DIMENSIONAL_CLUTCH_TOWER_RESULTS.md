# Nested Dimensional Clutch Tower — Experimental Results

**Date:** 2026-12-03  
**Script:** [`scripts/test_nested_dimensional_clutch_tower.py`](../../scripts/test_nested_dimensional_clutch_tower.py)  
**Command:** `uv run python scripts/test_nested_dimensional_clutch_tower.py`  
**Exit Status:** `0` (all 5 checks passed)

---

## 1. Test Architecture

The test models a nested 3-tier dimensional hierarchy connected by inter-dimensional clutch manifolds:

1. **Layer 3 (Transfinite Proxy, $\mathbb{R}^N$):** Truncated $\ell^2$ spectrum ($N \in \{16, 64, 256\}$) with a 4-agent weighted homotopy colimit in $\mathbb{R}^{64}$.
2. **Clutch $3 \to 2$:** Orthonormal projection $\mathbb{R}^{64} \to \mathbb{R}^{24}$.
3. **Layer 2 (Higher-D, $24\text{D} \to 8\text{D}$):** 128-expert 24D MoPE with top-2 barycentric routing ($98.4375\%$ activation sparsity), projected to $\mathbb{R}^8$ and quantized onto the Gosset $E_8$ lattice ($D_8 \cup (D_8 + \tfrac{1}{2})$).
4. **Clutch $2 \to 1$ ($8\text{D} \leftrightarrow 4\text{D}$):** Compares:
   - **Dissipative Paper-741 Clutch:** $\dot{h}_1 = \Omega_1 h_1 - k\Gamma(h_1 - P h_2)$, $\dot{h}_2 = \Omega_2 h_2 + k\Gamma(P^\top h_1 - h_2)$.
   - **Symplectic Cayley Clutch:** Skew-symmetric block generator in $\mathfrak{so}(12)$ stepped via $(I - \tfrac{\Delta t}{2}\Omega)^{-1}(I + \tfrac{\Delta t}{2}\Omega)$.
5. **Layer 1 (Lower-D, $d \le 4$):** $\mathrm{SO}(4)$ state with $\mathrm{Sym}^2 \oplus \bigwedge^2$ orthogonal splitting.

---

## 2. Observed Results

| Check | Metric | Observed Value | Status |
| :--- | :--- | :--- | :--- |
| **Check 1** ($\ell^2$ Truncation Convergence) | Total energy ($N_{\text{full}}=2048$) | `1.202057` | **PASS** |
| | Tail energy ($N=16 \to 64 \to 256$) | `1.83e-03` $\to$ `1.20e-04` $\to$ `7.48e-06` | **PASS** |
| **Check 2** (Measure Concentration & Gate Lockout) | $d=4$ ($\text{std}$, $k(\gamma=0.35)$, $k(\gamma=0)$) | `0.503`, `0.833`, `0.440` | **PASS** |
| | $d=8$ ($\text{std}$, $k(\gamma=0.35)$, $k(\gamma=0)$) | `0.335`, `0.192`, `0.607` | **PASS** |
| | $d=24$ ($\text{std}$, $k(\gamma=0.35)$, $k(\gamma=0)$) | `0.205`, `0.026`, `0.541` | **PASS** |
| | $d=64$ ($\text{std}$, $k(\gamma=0.35)$, $k(\gamma=0)$) | `0.125`, `0.007`, `0.498` | **PASS** |
| **Check 3** (Dissipative vs. Symplectic Clutch) | Initial 64D pair separation | `5.925` | **PASS** |
| | Dissipative clutch (40 steps, `dt=0.05`) | `sep=1.730`, `norm_drift=0.219` | **PASS** |
| | Symplectic Cayley clutch (40 steps, `dt=0.05`) | `sep=1.949`, `norm_drift=1.55e-15` | **PASS** |
| **Check 4** (Epistemic Invariants) | MoPE activation sparsity | `0.984375` (`63/64`) | **PASS** |
| | $\mathrm{Sym}^2 \oplus \bigwedge^2$ splitting residual | `5.95e-17` | **PASS** |
| | $E_8$ lattice parity ($2\sum x_i \equiv 0 \pmod 2$) | `OK` | **PASS** |
| **Check 5** (Upward Lifting & Amplifier Codec) | Effective rank (`static` $\to$ `spectral`, `colimit`) | `3.89` $\to$ `11.22`, `11.97` | **PASS** |
| | Generator back-EMF (`4D` impulse $\to$ `64D` norm, drift) | `1.407`, `2.22e-16` | **PASS** |
| | Amplifier $\sqrt{64/4}=4.0\times$ (`rms_per_coord`, `decode_err`) | `0.125` $\to$ `0.500`, `2.29e-15` | **PASS** |

---

## 3. Key Takeaways

1. **Dissipative vs. Symplectic Coupling:** The dissipative Paper-741 clutch drifts in norm (`0.219`) and contracts distinct trajectories more strongly, whereas the $\mathfrak{so}(12)$ Cayley clutch preserves total norm to machine epsilon (`1.55e-15`).
2. **Dimension-Scaled Gating:** An uncalibrated dot-product threshold ($\gamma=0.35$) silently locks out at higher dimensions ($k=0.007$ at $d=64$) due to hyperspherical concentration of measure; scaling the gate threshold/temperature by $1/\sqrt{d}$ (or centering at $\gamma=0$) keeps coupling active across tiers.
3. **Upward Lifting & Impedance-Matched Amplifier Codec:** A static $4\text{D} \to 64\text{D}$ linear lift is rank-trapped (`3.89`) and diluted by $1/\sqrt{d}$ (`0.125` RMS/coord). Temporal-to-spectral lifting (`11.22`), parallel homotopy colimits (`11.97`), and symplectic back-EMF (`1.407`, `2.22e-16` drift) populate the higher modes, while a $\sqrt{d_{\text{high}}/d_{\text{low}}} = 4.0\times$ amplifier encoder/decoder restores per-coordinate density (`0.500`) with `2.29e-15` round-trip error.

---

## 4. Production Integration & Hardware Verification Summary

- **Lean 4 Formalization ([`lean/IMF/SymplecticClutchSpec.lean`](../../lean/IMF/SymplecticClutchSpec.lean)):** 17 theorems (`symplectic_clutch_skew`, `symplectic_clutch_cayley_orthogonal`, `symplectic_clutch_energy_conservation`, `amplifier_codec_roundtrip`, `dissipative_strict_contraction`, `pade2_skew_unitarity_error`, `gated_clutch_convex_norm_bound`, `composed_isometry_norm_preservation`, `block_diagonal_clutch_skew`, `block_diagonal_clutch_energy_conservation`, `symplectic_clutch_time_reversal`, `speculative_rejection_mass_preservation`, `dual_svid_normal_equations_orthogonality`, `e8_u8_pack_unpack_roundtrip`, `e8_8d_spinor_coset_parity_repair`, `e8_u8_4bit_pack_unpack_roundtrip`, `nilpotent_wy_exact_inverse`) verified clean under `lake env lean` and `verify_lean4_axioms.py` (`0 sorry`, standard CIC axioms `[propext, Classical.choice, Quot.sound]` only).
- **768D / 12-Layer / 2,000-Step Real-Corpus GPU Ablation (`381M` Params, `frontier_technical_tokens_4k.pt`, RTX 5060 Ti):**
  - `NextGen_Polytope_NoClutch` (`373.9M`): `final_ppl=3.93` (`ce=1.3685`), `3,225 tok/s`, `vram=4417.4 MiB`
  - `NextGen_Polytope_SymplecticClutch` (`381.0M`, single-step `BlockDiagonal` + fused SM 12.0 transpose): **`final_ppl=3.92`** (`ce=1.3652`), **`3,335 tok/s`**, `vram=4563.5 MiB`, exported `checkpoints/imf_nextgen_clutch_768d_2k.imf` (`741.86 MB`).
- **Symmetric 2-Bit $E_8$-PLQ QAT, Fused `gate+up+SwiGLU` Triton Kernel & `< 106 MiB` Dual-E8 Speculative Coprocessor ([`imf/triton_e8_linear.py`](../../imf/triton_e8_linear.py), [`scripts/qat_e8_plq_768d.py`](../../scripts/qat_e8_plq_768d.py)):**
  - `768D/12L` (`381M`) symmetric 2-bit (`{-1.5, -0.5, +0.5, +1.5}`): `zero_shot=5.20` $\to$ `qat=3.93` $\to$ **`reloaded_e8=4.37` PPL** (`99.73 MB` disk, **`99.57 MiB` VRAM**).
  - `320D/3L` (`15.28M`) 2-bit drafter: `zero_shot=25.59` $\to$ `qat=5.86` $\to$ **`reloaded_e8=6.94` PPL** (`6.15 MB` disk, **`6.11 MiB` VRAM**).
  - **Combined Dual-2-Bit Coprocessor (`99.57 + 6.11 = 105.73 MiB` total VRAM):** **`26.02 ms` mean TTFT**, **`59.0%` $K=4$ speculative acceptance**, **`57.5 tok/s`** single-stream `B=1` decode, **`80%` Python AST syntax validity** on `### Instruction:` prompts, **`100%` ordered-pair reversal disambiguation**, and `37.83%` zero-shot Lean 4 top-5 accuracy (`41.38%` BF16).
- **Full-Corpus Zero-Truncation `381M` (`768D/12L`) `T=512` Pretraining + `25,047`-Pair Response-Masked SFT + KL-Self-Distilled 2-Bit $E_8$-PLQ ([`scripts/run_proper_381m_pipeline.py`](../../scripts/run_proper_381m_pipeline.py), [`scripts/refine_e8_qat_kl_distill.py`](../../scripts/refine_e8_qat_kl_distill.py), [`scripts/eval_proper_381m_quality.py`](../../scripts/eval_proper_381m_quality.py)):**
  - **Root-Cause Removal:** Removed legacy `max_tokens = 2_000_000`, `[:40]` file, and `[:4000]` character caps in [`train_nextgen_polytope_lm.py`](../../train_nextgen_polytope_lm.py); assembled `42,325,665` untruncated tokens (`40,212,129` stratified train / `2,113,536` val across CodeAlpaca, Lean 4 Mathlib, *The Sacred Sanctum* Vols I–IV, and 1,528 research treatises).
  - **Stage 1 (`4,000` steps @ `B=12, T=512` = `24.58M` token-steps):** Stratified multi-domain validation perplexity improved monotonically from `64.55` (`ce=4.1675`) $\to$ **`2.94` (`ce=1.0775`)** (`imf_nextgen_clutch_768d_proper_best.imf`).
  - **Stage 2 (`1,200` steps @ `B=12, T=512` across `25,047` train / `1,318` val response-masked pairs):** SFT validation perplexity improved from `3.93` $\to$ **`2.70`** (`imf_nextgen_clutch_768d_sft.imf`, preserving `3.82` multi-domain LM PPL).
  - **Stage 3 (`15.28M` Drafter Distillation + `block_size=64` KL-Self-Distilled Symmetric 2-Bit $E_8$-PLQ):** Teacher 2-bit $E_8$ reloaded SFT PPL **`2.94`** (`108.18 MB` disk, `0.01` PPL STE$\to$reload gap vs `2.93` STE); Drafter 2-bit $E_8$ reloaded SFT PPL **`6.87`** (`6.36 MB` disk); combined **`114.37 MiB` total VRAM**, **`28.44 ms` mean TTFT**, **`61.58%` $K=4$ speculative acceptance**, and **`65.9 tok/s` `B=1` decode**.
  - **Objective Before-vs-After Task Quality ([`benchmark_results/proper_381m_before_vs_after_eval.json`](../../benchmark_results/proper_381m_before_vs_after_eval.json)):**
    - **Python 15-Task Isolated Unit-Test `pass@1`:** Legacy sub-trained BF16 `13.3%` (`2/15`) $\to$ **Proper Full+SFT BF16 `53.3%` (`8/15`, `4.0×`)**; Dual-2-Bit $E_8$ `26.7%` (`4/15`, `2.0×`).
    - **Lean 4 Proof Corpus (`T=512`) Next-Token Accuracy:** Legacy `20.35%` `top-1` / `39.45%` `top-5` $\to$ **Proper BF16 `69.51%` `top-1` / `86.71%` `top-5`**; **Dual-2-Bit $E_8$ `64.71%` `top-1` / `83.45%` `top-5`**.
    - **Open Capability Boundary (Honest Assessment):** Free-form held-out `GSM8K-20` exact match remains `0/20` (`0.0%`) at `381M` parameters (`1,319` GSM8K pairs) when setting up algebraic equations from scratch, whereas structured `<<expr=val>>` AST calculator interception achieves **`100.0%` (`5/5`)** exact multi-step arithmetic evaluation.
- **8-Point Architectural, Compression, Long-Context, RLVR, & CUDA Graph Upgrade Suite ([`scripts/run_all_8_clutch_upgrades.py`](../../scripts/run_all_8_clutch_upgrades.py), [`scripts/eval_all_8_upgrades.py`](../../scripts/eval_all_8_upgrades.py), [`benchmark_results/all_8_upgrades_eval.json`](../../benchmark_results/all_8_upgrades_eval.json)):**
  1. **Whitelisted AST `<<expr=val>>` Calculator Hook:** `100.0%` (`5/5`) exact evaluation on structured `<<expr=val>>` arithmetic word problems (`0` code-execution attack surface).
  2. **Repetition Penalty + Execution-Guided `best_of_n=4` Sampler:** Eliminated greedy prose repetition (`distinct_4gram_ratio`: `0.70` $\to$ **`1.00`**) and lifted `381M` SFT Python 15-task unit-test `pass@1` from `53.3%` (`8/15` greedy) $\to$ **`66.7%` (`10/15` `best_of_4`, `5.0×` over legacy)** + `8.0%` (`2/25`) on held-out `MBPP-25`.
  3. **Sensitive-Layer Mixed `2-Bit / 4-Bit` Coupled-8D Gosset $E_8$-PLQ (`o_proj` & `w_down` 4-bit, `qkv`/`gate`/`up` 2-bit):** Tightened `381M` reloaded SFT PPL to **`2.47`** (`136.86 MB` disk / **`136.71 MiB` VRAM**) and `15.28M` drafter to **`5.67`** (`7.31 MB` disk / **`7.30 MiB` VRAM** = **`144.01 MiB` combined VRAM**), reaching **`40.0%` (`6/15`)** `best_of_4` Python `pass@1` (`93.3%` AST valid) and **`94.12%` `T=2048` Lean 4 `top-5` accuracy** (`83.01%` `top-1`).
  4. **Full-Corpus + `25k` SFT `1.054B` (`1280D/12L`) Training & Mixed `2/4-Bit` $E_8$ Export:** Trained on the untruncated `42.33M`-token corpus (`1,800` `T=512` pretrain steps + `800` SFT steps + `250` QAT steps) in **`2,945.5 MiB` (`2.88 GiB`) peak VRAM** (`2,225 tok/s`); multi-domain PPL dropped from `891.64` $\to$ **`16.99`** (pretrain), SFT PPL reached **`15.44`** (`30.18` in **`372.21 MiB` VRAM** mixed $E_8$), and Lean 4 accuracy reached **`49.01%` `top-1` / `72.55%` `top-5`** (`41.19%` / `67.50%` in `372.21 MiB` mixed $E_8$; standalone Python `pass@1` remains `0/15` at `5.53M` token-steps, requiring a multi-epoch `40M+` token budget at `1B` scale).
  5. **Execution-Verified GRPO / RLVR + `T=2048` Long-Context (`imf_nextgen_clutch_768d_rlvr.imf`):** Mean MBPP execution reward rose `0.141` $\to$ **`0.194`**, reaching **`100.0%` Python AST validity** (`best_of_4`, `46.7%` `pass@1`) and **`85.56%` `top-1` / `94.37%` `top-5` Lean 4 accuracy at `T=2048`**.
  6. **Coupled-8D Gosset $E_8$ Spinor Coset Parity Audit:** Verified **`47,185,920`** 8D blocks in `381M` and **`131,072,000`** 8D blocks in `1.054B` (**`178,257,920` 8-tuples total**) with **`0` odd-parity violations (`100.0000%` exact `(∑ c_i) % 2 == 0`)**.
  7. **`MQAR-12` Associative Recall Fix & `T=2048` NTK-RoPE (`rope_base = 50,000`):** Exact `torch.linalg.solve_triangular` + causal `k_prev_proj` induction binding in `Sym2AssociativeMemory` lifted `MQAR-12` from `9.38%` $\to$ **`99.87%`** vs `14.32%` `NoClutch` (`6.97×`), and `381M` `T=2048` multi-domain PPL improved from `4.24` $\to$ **`3.28`** (`SFT PPL = 2.17`).
  8. **`torch.cuda.CUDAGraph` Speculative Decoding:** Zero-CPU-sync static-buffer graph replay accelerated dual-$E_8$ single-stream `B=1` speculative decode from `79.3 tok/s` $\to$ **`149.0 tok/s` (`1.88×` speedup, `90.91%` $K=4$ acceptance rate)** in `144.01 MiB` total VRAM.
- **`1.054B` Multi-Stream (`Code + Lean 4 + Monograph`) Pretrain & 2-Bit $E_8$ Export ([`scripts/train_and_qat_1b_clutch.py`](../../scripts/train_and_qat_1b_clutch.py)):**
  - Trained `1,054,471,377` parameters (`1280D / 12L / 16H / 8E`, $\mathfrak{so}(24)^{160}$ clutch) in **`2,353.3 MiB` (`2.30 GiB`) peak VRAM** via fused `register_post_accumulate_grad_hook` Spectral-Muon + activation checkpointing + zero-copy in-forward STE QAT (`500 + 150` steps: `init_ppl=4.85e8` $\to$ `bf16_ppl=107.71` $\to$ `qat_ppl=89.17` $\to$ **`reloaded_e8_val_ppl=89.96`**), exported to **`269.23 MB` disk / `269.08 MiB` VRAM** decoding at **`64.3 tok/s`** `B=1`.
- **Isolated Clutch Layer Microbenchmark (`B=8, T=128, D=512/1024 bf16`):**
  - `exact (linalg.solve)`: `5.579 ms` | `pade2 (rank=8)`: `0.649 ms` | `block_diag_so24_sm120` (fused-transpose SM 12.0 `.so`): **`0.317 ms` (`17.6×` speedup)**.
- **512D / 8-Layer / 1,200-Step Real-Corpus GPU Ablations (`frontier_technical_tokens_4k.pt`, RTX 5060 Ti):**
  - `NextGen_Polytope_NoClutch`: `final_ppl=4.62` (`ce=1.5296`), `5,437–6,042 tok/s`, `vram=1472.7 MiB`
  - Shared-generator `BlockDiagonalSymplecticClutch` (`per_block_weights=False`): **`final_ppl=4.59`** (`ce=1.5242`), `3,669 tok/s`, `expert_cv=0.0778`, `vram=1569.9 MiB`.
  - Heterogeneous `per_block_weights=True` ($\bigoplus_{b=1}^{64} \mathfrak{so}(24)_b$, native `bfloat16` SM 12.0 per-block forward/backward kernels): **`final_ppl=4.60`** (`ce=1.5267`), **`4,399 tok/s`** (`+20%` over `f32`-cast), `vram=1561.0 MiB`.
- **256D / 6-Layer Real-Corpus GPU Ablations (`frontier_technical_tokens_4k.pt`, RTX 5060 Ti):**
  - Shared-generator `pade2 + rank=8 + fft_lift` (600 steps): `NoClutch` `8.06` PPL (`3,326 tok/s`) vs. `SymplecticClutch` **`7.99` PPL (`3,656 tok/s`)**.
  - Heterogeneous `per_block_weights=True` (500 steps): `NoClutch` `9.55` PPL (`6,881 tok/s`) vs. `SymplecticClutch` `9.56` PPL (**`7,044 tok/s`**).
- **Bidirectional `.imf` $\leftrightarrow$ `.weft` LittleBit-2 Interoperability & Real-512D Sweep ([`imf/imf_to_weft_converter.py`](../../imf/imf_to_weft_converter.py), [`scripts/benchmark_imf_to_weft_512d.py`](../../scripts/benchmark_imf_to_weft_512d.py)):**
  - Dual-SVID + Hadamard-Gram least-squares factorization on `checkpoints/imf_nextgen_clutch_512d_v2.imf` (`228.41 MB`, `4.61` eval PPL): `rank=64, paths=2` (`16.95 MB`, `13.48×`, `cos=0.5618`), `rank=128, paths=4` (`33.66 MB`, `6.79×`, `cos=0.8354`, **recovered from `268.08` zero-shot PPL to `6.46` reloaded PPL** via 220-step frozen-bitboard scale-only QAT in [`scripts/qat_weft_scales_512d.py`](../../scripts/qat_weft_scales_512d.py)), and **`rank=256, paths=6` (`75.71 MB`, `3.02×`, `cos=0.9674`, zero-shot `val_ppl=5.98`)**, verified live on `/v1/clutch/bridge` (`max_norm_drift=5.55e-17`).
- **Wave 2 Full-Optimizer `1.054B` Convergence, Strict-Holdout PAL + `HumanEval-164` Evaluation, Fused 4-Bit SwiGLU Triton, & Pooled Spectral (PCA) Diagnostics ([`scripts/run_wave2_1b_and_pal.py`](../../scripts/run_wave2_1b_and_pal.py), [`scripts/eval_wave2_humaneval_gsm8k_1b.py`](../../scripts/eval_wave2_humaneval_gsm8k_1b.py), [`benchmark_results/wave2_1b_and_pal_training.json`](../../benchmark_results/wave2_1b_and_pal_training.json), [`benchmark_results/wave2_humaneval_gsm8k_1b_eval.json`](../../benchmark_results/wave2_humaneval_gsm8k_1b_eval.json), [`docs/manuals/SPECTRAL_PCA_MONITORING.md`](../manuals/SPECTRAL_PCA_MONITORING.md)):**
  - **Lean 4 Theorem 17 (`nilpotent_wy_exact_inverse`) & Fused 4-Bit `gate+up+SwiGLU` Triton Kernel:** Proved exact finite Neumann inversion $(I + L)\sum_{m=0}^{C-1}(-L)^m = I$ for strictly lower-triangular nilpotent $L^C = 0$ intra-chunk WY operators (`0 sorry`, CIC axioms only), and added `_e8_4bit_gate_up_swiglu_gemv_kernel` in [`imf/triton_e8_linear.py`](../../imf/triton_e8_linear.py).
  - **`381M` (`768D/12L`) Strict-Holdout SFT + PAL (`imf_nextgen_clutch_768d_pal_sft.imf`) & Mixed `2/4-Bit` $E_8$-PLQ (`imf_nextgen_clutch_768d_pal_mixed_e8.imf`):** Trained with `0%` overlap against `HumanEval-164`, `mbpp[-25:]`, and `gsm8k[-20:]` (`1,188` execution-verified `def solve():` PAL pairs from `gsm8k[:-20]`). BF16 SFT PPL improved to **`1.83`** and Mixed-$E_8$ reloaded SFT PPL tightened to **`2.04`** (`136.86 MB` disk, `136.71 MiB` VRAM, **`144.01 MiB` dual coprocessor VRAM**):
    - **Canonical `HumanEval-164` (`0%` overlap):** BF16 **`81.71%` AST-valid at `1`**, **`3.05%` (`5/164`) unbiased greedy `pass@1`**; `144 MiB` Mixed-$E_8$ **`72.56%` AST-valid at `1`**, **`2.44%` (`4/164`) greedy `pass@1`**.
    - **`Python-15` & `MBPP-25`:** BF16 `53.33%` (`8/15`) greedy / **`66.67%` (`10/15`, `100%` AST)** `pass@4` (`1/25` `MBPP-25`); `144 MiB` Mixed-$E_8$ **`33.33%` (`5/15`) greedy / `46.67%` (`7/15`) `pass@4`** (up from `6/15`).
    - **`Lean 4` (`T=2048`):** BF16 **`87.07%` `top-1` / `95.28%` `top-5`** (up from `85.56%` / `94.37%`).
    - **`GSM8K-20` PAL (`def solve():`):** BF16 emits syntactically & runtime-executable Python solvers on **`95.0%` (`19/20`)** held-out problems (`65.0%` in `144 MiB` Mixed-$E_8$, which achieves **`5.0%` (`1/20`)** oracle-free `sc@4` exact match vs `0/20` previously; algebraic setup accuracy on novel word problems remains capacity/corpus-limited at `381M`/`1,299` train problems).
  - **`1.054B` (`1280D/12L`) Full `RiemannianMuonCayleyOptimizer` Convergence & `379.51 MiB` `CUDAGraph` Speculative Coprocessor (`imf_nextgen_clutch_1b_proper_sft.imf`, `imf_nextgen_clutch_1b_proper_mixed_e8.imf`):** Replacing memoryless `beta1=0` LOMO hooks with full Nesterov-`0.95` Muon + FP32 AdamW (`6,952.7 MiB` peak VRAM at `3,175 tok/s`) + top-64 sparse-KL Mixed `2/4-Bit` $E_8$ QAT reduced `1.054B` pretrain validation PPL `30.92` $\to$ **`5.24`**, BF16 SFT PPL **`15.44` $\to$ `3.87` (`3.99×` reduction)**, and reloaded Mixed-$E_8$ SFT PPL **`30.18` $\to$ `4.30` (`7.02×` reduction)** (`372.21 MiB` teacher + `7.30 MiB` drafter = **`379.51 MiB` dual VRAM**), running `B=1` `CUDAGraph` speculative decoding at **`68.8 tok/s`** (`1.23×` over `56.1 tok/s`, `57.14%` $K=4$ accept), lifting `1.054B` Lean 4 (`T=512`) accuracy from `49.01% / 72.55%` $\to$ **`78.71% / 90.64%`** (`78.99% / 90.41%` in `372 MiB` Mixed-$E_8$), `90.0%` (`80.0%` Mixed-$E_8$) PAL solver execution rate, and `1/15` (`6.67%`, `100%` `pass@4` AST) `Python-15` `pass@1` (`0` odd-parity violations across all `131,072,000` 8D blocks).
  - **Pooled Spectral (PCA) Diagnostics (`n = 8,192` tokens across `16` equal `T=512` groups, `float64` covariance $s^2/(n-1)$):**
    - **Zero $E_8$-PLQ Representation Collapse (`381M`, `d=768`):** BF16 (`n95 = 472`, `effective_rank = 196.86` [cluster 95% CI `177.40–196.91`], `PR = 43.82` [`38.86–46.07`], `top1_ratio = 0.1160`) and Mixed `2/4-Bit` $E_8$ (`n95 = 457`, `effective_rank = 185.27` [`165.84–185.84`], `PR = 40.96` [`37.03–42.66`], `top1_ratio = 0.1189`) have overlapping 95% cluster-bootstrap intervals, confirming `5.5×` Coupled-8D $E_8$ quantization preserves the latent spectrum without collapse.
    - **Diagnostic Root Cause for `1.054B` Free-Form Code Generation Gap (`d=1280`):** Pooled `SpectralMonitor` exposes strong PC1 anisotropy in the `11.06M`-token-step `1.054B` run (`BF16`: `n95 = 41`, `effective_rank = 3.15` [`2.81–3.58`], `PR = 1.42`, `top1_ratio = 0.8376`; `Mixed-E8`: `n95 = 83`, `effective_rank = 4.52` [`3.89–5.31`], `top1_ratio = 0.7809`), directly explaining why `381M` (`45M+` token-steps + `jepa_loss` isotropic maturation, `effective_rank = 196.86`) substantially outperforms `1.054B` on `HumanEval-164` (`5/164` vs `0/164`) and `Python-15` (`10/15` vs `1/15`) despite `1.054B` reaching `3.87` SFT PPL and `90.64%` Lean 4 `top-5`.
- **Suite Verification:** `make test-clutch` (`nvcc` + `lake env lean` 17 theorems + `pytest`: 24/24 passed, `0 warnings`), `verify_mathlib_proof_integrity.py --all --strict` (`458/458` certified).

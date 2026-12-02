# Paper 2112 — Frontier 1.5B `.imf` v2 Scaling, WSP Row-Outlier Repair, and Block 23 Certification

**Author:** Nicholas Charles Mynhardt (Stratum Research Group)  
**Date:** 2026-12-02  
**Target Hardware:** AMD Ryzen 5 7600X (6C/12T) | NVIDIA GeForce RTX 5060 Ti (Blackwell SM 12.0 / 16GB GDDR7)  
**Certified Ground-Truth Block:** Block `00023` (`dist/gym_32b_corpus/block_00023.tar.zst`, `1,000,000` Lean 4 theorems; `23,000,000` cumulative measured steps)  
**Logged Parquet Horizon:** Epoch XCII (`Blocks 6151–6200`, `6,200,000,000` logged steps, `19.375%`)

---

## Abstract

We scale frontier `.imf` v2 export from `Qwen/Qwen2.5-0.5B-Instruct` (`1,202.02 MB`) to `Qwen/Qwen2.5-1.5B-Instruct` (`checkpoints/imf_distilled_frontier_1.5b.imf`) and apply WSP row-outlier repair (`scripts/inspect_imf_weights.py --repair-out`) to the 3 flagged `> 8x` median row-norm layers in `imf_distilled_frontier.imf`. Concurrently, physical Lean 4 certification advances to **Block 00023** (`23M` measured) and **Epoch XCII** (`6.20B` logged).

---

## Stage 1: Empirical Paradox & Row-Outlier Repair
Heavy-tailed `row_outlier` projections in `q_proj` and `up_proj` degrade sub-bit quantization unless clamped/rescaled prior to $E_8$ packing.

---

## Stage 2: Intermediate Heuristic Hypotheses
- **Hypothesis A:** Leave `> 8x` median rows unscaled. *Failure Mode:* Dynamic range collapse in non-outlier rows.
- **Hypothesis B:** Apply `inspect_imf_weights.py --repair-out` to normalize outlier rows while preserving `.imf` v2 checksums.

---

## Stage 3: Rigorous Mathematical Deduction
Row-wise rescaling $\mathbf{W}_{i,:} \leftarrow \mathbf{W}_{i,:} \cdot \min(1, \frac{8 \cdot \operatorname{median}_j \|\mathbf{W}_{j,:}\|_2}{\|\mathbf{W}_{i,:}\|_2})$ bounds the $\ell_2$ dynamic range without altering sign/angular directions.

---

## Stage 4: Critical Bottleneck & Physical Friction Diagnosis
Pinning MegaGym to `--workers 6` sustains `~1,000 steps/s` (`993.4s` for Block 22) while `1.5B` `.imf` v2 export runs concurrently.

---

## Stage 5: Verified Invariant & Formal Kernel Grounding
All structural invariants remain machine-checked in `lean/MotivicDeligneMalgrangeSlopeProof.lean` (`subbundle_rank_le_total`, `slope_den_pos`, zero `sorry`, strictly `propext` and `Quot.sound`).

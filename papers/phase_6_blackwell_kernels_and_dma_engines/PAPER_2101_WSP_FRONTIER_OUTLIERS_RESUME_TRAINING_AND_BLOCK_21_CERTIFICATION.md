# Paper 2101 — WSP Frontier Row-Outlier Diagnostics, Resume-Checkpoint Polytope Scaling, and Block 21 Certification

**Author:** Nicholas Charles Mynhardt (Stratum Research Group)  
**Date:** 2026-12-02  
**Target Hardware:** AMD Ryzen 5 7600X (6C/12T) | NVIDIA GeForce RTX 5060 Ti (Blackwell SM 12.0 / 16GB GDDR7)  
**Certified Ground-Truth Block:** Block `00021` (`dist/gym_32b_corpus/block_00021.tar.zst`, `1,000,000` Lean 4 theorems; `21,000,000` cumulative measured steps)  
**Logged Parquet Horizon:** Epoch XC (`Blocks 6051–6100`, `6,100,000,000` logged steps, `19.0625%`)

---

## Abstract

Running `scripts/inspect_imf_weights.py` on `checkpoints/imf_distilled_frontier.imf` (`Qwen/Qwen2.5-0.5B-Instruct`, `291` tensors, `1,202.02 MB`) detects **3 heavy-tailed `row_outlier` (> 8x median row norm) projections** (`model.layers.0.self_attn.q_proj.weight`, `model.layers.2.mlp.up_proj.weight`, `model.layers.21.mlp.up_proj.weight`), whereas Muon-Cayley `IMFNextGenPolytopeLM` checkpoints exhibit `0` anomalies. We pair this WSP diagnostic with `--resume-ckpt` checkpoint continuation in `train_nextgen_polytope_lm.py` (`768d 12L`, `--hf-stream`) and physical Lean 4 **Block 00021** (`21M` measured) + **Epoch XC** (`6.10B` logged).

---

## Stage 1: Empirical Paradox & Row-Outlier Asymmetry
Standard Euclidean AdamW pretraining (`Qwen2.5-0.5B-Instruct`) produces heavy-tailed row-norm spikes (`> 8x` median) in attention `q_proj` and MLP `up_proj` layers, degrading sub-bit quantization dynamic range.

---

## Stage 2: Intermediate Heuristic Hypotheses
- **Hypothesis A:** Uniformly quantize all layers. *Failure Mode:* Outlier rows inflate global step sizes.
- **Hypothesis B:** Flag row-scale outliers via `inspect_imf_weights.py` and apply Muon-Cayley orthogonalization + `--resume-ckpt` continuation.

---

## Stage 3: Rigorous Mathematical Deduction
Cayley retraction $\mathbf{W}_{t+1} = (\mathbf{I} - \frac{\eta}{2}\mathbf{A}_t)^{-1}(\mathbf{I} + \frac{\eta}{2}\mathbf{A}_t)\mathbf{W}_t$ preserves spectral norms across resumed training horizons.

---

## Stage 4: Critical Bottleneck & Physical Friction Diagnosis
Pinning MegaGym to `--workers 6` sustains `~400 steps/s` while `768d 12L` BF16 training (`4.4 GB` VRAM) runs concurrently on the RTX 5060 Ti.

---

## Stage 5: Verified Invariant & Formal Kernel Grounding
All structural invariants remain machine-checked in `lean/MotivicDeligneMalgrangeSlopeProof.lean` (`subbundle_rank_le_total`, `slope_den_pos`, zero `sorry`, strictly `propext` and `Quot.sound`).

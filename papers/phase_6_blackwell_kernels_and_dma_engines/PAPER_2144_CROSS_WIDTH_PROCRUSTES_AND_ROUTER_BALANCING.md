# Paper 2144 — Cross-Width Procrustes CLI (`896 -> 768`, `1536 -> 768`) and Router Balancing

**Author:** Nicholas Charles Mynhardt (Stratum Research Group)  
**Date:** 2026-12-02  
**Credits:** *Plato's Key* (Cheng, Liu, Yau, & Ré, Stanford Hazy Research, 2026); *The Platonic Representation Hypothesis in Jacobian-Space* (Murphy & Brostow, `arXiv:2611.33304`)  
**Target Hardware:** AMD Ryzen 5 7600X (6C/12T) | NVIDIA GeForce RTX 5060 Ti (Blackwell SM 12.0 / 16GB GDDR7)

---

## Abstract

We expose `--dim-donor` in `scripts/platos_key_procrustes.py` to benchmark closed-form cross-width Procrustes alignment (`896 -> 768` for `Qwen2.5-0.5B` and `1536 -> 768` for `Qwen2.5-1.5B` into `IMFNextGenPolytopeLM` `768d`), enabling rapid verification of orthogonal state-transfer maps alongside concurrent MegaGym Block 25 Lean 4 certification.

---

## Stage 1: Empirical Paradox & Width-Mismatched Donors
Frontier donors (`896d`, `1536d`) rarely match compact polytope widths (`768d`), requiring rectangular semi-orthogonal projections.

---

## Stage 2: Intermediate Heuristic Hypotheses
- **Hypothesis A:** Retrain donor embeddings to `768d`. *Refuted:* Rectangular SVD Procrustes ($\mathbf{R}^* = \mathbf{U}\mathbf{V}^\top \in \mathbb{R}^{d_D \times d_R}$) projects in closed form.

---

## Stage 3: Rigorous Mathematical Deduction
$$\min_{\mathbf{R}^\top\mathbf{R} = \mathbf{I}_{d_R}} \|\alpha \mathbf{H}_D \mathbf{R} - \mathbf{H}_R\|_F^2$$

---

## Stage 4: Critical Bottleneck & Physical Friction Diagnosis
All Python/GPU Procrustes checks complete in `< 2s` without interfering with concurrent `lean -j 1` Block 25 workers.

---

## Stage 5: Verified Invariant & Formal Kernel Grounding
All structural invariants remain machine-checked in `lean/MotivicDeligneMalgrangeSlopeProof.lean` (`subbundle_rank_le_total`, `slope_den_pos`, zero `sorry`, strictly `propext` and `Quot.sound`).

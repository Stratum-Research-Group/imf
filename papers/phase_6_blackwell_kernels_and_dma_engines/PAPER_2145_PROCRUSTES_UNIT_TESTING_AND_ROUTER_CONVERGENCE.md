# Paper 2145 — Cross-Width Procrustes Regression Testing & Router Convergence

**Author:** Nicholas Charles Mynhardt (Stratum Research Group)  
**Date:** 2026-12-02  
**Credits:** *Plato's Key* (Cheng, Liu, Yau, & Ré, Stanford Hazy Research, 2026); *The Platonic Representation Hypothesis in Jacobian-Space* (Murphy & Brostow, `arXiv:2611.33304`)  
**Target Hardware:** AMD Ryzen 5 7600X (6C/12T) | NVIDIA GeForce RTX 5060 Ti (Blackwell SM 12.0 / 16GB GDDR7)

---

## Abstract

We add automated regression coverage (`test_round12_cross_width_procrustes_cli`) for cross-width Procrustes state-transfer tooling (`scripts/platos_key_procrustes.py --dim-donor`) alongside concurrent MegaGym Block 25 Lean 4 certification.

---

## Stage 1: Empirical Paradox & Regression Drift
As `platos_key_procrustes.py` evolves to support rectangular projections (`896 -> 768`, `1536 -> 768`), CLI flags and SVD contracts must remain regression-tested.

---

## Stage 2: Intermediate Heuristic Hypotheses
- **Hypothesis A:** Manual CLI spot-checks suffice. *Refuted:* Automated `pytest` assertions prevent silent regressions.

---

## Stage 3: Rigorous Mathematical Deduction
`fit_procrustes_map` guarantees $\mathbf{R}^\top \mathbf{R} = \mathbf{I}_{d_R}$ via reduced-rank SVD $\mathbf{U}\mathbf{V}^\top$.

---

## Stage 4: Critical Bottleneck & Physical Friction Diagnosis
Targeted `pytest -k test_round12_` executes in `< 5s` without contending with concurrent `lean -j 1` Block 25 workers.

---

## Stage 5: Verified Invariant & Formal Kernel Grounding
All structural invariants remain machine-checked in `lean/MotivicDeligneMalgrangeSlopeProof.lean` (`subbundle_rank_le_total`, `slope_den_pos`, zero `sorry`, strictly `propext` and `Quot.sound`).

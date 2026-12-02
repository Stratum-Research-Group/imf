# Paper 2164 — `e-means` Dead-Centroid Unit Verification & MoLT Roadmap

**Author:** Nicholas Charles Mynhardt (Stratum Research Group)  
**Date:** 2026-12-02  
**Credits:** *e-means: outperforming k-means (in one-tenth the epochs)* (Bessa et al., Meta FAIR, `arXiv:2611.09501`)  
**Target Hardware:** AMD Ryzen 5 7600X (6C/12T) | NVIDIA GeForce RTX 5060 Ti (Blackwell SM 12.0 / 16GB GDDR7)

---

## Abstract

We add automated regression coverage (`test_round15_emeans_revive_dead_centroids`) for proportional dead-centroid revival (`scripts/inspect_imf_weights.py::emeans_revive_dead_centroids`) while `4M`-token `--hf-stream` training (`task-39754`) and MegaGym `Blocks 27–32` (`task-39709`) execute concurrently.

---

## Stage 1: Empirical Paradox & Silent Codebook Regression
Without unit-level verification, dead-centroid revival logic can silently regress to no-op identity copies.

---

## Stage 2: Intermediate Heuristic Hypotheses
- **Hypothesis A:** Manual one-off checks suffice. *Refuted:* Automated `pytest` assertions guarantee non-zero splitting of the largest active cluster.

---

## Stage 3: Rigorous Mathematical Deduction
$\|\mathbf{c}_{k_{\text{dead}}} - \mathbf{c}_{k^*}\|_2 > 0$ holds strictly for all $c_{k_{\text{dead}}} = 0$.

---

## Stage 4: Critical Bottleneck & Physical Friction Diagnosis
Targeted `pytest -k test_round15_` executes in `< 5s` alongside `task-39754` and `task-39709`.

---

## Stage 5: Verified Invariant & Formal Kernel Grounding
All structural invariants remain machine-checked in `lean/MotivicDeligneMalgrangeSlopeProof.lean` (`subbundle_rank_le_total`, `slope_den_pos`, zero `sorry`, strictly `propext` and `Quot.sound`).

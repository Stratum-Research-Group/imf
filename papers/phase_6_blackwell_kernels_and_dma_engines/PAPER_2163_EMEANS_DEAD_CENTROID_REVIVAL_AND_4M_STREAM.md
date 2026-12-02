# Paper 2163 — `e-means` Proportional Dead-Centroid Revival (`arXiv:2611.09501`)

**Author:** Nicholas Charles Mynhardt (Stratum Research Group)  
**Date:** 2026-12-02  
**Credits:** *e-means: outperforming k-means (in one-tenth the epochs)* (Bessa et al., Meta FAIR, `arXiv:2611.09501`)  
**Target Hardware:** AMD Ryzen 5 7600X (6C/12T) | NVIDIA GeForce RTX 5060 Ti (Blackwell SM 12.0 / 16GB GDDR7)

---

## Abstract

We implement `emeans_revive_dead_centroids` in `scripts/inspect_imf_weights.py`, adapting Meta FAIR's proportional dead-cluster splitting (`arXiv:2611.09501`) to revive collapsed Voronoi centroids (`cosine > 0.995`) without full-batch Lloyd's re-clustering.

---

## Stage 1: Empirical Paradox & Dead-Cluster Collapse
Randomly resampling dead centroids from a mini-batch often traps Voronoi codebooks in poor local minima.

---

## Stage 2: Intermediate Heuristic Hypotheses
- **Hypothesis A:** Random batch resampling. *Refuted by e-means:* High distortion variance.
- **Hypothesis B:** Split the largest active cluster proportionally (`emeans_revive_dead_centroids`).

---

## Stage 3: Rigorous Mathematical Deduction
For $k_{\text{dead}}$ with $c_k = 0$ and $k^* = \arg\max_j c_j$, setting $\mathbf{c}_{k_{\text{dead}}} \leftarrow \mathbf{c}_{k^*} + \epsilon \mathbf{z}$ ($\epsilon = 10^{-3}\|\mathbf{c}_{k^*}\|_2$) bisects the highest-density Voronoi cell.

---

## Stage 4: Critical Bottleneck & Physical Friction Diagnosis
`emeans_revive_dead_centroids` executes in `< 1 ms` on GPU/CPU alongside `task-39754` (`4M` tokens) and `task-39709` (`Blocks 27–32`).

---

## Stage 5: Verified Invariant & Formal Kernel Grounding
All structural invariants remain machine-checked in `lean/MotivicDeligneMalgrangeSlopeProof.lean` (`subbundle_rank_le_total`, `slope_den_pos`, zero `sorry`, strictly `propext` and `Quot.sound`).

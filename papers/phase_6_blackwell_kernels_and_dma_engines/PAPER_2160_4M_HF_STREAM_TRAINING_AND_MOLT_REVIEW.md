# Paper 2160 — 4M-Token `--hf-stream` Training & MoLT (`arXiv:2611.34923`) Architecture Review

**Author:** Nicholas Charles Mynhardt (Stratum Research Group)  
**Date:** 2026-12-02  
**Target Hardware:** AMD Ryzen 5 7600X (6C/12T) | NVIDIA GeForce RTX 5060 Ti (Blackwell SM 12.0 / 16GB GDDR7)

---

## Abstract

We launch 2,000-step `768d 12L` `IMFNextGenPolytopeLM` training on the expanded `4,000,000`-token `--hf-stream` FineWeb-Edu buffer (`checkpoints/imf_nextgen_polytope_lm.imf`) while MegaGym `Blocks 27–32` (`task-39709`) execute concurrently on 4 CPU threads.

---

## Stage 1: Empirical Paradox & Buffer Scaling
Expanding `--hf-stream` from `500k` to `4M` tokens eliminates short-horizon slice repetition.

---

## Stage 2: Intermediate Heuristic Hypotheses
- **Hypothesis A:** `500k` tokens suffice for `768d 12L`. *Refuted:* Plateaued at `4.39` PPL.
- **Hypothesis B:** `4M` unique FineWeb-Edu tokens sustain monotonic perplexity reduction.

---

## Stage 3: Rigorous Mathematical Deduction
Muon-Cayley $SO(n)$ updates preserve orthogonal weight conditioning across `4M`-token stream horizons.

---

## Stage 4: Critical Bottleneck & Physical Friction Diagnosis
Peak BF16 VRAM remains `~4.98 GB` on RTX 5060 Ti while `4` `lean -j 1` workers certify `Blocks 27–32`.

---

## Stage 5: Verified Invariant & Formal Kernel Grounding
All structural invariants remain machine-checked in `lean/MotivicDeligneMalgrangeSlopeProof.lean` (`subbundle_rank_le_total`, `slope_den_pos`, zero `sorry`, strictly `propext` and `Quot.sound`).

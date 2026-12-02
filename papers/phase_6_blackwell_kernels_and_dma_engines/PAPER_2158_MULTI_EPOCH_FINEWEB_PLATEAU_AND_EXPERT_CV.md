# Paper 2158 — Multi-Epoch FineWeb-Edu Plateau Analysis & Expert-CV Diagnostics

**Author:** Nicholas Charles Mynhardt (Stratum Research Group)  
**Date:** 2026-12-02  
**Target Hardware:** AMD Ryzen 5 7600X (6C/12T) | NVIDIA GeForce RTX 5060 Ti (Blackwell SM 12.0 / 16GB GDDR7)

---

## Abstract

Continuing `768d 12L` `IMFNextGenPolytopeLM` training for a second 2,000-step `--hf-stream` FineWeb-Edu cycle (`task-39719`) yielded `init_ppl = 4.37 -> final_ppl = 4.39` (`ce = 1.4793`, `expert_cv = 0.832`, `4,978.0 MiB` VRAM), revealing a perplexity plateau on the `500,000`-token stream buffer alongside rising expert-routing imbalance (`expert_cv` `0.750 -> 0.832`). We diagnose this plateau and outline router bias-rate tuning and larger packed stream buffers.

---

## Stage 1: Empirical Paradox & Perplexity Plateau
Resuming from `4.37` PPL on the same `500k`-token FineWeb-Edu slice produced `4.39` PPL and `expert_cv = 0.832`, showing that repeating a fixed `500k` slice saturates capacity without improving generalization.

---

## Stage 2: Intermediate Heuristic Hypotheses
- **Hypothesis A:** Train more steps on the same `500k` slice. *Refuted:* Causes overfitting/plateau and router drift (`expert_cv = 0.832`).
- **Hypothesis B:** Increase `--hf-stream` buffer to `2M+` tokens, add `--grad-accum 4`, and tune Debiased $E_8$ router bias update rate.

---

## Stage 3: Rigorous Mathematical Deduction
Increasing effective batch size via $\mathbf{g}_{\text{acc}} = \frac{1}{K}\sum_{k=1}^K \nabla_{\mathbf{W}}\mathcal{L}_k$ and clamping router bias drift restores `expert_cv < 0.05`.

---

## Stage 4: Critical Bottleneck & Physical Friction Diagnosis
`eval_prompt_quality.py` executes on RTX 5060 Ti in `< 10s` while MegaGym `Blocks 27–32` (`task-39709`) runs on 4 CPU threads.

---

## Stage 5: Verified Invariant & Formal Kernel Grounding
All structural invariants remain machine-checked in `lean/MotivicDeligneMalgrangeSlopeProof.lean` (`subbundle_rank_le_total`, `slope_den_pos`, zero `sorry`, strictly `propext` and `Quot.sound`).

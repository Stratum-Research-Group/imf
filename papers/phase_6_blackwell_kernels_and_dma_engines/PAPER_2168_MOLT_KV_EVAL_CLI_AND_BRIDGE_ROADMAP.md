# Paper 2168 — `--use-molt-kv` Evaluation CLI (`arXiv:2611.34923`) & Bridge Integration

**Author:** Nicholas Charles Mynhardt (Stratum Research Group)  
**Date:** 2026-12-02  
**Credits:** *Mixture-of-Loops Transformer (MoLT)* (`arXiv:2611.34923`)  
**Target Hardware:** AMD Ryzen 5 7600X (6C/12T) | NVIDIA GeForce RTX 5060 Ti (Blackwell SM 12.0 / 16GB GDDR7)

---

## Abstract

We expose `--use-molt-kv` in `scripts/eval_prompt_quality.py` to benchmark `MoLTKVMemory` (`arXiv:2611.34923`) decoding throughput alongside standard `LieAlgebraicRollingKVCache` generation, while continuous MegaGym `Blocks 27–32` (`task-39709`) execute on 4 CPU threads.

---

## Stage 1: Empirical Paradox & Evaluation Parity
Comparing standard rolling KV vs. `MoLTKVMemory` requires a single CLI toggle (`--use-molt-kv`) over identical prompts.

---

## Stage 2: Intermediate Heuristic Hypotheses
- **Hypothesis A:** Hardcode `use_molt_kv=True`. *Refuted:* Prevents clean A/B throughput comparisons.

---

## Stage 3: Rigorous Mathematical Deduction
A/B throughput $\Delta_{\text{tok/s}}$ isolates the exact memory-readout overhead of `MoLTKVMemory`.

---

## Stage 4: Critical Bottleneck & Physical Friction Diagnosis
`eval_prompt_quality.py --use-molt-kv` executes on RTX 5060 Ti without contending with `task-39709`.

---

## Stage 5: Verified Invariant & Formal Kernel Grounding
All structural invariants remain machine-checked in `lean/MotivicDeligneMalgrangeSlopeProof.lean` (`subbundle_rank_le_total`, `slope_den_pos`, zero `sorry`, strictly `propext` and `Quot.sound`).

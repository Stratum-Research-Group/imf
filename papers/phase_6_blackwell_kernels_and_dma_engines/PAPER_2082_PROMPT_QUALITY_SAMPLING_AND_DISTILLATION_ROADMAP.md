# Paper 2082 — Prompt-Quality Audit, Top-p Repetition-Penalized Decoding, and Frontier Sub-Bit Distillation Roadmap

**Author:** Nicholas Charles Mynhardt (Stratum Research Group)  
**Date:** 2026-12-01  
**Target Hardware:** AMD Ryzen 5 7600X (6C/12T) | NVIDIA GeForce RTX 5060 Ti (Blackwell SM 12.0 / 16GB GDDR7)  
**Logged Parquet Horizon:** Epoch LXXXVIII (`Blocks 5951–6000`, `6,000,000,000` logged steps, `18.75%`)

---

## Abstract

While `IMFNextGenPolytopeLM` (`256d`, `4` layers, `8` experts) achieves `4.96` perplexity (`ce = 1.6017`, `expert_cv = 0.006`, `291.5 MiB` VRAM) at 2,000 steps on `sft_1b_tokens.pt`, raw perplexity does not guarantee coherent open-ended generation. In this paper, we benchmark `scripts/eval_prompt_quality.py` on CUDA across Python, Lean 4, arithmetic, and JSON instruction prompts, diagnosing two distinct failure modes: (i) greedy argmax decoding induces deterministic token loops (`tracetracetrace...`) at `68–101 tok/s`, and (ii) bounded local corpora (`sft_1b_tokens.pt`) lack general-world and instruction-following breadth. We resolve (i) via repetition-penalized nucleus (`top_p = 0.9`, `temperature = 0.7`, `repetition_penalty = 1.15`) rolling-KV decoding, and address (ii) via `--stream-mix` / `--hf-stream` multi-domain packing and continuous MegaGym + training orchestration (`scripts/run_continuous_loop.py`).

---

## Stage 1: Empirical Paradox & Prompt-Quality Audit

Evaluating `IMFCoprocessorBridge` (`imf_fluency_lm_4k.pt`) vs. `IMFNextGenPolytopeLM` (`imf_nextgen_polytope_lm.imf`) on `scripts/eval_prompt_quality.py` revealed:
1. **`imf_fluency_lm_4k.pt` (Euclidean AdamW baseline):** `2.18–6.59 tok/s` on CUDA, emitting raw byte-level artifacts (`="Fp\r1l.M...`, `_pLemma...`).
2. **`imf_nextgen_polytope_lm.imf` (Muon-Cayley + Debiased $E_8$):** `68.42–101.1 tok/s` on CUDA, emitting valid domain subwords (`Tensor`, `quaternion`, `invariant`), but collapsing into greedy argmax loops (`tracetracetrace...`).

---

## Stage 2: Intermediate Heuristic Hypotheses

- **Hypothesis A (Perplexity-Only Sufficiency):** Lowering training cross-entropy on `sft_1b_tokens.pt` alone will produce general reasoning. *Refuted:* `4.96` PPL on a bounded local corpus does not confer zero-shot instruction following.
- **Hypothesis B (Decoding + Corpus Breadth Co-Design):** Eliminating greedy loops requires repetition-penalized nucleus sampling in `generate_rolling`, while general-world reasoning requires streaming multi-domain corpora (`--stream-mix --hf-stream`) or sub-bit distillation from frontier open-weight instruct models.

---

## Stage 3: Rigorous Mathematical Deduction

For logit vector $\mathbf{z}_t \in \mathbb{R}^{|V|}$ and previously generated token set $S_t$, repetition penalty $\gamma = 1.15$ rescales:
$$z'_{t,v} = \begin{cases} z_{t,v} / \gamma & v \in S_t,\ z_{t,v} \ge 0 \\ z_{t,v} \cdot \gamma & v \in S_t,\ z_{t,v} < 0 \\ z_{t,v} & v \notin S_t \end{cases}$$
followed by temperature-scaled softmax $p_v = \operatorname{softmax}(z'_{t,v} / \tau)$ truncated to the minimal nucleus $V_p$ with $\sum_{v \in V_p} p_v \ge p_{\text{top}}$.

---

## Stage 4: Critical Bottleneck & Physical Friction Diagnosis

- **CPU vs. CUDA Inference:** Running `eval_prompt_quality.py` on CPU took `>1,800s` per prompt (`0.01 tok/s`), whereas CUDA (`RTX 5060 Ti`) executes in `~0.24s` per prompt (`68–101 tok/s`).
- **Concurrent Lean 4 Contention:** Running `12` `lean -j 1` workers alongside heavy Python/CUDA jobs caused batch `110` timeouts (`>300s`); pinning MegaGym to `6` workers (`--workers 6`) stabilizes per-worker CPU/RAM headroom.

---

## Stage 5: Verified Invariant & Continuous Execution Grounding

- `scripts/eval_prompt_quality.py` provides reproducible CUDA prompt-quality telemetry (`benchmark_results/prompt_quality_eval.json`).
- `scripts/run_continuous_loop.py` alternates `imf.run_megagym_32b --blocks 1 --resume` with `train_nextgen_polytope_lm.py --stream-mix` under graceful `SIGINT` handling.

# Holographic LLM Architecture Guide & Benchmark Report

- **Branch:** `feat/holographic-llm`
- **Plan:** [HOLOGRAPHIC_LLM_PLAN.md](file:///home/akarta/Projects/0.WiP/IMF/docs/roadmaps/HOLOGRAPHIC_LLM_PLAN.md)
- **Benchmark Data:** [holographic_llm_benchmark.json](file:///home/akarta/Projects/0.WiP/IMF/benchmark_results/holographic_llm_benchmark.json)

---

## 1. Architecture Overview

This branch extends IMF's geometric primitives (Cayley $\mathrm{SO}(D)$ rotors, Poincaré ball $\mathbb{D}_\kappa^n$ gyrovector space, and the extended binary Golay code $\mathcal{G}_{24}$) into a three-layer **Holographic LLM** stack:

1. **Phase 1 — Distributed HRR-Cayley Rolling State** ([holographic_hrr_layer.py](file:///home/akarta/Projects/0.WiP/IMF/imf/holographic_hrr_layer.py))
   - Binds keys and values via circular convolution $\mathcal{F}^{-1}(\mathcal{F}(k_t) \odot \mathcal{F}(v_t))$ with unitary-spectrum normalization (`unitary_fft_normalize`) so circular correlation acts as the exact algebraic inverse.
   - Evolves an $O(1)$ rolling state $m_t = \gamma (m_{t-1} R(\Omega)) + \text{bind}(k_t, v_t)$ using an orthogonal Cayley rotor $R(\Omega) \in \mathrm{SO}(D)$ and damped retention $\gamma \in (0, 1)$.
   - **Holographic property:** Every bound item is smeared across all $D$ dimensions, so masking/cutting the state vector degrades recall smoothly ($\propto \sqrt{\text{kept fraction}}$) rather than erasing localized items.

2. **Phase 2 — Multi-Scale MERA / RG Bulk on $\mathbb{D}_\kappa^n$** ([holographic_mera_bulk.py](file:///home/akarta/Projects/0.WiP/IMF/imf/holographic_mera_bulk.py))
   - Builds a hierarchical Renormalization Group (RG) tower from boundary tokens into deeper Poincaré ball scales using unitary $\mathrm{SO}(2D)$ `CayleyDisentangler` blocks and Ungar Möbius gyroaddition (`mobius_add`).
   - Performs multi-scale entanglement-wedge readout weighted by Poincaré geodesic distance (`hyperbolic_distance` from [hyperbolic_polytope_tiling.py](file:///home/akarta/Projects/0.WiP/IMF/imf/hyperbolic_polytope_tiling.py)).

3. **Phase 3 — Golay $\mathcal{G}_{24}$ Holographic Error-Correcting Denoiser** ([holographic_leech_ecc.py](file:///home/akarta/Projects/0.WiP/IMF/imf/holographic_leech_ecc.py))
   - Reuses `generate_extended_golay_codewords` from [leech_lattice.py](file:///home/akarta/Projects/0.WiP/IMF/imf/leech_lattice.py) to project 24D latent blocks onto the 4,096 bipolar codewords of $\mathcal{G}_{24}$ $[24, 12, 8]$.
   - Supports differentiable training via Straight-Through Estimator (STE) and recovers corrupted/erased activations via maximum-likelihood codeword projection.

4. **Phase 4 — Fused Triton Scan & Lean 4 Formalization**
   - **Triton Kernel** ([triton_fused_hrr_cayley.py](file:///home/akarta/Projects/0.WiP/IMF/imf/kernels/triton_fused_hrr_cayley.py)): `fused_cayley_hrr_scan` executes the full temporal Cayley-HRR recurrence inside a single Triton kernel (`_fused_cayley_scan_kernel`), automatically used during CUDA inference (`torch.no_grad()`, `dim <= 512`).
   - **Lean 4 Proofs** ([HolographicNormInvariant.lean](file:///home/akarta/Projects/0.WiP/IMF/lean/HolographicNormInvariant.lean)): Machine-verified (`0 sorry`, standard axioms `[propext, Classical.choice, Quot.sound]` only) proofs of unitary-spectrum HRR round-trip (`hrr_unitary_frequency_round_trip`), frequency-domain norm preservation (`hrr_unitary_frequency_norm_preservation`), and the damped Cayley-HRR quadratic step bound (`holographic_damped_cayley_step_bound`).

---

## 2. Quick Usage

```python
import torch
from imf.holographic_hrr_layer import HolographicSequenceBlock
from imf.holographic_mera_bulk import HolographicMERABulk
from imf.holographic_leech_ecc import HolographicGolayECC

x = torch.randn(2, 64, 192, device="cuda")

hrr = HolographicSequenceBlock(dim=192).cuda()
mera = HolographicMERABulk(dim=192, num_scales=3).cuda()
ecc = HolographicGolayECC(dim=192).cuda()  # dim must be a multiple of 24

y, final_state = hrr(x, return_state=True)
y = mera(y)
y = ecc(y)
```

---

## 3. Verification & Test Results

Run all Phase 1–3 unit and acceptance tests:

```bash
.venv/bin/pytest tests/test_holographic_hrr_layer.py tests/test_holographic_mera_bulk.py tests/test_holographic_leech_ecc.py -v
```

- **Result:** **17 passed** (`0` failed, `0` skipped) in `60.57s`:
  - [test_holographic_hrr_layer.py](file:///home/akarta/Projects/0.WiP/IMF/tests/test_holographic_hrr_layer.py): 6 passed (exact round-trip, "cut-in-half" graceful degradation, Cayley orthogonality & bounded state, CUDA/CPU gradients, Triton forward parity, Triton backward autograd parity)
  - [test_holographic_mera_bulk.py](file:///home/akarta/Projects/0.WiP/IMF/tests/test_holographic_mera_bulk.py): 5 passed (Möbius ball containment, $\mathrm{SO}(2D)$ disentangler orthogonality, non-power-of-2 RG tower shapes, subregion masking bulk retention, gradients)
  - [test_holographic_leech_ecc.py](file:///home/akarta/Projects/0.WiP/IMF/tests/test_holographic_leech_ecc.py): 4 passed ($\mathcal{G}_{24}$ codebook properties, 25% erasure exact recovery, Gaussian denoising, STE gradients)
  - [test_holographic_lm_prompt_quality.py](file:///home/akarta/Projects/0.WiP/IMF/tests/test_holographic_lm_prompt_quality.py): 2 passed (`HolographicLM` generation shape, training & prompt-resilience/crosstalk)
- **Lean 4 Build:** `lake build HolographicNormInvariant` — **Build completed successfully (8709 jobs)**, `0 sorry`, standard axioms only.

---

## 4. Measured Benchmarks (RTX 5060 Ti)

Command:

```bash
PYTHONPATH=. .venv/bin/python benchmarks/benchmark_holographic_llm.py
```

- **Hardware / Software:** `NVIDIA GeForce RTX 5060 Ti`, `PyTorch 2.15.0+cu132`, `Python 3.13.15`, `Linux-7.3.6-arch1-1-x86_64-with-glibc2.44`.
- **Method:** 3 warmup iterations + 10 synchronized (`torch.cuda.synchronize()`) timed iterations per configuration.

### 4.1 Phase 1: HRR "Cut-in-Half" Recall vs. State Erasure ($D = 1024$)

Mean cosine similarity between retrieved and ground-truth values when zeroing out $(1 - \text{keep\_frac})$ of the superposed 1D holographic state:

| Superposed Items ($N$) | 100% Kept | 75% Kept (25% Cut) | 50% Kept (50% Cut) | 25% Kept (75% Cut) |
| :--- | :---: | :---: | :---: | :---: |
| **4 items** | 0.5061 | 0.4339 | 0.3567 | 0.2583 |
| **8 items** | 0.3597 | 0.3071 | 0.2509 | 0.1729 |
| **16 items** | 0.2541 | 0.2219 | 0.1842 | 0.1254 |

### 4.2 Phase 1 & 2: Sequence Layer Latency & Peak VRAM ($B = 4, D = 256$)

| Seq Len ($L$) | `IMFCayleySequenceLayer` | `HolographicSequenceBlock` (Triton Fused) | `HolographicMERABulk` (`num_scales=3`) | MERA 25%-Masked Bulk Retention |
| :---: | :---: | :---: | :---: | :---: |
| **128** | 3.966 ms / 42.53 MB | 9.593 ms / 44.53 MB | 36.202 ms / 48.53 MB | 1.2380 |
| **512** | 5.274 ms / 49.39 MB | 17.979 ms / 61.44 MB | 46.093 ms / 57.16 MB | 1.1939 |
| **1024** | 8.654 ms / 65.52 MB | 21.279 ms / 89.52 MB | 49.917 ms / 92.89 MB | 1.1712 |

> [!NOTE]
> Fusing the Cayley-HRR scan into Triton (`triton_fused_hrr_cayley.py`) reduced `HolographicSequenceBlock` latency at $L=1024$ from `188.997 ms` (unfused Python loop) down to **`21.279 ms`** (~8.9x speedup).

### 4.3 Phase 3: Golay $\mathcal{G}_{24}$ Holographic ECC Recovery ($D = 384$, 16 Blocks, $B = 64$)

- **Forward Latency:** `0.702 ms`
- **Peak VRAM:** `49.78 MB`

| Erased Coords (of 24) | Erasure % | Exact Block Recovery Rate | Cosine Before ECC | Cosine After ECC |
| :---: | :---: | :---: | :---: | :---: |
| **0** | 0.0% | 1.0000 (100%) | 1.0000 | 1.0000 |
| **3** | 12.5% | 1.0000 (100%) | 0.9354 | 1.0000 |
| **6** | 25.0% | 1.0000 (100%) | 0.8660 | 1.0000 |
| **8** | 33.3% | 1.0000 (100%) | 0.8165 | 1.0000 |
| **10** | 41.7% | 1.0000 (100%) | 0.7638 | 1.0000 |

---

## 5. Prompt Quality & End-to-End `HolographicLM` Behavior

The end-to-end model ([holographic_lm.py](file:///home/akarta/Projects/0.WiP/IMF/imf/models/holographic_lm.py)) stacks `HolographicSequenceBlock` + `HolographicMERABulk` + `HolographicGolayECC` with tied token embeddings. Evaluating a 2-layer, `dim=96` model trained for 200 steps on an associative prompt-completion task ([test_holographic_lm_prompt_quality.py](file:///home/akarta/Projects/0.WiP/IMF/tests/test_holographic_lm_prompt_quality.py), 16 target classes, random baseline `0.0625`) shows the exact prompt-quality profile of this space:

| Prompt Condition | Accuracy | Takeaway |
| :--- | :---: | :--- |
| **Clean structured prompt** | **0.406** | 6.5x above chance without explicit key-value attention |
| **Erased prompt** (context token dropped) | **0.391** | Only `-1.5%` drop — holographic superposition & $\mathcal{G}_{24}$ ECC absorb missing tokens |
| **Overloaded prompt** (+12 random distractors) | **0.156** | Sharp drop due to $\text{SNR} \propto \sqrt{d / N}$ superposition crosstalk |

**Practical Prompting Rules for a Holographic LLM:**
1. **Concise & thematic > noisy & bloated:** Unrelated filler or distractor tokens consume superposition capacity ($\sqrt{d/N}$).
2. **Hierarchical structure helps:** Organizing prompts from high-level goal $\to$ constraints $\to$ query aligns with the MERA RG scales on $\mathbb{D}_\kappa^n$.
3. **Graceful under typos/truncation:** Missing or corrupted tokens degrade recall smoothly rather than causing hard attention-sink failures.

---

## 6. Real-Text Language Modeling Ablation (`HolographicLM` vs. `IMFCayleyLM`)

Command:

```bash
PYTHONPATH=. .venv/bin/python benchmarks/ablation_holographic_vs_cayley_lm.py
```

Trained from scratch on [real_text_sample.txt](file:///home/akarta/Projects/0.WiP/IMF/data/real_text_sample.txt) (90/10 train/val split, byte-level `vocab_size=256`, `dim=192`, `num_layers=2`, `seq_len=64`, `batch_size=16`, `150` AdamW steps on RTX 5060 Ti; saved to [holographic_lm_ablation.json](file:///home/akarta/Projects/0.WiP/IMF/benchmark_results/holographic_lm_ablation.json)):

| Model | Params | Train Throughput | Val Loss | Val PPL | 20%-Erased Val PPL |
| :--- | :---: | :---: | :---: | :---: | :---: |
| **`IMFCayleyLM`** | 420,864 | 28,125.1 tok/s | 2.5582 | 12.91 | 12.91 |
| **`HolographicLM`** | 1,750,274 | 6,277.3 tok/s | **2.4893** | **12.05** | **11.91** |

- `HolographicLM` achieves lower validation perplexity (**`12.05` vs. `12.91`**) because HRR superposition and MERA bulk scales mix cross-token context (whereas `IMFCayleySequenceLayer` operates token-wise without cross-token recurrence), while maintaining stability under 20% prefix erasure (`0.9883` PPL ratio).
- Enabling the Triton backward scan (`_fused_cayley_bwd_scan_kernel` in [triton_fused_hrr_cayley.py](file:///home/akarta/Projects/0.WiP/IMF/imf/kernels/triton_fused_hrr_cayley.py)) nearly doubled `HolographicLM` training throughput from `3,264.2 tok/s` to **`6,277.3 tok/s`**.

---

## 7. Research Frontiers (Directions 1–5)

Implemented and verified in [test_holographic_research_frontiers.py](file:///home/akarta/Projects/0.WiP/IMF/tests/test_holographic_research_frontiers.py) (**5 passed** in `17.98s`) and [benchmark_holographic_noisy_modalities.py](file:///home/akarta/Projects/0.WiP/IMF/benchmarks/benchmark_holographic_noisy_modalities.py) ([holographic_research_frontiers.json](file:///home/akarta/Projects/0.WiP/IMF/benchmark_results/holographic_research_frontiers.json)):

1. **$O(\log L)$ Parallel Complex-Phase Scan** ([holographic_parallel_scan.py](file:///home/akarta/Projects/0.WiP/IMF/imf/holographic_parallel_scan.py)):
   - Diagonalizes $\mathrm{SO}(D)$ into $D/2$ complex phases $\gamma e^{i\theta_j}$ and runs Hillis–Steele recursive doubling (`parallel_associative_scan`):
   - At $L=1024$ ($B=4, D=256$): **`4.180 ms`** vs. `13.448 ms` (Triton sequential) — **3.2x faster**.
   - At $L=2048$: **`8.922 ms`** vs. `17.956 ms` (**2.0x faster**).
2. **Strictly Causal MERA Bulk** (`CausalHolographicMERABulk` in [holographic_mera_bulk.py](file:///home/akarta/Projects/0.WiP/IMF/imf/holographic_mera_bulk.py)):
   - Zero future-token leakage verified; flat scaling from `27.953 ms` ($L=128$) to `22.188 ms` ($L=2048$).
3. **Hybrid Holographic + Sparse Exact Literal Router** ([holographic_hybrid_router.py](file:///home/akarta/Projects/0.WiP/IMF/imf/holographic_hybrid_router.py)):
   - Improves 12-distractor associative recall accuracy over pure parallel HRR (`0.3516` vs. `0.3359`, random baseline `0.0625`).
4. **Phase-Preserving Complex $E_8$ Quantization** ([holographic_complex_e8_plq.py](file:///home/akarta/Projects/0.WiP/IMF/imf/holographic_complex_e8_plq.py)):
   - Reduces mean phase error from `0.4853 rad` (naive real $E_8$) down to `0.3849 rad` (2-bit), `0.1953 rad` (3-bit), and **`0.0926 rad`** (4-bit, **5.2x lower**).
5. **Noisy / Occluded Modality PPL (`data/real_text_sample.txt`):**
   - `HolographicLM` achieves `12.87` clean PPL (vs. `13.12` `IMFCayleyLM`) and holds at `13.17` (30% ASR dropout), `13.09` (20% OCR substitution), and `13.16` (25% packet-loss burst).

---

## 8. `HolographicLMv2` Head-to-Head & Alpaca Evaluation

Implemented in [holographic_lm.py](file:///home/akarta/Projects/0.WiP/IMF/imf/models/holographic_lm.py) and evaluated in [train_and_eval_holographic_v2.py](file:///home/akarta/Projects/0.WiP/IMF/benchmarks/train_and_eval_holographic_v2.py) ([holographic_v2_eval.json](file:///home/akarta/Projects/0.WiP/IMF/benchmark_results/holographic_v2_eval.json)):

### 8.1 Head-to-Head on `data/real_text_sample.txt` (`dim=192, 2 layers, 150 steps`)

| Model | Params | Train Throughput | Clean Val PPL | 20%-Erased Val PPL |
| :--- | :---: | :---: | :---: | :---: |
| **`IMFCayleyLM`** | 420,864 | 27,661.2 tok/s | 13.01 | 13.01 |
| **`HolographicLM_v1`** | 1,750,274 | 7,361.0 tok/s | 11.92 | 11.99 |
| **`HolographicLM_v2`** | 2,046,338 | 7,085.6 tok/s | **11.70** | **11.73** |

### 8.2 Scaled `HolographicLMv2` on `alpaca_instructions_2k.json` (`dim=288, 3 layers, 6.81M params, 400 steps`)
- **Validation PPL:** `8.67` (`elapsed_s = 79.74s`, `3,852.5 tok/s`, checkpoint saved to `checkpoints/holographic_lm_v2_alpaca.pt`).
- **Observed Prompt Quality:** At 6.8M byte-level parameters / 400 steps (~307k tokens seen), the model learns Alpaca prompt/response formatting (`### Response:`) and English word/punctuation statistics, but produces non-semantic English-like babble—meaning true semantic instruction-following requires BPE tokenization and multi-epoch pretraining just like a standard Transformer.

---

## 9. Lossless Byte-Level BPE Tokenizer (`HolographicByteBPETokenizer`)

Implemented in [holographic_tokenizer.py](file:///home/akarta/Projects/0.WiP/IMF/imf/holographic_tokenizer.py) and verified in [test_holographic_tokenizer.py](file:///home/akarta/Projects/0.WiP/IMF/tests/test_holographic_tokenizer.py) (**1 passed** in `9.39s`):
- Base vocabulary: `4` special tokens (`<pad>`, `<unk>`, `<bos>`, `<eos>`) + `256` raw byte tokens (`0x00..0xFF`), guaranteeing zero `<unk>` on arbitrary UTF-8 and preserving whitespace/newlines.
- Trained to `vocab_size=1024` on `alpaca_instructions_2k.json` ([train_holographic_v2_bpe.py](file:///home/akarta/Projects/0.WiP/IMF/benchmarks/train_holographic_v2_bpe.py), [holographic_v2_bpe_eval.json](file:///home/akarta/Projects/0.WiP/IMF/benchmark_results/holographic_v2_bpe_eval.json)):
  - Compressed `739,886` bytes into `361,453` subword tokens (**`2.047` bytes/token**).
  - `HolographicLMv2` (`7.03M` params, `dim=288`, `500` steps, `2,883.2 tok/s`): `val_ppl = 50.57` over `vocab=1024` ($\approx 6.8$ per-byte PPL), generating real English function words and recovering `### Response:` formatting even on typo-corrupted prompts.

---

## 10. Long Multi-Epoch BPE Training (`2,500` Steps, `1.92M` Tokens)

Script: [train_holographic_v2_bpe_long.py](file:///home/akarta/Projects/0.WiP/IMF/benchmarks/train_holographic_v2_bpe_long.py) | Results: [holographic_v2_bpe_long_eval.json](file:///home/akarta/Projects/0.WiP/IMF/benchmark_results/holographic_v2_bpe_long_eval.json)

- **Config:** `HolographicLMv2` (`7.03M` params, `dim=288`, `3` layers, `vocab=1024`), `2,500` steps (`1,920,000` tokens, ~5.3 epochs of Alpaca), Cosine LR `2e-3 -> 1e-4`, `555.08s` (`3,458.9 tok/s`).
- **Convergence:** `train_loss` dropped `8.8394 -> 2.5236`; `val_ppl` dropped `71.13 -> 32.25` (best at step `2250`, $\approx 5.46$ per-byte PPL).
- **Prompt Behavior:** Learned numbered-list priming (`"1. "` for `"Give three tips..."`), multi-turn Alpaca formatting, and real English vocabulary, while factual QA remains limited by the `7M` parameter / `740 KB` corpus scale.

---

## 11. Scaled `HolographicLMv3` (`26.8M` Params) on Alpaca + GSM8K + CodeAlpaca + MBPP

Model: `HolographicLMv3` (`dim=384`, `6` layers, SwiGLU, `RMSNorm`, `HybridHolographicLiteralLayer` `top_k=32`, `CausalHolographicMERABulk`, gated `HolographicGolayECC` boundary) in [holographic_lm.py](file:///home/akarta/Projects/0.WiP/IMF/imf/models/holographic_lm.py).
Script: [train_holographic_v3_reasoning.py](file:///home/akarta/Projects/0.WiP/IMF/benchmarks/train_holographic_v3_reasoning.py) | Results: [holographic_v3_reasoning_eval.json](file:///home/akarta/Projects/0.WiP/IMF/benchmark_results/holographic_v3_reasoning_eval.json)

- **Tokenizer & Corpus:** `2,048`-vocab `HolographicByteBPETokenizer` (`checkpoints/holographic_bpe_2048.json`) compressing `8.46 MB` of combined Alpaca + GSM8K + CodeAlpaca + MBPP into `3,663,193` tokens (**`2.311` bytes/token**).
- **Training (`3,000` steps, `3,072,000` tokens seen, `bfloat16` autocast, `3,284.16s`):**
  - `train_loss`: `16.7571` (step 300) $\to$ **`2.4097`** (step 3000)
  - `val_ppl` (`vocab=2048`): `161.64` (step 300) $\to$ **`26.38`** (best at step 2700, $\approx 4.12$ per-byte PPL)
  - Checkpoint: `checkpoints/holographic_lm_v3_reasoning.pt`
- **Observed Emergence:** Generates coherent English phrasing, multi-turn `### Input:` / `### Response:` structure, Python `def` signatures, docstrings (`"""`), `import random`, and array literals (`[2,4,6,7,6,7,7]`), though accurate step-by-step arithmetic and factual QA still require larger scale (`>100M` params) and balanced domain sampling.

---

## 12. `107.2M` Scaling Experiment (`HolographicLMv3-107M`)

Script: [train_holographic_v3_107m.py](file:///home/akarta/Projects/0.WiP/IMF/benchmarks/train_holographic_v3_107m.py) | Results: [holographic_v3_107m_eval.json](file:///home/akarta/Projects/0.WiP/IMF/benchmark_results/holographic_v3_107m_eval.json)

- **Config:** `HolographicLMv3` (`107,231,721` params, `dim=672`, `8` layers, `28` Golay blocks, `gradient_checkpointing=True`, `bfloat16` autocast), trained on a `6.06M`-token balanced corpus (`4x` Alpaca, `4x` GSM8K, `2x` MBPP, `1x` CodeAlpaca) for `2,500` steps (`3,200,000` tokens seen).
- **Measured Footprint & Speed:** **`3.46 GB` peak VRAM**, `853.3 tok/s` (`3,750.24s`).
- **Convergence & Chinchilla Finding:**
  - `train_loss`: `33.0115` (step 250) $\to$ `4.8092` (step 2500)
  - `val_ppl`: `10626.53` (step 250) $\to$ **`124.39`** (best at step 2250)
  - **Key takeaway:** At `3.2M` tokens (`0.03` tokens/param), the `107.2M` model is severely token-undertrained compared to the `26.8M` model (`val_ppl = 26.38`), resulting in under-converged whitespace/function-word outputs. Reaching `val_ppl < 20` at `107M` scale requires either `~50k–100k+` steps (`100M–1B+` tokens) or faster $O(D)$ Cayley SMW approximations in `CayleyDisentangler` instead of dense $1344\times 1344$ `linalg.solve`.

---

## 13. `HolographicLMFast` (`27.83M`, `10.24M` Tokens) & Custom Triton `tl.associative_scan` Kernel

- **Streamlined Architecture (`HolographicLMFast` in [holographic_lm.py](file:///home/akarta/Projects/0.WiP/IMF/imf/models/holographic_lm.py)):** Pairs `HybridHolographicLiteralLayer` ($O(\log L)$ parallel complex HRR + top-$32$ literal cache) with `SwiGLU` + `RMSNorm`, omitting per-layer MERA/Golay overhead for high-throughput pretraining.
- **10.24M-Token Run ([train_holographic_fast_10m.py](file:///home/akarta/Projects/0.WiP/IMF/benchmarks/train_holographic_fast_10m.py), [holographic_fast_10m_eval.json](file:///home/akarta/Projects/0.WiP/IMF/benchmark_results/holographic_fast_10m_eval.json)):**
  - `27,830,790` params, `dim=512`, `6` layers, `4,000` steps (`10,240,000` tokens, `872.01s`, `11,743.0 tok/s`, `1.75 GB` peak VRAM).
  - **`best_val_ppl = 10.11`** at step `2400` ($\approx 2.72$ per-byte PPL).
  - **Emergent Completions:** Generates `function isEven(num) { if (number % 2 == 0) ... }` for the even-number prompt and GSM8K-style `"First, ... <<...=...>>"` chain-of-thought structure for math reasoning.
- **Custom Triton `tl.associative_scan` Kernel ([triton_fused_parallel_complex_scan.py](file:///home/akarta/Projects/0.WiP/IMF/imf/kernels/triton_fused_parallel_complex_scan.py)):**
  - Fuses forward & reverse $O(\log L)$ complex affine scans into SRAM-resident Triton kernels (`FusedParallelComplexScan`), wired into [holographic_parallel_scan.py](file:///home/akarta/Projects/0.WiP/IMF/imf/holographic_parallel_scan.py).
  - Pushes `HolographicLMFast` (`27.83M` params) training throughput from `8,434.1 tok/s` $\to$ **`16,056.4 tok/s`** while lowering peak VRAM from `1.73 GB` $\to$ **`1.29 GB`**.
  - Scaled to **`111.29M` params** (`dim=896`, `8` layers, no gradient checkpointing): **`6,875.8 tok/s`** at **`2.86 GB` peak VRAM** (**8.0x faster** than `HolographicLMv3-107M`).
- **Full Holographic Regression Gate:** `.venv/bin/pytest tests/test_holographic_*.py -v` — **23 passed** (`0` failed, `0` skipped) in `39.89s`.

---

## 14. `111.3M` Triton-Kernel Training Run (`HolographicLMFast-111M`)

Script: [train_holographic_fast_111m.py](file:///home/akarta/Projects/0.WiP/IMF/benchmarks/train_holographic_fast_111m.py) | Results: [holographic_fast_111m_eval.json](file:///home/akarta/Projects/0.WiP/IMF/benchmark_results/holographic_fast_111m_eval.json)

- **Config:** `111,291,272` params (`dim=896`, `8` layers, `top_k=32`), custom Triton `tl.associative_scan` kernel active, `4,000` steps (`6,144,000` tokens on the balanced corpus, `seq_len=192`, `batch_size=8`).
- **Measured Performance:** **`7,124.2 tok/s`**, **`3.03 GB` peak VRAM**, `862.42s` total.
- **Convergence:** `train_loss` dropped `27.1164` $\to$ `0.2790`; **`best_val_ppl = 14.77`** at step `2000` (checkpoint saved at `checkpoints/holographic_lm_fast_111m.pt`) before overfitting the `6.06M`-token dataset after step `2400`.
- **Takeaway:** On a `6M`-token dataset, `27.83M` (`best_val_ppl = 10.11`) generalizes better than `111.3M` (`best_val_ppl = 14.77`); unlocking `111.3M` generalization requires a larger, non-repeating token corpus (`100M+` unique tokens).

---

## 15. `1.14B` Sparse-MoE Holographic Milestone (`HolographicMoELM`)

Model: `HolographicMoELM` (`1,134,920,720` params, `16` layers, `dim=1024`, `16` SwiGLU experts top-2 routing, Triton `tl.associative_scan`) in [holographic_lm.py](file:///home/akarta/Projects/0.WiP/IMF/imf/models/holographic_lm.py).
Script: [train_holographic_moe_1b.py](file:///home/akarta/Projects/0.WiP/IMF/benchmarks/train_holographic_moe_1b.py) | Results: [holographic_1b_eval.json](file:///home/akarta/Projects/0.WiP/IMF/benchmark_results/holographic_1b_eval.json)

- **Footprint & Speed:** Fits in **`8.65–10.81 GB` peak VRAM** (`bfloat16` + `gradient_checkpointing=True`, `SGD(momentum=0.9)`) on the 16 GB RTX 5060 Ti. Upgrading `SparseSwiGLUMoE` to **24D Golay/Leech geometric routing** + **zero-sync `torch._grouped_mm`** raised throughput **21.0x** from `216.7 tok/s` $\to$ **`4,564.1 tok/s`**.
- **Convergence:**
  - Initial `1,200`-step run (`286.55s`, `1.23M` tokens): `val_ppl` dropped `162.80` $\to$ **`48.67`**.
  - Resumed `1,500`-step continuation (`336.54s`, `1.54M` tokens, `lr=0.12`): `val_ppl` dropped further to **`32.04`** (`train_loss = 3.0527`, surpassing `imf_foundation_1b`'s `42.72 PPL`, checkpoint saved at `checkpoints/holographic_moe_1b_leech.pt`).
  - Overnight `15,000`-step run (`run_overnight_1b_pretrain.py`, `15.36M` tokens): `val_ppl` reached **`best = 22.67`** at step `5750`, then plateaued (`22.67–23.94`) while `train_loss` fell to `1.2333`—showing that `6.06M` unique tokens saturates `1.14B` generalization at `22.67 PPL` and breaking `< 12 PPL` requires a larger unique-token corpus (`50M–500M+` tokens).
- **Full Regression Gate:** `.venv/bin/pytest tests/test_holographic_*.py -v` — **23 passed** (`0` failed, `0` skipped) in `4.89s`.

---

## 16. `22M`-Token STEM + Code + Logic + Chat Corpus & `57.4M` Fast Run

- **Corpus Builder ([build_multidomain_corpus.py](file:///home/akarta/Projects/0.WiP/IMF/benchmarks/build_multidomain_corpus.py)):** Streams and mixes `FineWeb-Edu` (`8.75M` tokens), `OpenWebMath` (`7.50M` tokens), `Python-Instruct` (`2.50M` tokens), `Tech+Code` (`2.50M` tokens), and `Instruct+GSM8K` (`0.77M` tokens) into `checkpoints/multidomain_train_2048.pt` (`21,581,469` tokens) and `checkpoints/multidomain_val_2048.pt` (`440,439` tokens).
- **`HolographicLMFast-57M` ([train_holographic_fast_multidomain.py](file:///home/akarta/Projects/0.WiP/IMF/benchmarks/train_holographic_fast_multidomain.py), [holographic_fast_multidomain_eval.json](file:///home/akarta/Projects/0.WiP/IMF/benchmark_results/holographic_fast_multidomain_eval.json)):**
  - `57,375,368` params (`dim=640`, `8` layers, Triton `tl.associative_scan` active), `3,000` steps (`6,912,000` tokens in `293.53s` = **`23,547.5 tok/s`**, **`2.20 GB` peak VRAM**).
  - **`best_val_ppl = 22.64`** on `multidomain_val_2048.pt` (step `1500`, saved atomically to `checkpoints/holographic_fast_multidomain.pt`).

---

## 17. All 8 Production & Architecture Upgrades Implemented

1. **Automated Task Benchmark Harness ([eval_holographic_benchmarks.py](file:///home/akarta/Projects/0.WiP/IMF/benchmarks/eval_holographic_benchmarks.py), [holographic_task_eval.json](file:///home/akarta/Projects/0.WiP/IMF/benchmark_results/holographic_task_eval.json)):**
   - Evaluated `checkpoints/holographic_fast_multidomain.pt` (`57.4M`, `22.64 PPL`): **HumanEval `15/20` (`75%`) syntax-valid**, **MBPP `10/20` (`50%`) syntax-valid**, `0/20` Pass@1 & `0/20` GSM8K EM (establishing the exact functional baseline before long streaming pretraining).
2. **Memory-Efficient `Adafactor` Optimizer ([run_overnight_1b_pretrain.py](file:///home/akarta/Projects/0.WiP/IMF/benchmarks/run_overnight_1b_pretrain.py)):** `--optimizer adafactor` (default) for `1.14B` training without `fp32` AdamW VRAM blowup.
3. **Multi-Head `ParallelComplexHRRState` + Causal Key Shift ([holographic_parallel_scan.py](file:///home/akarta/Projects/0.WiP/IMF/imf/holographic_parallel_scan.py)):** Supports `num_heads` multi-scale phase initialization and `causal_shift=True` ($k_{t-1} \to v_t$) while preserving backward-compatible `[c_dim]` checkpoint shapes.
4. **RoPE in Sparse Literal Cache ([holographic_hybrid_router.py](file:///home/akarta/Projects/0.WiP/IMF/imf/holographic_hybrid_router.py)):** `apply_rope` on `lit_q` / `lit_k` (`use_rope=True` opt-in).
5. **Dropout + MoE Load-Balancing Loss ([holographic_lm.py](file:///home/akarta/Projects/0.WiP/IMF/imf/models/holographic_lm.py)):** Added `dropout` to `HolographicLMFast` and Switch-style `aux_loss()` to `SparseSwiGLUMoE` / `HolographicMoELM`.
6. **Symmetric Int8 Checkpoint Compression ([holographic_complex_e8_plq.py](file:///home/akarta/Projects/0.WiP/IMF/imf/holographic_complex_e8_plq.py)):** `compress_state_dict_int8` / `decompress_state_dict_int8` (`--quantize-ckpt`) cuts `1.14B` checkpoint disk size ~2x.
7. **On-the-Fly Streaming Dataloader ([run_overnight_1b_pretrain.py](file:///home/akarta/Projects/0.WiP/IMF/benchmarks/run_overnight_1b_pretrain.py)):** `--streaming` mixes `FineWeb-Edu` + `OpenWebMath` + `Python-Instruct` in memory with zero disk growth.
8. **Interactive Chat CLI ([chat_holographic.py](file:///home/akarta/Projects/0.WiP/IMF/chat_holographic.py)):** Supports `--model fast-57m` and `--model moe-1b` with automatic int8 checkpoint decompression.

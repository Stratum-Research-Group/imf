# `feat/symplectic-clutch` — Architecture & Benchmark Status

## Architecture Summary
- **Multi-Head SAVG (`MultiHeadSAVGLayer`, `FusedSAVGLayer`)**:
  - Input-dependent per-token decays (`per_token_gamma=True`, default ON) in `imf/savg_pertoken_gamma.py`.
  - Fused Triton delta-rule erase kernel (`erase=True`) in `imf/savg_erase.py` with `bfloat16` autocast-safe casting.
  - Opt-in `int8_state` per-head symmetric quantization in `step()` (`CosineSim = 0.999830` vs. FP32).
- **Mixture-of-Recursions & Cross-Layer Mixing (`IMFMultiHeadLM` in `scripts/training/train_imf_corpus.py`)**:
  - `--mor_recursions` shared-block recursion with token-level sigmoid router and `--mor_exit_thresh` early-exit in `generate_step()`.
  - `--cross_layer_kv` learned cross-layer residual mixing.
  - Periodic `pca_scalar_metrics` (`imf/spectral_diagnostics.py`) and MoR gate diagnostics.
- **Default Corpus**: `data/frontier_corpus/frontier_technical_corpus.txt` (STEM / technical English).

## Key Benchmarks (Frontier Technical Corpus, `d_model=256, num_heads=8`)
| Model | Params | Steps | Val PPL | Step Time | Artifact |
|---|---:|---:|---:|---:|---|
| Standard Causal Transformer (SDPA, 6L) | 5,372,672 | 10,000 | 7.74 | 10.96 ms | — |
| IMF Multi-Head SAVG +per-token-gamma +erase (6L) | 5,291,760 | 10,000 | **6.70** | 22.00 ms | — |
| Standard Causal Transformer (SDPA, 2L) | 2,213,632 | 5,000 | 22.36 | 4.55 ms | `benchmark_results/mor_frontier_2l_3r_5k.json` |
| IMF MoR (2L $\times$ 3 recursions) | 1,837,650 | 5,000 | **9.50** | 20.84 ms | `benchmark_results/mor_frontier_2l_3r_5k.json` |
| Standard Causal Transformer (SDPA, 2L) | 2,213,632 | 10,000 | 19.16 | 4.40 ms | `benchmark_results/mor_frontier_2l_3r_10k.json` |
| IMF MoR (2L $\times$ 3 + `--cross_layer_kv`) | 1,837,651 | 10,000 | **8.76** | 21.59 ms | `benchmark_results/mor_frontier_2l_3r_10k.json` |
| IMF MoR (2L $\times$ 3 + `--causal_conv --swiglu --rmsnorm`) | 1,869,395 | 5,000 | **8.38** | 26.26 ms | `benchmark_results/mor_frontier_2l_3r_conv_swiglu_5k.json` |
| IMF MoR (2L $\times$ 3 + `--qk_norm --recursion_embed --layerscale_init 0.1 --warmup_steps 200`) | 1,871,059 | 10,000 | **7.44** | 27.89 ms | `benchmark_results/mor_frontier_2l_3r_full_10k.json` |
| IMF MoR (2L $\times$ 3 + `--out_gate --v_residual`) | 2,002,644 | 10,000 | **7.74** | 29.61 ms | `benchmark_results/mor_frontier_2l_3r_outgate_vres_10k.json` |
| IMF MoR (2L $\times$ 3, `--seq_len 512 --grad_accum 2`) | 1,871,059 | 2,000 | **12.95** | 137.10 ms | `benchmark_results/mor_frontier_2l_3r_seq512_2k.json` |
| IMF MoR (4L $\times$ 3, `d_model=512`, `--out_gate --v_residual`) | 15,258,280 | 3,000 | **8.82** | 219.71 ms | `benchmark_results/mor_frontier_512d_4l_3r_3k.json` |
| Standard Causal Transformer (SDPA, 4L, `d_model=512`) | 13,877,760 | 10,000 | 8.60 | 13.57 ms | `benchmark_results/mor_frontier_512d_4l_3r_10k.json` |
| IMF MoR (4L $\times$ 3, `d_model=512`, `--out_gate --v_residual`) | 15,258,280 | 10,000 | **6.90** | 212.39 ms | `benchmark_results/mor_frontier_512d_4l_3r_10k.json` |
| Standard Causal Transformer (SDPA, 4L, `d_model=512`, BPE) | 14,171,136 | 10,000 | 57.02 | 25.24 ms | `benchmark_results/mor_frontier_bpe4096_512d_4l_3r_10k.json` |
| IMF MoR (4L $\times$ 3, `d_model=512`, BPE, `--out_gate --v_residual`) | 15,551,656 | 10,000 | **48.45** | 398.71 ms | `benchmark_results/mor_frontier_bpe4096_512d_4l_3r_10k.json` |
| Standard Causal Transformer (SDPA, 4L, `d_model=512`, `seq_len=512`) | 13,877,760 | 3,000 | 9.24 | 120.66 ms | `benchmark_results/mor_frontier_512d_4l_3r_seq512_3k.json` |
| IMF MoR (4L $\times$ 3, `d_model=512`, `seq_len=512`, `--out_gate --v_residual`) | 15,258,280 | 3,000 | **5.74** | 1607.98 ms | `benchmark_results/mor_frontier_512d_4l_3r_seq512_3k.json` |
| Standard Causal Transformer (SDPA, 4L, `d_model=512`, `seq_len=512`) | 13,877,760 | 10,000 | 4.80 | 116.14 ms | `benchmark_results/mor_frontier_512d_4l_3r_seq512_10k.json` |
| IMF MoR (4L $\times$ 3, `d_model=512`, `seq_len=512`, `--out_gate --v_residual`) | 15,258,280 | 10,000 | **4.73** | 1570.98 ms | `benchmark_results/mor_frontier_512d_4l_3r_seq512_10k.json` |
| Standard Causal Transformer (SDPA, 2L, BPE-1000) | 2,360,320 | 3,000 | 56.75 | 4.80 ms | `benchmark_results/mor_frontier_bpe_2l_3r_3k.json` |
| IMF MoR (2L $\times$ 3, BPE-1000, `--lr 3e-4`) | 1,984,339 | 3,000 | **29.25** | 22.70 ms | `benchmark_results/mor_frontier_bpe_2l_3r_3k.json` |
| Standard Causal Transformer (SDPA, 2L, BPE-1000, `--lr 1e-3`) | 2,360,320 | 3,000 | 32.83 | 6.58 ms | `benchmark_results/mor_frontier_bpe_2l_3r_3k_lr1e3.json` |
| IMF MoR (2L $\times$ 3, BPE-1000, `--lr 1e-3`) | 1,984,339 | 3,000 | **20.39** | 26.11 ms | `benchmark_results/mor_frontier_bpe_2l_3r_3k_lr1e3.json` |
| Standard Causal Transformer (SDPA, 2L, BPE-2000, `--lr 1e-3`) | 2,616,320 | 3,000 | 65.18 | 4.97 ms | `benchmark_results/mor_frontier_bpe2k_2l_3r_3k.json` |
| IMF MoR (2L $\times$ 3, BPE-2000, `--lr 1e-3`) | 2,240,339 | 3,000 | **46.65** | 23.42 ms | `benchmark_results/mor_frontier_bpe2k_2l_3r_3k.json` |
| Standard Causal Transformer (SDPA, 3L, BPE-1000, `--lr 1e-3`) | 3,150,080 | 3,000 | 24.03 | 6.46 ms | `benchmark_results/mor_frontier_bpe_3l_3r_3k.json` |
| IMF MoR (3L $\times$ 3, BPE-1000, `--lr 1e-3`) | 2,847,996 | 3,000 | **21.23** | 34.96 ms | `benchmark_results/mor_frontier_bpe_3l_3r_3k.json` |

## Streaming Inference (`MultiHeadSAVGLayer.step()`, `d_model=256, num_heads=8`)
- Eager (`torch.inference_mode()`): `0.582 ms` (`1,717.6 tok/s`)
- `torch.compile(mode="default")`: `0.194 ms` (`5,163.5 tok/s`)

## Test Gate
- `pytest tests/test_train_imf_corpus_flags.py tests/test_savg_pertoken_layers.py tests/test_savg_erase.py tests/test_savg_pertoken_gamma.py tests/test_imf_components.py tests/test_probe_harness.py -q`: **120 passed**.

## MegaGym Pipeline & PreVision Outcome Helper
- `scripts/run_megagym_pipeline.py --fast` (with Stage 7 Lean 4): **ALL 8 STAGES PASSED** (zero `sorry` across 214 Lean 4 modules, `verify_lean4_axioms.py` & `verify_mathlib_proof_integrity.py --all --strict` passed).
- `imf/prevision_outcome.py` (`--prevision` in `run_megagym_pipeline.py`: `acc=1.000, mean_brier=0.0100` across 8 stages) & `imf/search_pathology.py` (`arXiv:2612.05687v1`): **125 passed** in full SAVG + probe + PreVision + SearchPathology suite.
- `tests/test_megagym_automation_and_integrity.py`: **4 passed in 85.60s**.
- `imf/prevision_outcome.py` (`tests/test_prevision_outcome.py`): Product-level outcome prediction & Brier calibration helper for MegaGym / SWE-agent (`arXiv:2612.04946`).

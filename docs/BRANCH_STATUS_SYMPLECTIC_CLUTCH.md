# `feat/symplectic-clutch` — Architecture & Benchmark Status

## Architecture Summary
- **Multi-Head SAVG (`MultiHeadSAVGLayer`, `FusedSAVGLayer`)**:
  - Input-dependent per-token decays (`per_token_gamma=True`, default ON) in `imf/savg_pertoken_gamma.py`.
  - Zero-transpose, chunk-checkpointed (`chunk_t=32`) fused Triton delta-rule erase kernel (`erase=True`) in `imf/savg_erase.py` with native `bfloat16` inputs/outputs (`3.37x` faster & `8x` lower backward workspace VRAM at `d_head=64`; `7.76x` faster at `H=16, d_head=32`) and `AutocastRMSNorm` fused CUDA dispatch.
  - Parallel Tensor-Core chunkwise WY scan (`imf/savg_wy_chunked.py`, `--wy_chunked`): ties SRAM Triton at `d_head=64` (`20.53 ms` vs. `20.41 ms`) and runs **`4.75x` faster at `d_head=128`** (`21.56 ms` vs. `102.45 ms`).
  - Recurrent state quantization (`--state_quant int8|fp8|int4`) in `step()` (`int8` `PPL 48.94`, `fp8` `PPL 48.86`, `int4` `PPL 50.50` vs. `FP32` `PPL 48.95`), vocabulary/head-protected `int4` `.safetensors` export (`5.03x` disk reduction, `+0.39` PPL delta), and full `.pt <-> .imf <-> .weft` MoR bridge (`imf/mor_weft_bridge.py`).
- **Mixture-of-Recursions & Cross-Layer Mixing (`IMFMultiHeadLM` in `scripts/training/train_imf_corpus.py`)**:
  - `--mor_recursions` shared-block recursion with `1/sqrt(d_model)` tied-embedding init, non-saturating `softplus` gate regularization (`--mor_gate_reg`), per-block `torch.compile` (`enable_compiled_blocks()`), and `--mor_exit_thresh` early-exit in both `forward()` and `generate_step()`.
  - `--cross_layer_kv` learned cross-layer residual mixing and `--v_residual` Layer-0 Value Residual mixing across both `forward()` and `generate_step()`.
  - Keyed BPE/CodeBPE cache (`data/bpe_cache/`) supporting true `4,096`-vocab `CodeBPETokenizer` with exact whitespace/newline/Unicode preservation and `--top_p` nucleus streaming in `chat_imf.py`.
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
| Standard Causal Transformer (SDPA, 4L, `d_model=512`, `H=16`, `seq_len=512`, `--compile`) | 13,877,760 | 300 | 18.16 | 139.95 ms (92.85 ms steady) | `benchmark_results/mor_frontier_512d_16h_4l_3r_seq512_speedup.json` |
| IMF MoR (4L $\times$ 3, `d_model=512`, `H=16`, `seq_len=512`, `--compile`, `gates=[0.040, 0.453]`) | 15,307,272 | 300 | **10.25** | **192.90 ms (184.26 ms steady, 8.53x speedup)** | `benchmark_results/mor_frontier_512d_16h_4l_3r_seq512_speedup.json` |
| Standard Causal Transformer (SDPA, 4L, `d_model=512`, `H=16`, `CodeBPE-4096`, `seq_len=256`, `--compile`) | 15,756,288 | 3,000 | 43.34 | 34.36 ms (25.14 ms steady) | `benchmark_results/mor_frontier_codebpe4096_512d_16h_4l_3r_3k.json` |
| IMF MoR (4L $\times$ 3, `d_model=512`, `H=16`, `CodeBPE-4096`, `seq_len=256`, `--compile`, `gates=[0.011, 0.202]`) | 17,185,800 | 3,000 | **39.18** | **71.26 ms (63.59 ms steady, 6.27x speedup)** | `benchmark_results/mor_frontier_codebpe4096_512d_16h_4l_3r_3k.json` |
| Standard Causal Transformer (SDPA, 4L, `d_model=512`, `H=16`, `CodeBPE-4096`, `seq_len=512->2048`) | 15,756,288 | 10,000 | 19.25 (`1024`: 51.56, `2048`: **89.41**) | 51.04 ms | `benchmark_results/mor_frontier_codebpe4096_512d_16h_4l_3r_seq512_10k.json` |
| IMF MoR (4L $\times$ 3 early-exit, `d_model=512`, `H=16`, `CodeBPE-4096`, `seq_len=512->2048`) | 17,185,800 | 10,000 | 35.31 (`1024`: **36.27**, `2048`: **32.06 — 2.79x better extrap**) | **89.31 ms** | `benchmark_results/mor_frontier_codebpe4096_512d_16h_4l_3r_seq512_10k.json` |

## Phase-2 Probes, WEFT Compression & CRAM Equilibrium (`benchmark_results/phase2_probes_and_cram.json`, `benchmark_results/mor_weft_vs_int4_512d_comparison.json`)
- **`H1a` Directional / Reversal Recall**: Dual `(S, A)` (`512` floats) **`0.9590`** vs. Symmetric-only `S` (`529` floats) `0.8337` (**`+12.53%`**).
- **`H2 / H3 (WY) / CRAM` Hard Overwrite-MQAR**: `mh_pt_erase_wy` **`0.9671`**, `mh_pt_erase` **`0.9661`**, `mh_pt_erase_gdn2` `0.9580`, `mh_pt_erase_cram` `0.9570`.
- **`H4` Non-Abelian $S_5$ Tracking (`chance=0.0083`)**: Fixed `lie` `0.0169`, `mh_pt_erase` `0.0124`, vs. **`InputDependentCayleyLieSSM` (`lie_id`) `0.8932` (`len16`) & `0.3763` (`len32` zero-shot extrapolation)**.
- **`H5` Weight Formats (`17.2M` `CodeBPE-4096` `512d`)**: `.pt` FP32 `65.77 MB` (`PPL 37.05`) -> `.imf` FP16 `33.08 MB` (`PPL 37.05`) -> `int4` `.safetensors` **`13.07 MB` (`PPL 37.44`)** -> `.weft` LittleBit-2 (`r128, p4` + 150-step scale-QAT) **`7.64 MB` (`PPL 61.33`)**.
- **`H6` Recurrent State Quantization (`128`-step `O(1)` streaming)**: FP32 `PPL 48.95` | `INT8` **`PPL 48.94`** (`cos=0.999996`) | `FP8` **`PPL 48.86`** (`cos=0.999968`) | `INT4` **`PPL 50.50`** (`cos=0.998005`).

## Streaming Inference (`MultiHeadSAVGLayer.step()`, `d_model=256, num_heads=8`)
- Eager (`torch.inference_mode()`): `0.582 ms` (`1,717.6 tok/s`)
- `torch.compile(mode="default")`: `0.194 ms` (`5,163.5 tok/s`)
- Full `17.2M` `512d` `CodeBPE-4096` (`4L x 3 MoR`, `int4` `.safetensors` `14 MB` + `int8`/`fp8` recurrent state): `50.5–74.1 tok/s` eager `O(1)` streaming in `chat_imf.py` with preserved Lean-4/code whitespace, indentation, and multi-byte UTF-8 symbols (`α`, `↔`).

## Test Gate
- `pytest tests/test_train_imf_corpus_flags.py tests/test_savg_pertoken_layers.py tests/test_savg_erase.py tests/test_savg_pertoken_gamma.py tests/test_savg_wy_chunked.py tests/test_mor_weft_bridge.py tests/test_phase2_probes_and_cram.py tests/test_imf_components.py tests/test_probe_harness.py tests/test_prevision_outcome.py tests/test_search_pathology.py tests/test_imf_to_weft_converter.py tests/test_weft_to_imf_converter.py tests/test_code_bpe_tokenizer.py -q`: **159 passed**.

## MegaGym Pipeline & PreVision Outcome Helper
- `scripts/run_megagym_pipeline.py --fast` (with Stage 7 Lean 4): **ALL 8 STAGES PASSED** (zero `sorry` across 214 Lean 4 modules, `verify_lean4_axioms.py` & `verify_mathlib_proof_integrity.py --all --strict` passed).
- `imf/prevision_outcome.py` (`--prevision` in `run_megagym_pipeline.py`: `acc=1.000, mean_brier=0.0100` across 8 stages) & `imf/search_pathology.py` (`arXiv:2612.05687v1`): **125 passed** in full SAVG + probe + PreVision + SearchPathology suite.
- `tests/test_megagym_automation_and_integrity.py`: **4 passed in 85.60s**.
- `imf/prevision_outcome.py` (`tests/test_prevision_outcome.py`): Product-level outcome prediction & Brier calibration helper for MegaGym / SWE-agent (`arXiv:2612.04946`).

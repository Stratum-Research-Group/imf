# `feat/symplectic-clutch` — Architecture & Benchmark Status

## Architecture Summary
- **Multi-Head SAVG (`MultiHeadSAVGLayer`, `FusedSAVGLayer`)**:
  - Input-dependent per-token decays (`per_token_gamma=True`, default ON) in `imf/savg_pertoken_gamma.py`.
  - Zero-transpose, chunk-checkpointed (`chunk_t=32`) fused Triton delta-rule erase kernel (`erase=True`) in `imf/savg_erase.py` with native `bfloat16` inputs/outputs (`3.37x` faster & `8x` lower backward workspace VRAM at `d_head=64`; `7.76x` faster at `H=16, d_head=32`) and `AutocastRMSNorm` fused CUDA dispatch.
  - Parallel Tensor-Core chunkwise WY scan (`imf/savg_wy_chunked.py`, `--wy_chunked`): fused per-SM SRAM unit-lower-triangular WY solver (`_wy_tri_fwd_kernel` / `_wy_tri_bwd_kernel`) + horizontal row-strip Tensor-Core inter-chunk scan (`_wy_inter_strip_fwd_kernel` / `_wy_inter_strip_bwd_kernel`), achieving linear $O(T)$ scaling up to `T=8192` and **`5.05x–5.64x` fwd+bwd speedup at `d_head=128`** across `T=1024..8192` (`578.97 ms -> 114.70 ms` compiled, `171.29 ms` eager at `T=8192`).
  - Hybrid `SAVG + InputDependentCayleyLieChannel` (`imf/cayley_lie_channel.py`, `--cayley_heads`, `--cayley_d_head`): fuses orthogonal $SO(d_h)$ parallel associative scan + $O(1)$ streaming `step()` alongside `MultiHeadSAVGLayer`, simultaneously solving **Hard Overwrite-MQAR (`0.9401`)** and **Non-Abelian $S_5$ (`0.9030` at `len16`, `0.5130` zero-shot at `len32`)** (`benchmark_results/hybrid_savg_cayley_multitask.json`).
  - Physical packed recurrent state quantization (`imf/packed_recurrent_state.py`, `--state_quant int8|fp8|int4`) in `MultiHeadSAVGLayer.step()`, `InputDependentCayleyLieChannel.step()`, and Rust C-ABI `imf_pack_state_int4x2` / `imf_packed_int4x2_savg_readout` (`imf_rs/src/lib.rs`): allocates physical `torch.float8_e4m3fn` / `torch.int8` (`~4.0x` smaller `S, A` state; `481.5 KiB` full `4L x 3` tree) and per-row `bfloat16`-scaled `uint8` `int4x2` (`~7.0x` smaller `S, A` state; `312.0 KiB` full `4L x 3` tree at `76.2 tok/s` with inference-only `--mor_exit_thresh 0.40`), plus vocabulary/head-protected `int4` `.safetensors` export (`5.03x` disk reduction, `+0.39` PPL delta) and `.pt <-> .imf <-> .weft` MoR bridge (`imf/mor_weft_bridge.py`).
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
| Standard Causal Transformer (SDPA, 4L, `d_model=512`, `H=16`, `CodeBPE-4096`, `seq_len=512->2048`) | 15,756,288 | 10,000 | 18.96 (`1024`: 50.83, `2048`: **88.82**) | 58.27 ms | `benchmark_results/mor_frontier_codebpe4096_512d_16h_4l_3r_fulldepth_seq512_10k.json` |
| IMF MoR (4L $\times$ 3 early-exit, `d_model=512`, `H=16`, `CodeBPE-4096`, `seq_len=512->2048`) | 17,185,800 | 10,000 | 35.31 (`1024`: **36.27**, `2048`: **32.06 — 2.79x better extrap**) | **89.31 ms** | `benchmark_results/mor_frontier_codebpe4096_512d_16h_4l_3r_seq512_10k.json` |
| IMF MoR (4L $\times$ 3 full-depth `--mor_exit_thresh 0.0`, `gates=[0.556, 0.321]`, `eff_rank=255.02`) | 17,185,800 | 10,000 | **34.93** (`1024`: **36.56**, `2048`: **32.59 — 2.73x better extrap**) | 238.75 ms (235.64 ms steady) | `benchmark_results/mor_frontier_codebpe4096_512d_16h_4l_3r_fulldepth_seq512_10k.json` |

## Post-Phase-2 Agenda Benchmarks (WY `8K`, Hybrid `SAVG + Cayley-Lie`, Physical Packed State, Lean-4 Verifier SFT)
- **Fused SRAM Triton WY + Row-Strip Tensor-Core Scan (`benchmark_results/triton_wy_long_context_speedup.json`)**:
  - `d_head = 128`, `T = 1024..8192`: **`5.64x`** (`71.58 -> 12.70 ms` at `1024`), **`5.40x`** (`144.92 -> 26.83 ms` at `2048`), **`4.99x`** (`286.25 -> 57.39 ms` at `4096`), and **`5.05x`** (`578.97 -> 114.70 ms` compiled, `171.29 ms` eager at `8192`).
- **3-Seed Multi-Task Hybrid `SAVG + InputDependentCayleyLieChannel` (`benchmark_results/hybrid_savg_cayley_multitask.json`)**:
  - `savg_only`: `Hard-MQAR = 0.9484` | `S5(16) = 0.0117` | `S5(32) = 0.0104`
  - `cayley_only`: `Hard-MQAR = 0.2135` | `S5(16) = 0.9336` | `S5(32) = 0.5521`
  - `hybrid_savg_cayley`: **`Hard-MQAR = 0.9401` | `S5(16) = 0.9030` | `S5(32) = 0.5130` (`61.6x` over chance zero-shot)**
- **Quarantined Verifier-Guided Lean-4 SFT + ReST/STaR + `PreVision` Brier Calibration (`benchmark_results/mor_512d_leanbench100_verifier_sft.json`)**:
  - Strict `0` file/theorem/statement overlap across `260` verified training traces vs. `LeanBench-30` & `LeanBench-100`; `27/60` (`45.0%`) self-play Mathlib proofs verified during ReST/STaR.
  - **Constructive `Core-Lean-12` (`DomainExecutionVerifierRegistry.verify_lean4`, zero-axiom `propext`/`Quot.sound`)**: greedy `pass@1` **`1/12 (8.3%) -> 8/12 (66.7%)`**, Brier `0.4026 -> 0.2454`.
  - **`LeanBench-100` (`lake env lean --stdin`, `#print axioms`, `0 sorryAx`)**: strict unassisted neural greedy `pass@1` **`0/100 -> 7/100`**, `pass@4` **`2/100 -> 9/100`**, compiler-guided closed-loop **`26/100 -> 27/100`** (`30/30` on `LeanBench-30`), and `PreVision` calibrated **`accuracy = 0.9500`, `mean_brier = 0.0597` (`7.37x` Brier reduction; `1.0000` acc / `0.0168` Brier on `LeanBench-30`)**.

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

## Phase-3 Scaling & Hybridization (`d_head=128`, `W=64` Local-Attn, Fused Triton `INT4x2`/`FP8` `step()`, `PreVision` Subgoal Search)
- **High-Rank `d_head=128` `--wy_chunked` (`17,112,696` params, `H=4, 512d, 4L x 3, seq_len=512 -> 2048`, 10k steps)**: `Val PPL 29.75` (`ppl_512 = 30.41`, `ppl_1024 = 34.73`, **`ppl_2048 = 29.70 — 2.99x` better than SDPA `88.82`**) (`benchmark_results/mor_frontier_codebpe4096_512d_4h_wy128_seq512_10k.json`).
- **`3:1` Hybrid (`W=64` Local-Attn + `d_head=128` WY-SAVG + `Cayley-Lie`, `18,210,585` params, `512d`, 10k steps)**: **`Val PPL 28.18`** (`ppl_512 = 29.92`, **`ppl_1024 = 25.69`**, **`ppl_2048 = 26.52 — 3.35x` better than SDPA `88.82`**) (`benchmark_results/mor_frontier_codebpe4096_512d_4h_wy128_w64_cayley_seq512_10k.json`).
- **Scaled `768d` Hybrid (`W=64` Local-Attn + `d_head=128` WY-SAVG + `Cayley-Lie`, `57,817,913` params, `H=6, 6L x 2`, 10k steps)**: **`Val PPL 26.05`** (`ppl_512 = 28.00`, **`ppl_1024 = 24.60`**, **`ppl_2048 = 27.04 — 3.28x` better than SDPA `88.82`**, `eff_rank = 313.16`, `gate = [0.328]`) (`benchmark_results/mor_frontier_codebpe4096_768d_6h_wy128_w64_cayley_seq512_10k.json`).
- **Untied `8L x 1` `768d` Hybrid (`74,391,936` params, `H=6, 8L x 1`, 10k steps)**: `Val PPL 29.84` (`ppl_512 = 32.24`, `ppl_1024 = 32.25`, `ppl_2048 = 28.61`, `eff_rank = 334.75`) — confirms `6L x 2` MoR (`26.05`) beats untied `8L x 1` by `-3.79` PPL with `16.6M` fewer parameters (`benchmark_results/mor_frontier_codebpe4096_768d_6h_8l1r_wy128_w64_cayley_seq512_10k.json`).
- **Lean-4 ReST/STaR + `PreVision` Best-First Search on `57.8M` `768d` Hybrid (`2` rounds, `1,047` traces)**: `Core-12` **`1/12 -> 7/12`**, `LeanBench-100` greedy `4/100`, **`PreVision` reranked `top1` `8/100` (`2.0x` greedy)**, `pass@4` `9/100`, **`best_first_subgoal` `26/100`**, **`mean_brier = 0.0423`** (`benchmark_results/phase3_768d_leanbench100_rest_prevision.json`).
- **15,000-step `58.4M` `768d` (`6L x 2`) Hybrid + `--mtp_steps 2` Ablation**: `Val Loss = 3.5029`, **`Val PPL = 33.21`** (`ppl_512 = 33.38`, `ppl_1024 = 34.85`, `ppl_2048 = 31.56`, `eff_rank = 340.82`, `MoR gate = [0.597]`, `steady = 660.45 ms/step`, `benchmark_results/mor_frontier_codebpe4096_768d_6h_wy128_w64_cayley_mtp2_seq512_15k.json`). `--mtp_steps 2` hurt 1-token `Val PPL` (`33.21` vs. `26.05` without MTP at 10k steps), so the `10k`-step `57.8M` `768d` Hybrid remains the best LM checkpoint.
- **`chat_imf.py` `O(1)` Streaming on `57.8M` `768d` `int4` `.safetensors`**: `--state_quant fp8` **`43.3 tok/s`** (`3985.1 KiB` state); `--state_quant int4` **`43.2 tok/s`** (`2868.4 KiB` state).
- **Fused SRAM Triton `INT4x2` / `FP8` Recurrent `step()` (`imf/triton_packed_savg_step.py`)**: **`29.74x` speedup & `11.2x` lower HBM spike** at `H=4, D=128, B=256` (`INT4x2`), **`24.04x` speedup** (`FP8`), and `4.93x` / `4.16x` at `H=16, D=32, B=256` (`benchmark_results/triton_packed_step_serving_benchmark.json`).
- **Multi-Round ReST/STaR (`1,047` quarantined traces) & `PreVision` Best-First Subgoal Search (`imf/prevision_subgoal_search.py`)**: `Core-Lean-12` **`1/12 -> 9/12`**, `LeanBench-100` unassisted `pass@4` **`1/100 -> 10/100`**, `PreVision` reranked `top1` **`7/100`**, `mean_brier = 0.0051` (`benchmark_results/phase3_leanbench100_multiround_rest_prevision.json`).

## Test Gate
- `pytest tests/test_packed_state_and_hybrid_cayley.py tests/test_mor_lean4_verifier_sft.py tests/test_savg_wy_chunked.py tests/test_train_imf_corpus_flags.py tests/test_savg_pertoken_layers.py tests/test_savg_erase.py tests/test_savg_pertoken_gamma.py tests/test_mor_weft_bridge.py tests/test_phase2_probes_and_cram.py tests/test_imf_components.py tests/test_probe_harness.py tests/test_prevision_outcome.py tests/test_search_pathology.py tests/test_imf_to_weft_converter.py tests/test_weft_to_imf_converter.py tests/test_code_bpe_tokenizer.py -q`: **165 passed** (`0 failed, 0 skipped`), plus `cd imf_rs && cargo test`: **3 passed** (`0 failed`).

## MegaGym Pipeline & PreVision Outcome Helper
- `scripts/run_megagym_pipeline.py --fast` (with Stage 7 Lean 4): **ALL 8 STAGES PASSED** (zero `sorry` across 214 Lean 4 modules, `verify_lean4_axioms.py` & `verify_mathlib_proof_integrity.py --all --strict` passed).
- `imf/prevision_outcome.py` (`--prevision` in `run_megagym_pipeline.py`: `acc=1.000, mean_brier=0.0100` across 8 stages) & `imf/search_pathology.py` (`arXiv:2612.05687v1`): **125 passed** in full SAVG + probe + PreVision + SearchPathology suite.
- `tests/test_megagym_automation_and_integrity.py`: **4 passed in 85.60s**.
- `imf/prevision_outcome.py` (`tests/test_prevision_outcome.py`): Product-level outcome prediction & Brier calibration helper for MegaGym / SWE-agent (`arXiv:2612.04946`).

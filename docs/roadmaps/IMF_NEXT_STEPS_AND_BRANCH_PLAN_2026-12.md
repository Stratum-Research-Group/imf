# IMF Next Steps, Architecture Plan & Branch Map (2026-12)

**Active Branch:** `feat/symplectic-clutch` (synced with `github/feat/symplectic-clutch`)  
**Branch Policy:** Keep all development isolated on `feat/symplectic-clutch` (do not merge into `main`).

---

## 1. Current Baseline on `feat/symplectic-clutch`

- **10,000-step Frontier Technical Corpus (`d_model=512, n_layers=4, mor_recursions=3, seq_len=512`)**:
  - **IMF Multi-Head SAVG MoR (`15,258,280` params)**: **`Val PPL 4.73`** vs. Standard Causal Transformer SDPA `Val PPL 4.80`.
- **`512d` Speed & MoR Adaptive-Gating Upgrade (`d_model=512, num_heads=16, 4L x 3, seq_len=512, grad_accum=2, --compile`)**:
  - Zero-transpose, chunk-checkpointed (`chunk_t=32`) Triton kernels (`imf/savg_erase.py`) + `AutocastRMSNorm` + per-block `torch.compile` + non-saturating `softplus` MoR gate regularization reduced step latency from **`1,570.98 ms/step` -> `192.90 ms/step` (`184.26 ms/step` steady-state, `8.53x` faster)** with specialized gates **`[0.040, 0.453]`** (`550` early exits) and **`Val PPL 10.25`** vs. SDPA `18.16` at 300 steps.
- **True `4,096`-Vocab `CodeBPETokenizer` Frontier Benchmarks (`d_model=512, num_heads=16, 4L x 3`)**:
  - Eliminated the hardcoded `shakespeare_bpe.json` (`1,000`-vocab) cache bug via corpus/vocab-keyed `data/bpe_cache/`.
  - **3,000 steps (`seq_len=256`)**: IMF Multi-Head SAVG (`17,185,800` params) **`Val PPL 39.18`** (`63.59 ms/step` steady) vs. SDPA (`15,756,288` params) `Val PPL 43.34`.
  - **10,000 steps (`seq_len=512`, `512 -> 1024 -> 2048` extrapolation)**: While early training-time `--mor_exit_thresh 0.22` collapsed `9,608/10,000` steps to `4L x 1` (`89.18 ms/step`, `ppl_512 = 35.31` vs. SDPA `19.25`; root cause fixed by removing post-exit `softplus` penalty), IMF's `O(1)` recurrent state **improved monotonically beyond training length (`37.17 -> 36.27 -> 32.06` at `2048` tokens)** whereas SDPA degraded **`4.47x` (`20.02 -> 51.56 -> 89.41`)**.
- **Completed Roadmap Items 2–5**:
  - **Chunkwise Parallel WY Scan (`imf/savg_wy_chunked.py`)**: Exact `1.3e-5` parity across all 7 gradients; **`4.75x` faster than Triton at `d_head=128`** (`21.56 ms` vs. `102.45 ms`).
  - **`.pt <-> .imf <-> .weft` MoR Bridge (`imf/mor_weft_bridge.py`)**: Lossless `.imf` FP16 (`33.08 MB`, `PPL 37.05`), near-lossless `int4` `.safetensors` (`13.07 MB`, `PPL 37.44`), and `7.64 MB` `.weft` LittleBit-2 (`PPL 61.33` after 150-step scale-QAT).
  - **Phase-2 Probes (`H1a`, `H2`, `H4`, `H6`) & `CRAMEquilibriumHead` (`imf/holographic_entanglement_pipeline.py`)**: `H1a` dual `(S,A)` `+12.53%` directional/reversal recall (`0.9590` vs. `0.8337`); `H4` `InputDependentCayleyLieSSM` **`0.8932` on non-abelian $S_5$ (`0.3763` zero-shot `2x` length extrap vs. `0.0083` chance)**; `H6` `FP8`/`INT8` recurrent state lossless (`48.86`/`48.94` vs. `48.95`) and `INT4` state `50.50`.
- **Test Suite**: **`159 passed`** across all 14 SAVG, WY, MoR-WEFT, Phase-2/CRAM, BPE/CodeBPE, PreVision, and SearchPathology test suites.

---

## 2. Next Phase Roadmap (Post-Phase-2)

1. **Full-Depth `4L x 3` `CodeBPE-4096` `seq_len=512..1024` Run (Curriculum Early-Exit)**
   - Keep `--mor_exit_thresh 0.0` during training (inference-only early exit, now that the post-exit gate-penalty trap is fixed) so all `3` MoR recursions stay active at `seq_len=512`, combining in-window `4L x 3` perplexity (`< 19` PPL target) with SAVG's `2.8x` superior `2048`-token extrapolation.
2. **Hybrid `SAVG + InputDependentCayleyLieSSM` Channel (`H4 -> Full LM`)**
   - Fuse a lightweight `d_head=8` `InputDependentCayleyLieSSM` (`lie_id`) head alongside `MultiHeadSAVGLayer` heads so the LM combines SAVG's associative key-value recall (`0.967` Hard-MQAR) with non-abelian state/code-execution tracking (`0.893` $S_5$).
3. **Fused Triton Intra-Chunk WY Kernel & `d_head=64..128` Scaling**
   - Fuse `savg_scan_wy_chunked`'s `64 x 64` unit-triangular forward substitution and `tl.dot` Tensor-Core matmuls into a single SRAM Triton kernel to eliminate intermediate `[B*H, N, 64, 64]` DRAM traffic and push `seq_len = 2048..8192` training throughput past SDPA.
4. **Downstream SFT / Verifier Loop on Lean-4 & Passkey-4k (`MegaGym` + `DomainExecutionVerifierRegistry`)**
   - Fine-tune the `17.2M` / `50M+` `CodeBPE-4096` checkpoint on instruction/Lean-4 proof pairs with `verify_lean4` rejection sampling (`PreVision` calibrated outcome scoring) and evaluate on `leanbench_100_holdout.json`.
5. **Native `INT4` / `FP8` Packed Recurrent State Buffers in `C++`/`Rust` & Triton `step()`**
   - Materialize physical `fp8_e4m3fn` / packed `uint8` (`int4x2`) recurrent state tensors in `MultiHeadSAVGLayer.step()` and `csrc/` / `imf_rs/` so multi-batch serving cuts recurrent state SRAM/VRAM bandwidth `4x–8x` in hardware.

---

## 3. Branch Plan

| Branch | Purpose | Status | Next Action |
|---|---|---|---|
| `main` | Independent baseline | Isolated | Do not merge `feat/symplectic-clutch` into `main` |
| `feat/symplectic-clutch` | MoR + SAVG + WY chunked scan + MoR-WEFT bridge + Phase-2 probes + CRAM + `CodeBPE-4096` 10k | Active (`159` tests green) | Full-depth `4L x 3` `seq_len=512..1024` run, hybrid `SAVG + CayleyLieSSM` block, and Lean-4 verifier SFT |

# IMF Next Steps, Architecture Plan & Branch Map (2026-12)

**Active Branch:** `feat/symplectic-clutch` (synced with `github/feat/symplectic-clutch`)  
**Branch Policy:** Keep all development isolated on `feat/symplectic-clutch` (do not merge into `main`).

---

## 1. Current Baseline on `feat/symplectic-clutch`

- **10,000-step Frontier Technical Corpus (`d_model=512, n_layers=4, mor_recursions=3, seq_len=512`)**:
  - **IMF Multi-Head SAVG MoR (`15,258,280` params)**: **`Val PPL 4.73`** vs. Standard Causal Transformer SDPA `Val PPL 4.80`.
- **`512d` Speed & MoR Adaptive-Gating Upgrade (`d_model=512, num_heads=16, 4L x 3, seq_len=512, grad_accum=2, --compile`)**:
  - Zero-transpose, chunk-checkpointed (`chunk_t=32`) Triton kernels (`imf/savg_erase.py`) + `AutocastRMSNorm` + per-block `torch.compile` + non-saturating `softplus` MoR gate regularization reduced step latency from **`1,570.98 ms/step` -> `192.90 ms/step` (`184.26 ms/step` steady-state, `8.53x` faster)** with specialized gates **`[0.040, 0.453]`** (`550` early exits) and **`Val PPL 10.25`** vs. SDPA `18.16` at 300 steps.
- **True `4,096`-Vocab `CodeBPETokenizer` Frontier Benchmark (`d_model=512, num_heads=16, 4L x 3, seq_len=256, 3,000 steps`)**:
  - Eliminated the hardcoded `shakespeare_bpe.json` (`1,000`-vocab) cache bug via corpus/vocab-keyed `data/bpe_cache/`.
  - **IMF Multi-Head SAVG MoR (`17,185,800` params)**: **`Val PPL 39.18`** (`71.26 ms/step`; `63.59 ms/step` steady-state — `6.27x` faster than the prior `398.71 ms/step` BPE run, `eff_rank=118.80`, `MoR gates=[0.011, 0.202]`) vs. Standard Causal Transformer SDPA (`15,756,288` params) `Val PPL 43.34`.
  - Vocabulary-protected `int4` `.safetensors` export (`66 MB` -> `14 MB`, `4.7x` compression) verified streaming coherent Lean-4/code syntax with `int8` recurrent state in `chat_imf.py`.
- **Test Suite**: **`144 passed`** across all 11 SAVG, MoR, BPE/CodeBPE, WEFT, PreVision, and SearchPathology test suites.

---

## 2. Roadmap Items & Execution Plan

### A. Speeding Up MoR / SAVG Loops (Closing the `27.89 ms` vs `4.87 ms` Gap)
1. **Parallel / Chunked Associative Scan (`imf/savg_erase.py`)**:
   - Replace the sequential `for t in range(0, T)` loop inside the Triton kernel with a chunked parallel scan (Mamba-2 / GLA style) to eliminate `O(T)` sequential kernel steps.
2. **Token-Level Early Exit in `forward()` (`scripts/training/train_imf_corpus.py`)**:
   - Extend `mor_exit_thresh` from `generate_step()` into `forward()` with `--mor_gate_reg` so easy tokens exit after `r=1` instead of running all `R` loops.
3. **`torch.compile` Integration**:
   - Benchmark `torch.compile(model, mode="reduce-overhead")` on `IMFMultiHeadLM` to fuse `RMSNorm`, `SwiGLU`, `LayerScale`, and `MoR` router overhead.

### B. CRAM (`arXiv:2611.17309`) & HolographicLLM
- **Assessment**: CRAM (*Classical Energies Learn to Reason 1,000× Faster than Looped Models*) uses Hopfield/Tank energy minimization (`∇E = 0`) instead of unrolled BPTT, giving built-in early stopping and adaptive compute.
- **Plan**:
  - Keep the causal `SAVG + MoR` backbone for autoregressive language modeling.
  - Prototype an **energy-based halting / equilibrium-refinement head** in `imf/holographic_entanglement_pipeline.py` (and optionally as an MoR halting criterion) so associative recall can settle to a fixed point without fixed `16×` unrolled loops.

### C. WEFT Bridge & Checkpoint Serialization
- **Assessment**: Existing bridges (`imf/weft_to_imf_converter.py`, `imf/imf_to_weft_converter.py`, `scripts/qat_weft_scales_512d.py`) predate the new MoR flags.
- **Plan**:
  - Persist `qk_norm`, `recursion_embed`, `layerscale_init`, `causal_conv`, `conv_kernel_size`, `swiglu`, `rmsnorm`, and `tie_embeddings` in checkpoint metadata.
  - Update `imf_to_weft_converter.py` and `weft_to_imf_converter.py` to round-trip `7.44 PPL` MoR checkpoints cleanly.

### D. Weight Formats & Saving Disk Space
- **Practical Immediate Win**:
  - Export checkpoints to **`safetensors` + `int8` / `int4` / `NF4`** (or **WEFT quantized scales**) for **2×–4× disk savings** with zero decompression overhead.
- **Research / Implicit Compression**:
  - Evaluate low-rank / spectral basis or Hopfield-attractor prototype storage only if extreme compression is needed beyond `int4`/WEFT scales.

---

## 3. Branch Plan

| Branch | Purpose | Status | Next Action |
|---|---|---|---|
| `main` | Independent baseline | Isolated | Do not merge `feat/symplectic-clutch` into `main` |
| `feat/symplectic-clutch` | MoR + SAVG + zero-transpose chunked-adjoint Triton + `CodeBPE-4096` + `int4` safetensors | Active (`144` tests green) | Scale `CodeBPE-4096` to longer context (`seq_len=512..1024`, 10k+ steps) & downstream evals (MQAR / LeanBench) |
| `perf/savg-chunked-scan` *(planned)* | Inter-token parallel chunked associative scan for `savg_erase.py` | Planned | Branch off `feat/symplectic-clutch` for `seq_len >= 1024` scaling |
| `exp/cram-holographic-halt` *(planned)* | CRAM energy-based equilibrium refinement head | Planned | Branch off `feat/symplectic-clutch` for associative recall benchmarks |

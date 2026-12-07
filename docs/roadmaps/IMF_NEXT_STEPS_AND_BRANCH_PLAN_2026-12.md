# IMF Next Steps, Architecture Plan & Branch Map (2026-12)

**Active Branch:** `feat/symplectic-clutch` (HEAD `07330ee`, synced with `github/feat/symplectic-clutch`)  
**Protected Branch:** `main` (do not merge until all gates pass and explicitly approved)

---

## 1. Current Baseline on `feat/symplectic-clutch`

- **10,000-step Frontier Technical Corpus (`d_model=256, num_heads=8, n_layers=2, mor_recursions=3`)**:
  - **Standard Causal Transformer (SDPA, 2L, 2,213,632 params)**: `Val Loss 2.9563`, `Val PPL 19.23` (`4.87 ms/step`).
  - **IMF Multi-Head SAVG MoR (`1,871,059` params)** with `--cross_layer_kv --causal_conv --swiglu --rmsnorm --qk_norm --recursion_embed --layerscale_init 0.1 --warmup_steps 200 --per_token_gamma --erase`: `Train Loss 1.0013`, `Val Loss 2.0062`, **`Val PPL 7.44`** (`27.89 ms/step`), `PCA: eff_rank=62.27, top1=0.141`.
- **Test Suite**: `127 passed` across `test_train_imf_corpus_flags.py`, `test_savg_pertoken_layers.py`, `test_savg_erase.py`, `test_savg_pertoken_gamma.py`, `test_imf_components.py`, `test_probe_harness.py`, `test_prevision_outcome.py`, and `test_search_pathology.py`.
- **Recent Kernel Fix (`07330ee`)**: Native `bf16` support inside `imf/savg_erase.py` (`v.to(tl.float32)` inside `_er_fwd_kernel` / `_er_bwd_kernel`), removing `.float()` pre-casts in `multihead_savg.py`.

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
| `main` | Stable baseline | Protected | Do not merge yet |
| `feat/symplectic-clutch` | MoR + SAVG + `qk_norm` + `bf16` Triton + Frontier 10k (`PPL 7.44`) | Active (`07330ee`) | Keep as primary integration branch; add checkpoint flag serialization & `torch.compile` benchmark |
| `perf/savg-chunked-scan` *(planned)* | Chunked parallel associative scan for `savg_erase.py` | Planned | Branch off `feat/symplectic-clutch` once checkpoint serialization is landed |
| `exp/cram-holographic-halt` *(planned)* | CRAM energy-based halting prototype for `holographic_entanglement_pipeline.py` | Planned | Branch off `feat/symplectic-clutch` after scan speedup |

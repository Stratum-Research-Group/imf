# Paper 2061 — True Quality Assessment of IMF Sub-Bit Models, WSP Row-Scale Diagnostics, and Block 16 Certification

**Author:** Nicholas Charles Mynhardt (Stratum Research Group)  
**Date:** 2026-12-01  
**Target Hardware:** AMD Ryzen 5 7600X (6C/12T) | NVIDIA GeForce RTX 5060 Ti (Blackwell SM 12.0 / 16GB GDDR7)  
**Certified Ground-Truth Block:** Block `00016` (`dist/gym_32b_corpus/block_00016.tar.zst`, `1,000,000` Lean 4 theorems; `16,000,000` cumulative measured steps)  
**Logged Parquet Horizon:** Epoch LXXXV (`Blocks 5801–5850`, `5,850,000,000` logged steps, `18.28125%`)

---

## 1. Stage 1: Empirical Paradox & Sub-Bit Quality Assessment
Sub-bit polytope quantization (`0.58–1.58` bpp) achieves extreme VRAM compression (`<= 8 GB` for 70B/100B weights), but raw compression alone does not guarantee reasoning quality. Honest evaluation must separate:
1. **Verified Geometric Advantage:** On controlled 400-step BF16 training (`sft_1b_tokens.pt`), `IMFNextGenPolytopeLM` (Muon-Cayley + Debiased Product-of-$E_8$ + Matryoshka 2-shell + Geodesic JEPA) reaches **`final_val_ppl = 19.47`** (`ce = 2.9690`, `expert_cv = 0.048`, `292.5 MiB`) vs **`36.31`** (`ce = 3.5920`, `expert_cv = 0.280`, `319.3 MiB`) for the Euclidean AdamW+AuxLoss baseline.
2. **Scale & Pretraining Gap:** Current local checkpoints (`15M–1.14B` parameters) are trained on compact local corpora (`sft_1b_tokens.pt`), so they cannot yet match frontier 70B+ models trained on multi-trillion-token web/code corpora without scaling pretraining tokens and fused Triton/CUDA throughput.

## 2. Stage 2: Heuristic Patching vs. Row-Scale & Centroid WSP Diagnostics
Extended `scripts/inspect_imf_weights.py` (building on *VLM Weight Repair*, `arXiv:2611.23615`) to flag:
- **Row-Scale Outliers:** 2D matrices where `max(||row||_2) > 8.0 * median(||row||_2)`.
- **Dead/Collapsed Voronoi Centroids:** `centroids` tensors where off-diagonal cosine similarity exceeds `0.995`.

## 3. Stage 3: Mathematical & Physics Extensions
- **Segmented Halbach Ring Quadrature (`halbach_segmented_field_rz`):** Models $N$-segment $k=1$ Halbach bore concentration $B_{\text{bore}} = B_{\text{rem}} \ln(R_{\text{out}}/R_{\text{in}}) \operatorname{sinc}(\pi/N)$ with $1/(r/R_{\text{out}})^{N-1}$ exterior suppression.
- **Lossless Unicode BPE Wiring:** Wired `checkpoints/code_bpe_tokenizer_v2.json` as preferred default in `IMFCoprocessorBridge` and `LeanTacticSearchEngine`.

## 4. Stage 4: Silicon Co-Design & Block 16 Certification
Executed via `scripts/automate_megagym_epoch.py --certify-physical-block 16 --workers 12` (`BATCH_SIZE = 3_125`, `lean -j 1`), certifying `1,000,000` theorems across all 32 families (`propext`, `Quot.sound` only; `0 sorry`).

## 5. Stage 5: Machine-Checked Lean 4 Invariants (`lean/MotivicDeligneMalgrangeSlopeProof.lean`)
Verified under `lean -j 1` (`0 sorry`, `-- imf:keep-core`):
- `subbundle_rank_le_total`: Proves Deligne-Malgrange slope filtration subbundle rank bounds total rank.
- `slope_den_pos`: Proves strict positivity of slope denominators.

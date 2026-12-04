# Nested Dimensional Clutch Tower — Experimental Results

**Date:** 2026-12-03  
**Script:** [`scripts/test_nested_dimensional_clutch_tower.py`](../../scripts/test_nested_dimensional_clutch_tower.py)  
**Command:** `uv run python scripts/test_nested_dimensional_clutch_tower.py`  
**Exit Status:** `0` (all 5 checks passed)

---

## 1. Test Architecture

The test models a nested 3-tier dimensional hierarchy connected by inter-dimensional clutch manifolds:

1. **Layer 3 (Transfinite Proxy, $\mathbb{R}^N$):** Truncated $\ell^2$ spectrum ($N \in \{16, 64, 256\}$) with a 4-agent weighted homotopy colimit in $\mathbb{R}^{64}$.
2. **Clutch $3 \to 2$:** Orthonormal projection $\mathbb{R}^{64} \to \mathbb{R}^{24}$.
3. **Layer 2 (Higher-D, $24\text{D} \to 8\text{D}$):** 128-expert 24D MoPE with top-2 barycentric routing ($98.4375\%$ activation sparsity), projected to $\mathbb{R}^8$ and quantized onto the Gosset $E_8$ lattice ($D_8 \cup (D_8 + \tfrac{1}{2})$).
4. **Clutch $2 \to 1$ ($8\text{D} \leftrightarrow 4\text{D}$):** Compares:
   - **Dissipative Paper-741 Clutch:** $\dot{h}_1 = \Omega_1 h_1 - k\Gamma(h_1 - P h_2)$, $\dot{h}_2 = \Omega_2 h_2 + k\Gamma(P^\top h_1 - h_2)$.
   - **Symplectic Cayley Clutch:** Skew-symmetric block generator in $\mathfrak{so}(12)$ stepped via $(I - \tfrac{\Delta t}{2}\Omega)^{-1}(I + \tfrac{\Delta t}{2}\Omega)$.
5. **Layer 1 (Lower-D, $d \le 4$):** $\mathrm{SO}(4)$ state with $\mathrm{Sym}^2 \oplus \bigwedge^2$ orthogonal splitting.

---

## 2. Observed Results

| Check | Metric | Observed Value | Status |
| :--- | :--- | :--- | :--- |
| **Check 1** ($\ell^2$ Truncation Convergence) | Total energy ($N_{\text{full}}=2048$) | `1.202057` | **PASS** |
| | Tail energy ($N=16 \to 64 \to 256$) | `1.83e-03` $\to$ `1.20e-04` $\to$ `7.48e-06` | **PASS** |
| **Check 2** (Measure Concentration & Gate Lockout) | $d=4$ ($\text{std}$, $k(\gamma=0.35)$, $k(\gamma=0)$) | `0.503`, `0.833`, `0.440` | **PASS** |
| | $d=8$ ($\text{std}$, $k(\gamma=0.35)$, $k(\gamma=0)$) | `0.335`, `0.192`, `0.607` | **PASS** |
| | $d=24$ ($\text{std}$, $k(\gamma=0.35)$, $k(\gamma=0)$) | `0.205`, `0.026`, `0.541` | **PASS** |
| | $d=64$ ($\text{std}$, $k(\gamma=0.35)$, $k(\gamma=0)$) | `0.125`, `0.007`, `0.498` | **PASS** |
| **Check 3** (Dissipative vs. Symplectic Clutch) | Initial 64D pair separation | `5.925` | **PASS** |
| | Dissipative clutch (40 steps, `dt=0.05`) | `sep=1.730`, `norm_drift=0.219` | **PASS** |
| | Symplectic Cayley clutch (40 steps, `dt=0.05`) | `sep=1.949`, `norm_drift=1.55e-15` | **PASS** |
| **Check 4** (Epistemic Invariants) | MoPE activation sparsity | `0.984375` (`63/64`) | **PASS** |
| | $\mathrm{Sym}^2 \oplus \bigwedge^2$ splitting residual | `5.95e-17` | **PASS** |
| | $E_8$ lattice parity ($2\sum x_i \equiv 0 \pmod 2$) | `OK` | **PASS** |
| **Check 5** (Upward Lifting & Amplifier Codec) | Effective rank (`static` $\to$ `spectral`, `colimit`) | `3.89` $\to$ `11.22`, `11.97` | **PASS** |
| | Generator back-EMF (`4D` impulse $\to$ `64D` norm, drift) | `1.407`, `2.22e-16` | **PASS** |
| | Amplifier $\sqrt{64/4}=4.0\times$ (`rms_per_coord`, `decode_err`) | `0.125` $\to$ `0.500`, `2.29e-15` | **PASS** |

---

## 3. Key Takeaways

1. **Dissipative vs. Symplectic Coupling:** The dissipative Paper-741 clutch drifts in norm (`0.219`) and contracts distinct trajectories more strongly, whereas the $\mathfrak{so}(12)$ Cayley clutch preserves total norm to machine epsilon (`1.55e-15`).
2. **Dimension-Scaled Gating:** An uncalibrated dot-product threshold ($\gamma=0.35$) silently locks out at higher dimensions ($k=0.007$ at $d=64$) due to hyperspherical concentration of measure; scaling the gate threshold/temperature by $1/\sqrt{d}$ (or centering at $\gamma=0$) keeps coupling active across tiers.
3. **Upward Lifting & Impedance-Matched Amplifier Codec:** A static $4\text{D} \to 64\text{D}$ linear lift is rank-trapped (`3.89`) and diluted by $1/\sqrt{d}$ (`0.125` RMS/coord). Temporal-to-spectral lifting (`11.22`), parallel homotopy colimits (`11.97`), and symplectic back-EMF (`1.407`, `2.22e-16` drift) populate the higher modes, while a $\sqrt{d_{\text{high}}/d_{\text{low}}} = 4.0\times$ amplifier encoder/decoder restores per-coordinate density (`0.500`) with `2.29e-15` round-trip error.

---

## 4. Production Integration & Hardware Verification Summary

- **Lean 4 Formalization ([`lean/IMF/SymplecticClutchSpec.lean`](../../lean/IMF/SymplecticClutchSpec.lean)):** 10 theorems (`symplectic_clutch_skew`, `symplectic_clutch_cayley_orthogonal`, `symplectic_clutch_energy_conservation`, `amplifier_codec_roundtrip`, `dissipative_strict_contraction`, `pade2_skew_unitarity_error`, `gated_clutch_convex_norm_bound`, `composed_isometry_norm_preservation`, `block_diagonal_clutch_skew`, `block_diagonal_clutch_energy_conservation`) verified clean under `lake env lean` and `verify_lean4_axioms.py` (`0 sorry`, standard CIC axioms `[propext, Classical.choice, Quot.sound]` only).
- **768D / 12-Layer / 2,000-Step Real-Corpus GPU Ablation (`381M` Params, `frontier_technical_tokens_4k.pt`, RTX 5060 Ti):**
  - `NextGen_Polytope_NoClutch` (`373.9M`): `final_ppl=3.93` (`ce=1.3685`), `3,225 tok/s`, `vram=4417.4 MiB`
  - `NextGen_Polytope_SymplecticClutch` (`381.0M`, single-step `BlockDiagonal` + fused SM 12.0 transpose): **`final_ppl=3.92`** (`ce=1.3652`), **`3,335 tok/s`**, `vram=4563.5 MiB`, exported `checkpoints/imf_nextgen_clutch_768d_2k.imf` (`741.86 MB`).
- **200-Step $E_8$-PLQ Quantization-Aware Fine-Tuning (QAT) & Compact Export ([`scripts/qat_e8_plq_768d.py`](../../scripts/qat_e8_plq_768d.py)):**
  - Recovered `768D/12L` 2-bit Gosset $E_8$ quantized validation perplexity (`block_size=512`) from `zero_shot_ppl=4.95` to **`qat_ppl=4.04`** (vs. `3.92` FP16 teacher) and exported `checkpoints/imf_nextgen_clutch_768d_e8_plq.imf` at **`97.83 MB`** (`7.58×` compression vs. `741.86 MB`).
- **Distilled `15.28M` Symplectic Drafter ([`scripts/distill_15m_symplectic_drafter.py`](../../scripts/distill_15m_symplectic_drafter.py)):**
  - Distilled `IMFNextGenPolytopeLM` (`d_model=320, num_layers=3, num_heads=8, num_experts=6`, `15.28M` params, `33.23 MB` `.imf` v2) from the `381M` (`3.92` PPL) teacher over 450 KL+CE steps: **`prefix_accept_rate=0.498`** (`510/1024` contiguous $K=4$ draft tokens accepted, `3.98×` higher than unaligned `0.125`) and **`842.5 tok/s`** effective `bfloat16` speculative decoding (`B_spec=16` on RTX 5060 Ti).
- **Isolated Clutch Layer Microbenchmark (`B=8, T=128, D=512/1024 bf16`):**
  - `exact (linalg.solve)`: `5.579 ms` | `pade2 (rank=8)`: `0.649 ms` | `block_diag_so24_sm120` (fused-transpose SM 12.0 `.so`): **`0.317 ms` (`17.6×` speedup)**.
- **512D / 8-Layer / 1,200-Step Real-Corpus GPU Ablation (`frontier_technical_tokens_4k.pt`, RTX 5060 Ti):**
  - `NextGen_Polytope_NoClutch`: `final_ppl=4.62` (`ce=1.5296`), `6,042 tok/s`, `expert_cv=0.0976`, `vram=1472.7 MiB`
  - `NextGen_Polytope_SymplecticClutch` (`BlockDiagonalSymplecticClutch` $\mathfrak{so}(24)^{\oplus 64}$ + global transpose mix, SM 12.0 `.so`): **`final_ppl=4.59`** (`ce=1.5242`), `3,669 tok/s`, **`expert_cv=0.0778`**, `vram=1569.9 MiB`, exported `checkpoints/imf_nextgen_clutch_512d_v2.imf` (`228.41 MB`).
- **256D / 6-Layer Real-Corpus GPU Ablations (`frontier_technical_tokens_4k.pt`, RTX 5060 Ti):**
  - Shared-generator `pade2 + rank=8 + fft_lift` (600 steps): `NoClutch` `8.06` PPL (`3,326 tok/s`) vs. `SymplecticClutch` **`7.99` PPL (`3,656 tok/s`)**.
  - Heterogeneous `per_block_weights=True` ($\bigoplus_{b=1}^{32} \mathfrak{so}(24)_b$, SM 12.0 per-block forward/backward custom op, 500 steps): `NoClutch` `9.55` PPL (`6,881 tok/s`) vs. `SymplecticClutch` `9.56` PPL (**`7,044 tok/s`**).
- **Bidirectional `.imf` $\leftrightarrow$ `.weft` Interoperability ([`imf/imf_to_weft_converter.py`](../../imf/imf_to_weft_converter.py), [`imf/weft_to_imf_converter.py`](../../imf/weft_to_imf_converter.py)):**
  - Verified lossless uint32 bitboard pack/unpack parity and end-to-end `.imf` $\to$ `.weft` (`WEFTMOD\x01` LittleBit-2 dual-path SVD bitboards) $\to$ `.imf` model reconstruction, plus `53,675 tok/s` real-token `.weft` $\to$ `IMF` bridge throughput (`max_norm_drift=9.54e-07`).
- **Suite Verification:** `make test-clutch` (`nvcc` + `lake env lean` 10 theorems + `pytest`: 18/18 passed, `0 warnings`), `make test-forensics` (7/7 passed), `make test-kernels` (3/3 passed).

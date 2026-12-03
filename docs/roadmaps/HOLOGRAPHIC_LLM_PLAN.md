# Holographic LLM Architecture Plan (IMF Extension)

- **Repository:** `/home/akarta/Projects/0.WiP/IMF`
- **Branch:** `feat/holographic-llm` (branched from `main` at `fc81cafd5f5624db04b90bab424643e8d173b54b`)
- **Status:** Draft Architecture & Implementation Plan

---

## 1. Objective & Core Hypothesis

Transform IMF's existing geometric neural memory and manifold primitives into a **Holographic LLM**—a language model where semantic state is **non-locally superposed** across the hidden state, **phase-coherent interference** replaces purely localized/sparse routing, and **multi-scale renormalization depth** on the Poincaré ball $\mathbb{D}_\kappa^n$ enables **subregion-to-bulk reconstruction** (the defining property of a hologram: cutting or masking part of the boundary degrades resolution gracefully rather than erasing localized facts).

---

## 2. Baseline Comparison: Current IMF vs. Target Holographic LLM

| Architectural Axis | Current IMF Baseline (see [README.md](file:///home/akarta/Projects/0.WiP/IMF/README.md)) | Target Holographic LLM |
| :--- | :--- | :--- |
| **Sequence Memory** | $O(1)$ rolling KV state ($8\text{ KB}$/head) via $\mathrm{Sym}^2(V) \oplus \bigwedge^2(V)$ and Cayley $\mathrm{SO}(d)$ rotors (`csrc/fused_blackwell_lie_rolling_kv.cu`) | **Holographic Superposition State**: FFT / circular-convolution binding (HRR) or complex-phase outer products smeared across the full state |
| **Attention / Mixing** | Real-valued outer products $k_t \otimes v_t$ with symmetric/antisymmetric splitting | **Phase-Coherent Wave Attention**: Complex-valued ($A e^{i\theta}$) or unitary interference where constructive/destructive phase encodes relevance & order |
| **Routing / Capacity** | Sparse Leech Lattice $\Lambda_{24}$ MoPE ($k=2$ of $E=128$ experts, 98.4375% inactive) | **Dense-in-Superposition / Holographic Codebook**: Distributed encoding across $\Lambda_{24}$ / $\mathcal{G}_{24}$ codewords so partial states still decode the whole |
| **Depth & Hierarchy** | Sequential layer stack + Ungar gyrovector manifolds $\mathbb{D}_\kappa^n$ | **MERA / Renormalization Group (RG) Bulk**: Boundary token layer $\to$ unitary $\mathrm{SO}(d)$ disentanglers $\to$ coarse-grained hyperbolic bulk layers |
| **Quantization** | Sub-bit PLQ on $E_8$ Voronoi cells & 4,096 $\beta_8$ chambers ($0.58\text{–}1.58\text{ b/w}$) | Phase-preserving $E_8$ / complex-lattice quantization (preserving phase angles under sub-bit projection) |

---

## 3. Staged Implementation Plan

### Phase 1: Holographic Reduced Representation (HRR) & Complex-Phase Memory
**Goal:** Replace or augment localized key-value slots with distributed holographic superposition in the $O(1)$ rolling state.

1. **Circular Convolution / FFT Binding Module:**
   - Implement a PyTorch/Triton module that binds keys and values via circular convolution:
     $$m_t = \gamma \, R(\Omega_t) m_{t-1} + \mathcal{F}^{-1}\big(\mathcal{F}(k_t) \odot \mathcal{F}(v_t)\big)$$
     where $R(\Omega_t) \in \mathrm{SO}(d)$ preserves norm stability from IMF's Cayley rotor.
   - Retrieval uses circular correlation ($\mathcal{F}^{-1}(\overline{\mathcal{F}(q_t)} \odot \mathcal{F}(m_t))$).
2. **Complex-Phase State Option:**
   - Test complex-valued $k_t, v_t \in \mathbb{C}^{d/2}$ so phase differences encode relative sequence order alongside $\bigwedge^2(V)$.
3. **Acceptance Criteria:**
   - **Graceful Degradation Test:** Zeroing or masking 25%, 50%, and 75% of the state vector dimensions must degrade recall accuracy smoothly (graceful SNR drop) rather than causing catastrophic loss of specific tokens/positions.
   - **Norm & Stability:** Unitary / damped Cayley evolution maintains bounded state norm $\|m_t\|$ across 32k+ tokens without NaN/explosion.

---

### Phase 2: Multi-Scale MERA / RG Bulk Architecture on $\mathbb{D}_\kappa^n$
**Goal:** Give the model an explicit holographic "radial/scale" dimension mapping boundary tokens into a hyperbolic bulk.

1. **Boundary-to-Bulk Coarse-Graining:**
   - **Boundary Layer (Scale 0):** Fine-grained token embeddings quantized/anchored to $E_8$ primitives.
   - **Disentangler Step:** Apply local Cayley $\mathrm{SO}(d)$ unitary blocks across adjacent pairs/windows to remove short-range correlations.
   - **Isometric Coarse-Graining:** Project pairs of disentangled states into the next coarser scale on the Poincaré ball $\mathbb{D}_\kappa^n$ using Ungar Möbius gyroaddition ($\oplus_\kappa$).
2. **Entanglement Wedge Readout:**
   - Allow generation/query heads to attend across *multiple* RG scales (boundary + bulk), matching how deep concepts live in the hyperbolic interior while syntax lives near the boundary.
3. **Acceptance Criteria:**
   - **Subregion Reconstruction Check:** Masking a contiguous span on the boundary and decoding from the remaining boundary + bulk layers outperforms a flat (non-RG) baseline on masked-span recovery and long-range MQAR (Multi-Query Associative Recall).

---

### Phase 3: Holographic Error-Correcting Decoding via $\Lambda_{24}$ / $\mathcal{G}_{24}$
**Goal:** Repurpose IMF's Leech lattice ($\Lambda_{24}$) and Golay code ($\mathcal{G}_{24}$) from sparse expert selection to **redundant holographic state recovery**.

1. **Codeword-Spread Representation:**
   - Encode hidden state blocks into overlapping $\Lambda_{24}$ / $\mathcal{G}_{24}$ cosets so any subset of active components carries parity information for the full state.
2. **Syndrome / Nearest-Lattice Denoising:**
   - Add a lightweight decoding pass (or iterative projection) that snaps corrupted/noisy superposition states back toward valid lattice codewords during inference.
3. **Acceptance Criteria:**
   - Under synthetic noise injection or weight/activation dropout (e.g., 20–40% activation erasure), the lattice-denoised holographic model maintains lower perplexity degradation than a standard sparse MoPE baseline at matched active FLOPs.

---

### Phase 4: Kernel Fusion & Lean 4 Invariant Proofs
**Goal:** Keep IMF's single-workstation performance (RTX 5060 Ti 16GB / SM 12.0) and formal verification discipline.

1. **Custom Triton / CUDA Kernels:**
   - Fuse FFT/NTT-based circular convolution + Cayley $\mathrm{SO}(d)$ rotation into a single SRAM-resident kernel (avoiding global memory round-trips).
   - Benchmark latency and VRAM footprint against IMF's existing `csrc/fused_blackwell_lie_rolling_kv.cu`.
2. **Lean 4 Formalization:**
   - Prove norm preservation / energy bounds for the combined Cayley + unitary FFT binding operator (`0 sorry`, standard axioms only per [AXIOMS.md](file:///home/akarta/Projects/0.WiP/IMF/AXIOMS.md)).

---

## 4. Key Risks & Open Questions

1. **Superposition Interference Capacity (Crosstalk Noise):**
   - Storing too many items in one fixed-size holographic vector introduces crosstalk noise ($\text{SNR} \propto \sqrt{d / N}$). Need to benchmark the exact capacity-vs-dimension curve ($d = 512, 1024, 4096$) against IMF's current $O(1)$ Lie rolling cache.
2. **Sub-Bit Quantization vs. Phase Precision:**
   - $E_8$ PLQ at $0.58\text{–}1.58\text{ bits/weight}$ may distort phase angles needed for destructive interference. Need an ablation comparing phase-aware complex $E_8$ quantization vs. real PLQ.
3. **Training Dynamics:**
   - Complex/FFT-bound recurrent states can suffer vanishing/exploding phase gradients; Cayley unitary parameterization should mitigate magnitude blowup, but phase-wrapping stability needs empirical verification.

---

## 5. Immediate Next Steps

1. Prototype **Phase 1 (HRR / FFT-Cayley Rolling State)** as a standalone Python/PyTorch layer in `imf/` and run a side-by-side ablation against IMF's current `Sym² ⊕ ∧²` layer on:
   - Long-context MQAR (4k $\to$ 32k)
   - State-masking / "cut-in-half" graceful degradation test
2. Measure throughput and VRAM on RTX 5060 Ti before writing fused Triton/CUDA kernels.

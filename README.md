<p align="center">
  <img src="assets/logo.png" alt="IMF — Stratum Research Group" width="720" />
</p>

# IMF: Interaction Primitive Families

### Lie-Algebraic Neural Memory, Sub-Bit Polytope Lattice Quantization, Closed-Loop GWT/IIT Cognitive Architecture, and Machine-Verified Deductive Epistemology

[![Author: Nicholas Charles Mynhardt](https://img.shields.io/badge/Author-Nicholas%20Charles%20Mynhardt-blue.svg)](https://github.com/Stratum-Research-Group)
[![Organization: Stratum Research Group](https://img.shields.io/badge/Organization-Stratum%20Research%20Group-black.svg)](#14-ownership-governance--academic-reference)
[![Hardware: AMD Ryzen 5 7600X | NVIDIA RTX 5060 Ti](https://img.shields.io/badge/Hardware-Ryzen%205%207600X%20%7C%20RTX%205060%20Ti%2016GB-76B900.svg)](#7-hardware-silicon-execution-custom-cudatriton-kernels--io_uring-dma)
[![Microarchitecture: Blackwell SM 12.0](https://img.shields.io/badge/Microarchitecture-Blackwell%20SM%2012.0-orange.svg)](#7-hardware-silicon-execution-custom-cudatriton-kernels--io_uring-dma)
[![Formal Verification: Lean 4 v4.33.1](https://img.shields.io/badge/Lean%204%20v4.33.1-131%20Modules%20%7C%200%20sorry%20%7C%200%20Custom%20Axioms-purple.svg)](#6-formal-verification--lean-4-mathlib--the-faithfulness-ledger)
[![Mathlib Proofed](https://img.shields.io/badge/Mathlib%20Proofed-66%20Core%20%7C%2064%20Monograph%20%7C%201%20ProofsIMF-brightgreen.svg)](docs/reports/lean-faithfulness-ledger/IMF-LEAN-FAITHFULNESS-LEDGER.md)
[![Monograph Series: Volumes I–IV](https://img.shields.io/badge/Monograph-The%20Sacred%20Sanctum%20(Vols%20I--IV)-8a2be2.svg)](#5-the-four-volume-monograph-series--the-sacred-sanctum)
[![Research Corpus: 1,528 Treatises](https://img.shields.io/badge/Research%20Corpus-1%2C528%20Treatises-darkgreen.svg)](#11-the-1528-research-treatises-corpus)
[![License: Apache-2.0](https://img.shields.io/badge/License-Apache%202.0-blue.svg)](LICENSE)

---

## Table of Contents

- [1. Executive Scope & The Four Foundational Pillars](#1-executive-scope--the-four-foundational-pillars)
- [2. End-to-End System Architecture & Dataflow Topology](#2-end-to-end-system-architecture--dataflow-topology)
- [3. Mathematical Foundations](#3-mathematical-foundations)
  - [3.1 Symmetric–Antisymmetric Lie-Algebraic Memory Splitting & O(1) Rolling KV Cache](#31-symmetricantisymmetric-lie-algebraic-memory-splitting--o1-rolling-kv-cache)
  - [3.2 Sub-Bit Polytope Lattice Quantization (PLQ) in E8 Voronoi & Matryoshka Space](#32-sub-bit-polytope-lattice-quantization-plq-in-e8-voronoi--matryoshka-space)
  - [3.3 24-Dimensional Leech Lattice (Lambda_24) Mixture-of-Polytope-Experts (MoPE)](#33-24-dimensional-leech-lattice-lambda_24-mixture-of-polytope-experts-mope)
  - [3.4 Relativistic Gyrovector Parameter Manifolds](#34-relativistic-gyrovector-parameter-manifolds)
  - [3.5 Symplectic SO(8) / SO(4)^8 Cayley Geodesic Flows & Lyapunov Stability](#35-symplectic-so8--so48-cayley-geodesic-flows--lyapunov-stability)
  - [3.6 Inter-Dimensional Symplectic Cayley Clutch & Impedance-Matched Amplifier Codec](#36-inter-dimensional-symplectic-cayley-clutch--impedance-matched-amplifier-codec)
- [4. Cognitive Architecture: 6-Stage GWT/IIT Closed Loop & 5-Phase Flow State Machine](#4-cognitive-architecture-6-stage-gwtiit-closed-loop--5-phase-flow-state-machine)
  - [4.1 The 6-Stage GWT / IIT Loop (functional analogue)](#41-the-6-stage-gwt--iit-loop-functional-analogue)
  - [4.2 Multi-Phase Real-Engine Deliberation & Isolated Sandbox (`CouncilModel`)](#42-multi-phase-real-engine-deliberation--isolated-sandbox-councilmodel)
  - [4.3 Formally Verified 5-Phase Cognitive Flow State Machine](#43-formally-verified-5-phase-cognitive-flow-state-machine)
- [5. The Four-Volume Monograph Series — *The Sacred Sanctum*](#5-the-four-volume-monograph-series--the-sacred-sanctum)
- [6. Formal Verification — Lean 4, Mathlib & The 4-State Epistemic Taxonomy](#6-formal-verification--lean-4-mathlib--the-4-state-epistemic-taxonomy)
- [7. Hardware Silicon Execution, Custom CUDA/Triton Kernels & `io_uring` DMA](#7-hardware-silicon-execution-custom-cudatriton-kernels--io_uring-dma)
- [8. The MegaGym Prover Engine, 6.50B Logged Step Horizon & Parquet Lake](#8-the-megagym-prover-engine-650b-logged-step-horizon--parquet-lake)
- [9. Local Model Inventory, Native `.imf` / `.weft` Containers & Domain Squads](#9-local-model-inventory-native-imf--weft-containers--domain-squads)
- [10. Interaction Primitive Families MSS Void (`imf-mss-void` Sovereign IDE)](#10-interaction-primitive-families-mss-void-imf-mss-void-sovereign-ide)
- [11. The 1,528 Research Treatises Corpus](#11-the-1528-research-treatises-corpus)
- [12. Quickstart, Verification & Operational Runbook](#12-quickstart-verification--operational-runbook)
- [13. Repository Structure & Technical Manuals Index](#13-repository-structure--technical-manuals-index)
- [14. Ownership, Governance & Academic Reference](#14-ownership-governance--academic-reference)

---

## 1. Executive Scope & The Four Foundational Pillars

**Interaction Primitive Families (IMF)** is a local-first neural memory, sub-bit geometric compression, closed-loop cognitive orchestration, and formal verification research platform engineered by **Stratum Research Group (SRG)** under **Nicholas Charles Mynhardt**.

Rather than relying on external cloud APIs, unconstrained linear KV-cache growth, or unverified heuristic claims, IMF investigates how mathematical physics, high-dimensional sphere packings, cognitive workspace theory, and interactive theorem proving can be unified on single-workstation consumer silicon (**AMD Ryzen 5 7600X + NVIDIA GeForce RTX 5060 Ti 16GB GDDR7, Blackwell SM 12.0**).

The research program rests on **four coupled pillars**:

1. **Continuous Lie-Algebraic Memory Splitting ($\mathrm{Sym}^2 \oplus \bigwedge^2$)**: Replaces growing $O(T)$ sequence KV caches with constant-footprint $O(1)$ orthogonal state-space rotors ($8\text{ KB}$ per head/slot). Incoming key-value outer products are decomposed into a symmetric retention operator and an antisymmetric $\mathfrak{so}(d)$ Lie-algebraic generator evolved via the rational Cayley transform, preserving directional ordering (addressing the Reversal Curse) and Euclidean norm stability without matrix exponential blowup.
2. **Sub-Bit Polytope Lattice Quantization (PLQ) & Leech MoPE**: Compresses dense weight tensors into **0.58 to 1.58 effective bits per weight** by vector-quantizing 8D blocks onto Gosset $E_8$ lattice Voronoi cells and 4,096 nested Matryoshka cross-polytope ($\beta_8$) shells, while routing sparse experts over minimal vectors of the 24-dimensional Leech lattice ($\Lambda_{24}$, kissing number $\tau_{24} = 196{,}560$, minimum angle $60^\circ$).
3. **Closed-Loop Cognitive Architecture (GWT / IIT + 5-Phase Flow)**: Grounds agentic execution in two coupled, inspectable state machines—a **6-Stage Global Workspace Theory (GWT) & Integrated Information Theory (IIT) Closed Loop** ([`imf/cognitive_closed_loop.py`](imf/cognitive_closed_loop.py), persisted to append-only SQLite WAL in [`imf/cognitive_state_store.py`](imf/cognitive_state_store.py) and executed via real multi-phase model & sandbox deliberation in [`imf/council_orchestrator.py`](imf/council_orchestrator.py)) and a **Lean 4–verified 5-Phase Cognitive Flow State Machine** ([`lean/IMF/CognitiveFlowSpec.lean`](lean/IMF/CognitiveFlowSpec.lean), [`imf/cognitive_engine.py`](imf/cognitive_engine.py)).
4. **Machine-Verified Deductive Epistemology (Lean 4 + Mathlib `v4.33.1`)**: Enforces strict epistemic hygiene across **132 Lean 4 Lake root modules** (`67` name-faithful modules under `lean/`, `64` across Monograph Volumes I–IV, and `1` under `proofs/lean/IMF/`; `555` public theorems in [`AXIOMS.md`](AXIOMS.md); `0 sorry`, `0` custom axioms; standard Calculus of Inductive Constructions axioms `propext`, `Classical.choice`, `Quot.sound` only; `132` signature-hashed entries in [`IMF-LEAN-FAITHFULNESS-LEDGER.md`](docs/reports/lean-faithfulness-ledger/IMF-LEAN-FAITHFULNESS-LEDGER.md): `FAITHFUL 119, WRAPPER 13, OVERCLAIM 0, TEMPLATE 0, UNRESOLVED 0`, with `412` hypothesis rows: `CIRCULAR 0, FAITHFUL 113, LEAN-ONLY 151, ASSUMED 5, UNRESOLVED 143`), paired with negative-control mutation gates ([`scripts/lean_mutation_check.py`](scripts/lean_mutation_check.py)), executable Python numerical verifiers across all four volumes of *The Sacred Sanctum* monograph series, and explicit separation between measured silicon benchmarks and analytical/scaffold projections ([`docs/manuals/FORENSIC_BENCHMARK_AND_CLAIMS_AUDIT.md`](docs/manuals/FORENSIC_BENCHMARK_AND_CLAIMS_AUDIT.md)).

---

## 2. End-to-End System Architecture & Dataflow Topology

```mermaid
flowchart TD
    subgraph COG["1. Sovereign Cognitive Layer (GWT / IIT & 5-Phase Flow)"]
        S1["Stage 1-2: Exteroception + Interoception (VRAM/Lean) & Surprise ΔH"]
        S3["Stage 3-4: Winner-Take-All Ignition & Global Workspace Dispatch"]
        S5["Stage 5-6: Metacognitive Interrogation, IsolatedSandbox & SQLite WAL"]
        S1 --> S3 --> S5
    end

    subgraph GEO["2. Geometric & Algebraic Representation Layer"]
        LIE["Lie Memory Splitting: Sym²(V) ⊕ Λ²(V) & Cayley SO(4)⁸ Rotors"]
        PLQ["Sub-Bit PLQ: E₈ Gosset Roots (240) & 4,096 Matryoshka β₈ Cells"]
        MOPE["Sparse MoPE Routing: 24D Leech Lattice Λ₂₄ (196,560 Kissing Vectors)"]
        GYRO["Hyperbolic Optimization: Ungar Gyrovector Manifolds D_κⁿ"]
    end

    subgraph SIL["3. Blackwell SM 12.0 & Linux Kernel-Bypass Silicon Layer"]
        KERN["179 CUDA (.cu) + 213 Triton 3.9 Kernels | 0.050 ms Custom SO(4)⁸ Warp"]
        DMA["liburing O_DIRECT + cudaHostRegister Zero-Copy NVMe→Host→VRAM (2.13–3.68 GB/s)"]
        SHM["memfd_create + MAP_SHARED + std::atomic Acquire/Release Council Ring"]
    end

    subgraph VER["4. Formal & Empirical Epistemic Verification Layer"]
        LEAN["Lean 4 v4.33.1 + Mathlib: 131 Modules (118 FAITHFUL / 13 WRAPPER)"]
        GYM["MegaGym Pipeline & Systemd Verifier: 28 Manifest Blocks (28M Generated Steps)"]
        MONO["The Sacred Sanctum Monograph (Volumes I–IV) + Executable Worked Examples"]
    end

    COG --> GEO --> SIL --> VER
    VER -. "Interoceptive Proof & Telemetry Feedback" .-> S1
```

---

## 3. Mathematical Foundations

### 3.1 Symmetric–Antisymmetric Lie-Algebraic Memory Splitting & O(1) Rolling KV Cache

Standard autoregressive transformers suffer $O(T)$ memory growth and conflate forward/reverse relational bindings in symmetric dot-product attention. IMF decomposes outer-product state updates $k_t \otimes v_t \in V \otimes V$ into orthogonal irreducible subspaces:

$$V \otimes V \cong \mathrm{Sym}^2(V) \oplus \bigwedge^2(V), \qquad S_t = \frac{1}{2}(k_t v_t^\top + v_t k_t^\top), \qquad \Omega_t = \frac{1}{2}(k_t v_t^\top - v_t k_t^\top) \in \mathfrak{so}(d)$$

- **Retention ($\mathrm{Sym}^2$)**: Captures commutative co-occurrence magnitude.
- **Directional Order ($\bigwedge^2$)**: Encodes causal sequence order as a skew-symmetric generator $\Omega_t^\top = -\Omega_t$ in the Lie algebra $\mathfrak{so}(d)$, updating a fixed **$8\text{ KB}$ rolling KV state** per head/slot (`csrc/fused_blackwell_lie_rolling_kv.cu`) independent of context length $T$.
- **Formalization**: [`lean/BasicMatrixLemmas.lean`](lean/BasicMatrixLemmas.lean) & [`lean/CayleyNormPreservation.lean`](lean/CayleyNormPreservation.lean) (frozen manuscript path redirects: [`docs/thesis/PROOF_PATH_REDIRECTS.md`](docs/thesis/PROOF_PATH_REDIRECTS.md)).

### 3.2 Sub-Bit Polytope Lattice Quantization (PLQ) in E8 Voronoi & Matryoshka Space

Weight tensors are partitioned into 8-dimensional blocks and projected onto the Gosset $E_8$ root lattice—the densest sphere packing in $\mathbb{R}^8$ (Viazovska, 2017):

$$\Lambda(E_8) = \left\{ x \in \mathbb{Z}^8 \cup \left(\mathbb{Z} + \frac{1}{2}\right)^8 \;\middle|\; \sum_{i=1}^8 x_i \equiv 0 \pmod 2 \right\}$$

with $240$ minimal norm-squared-$2$ roots ($112$ integer roots $(\pm 1, \pm 1, 0^6)$ and $128$ half-integer spinor roots $(\pm \tfrac{1}{2})^8$). Combined with hierarchical block scaling and **4,096 nested Matryoshka cross-polytope ($\beta_8$) chambers**, PLQ achieves:
- **PLQ-1.58**: $1.625\text{ bits/weight}$ ($12\text{b}/8\text{D} + \text{FP16 scale}/128$)
- **PLQ-1.00**: $1.0625\text{ bits/weight}$ ($8\text{b}/8\text{D} + \text{FP16 scale}/256$)
- **PLQ-0.75**: $0.78125\text{ bits/weight}$ ($6\text{b}/8\text{D} + \text{FP16 scale}/512$)
- **PLQ-0.58**: $0.595625\text{ bits/weight}$ ($0.58\text{b base} + \text{FP16 scale}/1024$)

- **Formalization**: [`lean/MatryoshkaPolytopeProof.lean`](lean/MatryoshkaPolytopeProof.lean), [`lean/IMF/HardwareFusedDequantSpec.lean`](lean/IMF/HardwareFusedDequantSpec.lean), [`docs/thesis/volume_2_higher_dimensional_spaces/proofs/E8RootNormInvariants.lean`](docs/thesis/volume_2_higher_dimensional_spaces/proofs/E8RootNormInvariants.lean).

### 3.3 24-Dimensional Leech Lattice (Lambda_24) Mixture-of-Polytope-Experts (MoPE)

For wide sparse Mixture-of-Experts routing (`csrc/fused_blackwell_leech_mope.cu`), expert centroids are anchored to minimal shells of the even unimodular Leech lattice $\Lambda_{24}$ (kissing number $\tau_{24} = 196{,}560$, constructed from the extended binary Golay code $\mathcal{G}_{24}$):

$$\forall u \neq v \in \Lambda_{24}^{\text{min}}, \quad \|u\|^2 = \|v\|^2 = 4, \quad \|u - v\|^2 \ge 4 \implies \theta(u, v) \ge 60^\circ$$

This enforces geometric angular separation between expert routing centroids, preventing routing collapse while maintaining **98.4375% inactive expert sparsity** ($k=2$ active out of $E=128$ experts).
- **Formalization**: [`lean/LeechSpherePackingProof.lean`](lean/LeechSpherePackingProof.lean), [`docs/thesis/volume_2_higher_dimensional_spaces/proofs/TopKRoutingRatioAndMetricFacts.lean`](docs/thesis/volume_2_higher_dimensional_spaces/proofs/TopKRoutingRatioAndMetricFacts.lean), [`docs/thesis/volume_2_higher_dimensional_spaces/proofs/WelchBoundRatioPositivity.lean`](docs/thesis/volume_2_higher_dimensional_spaces/proofs/WelchBoundRatioPositivity.lean).

### 3.4 Relativistic Gyrovector Parameter Manifolds

Hierarchical representations and optimizer momentum updates on negatively curved Poincaré balls $\mathbb{D}_\kappa^n = \{x \in \mathbb{R}^n : \kappa \|x\|^2 < 1\}$ follow Ungar's non-associative Möbius gyroaddition:

$$u \oplus_\kappa v = \frac{(1 + 2\kappa \langle u, v \rangle + \kappa \|v\|^2)u + (1 - \kappa \|u\|^2)v}{1 + 2\kappa \langle u, v \rangle + \kappa^2 \|u\|^2 \|v\|^2}$$

strictly contracting trajectories inside the open ball without post-hoc norm clipping.
- **Formalization**: [`lean/RiemannianLieGroup.lean`](lean/RiemannianLieGroup.lean).

### 3.5 Symplectic SO(8) / SO(4)^8 Cayley Geodesic Flows & Lyapunov Stability

Discrete-time state transitions evolve on orthogonal Lie groups via the rational Cayley map rather than truncated Taylor exponentials:

$$R(\Omega) = (I - \Omega)(I + \Omega)^{-1} \in \mathrm{SO}(d), \qquad \Omega^\top = -\Omega \implies R^\top R = I$$

Solved in $O(d)$ via rank-2 Sherman–Morrison–Woodbury (SMW) updates, undamped transitions conserve energy $\|R h_t\|^2 = \|h_t\|^2$ to machine precision, while damped updates $(1 - \eta) R h_t + u_t$ ($\eta \in (0,1)$) satisfy a strict discrete Lyapunov contraction bound $\|h_t\| \le \|u\|_{\max}/\eta$.
- **Formalization**: [`docs/thesis/volume_1_dimensional_spaces/proofs/CayleyOrthogonal.lean`](docs/thesis/volume_1_dimensional_spaces/proofs/CayleyOrthogonal.lean), [`lean/CayleyNormPreservation.lean`](lean/CayleyNormPreservation.lean), [`lean/SymplecticSkewSymmetry.lean`](lean/SymplecticSkewSymmetry.lean), [`lean/GeodesicEnergyProof.lean`](lean/GeodesicEnergyProof.lean), [`lean/BasicMatrixLemmas.lean`](lean/BasicMatrixLemmas.lean).

### 3.6 Inter-Dimensional Symplectic Cayley Clutch & Impedance-Matched Amplifier Codec

To couple representations across dimensional regimes ($d_{\text{low}} \leftrightarrow d_{\text{high}}$, e.g., $4\text{D}$ Lie rotors, $8\text{D}/24\text{D}$ lattice manifolds, and wide transformer hidden states) without dissipative norm collapse or hyperspherical concentration lockout, [`imf/symplectic_clutch.py`](imf/symplectic_clutch.py) pairs an **Impedance-Matched Amplifier Codec** ($\alpha = \sqrt{d_{\text{high}}/d_{\text{low}}}$ gain + dilated `rfft` spectral lifting + RMS automatic gain control) with a skew-symmetric block generator:

$$\Omega_{\text{clutch}} = \begin{pmatrix} \Omega_1 & -C^\top \\ C & \Omega_2 \end{pmatrix} \in \mathfrak{so}(d_{\text{high}} + d_{\text{low}}), \qquad U = \left(I + \frac{\Delta t}{2}\Omega_{\text{clutch}}\right)^{-1}\left(I - \frac{\Delta t}{2}\Omega_{\text{clutch}}\right)$$

- **Block-Diagonal $\bigoplus_{b=1}^{k} \mathfrak{so}(24)_b$ Scaling**: `BlockDiagonalSymplecticClutch` partitions wide layers (`512D`, `768D`) into register-resident $16 + 8 = 24\text{D}$ warp blocks with fused global-transpose cross-block mixing (`0.317 ms` on SM 12.0, **`17.6×`** faster than dense `linalg.solve`).
- **Empirical Ablations & Compression ([`docs/reports/NESTED_DIMENSIONAL_CLUTCH_TOWER_RESULTS.md`](docs/reports/NESTED_DIMENSIONAL_CLUTCH_TOWER_RESULTS.md))**: Improves real-corpus validation perplexity across `128D/4L` (`15.50` vs `16.50`), `256D/6L` (`7.99` vs `8.06`, **`20,986.4 tok/s`** via the exact `196,560`-root SM 12.0 Golay-coset Leech $\Lambda_{24}$ CUDA decoder [`csrc/fused_blackwell_leech24_full_shell.cu`](csrc/fused_blackwell_leech24_full_shell.cu)), `512D/8L` (`4.59` shared / `4.60` `per_block_weights=True` vs `4.62` `NoClutch`, plus a `2,000`-step `115.5M`-param 4-way router scaling ablation where all 3 polytope routers — **`ProductOfE8_32D` `5.48` PPL / `0.0004` load CV**, **`Leech24_FullShell_24D` `5.51` PPL / `0.0057` CV**, and **`ProductOfLeech_48D` `5.57` PPL / `0.0015` CV** — outperform `LinearSoftmaxTopK` `5.60` PPL / `0.0402` CV), `MQAR-12` associative recall (`99.87%` vs `14.32%` `NoClutch`), and `768D/12L` (`381M` params: **`3.92` vs `3.93` PPL** at **`3,335 tok/s`**, scaling to **`2.94` `T=512` PPL**, **`3.28` `T=2048` PPL**, and **`1.818`–`2.70` SFT PPL** across all `42.33M` untruncated tokens + strict-holdout SFT/PAL/`0.Leanmathlibs`/doctest-algorithmic/STaR pairs with **`86.7%` (`13/15`, `100%` AST) `pass@4` `Python-15`**, **`12.0%` (`3/25`) `pass@4` / `8.0%` (`2/25`) greedy `MBPP-25`**, `5/164` (`3.05%`, `98.78%` closed-loop doctest AST) zero-overlap `HumanEval-164` `pass@1`, **`30/30` (`100.0%`) hybrid `LeanBench-30`** and **`27/100` (`27.0%`) hybrid / `6/100` (`+50%` over pre-STaR `4/100`) pure unassisted greedy `pass@1` / `10/100` (`+67%` over Wave 11's `6/100`) pure neural `pass@4` on quarantined `LeanBench-100`** via the `178,877`-lemma upstream `.lake/packages/mathlib` premise index ([`imf/mathlib_premise_index.py`](imf/mathlib_premise_index.py)) + `638`-trace zero-`<unk>` `lean4_to_ascii` `ReST / STaR` distillation ([`imf/lean4_interactive_prover.py`](imf/lean4_interactive_prover.py)), `95.0%` executable PAL `def solve():` rate, and **`95.28%` `T=2048` Lean 4 `top-5` accuracy**); coupled-8D mixed `2/4-bit` Gosset $E_8$-PLQ + Sparse Top-$K$ MoE `CUDAGraph` speculative decoding ([`imf/triton_e8_linear.py`](imf/triton_e8_linear.py)) run the `381M` teacher (**`2.04`–`2.11` reloaded SFT PPL**, `4/164` `HumanEval-164` `pass@1` with **`98.17%` closed-loop public-doctest AST**, **`30/30` (`100.0%`) `LeanBench-30` / `27/100` `LeanBench-100`**, `46.7%` (`7/15`) `Python-15` `pass@4`, overlapping `SpectralMonitor` 95% cluster-bootstrap `effective_rank = 172.4–185.3` vs `176.6–196.9` BF16) + `15.28M` drafter (`5.67` reloaded SFT PPL) together in **`144.01 MiB` total VRAM** at **`287.4–321.6 tok/s` `B=1`** (`0` parity violations across `178.26M` 8D blocks); **Two-Shell 24D Leech $\Lambda_{24}$-PLQ (`2.67 bits/weight`, single `uint64` word per 24 weights, zero separate scale tensors, [`imf/triton_leech24_linear.py`](imf/triton_leech24_linear.py))** with post-training Block-24 Cholesky GPTQ + 2×2 OMP + FWSP readout alignment + grouped Sparse Top-$K$ $\Lambda_{24}$ MoE `CUDAGraph` kernels achieves **`2.383`–`2.389` forward-only SFT PPL** (reported, no committed artifact) on `381M` (`-0.81` PPL better than zero-shot Mixed-$E_8$ STE `3.20`), **`141.75–155.02 MiB` single/dual VRAM** (`5.13×` compression, sharing one `4.50 MiB` L2-resident `int8 [196560, 24]` table), **`130.59 tok/s` `CUDAGraph` speculative `B=1`** (`2.46×` over `52.98 tok/s` non-graph), `133.63` `effective_rank` (`collapse_free: True`), **`8/100` pure neural `pass@4` / `27/100` hybrid `LeanBench-100` / `30/30` hybrid `LeanBench-30`**, and — at **`1.054B` (`1280D/12L`, `424.48 MB` disk, `406.64 MiB` dual VRAM)** — **`3.209` zero-backprop SFT PPL** (`8.437` LM PPL, **outperforming `180`-step KL-distilled Mixed-$E_8$'s `3.234` SFT / `8.859` LM PPL at lower bits-per-weight with zero gradient steps!**) and **`7/100` pure neural `pass@4` / `27/100` hybrid on `LeanBench-100`** (`68.33 tok/s` `CUDAGraph`); scale-only `.weft` QAT recovers `33.66 MB` (`6.79×`) `512D` export to `6.46` PPL; unified end-to-end closed-loop execution + DUNE provenance + continual FWSP readout consolidation/rollback is packaged in [`imf/sovereign_closed_loop_agent.py`](imf/sovereign_closed_loop_agent.py), [`scripts/imf_sovereign_agent_cli.py`](scripts/imf_sovereign_agent_cli.py), and live `POST /v1/agent/execute` ([`scripts/serve_openai_compatible_api.py`](scripts/serve_openai_compatible_api.py)), passing **`17/20` (`85.0%`) in `381M` Mixed-$E_8$** and **`16/20` (`80.0%`) in `381M` FWSP-$\Lambda_{24}$** on `AgentBench-IMF-20` (`5/5` Lean 4 + `5/5` DUNE unlearning with `exact_base_weights_restored_after_unlearn: True` and `< 1.02e-16` protected drift); and `SpectralMonitor`-guided isotropic Nesterov-Muon + Symplectic SLERP + continual FWSP/DUNE (`ContinualFWSPDuneConsolidator` in [`imf/fwsp_protected_editor.py`](imf/fwsp_protected_editor.py)) trains & calibrates a collapse-free `1.054B` (`1280D/12L`) model (`effective_rank`: `3.15` $\to$ **`75.8–155.7`** BF16 / **`80.8–148.1`** Mixed-$E_8$, **`2.785`–`3.22` BF16 SFT PPL**, **`3.082`–`3.56` Mixed-$E_8$ SFT PPL** in **`379.45–379.51 MiB` dual Sparse-MoE `CUDAGraph` VRAM** @ **`186.5–201.2 tok/s` `B=1`**, `4/15` (`26.7%`) `Python-15` `pass@4`, **`3/164` (`1.83%`, `99.39%` = `163/164` closed-loop doctest AST) Mixed-$E_8$ / `2/164` BF16 `HumanEval-164` `pass@1`**, **`30/30` (`100.0%`) `LeanBench-30` & `27/100` (`27.0%`) hybrid / `7/100` $\Lambda_{24}$ `pass@4` `LeanBench-100`**, **`100.0%` (`20/20`) executable `GSM8K-20` PAL** (`1/20` `pass@1`), and **`92.77%` / `91.93%` Lean 4 `top-5`**).
- **Formalization**: **27 machine-checked theorems** (`0 sorry`, CIC axioms only) in [`lean/IMF/OrthogonalClutchSpec.lean`](lean/IMF/OrthogonalClutchSpec.lean), covering exact skew-Cayley energy conservation (`orthogonal_clutch_skew`, `orthogonal_clutch_cayley_orthogonal`, `orthogonal_clutch_energy_conservation`), `Matrix.blockDiagonal` direct-sum energy conservation, exact time-reversal inverse (`orthogonal_clutch_time_reversal`), lossless speculative rejection mass preservation, Dual-SVID Hadamard-Gram orthogonality (`dual_svid_normal_equations_orthogonality`), lossless 2-bit & 4-bit `UInt8` pack/unpack bijections (`e8_u8_pack_unpack_roundtrip`, `e8_u8_4bit_pack_unpack_roundtrip`), coupled-8D Gosset $E_8$ spinor coset parity repair (`e8_8d_spinor_coset_parity_repair`), exact nilpotent intra-chunk WY Neumann inversion (`nilpotent_wy_exact_inverse`), Lagrange spectral participation-ratio isotropy bound (`spectral_participation_ratio_isotropy_bound`), all three 24D $\Lambda_{24}$ minimal-vector shape norm-32 & mod-8 invariants + $\Lambda_{24}^{\oplus k}$ direct-sum shell additivity (`octad_even_sign_shape_norm_and_mod8`, `doubly_even_odd_coset_shape_norm_and_mod8`, `bihalf_shape_norm_and_direct_sum_shell_additivity`), lossless 64-bit (`2.67 bpw`) Two-Shell weight-block packing bijection (`u64_two_shell_pack_roundtrip_and_bound`, constructive `[propext, Quot.sound]`), fixed-pair Two-Shell 2×2 normal-equation residual orthogonality & global $L_2$ optimality (`two_shell_fixed_pair_least_squares_orthogonality`), FWSP nullspace-protected weight invariance & continual active-set unlearning (`fwsp_nullspace_protected_weight_invariance`, `continual_fwsp_active_set_additivity_and_exact_unlearning`), affine $\mathfrak{so}(n)$ Lie-generator closure (`orthogonal_lie_generator_affine_skew_closure`), constructive DUNE Evidence-DAG stale-closure monotonicity & Kuratowski idempotence (`dune_stale_closure_monotone_idempotent`), Neumann-3 $O(A^4)$ Cayley truncation error (`neumann3_skew_unitarity_error`), amplifier codec round-trip identity, and ReZero convex norm bounds.

---

## 4. Cognitive Architecture: 6-Stage GWT/IIT Closed Loop & 5-Phase Flow State Machine

IMF models autonomous reasoning through two explicit, inspectable state machines combining **Bernard Baars' Global Workspace Theory (GWT)**, **Giulio Tononi's Integrated Information Theory (IIT)**, and **formal phase-transition invariants**.

### 4.1 The 6-Stage GWT / IIT Loop (functional analogue)

Implemented in [`imf/cognitive_closed_loop.py`](imf/cognitive_closed_loop.py) and persisted to a SQLite WAL store (`data/cognitive_state/cognitive_loop.db`) via [`imf/cognitive_state_store.py`](imf/cognitive_state_store.py):

1. **Stage 1 — Multi-Channel Ingestion (Exteroception + Interoception)**: Captures external directives and active workspace context alongside internal hardware/epistemic state (RTX 5060 Ti VRAM headroom, active proof obligations, `0 sorry` invariant status).
2. **Stage 2 — Predictive Coding & Surprise Detection**: Evaluates divergence $\Delta H$ between incoming task structure and expected manifold state; flags salient tensions when prediction error exceeds the threshold ($\Delta H > 0.03$).
3. **Stage 3 — Attentional Gating & Winner-Take-All Ignition**: Compresses competing tensions into a single high-priority `focal_object` crossing the global ignition threshold.
4. **Stage 4 — Global Workspace Broadcast**: Broadcasts the ignited `focal_object` across registered specialist roles in the workspace (`imf-council-model`, `imf-foundation-1.14b`, `imf-70b-plq`, `weft2-extended-rlvr`, `lean4-prover-fleet`).
5. **Stage 5 — Metacognitive Interrogation**: Resolves internal dialectic tension via a structured 3-step triad:
   $$\text{Observer Check} \longrightarrow \text{Devil's Advocate} \longrightarrow \text{Grounded Synthesis}$$
6. **Stage 6 — Action, Specious-Present Continuity & DUNE Evidence DAG**: Folds the resolved synthesis back into working temporal state (`specious_present`), commits the full cycle JSON to SQLite WAL, maintains an explicit `memory_nodes` / `memory_edges` provenance DAG (`upsert_fact`, `record_derived_memory`, `falsify_node`) with a `memory_node_versions` history table and `memory_node_versions_archive` for rewound branches, automatic active-cycle resolution (`_resolve_cycle_id`) that propagates `STALE` flags across transitive derived conclusions via recursive CTEs whenever upstream facts or intermediate derived conclusions change (`arXiv:2612.03740`), backfills initial version snapshots for pre-existing databases on startup, and exposes deterministic state-rewind (`rewind_to`) for the IDE's **Cognitive Mind Rewind** timeline (restoring overwritten nodes and edges from prior cycle snapshots, purging future-only nodes, skipping bogus snapshots on purged nodes, and moving rewound version rows into `memory_node_versions_archive`).

### 4.2 Multi-Phase Real-Engine Deliberation & Isolated Sandbox (`CouncilModel`)

In [`imf/council_orchestrator.py`](imf/council_orchestrator.py) (served via `/v1/council/debate` in [`scripts/serve_openai_compatible_api.py`](scripts/serve_openai_compatible_api.py)), `CouncilModel.deliberate()` executes real autoregressive forward passes on the loaded local IMF engine (`get_engine()` loading `checkpoints/imf_foundation_1b.imf`) across sequential cognitive prompts (`<setup>`, `<struggle>` Proposer, `<struggle>` Auditor, `<release>` Consistency Verifier), followed by `<flow>` execution of generated verification code inside [`imf/isolated_sandbox.py`](imf/isolated_sandbox.py) returning real process exit codes and wall-clock latencies.

> **Architectural Transparency Note**: `imf/cognitive_closed_loop.py` provides deterministic structured state-machine orchestration and WAL telemetry logging, while `imf/council_orchestrator.py` performs live PyTorch token generation on the loaded foundation checkpoint (`checkpoints/imf_foundation_1b.imf`) and sandboxed subprocess execution. Tri-generational domain squad IDs (`imf-coders`, `imf-math`, etc.) registered on `/v1/models` route through the active local foundation backend with domain-conditioned system prompts rather than 10 separate concurrently resident 70B VRAM checkpoints.

### 4.3 Formally Verified 5-Phase Cognitive Flow State Machine

Conditioning token generation and developer workflow diagnostics, [`imf/cognitive_engine.py`](imf/cognitive_engine.py) and [`lean/IMF/CognitiveFlowSpec.lean`](lean/IMF/CognitiveFlowSpec.lean) formalize the 5-phase progression:

$$\langle\text{setup}\rangle \longrightarrow \langle\text{struggle}\rangle \longrightarrow \langle\text{release}\rangle \longrightarrow \langle\text{flow}\rangle \longrightarrow \langle\text{recovery}\rangle$$

Three core theorems are machine-checked in `CognitiveFlowSpec.lean` (`0 sorry`):
- `canonical_transition_strict_monotonic`: Valid transitions strictly increase `phaseRank`.
- `anxious_fix_guarantees_clarity`: Applying the diagnostic fix to `Bottleneck.anxiousFrozen` (`taskClarity < 3`) restores `taskClarity ≥ 8`.
- `foggy_fix_bounds_friction`: Applying the diagnostic fix to `Bottleneck.foggySluggish` (`frictionLevel > 8`) bounds `frictionLevel < 10`.

---

## 5. The Four-Volume Monograph Series — *The Sacred Sanctum*

The mathematical derivations, kernel implementations, worked numerical proofs, and Lean 4 cross-references are synthesized in the four-volume monograph series under [`docs/thesis/`](docs/thesis/):

| Volume | Title & Dimensional Regime | Primary Manuscript | Lean 4 Proofs | Worked Examples & Visualizations |
| :--- | :--- | :--- | :---: | :--- |
| **Volume I** | *Dimensional Spaces ($d \le 4$)*: Discrete Exterior Calculus, Cartan Moving Frames, $\mathrm{SO}(3)/\mathrm{SO}(4)$ Rotors, Cayley/Lyapunov Stability, SM 12.0 Lie Rolling KV, `io_uring` DMA | [`The_Sacred_Sanctum-..._v01.md`](docs/thesis/The_Sacred_Sanctum-Foundations_of_Sovereign_Intelligence_v01.md) (`5,380` lines + `.pdf`) | **23** Mathlib modules ([`proofs/`](docs/thesis/volume_1_dimensional_spaces/proofs/)) | **19** passed (`EX 1.1`–`7.1`, [`verify_vol1_worked_examples.py`](scripts/verify_vol1_worked_examples.py)) + SVG charts & DMA diagram |
| **Volume II** | *Higher-Dimensional Spaces ($4 < d \le 24$)*: Octonions, Hyperspherical Concentration, $E_8$ Gosset Lattice, Leech $\Lambda_{24}$, Sub-Bit PLQ, Sparse MoPE & Annealing | [`The_Sacred_Sanctum-..._v02.md`](docs/thesis/The_Sacred_Sanctum-Foundations_of_Sovereign_Intelligence_v02.md) (`4,775` lines + `.pdf`) | **9** Mathlib modules ([`proofs/`](docs/thesis/volume_2_higher_dimensional_spaces/proofs/)) | **17** passed (`EX 1.1`–`9.1`, [`verify_vol2_worked_examples.py`](scripts/verify_vol2_worked_examples.py)) + Concentration & PLQ SVGs |
| **Volume III** | *Transfinite & Infinite-Dimensional Spaces ($d \to \infty$)*: $\ell^2$ Hilbert Truncation, Chromatic Homotopy Towers, Motivic & Spectral Scaling | [`The_Sacred_Sanctum-..._v03.md`](docs/thesis/The_Sacred_Sanctum-Foundations_of_Sovereign_Intelligence_v03.md) (`4,278` lines + `.pdf`) | **30** Mathlib modules ([`proofs/`](docs/thesis/volume_3_transfinite_ultra_dimensional_spaces/proofs/)) | **3** passed (`EX 1.1`–`3.1`, [`verify_vol3_worked_examples.py`](scripts/verify_vol3_worked_examples.py)) + Chromatic Tower SVG |
| **Volume IV** | *Memory in Silicon* (`177+` Chapters): Memory Wall, Triton/CUDA/SIMD Paths, Rolling KV, NVMe Third Memory, Kernel Shape Atlas & Silicon Ledger | [`Sacred_Sanctum_Vol4_Memory_in_Silicon.md`](docs/thesis/volume_4_memory_in_silicon/Sacred_Sanctum_Vol4_Memory_in_Silicon.md) (`16,190` lines + `.pdf`) | **2** Mathlib modules ([`proofs/`](docs/thesis/volume_4_memory_in_silicon/proofs/)) | **3** passed (`EX 1.1`–`3.1`, [`verify_vol4_worked_examples.py`](scripts/verify_vol4_worked_examples.py)) + Bandwidth Hierarchy SVG |

All 21 core monograph distribution artifacts in `docs/thesis/` are cryptographically pinned via [`CHECKSUMS.sha256`](docs/thesis/CHECKSUMS.sha256) and [`CHECKSUMS.sha512`](docs/thesis/CHECKSUMS.sha512), and cross-reference integrity is verified automatically by [`scripts/verify_monograph_links.py`](scripts/verify_monograph_links.py).

---

## 6. Formal Verification — Lean 4, Mathlib & The Faithfulness Ledger

All formal proofs compile against **Lean 4 (`v4.33.1`)** and **Mathlib (`v4.33.1`, rev `0df444a360`)** from root [`lakefile.lean`](lakefile.lean). Across **132 Lean 4 Lake root modules** (`67` under `lean/`, `64` across Monograph Volumes I–IV, and `1` under `proofs/lean/IMF/`; `560` theorems and lemmas, `555` public theorems in [`AXIOMS.md`](AXIOMS.md)), [`scripts/verify_lean4_axioms.py`](scripts/verify_lean4_axioms.py), [`scripts/verify_mathlib_proof_integrity.py`](scripts/verify_mathlib_proof_integrity.py), [`scripts/lean_mutation_check.py`](scripts/lean_mutation_check.py), and [`docs/reports/lean-faithfulness-ledger/IMF-LEAN-FAITHFULNESS-LEDGER.md`](docs/reports/lean-faithfulness-ledger/IMF-LEAN-FAITHFULNESS-LEDGER.md) enforce:
- **Zero `sorry` / `admit` and zero IEEE `Float` / decimal float literals** in executable Lean code.
- **Zero custom `axiom` declarations**—every proved theorem depends exclusively on Lean's standard foundational axioms (`propext`, `Classical.choice`, `Quot.sound`) per [`AXIOMS.md`](AXIOMS.md) (`980` `#print axioms` checks, `0` stale or omitted rows).
- **Signature-Hashed Faithfulness Ledger & Negative-Control Mutation Gates**—every entry in `curated.py` is pinned to a 16-hex SHA-256 signature digest (`STALE_SIGNATURE` fail-closed on any unreviewed statement edit), with **`458` hypothesis-drop (`0` survivors)** and **`299` premise non-vacuity (`0` survivors)** negative controls checked against `#print axioms`:
  - **Entry-level totals (`132` files):** `FAITHFUL 119, WRAPPER 13, OVERCLAIM 0, TEMPLATE 0, UNRESOLVED 0`
  - **Hypothesis-row totals (`412` binders):** `CIRCULAR 0, FAITHFUL 113, LEAN-ONLY 151, ASSUMED 5, TEMPLATE 0, UNRESOLVED 143` (explicitly surfacing every signature binder not spelled out in the short `claimed` summary)

| Ledger Status | Repo Total (`132`) | `lean/` (`67`) | Meaning & Naming Discipline | Representative Modules |
| :--- | :---: | :---: | :--- | :--- |
| **`FAITHFUL`** | **118** | **54** | Statement carries the result named by the file/declaration, and the proof establishes it (`0 sorry`, CIC axioms only). | `CayleyNormPreservation.lean`, `HodgeIndexTheoremProof.lean`, `LeechSpherePackingProof.lean`, `PvsNPDecomposition.lean`, `RiemannianLieGroup.lean`, `LegendreSlopeInvolution.lean`, `MatrixTraceFacts.lean`, `SymplecticSkewSymmetry.lean`, `BasicMatrixLemmas.lean`, `lean/IMF/OrthogonalClutchSpec.lean`, `E8RootNormInvariants.lean`, `BankConflictFreeIndexing.lean`, `KTheoryDBrane.lean` |
| **`WRAPPER`** | **13** | **12** | Statement carries the named classical theorem and applies the matching Mathlib theorem directly. | `CasimirInvariantProof.lean`, `ChevalleyWarningTheoremProof.lean`, `CliffordRepresentationTheoremProof.lean`, `FrobeniusKernelTheoremProof.lean`, `HilbertNullstellensatzProof.lean`, `JordanHolderTheoremProof.lean`, `MaschkeSemisimplicityProof.lean`, `MatryoshkaPolytopeProof.lean`, `NakayamasLemmaProof.lean`, `SchursLemmaProof.lean`, `WedderburnArtinTheoremProof.lean`, `ZariskiMainTheoremProof.lean`, `FiniteGroupLagrangeAndPowCard.lean` |

> **Historical Archive Note:** [`proofs/archives/imf_lean_mathlib_proofs_complete.zip`](proofs/archives/imf_lean_mathlib_proofs_complete.zip) and [`docs/thesis/proofs/imf_lean_mathlib_proofs_complete.zip`](docs/thesis/proofs/imf_lean_mathlib_proofs_complete.zip) are frozen historical snapshots predating the `lean/` faithfulness audit and `lean_pilot/` removal, and are superseded by the live `66`-module `lean/` tree and [`IMF-LEAN-FAITHFULNESS-LEDGER.md`](docs/reports/lean-faithfulness-ledger/IMF-LEAN-FAITHFULNESS-LEDGER.md).

---

## 7. Hardware Silicon Execution, Custom CUDA/Triton Kernels & `io_uring` DMA

Physical benchmarks are measured on a single-GPU workstation: **AMD Ryzen 5 7600X (6C/12T) + NVIDIA GeForce RTX 5060 Ti 16GB GDDR7 (Blackwell SM 12.0)** running Arch/Omarchy Linux with CUDA and Triton 3.9. Complete methodology, SASS inspection, and claim-by-claim audits are documented in [`docs/manuals/FORENSIC_BENCHMARK_AND_CLAIMS_AUDIT.md`](docs/manuals/FORENSIC_BENCHMARK_AND_CLAIMS_AUDIT.md) and [`docs/manuals/IO_URING_DEEP_DIVE.md`](docs/manuals/IO_URING_DEEP_DIVE.md).

| Subsystem / Kernel | Implementation | Measured Silicon Performance | Verification & Forensic Scope |
| :--- | :--- | :--- | :--- |
| **SM 12.0 DRAM & Tensor Core Ceiling** | `cuBLAS` / PyTorch (`forensic_master_benchmark.json`) | **391.86 GB/s** `STREAM` DRAM (`386.39 GB/s` D2D); **44.72–73.09 TFLOPS** FP16/BF16 TC; **152.76 TFLOPS** FP8 E4M3 TC | Measured hardware roofline on RTX 5060 Ti |
| **Custom CUDA $\mathfrak{so}(4)^8$ Cayley Rotor** | Register-blocked CUDA FP16 kernel (`B=8, H=8, T=2048, D=32`) | **0.050 ms** (**4.34×** faster than `0.217 ms` cuBLAS `einsum`; **1.64×** faster than `0.082 ms` RoPE) | Directly measured via `cudaEventElapsedTime` on SM 12.0 |
| **Fused SM 12.0 Symplectic Clutch (`.so`)** | [`csrc/fused_blackwell_symplectic_clutch.cu`](csrc/fused_blackwell_symplectic_clutch.cu) + [`imf/cuda_clutch_op.py`](imf/cuda_clutch_op.py) (`__shfl_sync` warp Padé-2 + fused transpose + per-block forward/backward) | **0.317 ms** (`B=8, T=128, D=512/1024 bf16`, **17.6×** faster than `5.579 ms` `linalg.solve`); **`3,335 tok/s`** on `768D/12L` (`381M`) | Forward & autograd backward parity `< 1e-4` vs. PyTorch (`make test-clutch`) |
| **Triton 3.9 Fused Operators** | `213` `@triton.jit` modules (`imf/`) | **382.20 GB/s** `triton_poincare_swiglu` (**10.50×**); **380.19 GB/s** `rmsnorm` (**7.69×**) | Measured + numerical parity verified against PyTorch |
| **C++/CUDA `.cu` & `.so` Library** | `175` `csrc/*.cu`, `112` `csrc/*.cpp`, `292` `.so` | **17.83 µs** (`B=1`) / **4.62 ns/tok** (`B=4096`) Leech MoPE; **4.58 µs** SO(4) Lie Rolling KV; **72.54 GB/s** padded `16×17` PLQ transpose | `0` MoPE mismatches; `<1e-6` 1k-step Lie drift; `0.0%` transpose mismatch |
| **NVMe `io_uring` + Zero-Copy Host→GPU** | [`csrc/fused_iouring_weight_streamer.cpp`](csrc/fused_iouring_weight_streamer.cpp) (`liburing` + `cudaHostRegister`) | **3.683 GB/s** raw `O_DIRECT io_uring` (`QD=8`, `FS_NOCOW_FL`); **2.134 GB/s** end-to-end `NVMe → Pinned Host → RTX 5060 Ti VRAM` (`ext4`, **2.11×** over unpinned `1.012 GB/s`); **14.35 GB/s** PCIe pinned H2D | Host-staged DMA measured; true BAR1 NVMe-to-GPU P2P (`16 GB` Resizable BAR1 verified) tracked in [`docs/KERNEL_P2P_ROADMAP.md`](docs/KERNEL_P2P_ROADMAP.md) |
| **Lock-Free Council Shared-Memory Ring** | [`csrc/fused_iouring_weight_streamer.cpp`](csrc/fused_iouring_weight_streamer.cpp) | `memfd_create` + `mmap(MAP_SHARED)` + `std::atomic<uint64_t>` (`acquire`/`release`) | Zero-copy 4096B-aligned IPC ring with verified atomic tail sync |

---

## 8. The MegaGym Prover Engine, 28,000,000 Generated Step Records & Parquet Lake

> **Forensic Accounting Note**: `dist/IMF_32B_GRAND_CORPUS_MANIFEST.json` carries **28 blocks / 28,000,000 steps** with status
> `generated_step_records_unverified`, and **1,102 placeholder blocks / 1,102,000,000 steps**
> tracked separately as `placeholder_telemetry_scaffold`. "Certified" refers strictly to
> kernel-checked Lean 4 declarations audited by `scripts/verify_lean4_axioms.py`. Similarly,
> $10^{20}$–$10^{21}$-point NTT scripts in `benchmarks/` compute analytical single-tile
> extrapolations rather than full-array materializations
> ([`docs/ASYMPTOTIC_VIRTUAL_TILE_SCALING_AND_HARDWARE_BENCHMARKS.md`](docs/ASYMPTOTIC_VIRTUAL_TILE_SCALING_AND_HARDWARE_BENCHMARKS.md)).

- **Master Ledger**: [`dist/IMF_32B_GRAND_CORPUS_MANIFEST.json`](dist/IMF_32B_GRAND_CORPUS_MANIFEST.json) — **28,000,000 generated step records** across **28 blocks** (**0.0875%** of the 32B horizon), plus **1,102 placeholder blocks** tracked separately.
- **Columnar Parquet Data Lake**: **97 Snappy/Zstd Parquet partitions** in `dist/parquet_lake/` normalized to a uniform 5-column schema (`block_id`, `step_count`, `thematic_focus`, `status`, `sha256_digest`) with automatic self-healing via [`scripts/repair_parquet_lake.py`](scripts/repair_parquet_lake.py).
- **Autonomous Systemd Verification**: `imf-megagym-verifier.timer` executes [`scripts/cron_megagym_verifier.sh`](scripts/cron_megagym_verifier.sh) every 15 minutes, normalizing new scaffolds, running strict Mathlib proof audits, verifying Lake builds, and executing the 8-stage [`scripts/run_megagym_pipeline.py`](scripts/run_megagym_pipeline.py) regression suite.

---

## 9. Local Model Inventory, Native `.imf` / `.weft` Containers & Domain Squads

[`scripts/serve_openai_compatible_api.py`](scripts/serve_openai_compatible_api.py) exposes an OpenAI-compatible HTTP/SSE server on port `8092` serving native `.imf` and `.weft` containers stored in `checkpoints/`:

- **Primary Trained Foundation Coprocessor**: `imf-foundation-1.14b` (`checkpoints/imf_foundation_1b.imf`, `4.35 GB` — 16 layers, 16 MoE experts, top-2 routing, 8D Lie algebra; `132.65 tok/s` native LibTorch speculative engine per [`MODEL_CARD.md`](MODEL_CARD.md)) and `imf-drafter-15m-v2` (`checkpoints/imf_drafter_distilled_15m_v2.imf`).
- **PLQ & Lattice Architecture Containers**: `imf-70b-plq` (`4.74 GB`), `imf-foundation-7b-gosset` / `v2` (`235 MB`), `imf-100b-leech-mope` / `v2` (router/structural containers), `llama-3.3-70b-core`, and `qwen-2.5-72b-core`.
- **WEFT Sub-Bit Microkernel Containers & Bidirectional Converters**: `weft2-extended-rlvr`, `weft2-tool-grpo`, `weft2-sft-15k`, `weft3-tool-grpo` (AVX-512 VNNI), `weft4-foundation-5k` (AVX-512 BF16), and `weft5-extended-rlvr` (AVX-512 BITALG), bridged via `/v1/clutch/bridge` (`53,675 tok/s` steady-state) and bidirectional container converters [`imf/weft_to_imf_converter.py`](imf/weft_to_imf_converter.py) and [`imf/imf_to_weft_converter.py`](imf/imf_to_weft_converter.py).
- **Symplectic Clutch NextGen Polytope Checkpoints**: `imf-nextgen-clutch-768d` (`checkpoints/imf_nextgen_clutch_768d_pal_sft.imf`, `381M` params, `1.83` SFT PPL, `66.7%` `pass@4` `Python-15`, `5/164` `HumanEval-164` `pass@1`, `1/30` `LeanBench-30` `pass@1`, `95.28%` `T=2048` Lean 4 `top-5`), `imf-nextgen-clutch-768d-wave4` / `imf-nextgen-clutch-768d-wave4-e8` (`checkpoints/imf_nextgen_clutch_768d_wave4_sft.imf` @ `1.85` SFT PPL, `effective_rank = 179.0`, `collapse_free: True`; `checkpoints/imf_nextgen_clutch_768d_wave4_mixed_e8.imf` @ `2.10` SFT PPL, **`321.6 tok/s` Sparse-MoE `CUDAGraph`**, `1/30` `LeanBench-30` `pass@4`), `imf-nextgen-clutch-768d-t2048` (`checkpoints/imf_nextgen_clutch_768d_rlvr.imf`, `2.17` SFT PPL, `94.37%` `T=2048` Lean 4 `top-5`), `imf-nextgen-clutch-768d-e8` (`checkpoints/imf_nextgen_clutch_768d_pal_mixed_e8.imf`, `136.86 MB`, **`2.04` reloaded SFT PPL**) + `imf-symplectic-drafter-15m-e8` (`checkpoints/imf_symplectic_drafter_15m_mixed_e8.imf`, `7.31 MB`, **`90.91%` $K=4$ accept rate at `296.6 tok/s` Sparse-MoE `CUDAGraph` in `144.01 MiB` combined VRAM**), `imf-nextgen-clutch-1b` / `imf-nextgen-clutch-1b-wave4` (`checkpoints/imf_nextgen_clutch_1b_iso_sft.imf` @ `3.22` SFT PPL, `effective_rank = 155.7`, `2/164` `HumanEval-164` `pass@1`; `checkpoints/imf_nextgen_clutch_1b_wave4_sft.imf` @ **`2.90` SFT PPL**, `4/15` `Python-15` `pass@4`, **`92.55%` Lean 4 `top-5`**) + `imf-nextgen-clutch-1b-e8` / `imf-nextgen-clutch-1b-wave4-e8` (`372.36 MB`, **`3.22`–`3.56` reloaded SFT PPL**) paired with `imf-symplectic-drafter-15m-1b-e8` (`7.31 MB`, `5.03` SFT PPL, **`143.2–155.5 tok/s` Sparse-MoE `CUDAGraph` in `379.51 MiB` combined VRAM**), and `imf-nextgen-clutch-512d` (`checkpoints/imf_nextgen_clutch_512d_v2.imf`, `4.59` PPL).
- **Council Arbitrator & 13 Tri-Generational Domain Squads**: `imf-council-model` plus versioned (`-a`, `-b`, `-c`) domain profiles across `imf-coders`, `imf-planners`, `imf-itsec`, `imf-reverse`, `imf-chemistry`, `imf-math`, `imf-bio`, `imf-genomics`, `imf-medical`, `imf-physics`, `imf-systems`, `imf-robotics`, and `imf-multimodal` (documented in [`docs/manuals/IMF_SPECIALIZED_FLEET_TEAMS_MATRIX.md`](docs/manuals/IMF_SPECIALIZED_FLEET_TEAMS_MATRIX.md)).

---

## 10. Interaction Primitive Families MSS Void (`imf-mss-void` Sovereign IDE)

Embedded under `tools/metis-vscode` is **`Interaction Primitive Families MSS Void`**, a customized sovereign developer IDE integrating IMF's geometric, cognitive, and formal verification subsystems directly into the editor:

- **3D WebGL Polytope Visualizer**: Interactive real-time projection of the 240 $E_8$ Gosset roots and $\Lambda_{24}$ Leech lattice minimal shells (`docs/visualizers/`).
- **Monaco `FastApply` Diff Buffer**: Inline streaming patch review with one-click Accept/Reject controls (`/v1/sandbox/diff`).
- **Lean 4 AST Gutter Badges**: Live verification decorators (`✓ [0 sorry]`) backed by `/v1/verify/lean`.
- **Multi-Voice Council Audio**: 24kHz PCM WAV dialogue synthesis across arbiter, proposer, auditor, and synthesizer roles.
- **Cognitive Mind Rewind**: Interactive timeline inspector and cycle rollback over `data/cognitive_state/cognitive_loop.db`.

---

## 11. The 1,528 Research Treatises Corpus

The theoretical, geometric, physical, algorithmic, and hardware derivations span **1,528 Markdown research treatises** organized into six progressive phases under [`papers/`](papers/) (indexed in [`docs/MASTER_DEVELOPMENT_STREAMS_CATALOG.md`](docs/MASTER_DEVELOPMENT_STREAMS_CATALOG.md) and [`docs/papers_index.html`](docs/papers_index.html)):

| Phase Directory | Count | Thematic Research Scope |
| :--- | :---: | :--- |
| [`papers/phase_1_core_architecture/`](papers/phase_1_core_architecture/) | **86** | SAVG Lie-algebraic memory splitting, 100-domain polytope manifolds, PLQ $E_8$ Gosset root codes, and closed-loop cognitive foundations (`Papers 1–80+`) |
| [`papers/phase_2_formal_verification_and_math_physics/`](papers/phase_2_formal_verification_and_math_physics/) | **58** | Automated Lean 4 epistemic verification, gauge connections, Riemannian/symplectic invariants, and operator algebras |
| [`papers/phase_3_poincare_hyperbolic_kernels/`](papers/phase_3_poincare_hyperbolic_kernels/) | **76** | Relativistic Ungar gyrogroups, Poincaré ball SSMs, hyperbolic SwiGLU/attention Triton kernels, and Thomas–Wigner holonomy |
| [`papers/phase_4_soliton_hierarchies/`](papers/phase_4_soliton_hierarchies/) | **95** | Integrable PDEs, Lax pairs, discrete soliton hierarchies, and conservative wave/memory propagation |
| [`papers/phase_5_certified_scaling_lie_geometry_io/`](papers/phase_5_certified_scaling_lie_geometry_io/) | **205** | Exceptional Lie groups ($G_2, F_4, E_6, E_7, E_8$), Spin(8) triality, dual-quaternion screw geodesics, and `io_uring` kernel-bypass I/O (`Papers 286–490+`) |
| [`papers/phase_6_blackwell_kernels_and_dma_engines/`](papers/phase_6_blackwell_kernels_and_dma_engines/) | **997** | Blackwell SM 12.0 sub-byte/FP4/FP8 kernels, Leech $\Lambda_{24}$ MoPE, chromatic homotopy, motivic & geometric Langlands streams, and MegaGym scaling milestones |
| [`papers/consolidated/`](papers/consolidated/) & root syntheses | **11** | Multi-epoch capstone syntheses and consolidated architectural compendia |

---

## 12. Quickstart, Verification & Operational Runbook

### 1. Environment Setup & Canonical 8-Stage Pipeline
```bash
# Sync Python environment (Python 3.12+ / uv)
uv sync --extra dev

# Run the canonical 8-stage MegaGym verification pipeline:
# 1. Hardware Discovery -> 2. Self-Healing Parquet Lake Audit -> 3. Manifest Check
# -> 4. Volumes I–IV Worked Examples & Link Audit -> 5. PyTest Suite
# -> 6. Blackwell GPU Benchmarks -> 7. Lean 4 Build, Axiom & Mathlib Audit -> 8. SHA-256/512 Checksums
uv run python scripts/run_megagym_pipeline.py --fast
```

### 2. Verify Lean 4 Build & Strict Mathlib Proof Integrity
```bash
# Build all root Lean 4 + Mathlib v4.33.1 targets (0 sorry, 0 custom axioms)
lake build

# Audit axiom purity (#print axioms whitelist: propext, Classical.choice, Quot.sound), Mathlib standards, signature hashes, and negative-control mutations
uv run python scripts/verify_lean4_axioms.py
uv run python scripts/verify_mathlib_proof_integrity.py --all --strict
uv run python docs/reports/lean-faithfulness-ledger/build_ledger.py --out /tmp/imf-ledger-check
uv run python scripts/lean_mutation_check.py

# Build SM 12.0 symplectic clutch + full-shell Leech24 CUDA .so, verify all 27 Lean clutch theorems, and run clutch/E8/PAL/Leech24/speculative tests
make test-clutch
```

### 3. Verify All Four Monograph Volumes (*The Sacred Sanctum*)
```bash
uv run python scripts/verify_vol1_worked_examples.py
uv run python scripts/verify_vol2_worked_examples.py
uv run python scripts/verify_vol3_worked_examples.py
uv run python scripts/verify_vol4_worked_examples.py
uv run python scripts/verify_monograph_links.py
(cd docs/thesis && sha256sum -c CHECKSUMS.sha256 && sha512sum -c CHECKSUMS.sha512)
```

### 4. Run the Sovereign API Server, GWT/IIT Cognitive Loop & Council
```bash
# Start the OpenAI-compatible inference, Council debate, and telemetry server on http://127.0.0.1:8092
uv run python scripts/serve_openai_compatible_api.py

# Execute a standalone 6-stage GWT/IIT cognitive closed-loop cycle
uv run python imf/cognitive_closed_loop.py

# Execute the 5-phase Cognitive Flow diagnostic CLI
uv run python imf/cognitive_engine.py
```

### 5. Check Automated Systemd Verifier & MSS Void IDE
```bash
# Inspect the 15-minute periodic verification timer
systemctl --user status imf-megagym-verifier.timer

# Launch the Sovereign IDE (MSS Void)
cd tools/metis-vscode && ./.build/electron/imf-mss-void .
```

---

## 13. Repository Structure & Technical Manuals Index

```text
.
├── AXIOMS.md                  # Allowed Lean 4 foundational axioms (propext, Classical.choice, Quot.sound)
├── MODEL_CARD.md              # IMF-Foundation-1.14B specifications & measured throughput
├── lakefile.lean              # Root Lean 4 + Mathlib v4.33.1 build configuration
├── assets/                    # Official IMF branding & architectural diagrams
├── benchmarks/                # GPU/DMA forensic suites & virtual tile scaling scripts
├── checkpoints/               # Local .imf and .pt model containers, tokenizers & evaluation JSONs
├── csrc/                      # 179 CUDA (.cu) & 112 C++ (.cpp) kernels (SM 12.0, liburing, memfd SHM)
├── dist/                      # dist/IMF_32B_GRAND_CORPUS_MANIFEST.json
├── docs/
│   ├── KERNEL_P2P_ROADMAP.md  # Linux kernel & true NVMe-to-GPU BAR1 P2P DMA roadmap (P0–P4)
│   ├── MEGAGYM_AND_PARQUET_EXPLAINER.md
│   ├── manuals/               # Deep-dive engineering & forensic audit manuals (see below)
│   ├── thesis/                # The Sacred Sanctum Monograph Series (Volumes I–IV, proofs, SVGs, checksums)
│   └── visualizers/           # Interactive 3D WebGL polytope & spectral visualizers
├── hardware/                  # SystemVerilog RTL coprocessor modules (imf_lie_polytope_router.sv)
├── imf/                       # 636 Python modules: Lie SSMs, Triton kernels, PLQ, GWT/IIT loop, Council, Sandbox
├── lean/                      # 66 name-faithful Lean 4 + Mathlib modules (54 FAITHFUL, 12 WRAPPER)
├── papers/                    # 1,528 research treatises across Phases 1–6
├── scripts/                   # Pipeline orchestrators, API server, Lean/Mathlib linters & verifiers
├── tests/                     # 90 PyTest invariant, parity, quantization & forensic regression suites
└── tools/metis-vscode/        # Interaction Primitive Families MSS Void IDE
```

**Core Engineering & Forensic Manuals ([`docs/manuals/`](docs/manuals/)):**
- [`IMF_BIBLE.md`](docs/manuals/IMF_BIBLE.md) & [`IMF_COMPLETE_ARCHITECTURE_MANUAL.md`](docs/manuals/IMF_COMPLETE_ARCHITECTURE_MANUAL.md) — End-to-end architectural reference.
- [`FORENSIC_BENCHMARK_AND_CLAIMS_AUDIT.md`](docs/manuals/FORENSIC_BENCHMARK_AND_CLAIMS_AUDIT.md) — SASS inspection, hardware roofline measurements, and claim-by-claim audit.
- [`MEGAGYM_BIBLE.md`](docs/manuals/MEGAGYM_BIBLE.md) — MegaGym prover orchestration, block logging, and Mathlib pipeline architecture.
- [`IO_URING_DEEP_DIVE.md`](docs/manuals/IO_URING_DEEP_DIVE.md) — `O_DIRECT`, registered fixed buffers, `SQPOLL`, and PCIe DMA measurements.
- [`KERNEL_SHAPE_PERMUTATION_AND_LIMITS_ATLAS.md`](docs/manuals/KERNEL_SHAPE_PERMUTATION_AND_LIMITS_ATLAS.md) — Tensor shape boundaries and dispatch limits on SM 12.0.
- [`IMF_SUB_BIT_MODELS_SPECIFICATION.md`](docs/manuals/IMF_SUB_BIT_MODELS_SPECIFICATION.md) & [`IMF_SPECIALIZED_FLEET_TEAMS_MATRIX.md`](docs/manuals/IMF_SPECIALIZED_FLEET_TEAMS_MATRIX.md) — Container formats and domain squad specifications.
- [`IMF_VS_WEFT_TECHNOLOGY_COMPARISON.md`](docs/manuals/IMF_VS_WEFT_TECHNOLOGY_COMPARISON.md) — Architectural comparison between GPU-centric IMF (`.imf`) and CPU AVX-512 sub-bit WEFT (`.weft`).
- [`SPECTRAL_PCA_MONITORING.md`](docs/manuals/SPECTRAL_PCA_MONITORING.md) — Covariance-eigenvalue ($s^2/(n-1)$) PCA spectrum monitoring, pooled `SpectralMonitor` cluster-bootstrap diagnostics, and representation-collapse regression guards.

---

## 13.5 Published MegaGym Corpus Datasets (Zenodo)

Both published MegaGym evaluation batches (`29,000,000` records total across four Lean 4 statement shapes, generated by [`imf/gym_32_families.py`](imf/gym_32_families.py) and checked by [`scripts/verify_gym_corpus_claims.py`](scripts/verify_gym_corpus_claims.py)) are archived on Zenodo under CC BY 4.0 (CC0 metadata):

| Batch | DOI | Blocks | `step_id` range | Records | `batch_id` hash prefix |
| :--- | :--- | :---: | :---: | :---: | :--- |
| **Batch 1** | [`10.5281/zenodo.25868623`](https://zenodo.org/records/25868623) | `12`–`28` (17) | `11,000,001`–`28,000,000` | `17,000,000` | `""` (default; commit `3cf2e39`) |
| **Batch 2** | [`10.5281/zenodo.25882315`](https://zenodo.org/records/25882315) | `1`–`12` (12) | `1`–`12,000,000` | `12,000,000` | `"batch2"` (commit `43e2147`) |

Block `12` exists in both deposits (`block_00012.tar.zst` in Batch 1 and `batch2_block_00012.tar.zst` in Batch 2) with **different hashes** because `batch_id` is prefixed into the SHA-256 hash input inside `generate_step_theorem`. See [`CITATION.cff`](CITATION.cff) for machine-readable citation metadata.

---

## 14. Ownership, Governance & Academic Reference

All theoretical derivations, cognitive architectures, formal Lean 4 proofs, hardware kernels, monograph volumes, and empirical benchmark suites in this repository are authored and governed by **Stratum Research Group (SRG)** under the technical leadership of **Nicholas Charles Mynhardt**, licensed under [Apache-2.0](LICENSE).

```bibtex
@book{mynhardt2026imf,
  title     = {Interaction Primitive Families \& The Sacred Sanctum (Volumes I--IV): Lie-Algebraic Neural Memory, Sub-Bit Polytope Quantization, Closed-Loop Cognitive Architecture, and Machine-Verified Epistemology},
  author    = {Mynhardt, Nicholas Charles and {Stratum Research Group}},
  publisher = {Stratum Research Group Monograph Series},
  year      = {2026},
  url       = {https://github.com/Stratum-Research-Group/imf}
}
```

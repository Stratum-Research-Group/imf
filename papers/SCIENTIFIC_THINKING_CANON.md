# IMF Scientific Thinking Canon: Epistemic Trajectory Specification

**Governing Standard:** IMF Theoretical Manuscript Series  
**Target Architecture:** Interaction Model Foundations (IMF), LittleBit-2 Sub-Bit Inferences, Blackwell SM120  
**Effective Date:** November 2026  

---

## 1. Core Mandate

Every theoretical manuscript in the IMF papers series (including standalone monographs, treatises, and stream syntheses) must explicitly articulate the **complete, step-by-step scientific thinking** behind the work. 

A manuscript cannot simply declare a definition, algorithm, or formal proof in isolation. It must document the full intellectual and deductive path:
$$\text{Empirical Paradox} \longrightarrow \text{Heuristic Hypotheses} \longrightarrow \text{Mathematical Deduction} \longrightarrow \text{Bottleneck Diagnosis} \longrightarrow \text{Verified Invariant}$$

---

## 2. The Five Mandatory Scientific Stages

Every manuscript must structure its theoretical exposition through five distinct epistemological phases:

```
┌────────────────────────────────────────────────────────────────────────┐
│ Stage 1: Empirical Paradox or Foundational Physical Question           │
│ • Observed breakdown of standard paradigms (e.g., Reversal Curse,      │
│   eigenvalue explosion, memory bus saturation, context drift).         │
│ • Exact quantitative discrepancy between theory and observation.      │
└───────────────────────────────────┬────────────────────────────────────┘
                                    │
                                    ▼
┌────────────────────────────────────────────────────────────────────────┐
│ Stage 2: Intermediate Heuristic Hypotheses                             │
│ • Intuitive physical models, geometric symmetries, and conjectures.    │
│ • Competing hypotheses and dialectic tradeoffs (pros vs. cons).        │
└───────────────────────────────────┬────────────────────────────────────┘
                                    │
                                    ▼
┌────────────────────────────────────────────────────────────────────────┐
│ Stage 3: Rigorous Mathematical Deduction                               │
│ • Formal derivation from foundational first principles.                │
│ • Lie-algebraic decomposition, continuous manifold parameterization,   │
│   or homological algebra sequences.                                    │
└───────────────────────────────────┬────────────────────────────────────┘
                                    │
                                    ▼
┌────────────────────────────────────────────────────────────────────────┐
│ Stage 4: Critical Bottleneck & Physical Friction Diagnosis            │
│ • Concrete hardware/mathematical limits (e.g., warp divergence,        │
│   denominator singularities, non-holonomic drift, thermal noise).      │
│ • Why naive mathematical abstractions fail on real silicon.            │
└───────────────────────────────────┬────────────────────────────────────┘
                                    │
                                    ▼
┌────────────────────────────────────────────────────────────────────────┐
│ Stage 5: Verified Physical Invariant & Formal Kernel Grounding         │
│ • The indestructible conservation law or invariant proven in Lean 4.  │
│ • Real silicon validation (zero sorry, Blackwell SM120 kernel bounds). │
└────────────────────────────────────────────────────────────────────────┘
```

---

### Detailed Phase Specifications

### Stage 1: The Initial Empirical Paradox or Physical Question
- **What to document:** The specific real-world failure mode, empirical contradiction, or unresolved question that triggered the research.
- **Examples in IMF:**
  - *The Reversal Curse:* Standard matrix outer products $M_t = \sum \mathbf{v}_\tau \mathbf{k}_\tau^\top$ lack directional discrimination, causing language models trained on $A \to B$ to fail when queried in reverse $B \to ?$.
  - *The 70B Memory Barrier:* Storing dense FP16 weights requires 140GB+ of VRAM, exceeding consumer and workstation hardware ceilings (16GB GDDR7).
  - *Spectral Drift:* Extended recurrent context accumulation causes non-orthogonal state matrices to suffer eigenvalue explosion or numerical collapse.

### Stage 2: Intermediate Heuristic Hypotheses
- **What to document:** The preliminary physical or geometric intuitions formulated to address the paradox before formal rigor is applied.
- **Requirements:**
  - Formulate at least one competing or intermediate hypothesis.
  - Document the dialectic reasoning (e.g., why naive scalar sign-clipping fails due to directional bias, motivating higher-dimensional polytope Voronoi partitions).
  - State the physical analogy (e.g., viewing recurrent token accumulation as a continuous Hamiltonian flow or gauge field).

### Stage 3: Rigorous Mathematical Deduction
- **What to document:** The complete formal mathematical derivation that converts the heuristic into exact analytical equations.
- **Requirements:**
  - Complete derivations (e.g., Jordan-Lie decomposition into $\mathrm{Sym}^2(\mathbb{R}^d) \oplus \bigwedge^2(\mathbb{R}^d)$).
  - Exact operator definitions, commutators, and coordinate projections.
  - Transformation laws under coordinate change, time evolution, or outer automorphism.

### Stage 4: Identification of Bottlenecks and Physical Friction
- **What to document:** The critical friction points that arise when moving from abstract equations to implementation.
- **Categories of Bottlenecks:**
  - *Mathematical Singularities:* Potential division-by-zero poles in Cayley rational transforms $(I - \Omega)(I + \Omega)^{-1}$ when $1 + w^2 = 0$.
  - *Silicon Hardware Limits:* Warp divergence on NVIDIA Blackwell SM120 when branching on sub-bit thresholds; L1 cache eviction when accessing irregular lattice codebooks; GDDR7 DRAM bus contention during unaligned DMA transfers.
  - *Numerical Stability:* FP16 underflow in multi-layer cumulative Kronecker factorizations.

### Stage 5: The Final Verified Physical Invariant
- **What to document:** The ultimate grounded truth established by the manuscript.
- **Requirements:**
  - **Lean 4 Machine Certification:** Reference the formal theorem proving the invariant with 0 `sorry` and 0 non-standard axioms (e.g., `cayley_denominator_ne_zero` in `CayleyNormPreservation.lean` or `leech_minimal_norm_ge_four` in `LeechSpherePackingProof.lean`).
  - **Empirical Invariant Metric:** State the conserved quantity measured on physical hardware (e.g., Frobenius norm energy drift $< 0.0054\%$, zero directional leakage in reverse attention queries, or strictly bounded quantization error $\Delta / 2$).

---

## 3. Standard Manuscript Template Structure

When authoring or revising theoretical treatises in the IMF series, authors and autonomous agents must organize the manuscript with the standard canonical frontmatter and metadata block (parameterized dynamically to reflect the active benchmark and execution environment), followed by the five-stage epistemic trajectory:

```markdown
# Paper N: [Title: Subtitle]

**Hardware Target:** [Active Hardware & Environment Specification, e.g.: Target GPU / Architecture | Host CPU | Kernel / Driver / I/O Engine]
**Series:** Phase [I–VI]: [Phase Context / Sub-series Title]  
**Paper Type:** [Theoretical Monograph | GPU Kernel Design & Microbenchmark | Machine-Certified Formal Proof]  
**Author:** Nicholas Charles Mynhardt (Stratum Research Group)  
**Date:** [Month Year]  
**Status:** [Evidence Included — Machine-Certified in Mathlib (0 sorry) | Evidence Included — Not Independently Reviewed]  
**Verification Level:** [Lean 4 abstract-model check (core Lean, no Mathlib) | Machine-Certified Formal Proof (Lean 4 + Mathlib)]  

---

<!-- FORMALIZATION-SCOPE-NOTICE -->
> **ℹ FORMALIZATION SCOPE.** The Lean 4 files referenced by this paper contain no `sorry`, verifying the formal invariants of the architectural model with zero non-standard axioms.

## Abstract
[Summary of the paradox, the heuristic leap, the deduction, the bottleneck, and the verified invariant.]

## 1. Initial Empirical Paradox & Physical Motivation
### 1.1 The Observed Contradiction
[Concrete empirical failure mode or paradox in existing systems.]
### 1.2 Quantitative Discrepancy
[Mathematical formulation of why current paradigms fail.]

## 2. Heuristic Hypotheses & Geometric Intuition
### 2.1 Physical / Geometric Analogies
[Intuitive models, symmetries, and continuous field hypotheses.]
### 2.2 Dialectic Tradeoffs
[Analysis of competing heuristics and structural pros/cons.]

## 3. Mathematical Deduction & Theoretical Architecture
### 3.1 First-Principles Derivation
[Exact equations, Lie brackets, tensor decompositions, and proofs.]
### 3.2 Dynamic State Transitions
[Continuous evolution laws and algebraic invariants.]

## 4. Bottleneck Diagnosis & Silicon Friction
### 4.1 Mathematical Singularities & Boundary Drift
[Identification of poles, non-holonomic constraints, or instability.]
### 4.2 Microarchitectural & Memory Constraints
[Warp execution, cache hierarchies, io_uring DMA, and register limits.]

## 5. Verified Physical Invariant & Formal Kernel Grounding
### 5.1 Machine-Checked Formal Verification in Lean 4
[Exact Lean 4 theorem statement, 0 sorry certification, and proof structure.]
### 5.2 Empirical Silicon Validation
[Hardware measurement on RTX 5060 Ti / Blackwell SM120 confirming the invariant.]

## 6. Conclusion and Future Horizons
[Synthesis and implications for subsequent treatises in the stream.]
```

---

> **Note on Dynamic Metadata:** Fields such as `Hardware Target`, `Series / Phase`, `Date`, and `Verification Level` are dynamic and continuously evolving across research phases (e.g., varying between Linux 6.18 io_uring / Direct-DMA, CUDA 12.8 / Triton, PREEMPT_RT, and specific Blackwell SM120 or Ryzen testbeds). Templates must not hardcode static environment strings as permanent dogma, but rather specify the active platform under evaluation.

---

## 4. Verification & Audit Criteria

An IMF theoretical manuscript is considered **epistemically compliant** only when an independent reviewer or auditor can trace every theorem back to:
1. The empirical question that necessitated it.
2. The reason simpler heuristic solutions proved insufficient.
3. The exact mathematical proof.
4. The hardware or physical constraints that conditioned the final form.
5. The certified Lean 4 formalization guaranteeing absolute soundness.

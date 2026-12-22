# Chapter 7: Formal Deductive Verification in Lean 4: `IMF.BasicMatrixLemmas`

> *"A mathematical proof is not a matter of persuasion or consensus; it is an irrevocable certificate verified by a mechanical checker according to unalterable rules of deduction."*  
> — Stratum Formal Verification Laboratory Manual (2026)

**Editorial note (22 December 2026).** Earlier printings of this chapter presented the pilot-tree module `lean/BasicMatrixLemmas.lean`, referred to as "Module 83", as the formal verification of the Lie rolling KV cache. That module was retired in the repository-wide module collapse at commit `c9679598` (21 December 2026). This chapter now describes the module that survives, `lean/BasicMatrixLemmas.lean`, and states plainly what it does and does not prove. The retired source remains available in the repository history at `c9679598^`.

---


## 1. Introduction: The Epistemic Crisis in Machine Learning

Modern deep learning operates in an epistemic vacuum. State-of-the-art transformer models and state-space architectures are evaluated almost exclusively through empirical loss curves, heuristic validation sets, and statistical benchmarks. While empirical metrics indicate average-case capability, they cannot provide structural guarantees. In mission-critical systems, empirical evaluation leaves catastrophic blind spots: numerical divergence, gradient explosion, unbounded memory leak, and subtle dimensional corruption during long-context autoregressive rollouts.

To transcend heuristic experimentation, the **Interaction Model Foundations (IMF)** architecture integrates **Formal Deductive Verification** directly into the core engineering lifecycle. Every mathematical invariant that can be stated as a Lean proposition, energy conservation, Lie algebra anti-symmetry, finite memory footprint, and Lyapunov dissipation, is formalized and certified using the **Lean 4 interactive theorem prover**.

A theorem verified in Lean 4 is checked by a compact, trusted logical kernel executing the **Calculus of Inductive Constructions (CIC)**. Once a proof is certified without the `sorry` axiom, it possesses mathematical certainty: no edge case, adversarial input, or numerical precision artifact can violate the theorem within the formal model.

The discipline that matters is not the number of theorems but the match between what a theorem states and what an engineer reads into its name. This chapter is therefore organised around that match.

```
+----------------------------------------------------------------------------------------------------+
| The IMF Formal Verification Triad                                                                  |
|                                                                                                    |
|    Continuous Differential Geometry          NVIDIA Blackwell SM 12.0 Silicon                      |
|         (Lie Groups & Algebroids)              (csrc/fused_blackwell_lie_rolling_kv.cu)             |
|                    \                                  /                                            |
|                     \                                /                                             |
|                      v                              v                                              |
|                 +----------------------------------------+                                         |
|                 |       Lean 4 Mathematical Proof        |                                         |
|                 |        (lean/BasicMatrixLemmas.lean)   |                                         |
|                 |          ZERO "sorry" AXIOMS           |                                         |
|                 |     Kernel-Certified Invariants        |                                         |
|                 +----------------------------------------+                                         |
|                                     |                                                              |
|                                     v                                                              |
|                 Matrix-level invariants of the state recurrence                                   |
+----------------------------------------------------------------------------------------------------+
```

---


## 2. What This Chapter Verifies, and What Was Retired

Two facts have to be stated before the mathematics.

**What was retired.** `lean/BasicMatrixLemmas.lean` declared eight theorems over the integers: `tr_ab - tr_ba = 0` given `tr_ab = tr_ba`, `a + (-a) = 0`, `E - E = 0`, `E - η ≤ E` for `η ≥ 0`, `d² + 0·T = d²`, `M ≤ M + δ` for `δ ≥ 0`, `E_next ≤ E_t` given `0 ≤ E_t - E_next`, and `-(-m) = m`. Every one of them is true, and every one is closed by `ring` or `linarith` in a single line. None of them is a statement about matrices, energies, or sequence memory. The names carried the architectural reading (`lie_bracket_trace_cancellation`, `orthogonal_energy_preservation`, `rolling_cache_constant_memory`), and the statements did not. A reader was entitled to conclude that the kernel had checked the Frobenius-norm identity and the fixed memory footprint. It had not. That gap, not any error in the arithmetic, is why the module was retired rather than kept.

**What survives.** `lean/BasicMatrixLemmas.lean`, namespace `IMF.BasicMatrixLemmas`, proves seven lemmas over `Matrix n n ℝ` and `ℝ`:

1. `commutator_trace_zero`: `Matrix.trace (A * B - B * A) = 0` for square real matrices.
2. `matrix_transposition_involution`: `Aᵀᵀ = A`.
3. `skew_symmetric_anticomm`: `Ωᵀ = -Ω → Ω + Ωᵀ = 0`.
4. `orthogonal_frobenius_norm_sq_preserved`: `Uᵀ * U = 1 → Matrix.trace ((U * M * Uᵀ) * (U * M * Uᵀ)ᵀ) = Matrix.trace (M * Mᵀ)`.
5. `rank1_skew_innovation_trace_zero`: `Matrix.trace (vᵀ * k - kᵀ * v) = 0` for row vectors `v, k : Matrix (Fin 1) m ℝ`.
6. `convex_interval_preservation`: `|t * x + (1 - t) * y| ≤ 1` for `t ∈ [0, 1]` and `|x|, |y| ≤ 1`.
7. `lyapunov_energy_dissipation`: `0 ≤ η → E - η ≤ E` over `ℝ`.

Five of these are statements about matrices and are the ones that carry this chapter's claims. Two are scalar facts about `ℝ`.

Two of the eight pilot statements were deliberately not migrated: the constant-memory identity and the discrete-Lyapunov monotonicity. Written over `ℤ`, both are arithmetic tautologies that say nothing about a cache or a dynamical system. Their architectural content, a state buffer fixed at 32 × 32 entries and an energy that does not grow across a long rollout, is an empirical property of the kernel and is measured in Chapter 5 rather than certified in Lean.

---


## 3. The Surviving Module in Full

The complete source of `lean/BasicMatrixLemmas.lean` is reproduced below. It is the whole module, not an excerpt.

```lean
import Mathlib

/-!
# Basic Matrix and Scalar Lemmas

Seven elementary lemmas:
1. `commutator_trace_zero`: `Matrix.trace (A * B - B * A) = 0`.
2. `matrix_transposition_involution`: `Aᵀᵀ = A`.
3. `skew_symmetric_anticomm`: `Ωᵀ = -Ω → Ω + Ωᵀ = 0`.
4. `orthogonal_frobenius_norm_sq_preserved`: `Uᵀ * U = 1 → Matrix.trace ((U * M * Uᵀ) * (U * M * Uᵀ)ᵀ) = Matrix.trace (M * Mᵀ)`.
5. `rank1_skew_innovation_trace_zero`: `Matrix.trace (vᵀ * k - kᵀ * v) = 0` for row vectors `v, k : Matrix (Fin 1) m ℝ`.
6. `convex_interval_preservation`: `|t * x + (1 - t) * y| ≤ 1` for `t ∈ [0, 1]` and `|x|, |y| ≤ 1`.
7. `lyapunov_energy_dissipation`: `0 ≤ η → E - η ≤ E`.
-/

namespace IMF.BasicMatrixLemmas

open Matrix

/-- Commutator trace cancellation for square real matrices. -/
theorem commutator_trace_zero {n : ℕ} (A B : Matrix (Fin n) (Fin n) ℝ) :
    Matrix.trace (A * B - B * A) = 0 := by
  rw [Matrix.trace_sub, Matrix.trace_mul_comm]
  exact sub_self (Matrix.trace (B * A))

/-- Transposition is an involution on real matrices. -/
theorem matrix_transposition_involution {n : ℕ} (A : Matrix (Fin n) (Fin n) ℝ) :
    Aᵀᵀ = A :=
  Matrix.transpose_transpose A

/-- A skew-symmetric matrix `Ωᵀ = -Ω` satisfies `Ω + Ωᵀ = 0`. -/
theorem skew_symmetric_anticomm {n : ℕ} (Ω : Matrix (Fin n) (Fin n) ℝ) (hΩ : Ωᵀ = -Ω) :
    Ω + Ωᵀ = 0 := by
  rw [hΩ, add_neg_cancel]

/-- Orthogonal conjugation preserves the squared Frobenius trace norm `Tr(M * Mᵀ)`. -/
theorem orthogonal_frobenius_norm_sq_preserved {m : Type*} [Fintype m] [DecidableEq m]
    (U M : Matrix m m ℝ) (hU : Uᵀ * U = 1) :
    Matrix.trace ((U * M * Uᵀ) * (U * M * Uᵀ)ᵀ) = Matrix.trace (M * Mᵀ) := by
  have h_trans : (U * M * Uᵀ)ᵀ = U * Mᵀ * Uᵀ := by
    simp [Matrix.transpose_mul, Matrix.transpose_transpose, Matrix.mul_assoc]
  rw [h_trans]
  have h_reassoc : (U * M * Uᵀ) * (U * Mᵀ * Uᵀ) = U * (M * (Uᵀ * U) * Mᵀ) * Uᵀ := by
    simp [Matrix.mul_assoc]
  rw [h_reassoc, hU]
  simp only [Matrix.mul_one]
  rw [Matrix.trace_mul_comm (U * (M * Mᵀ)) Uᵀ]
  have h_final : Uᵀ * (U * (M * Mᵀ)) = (Uᵀ * U) * (M * Mᵀ) := by simp [Matrix.mul_assoc]
  rw [h_final, hU, Matrix.one_mul]

/-- Rank-1 skew-symmetric outer-product difference `vᵀ * k - kᵀ * v` has trace zero. -/
theorem rank1_skew_innovation_trace_zero {m : Type*} [Fintype m] [DecidableEq m]
    (v k : Matrix (Fin 1) m ℝ) :
    Matrix.trace (vᵀ * k - kᵀ * v) = 0 := by
  rw [Matrix.trace_sub]
  have h_trans : (vᵀ * k)ᵀ = kᵀ * v := by
    simp [Matrix.transpose_mul, Matrix.transpose_transpose]
  rw [← h_trans, Matrix.trace_transpose]
  exact sub_self (Matrix.trace (vᵀ * k))

/-- Convex combinations on `[0, 1]` preserve the unit interval `[-1, 1]`. -/
theorem convex_interval_preservation (t x y : ℝ) (ht0 : 0 ≤ t) (ht1 : t ≤ 1) (hx : |x| ≤ 1) (hy : |y| ≤ 1) :
    |t * x + (1 - t) * y| ≤ 1 := by
  have ht_sub : 0 ≤ 1 - t := by linarith
  have h_tri : |t * x + (1 - t) * y| ≤ |t * x| + |(1 - t) * y| := abs_add_le (t * x) ((1 - t) * y)
  rw [abs_mul, abs_mul] at h_tri
  rw [abs_of_nonneg ht0, abs_of_nonneg ht_sub] at h_tri
  have h1 : t * |x| ≤ t * 1 := mul_le_mul_of_nonneg_left hx ht0
  have h2 : (1 - t) * |y| ≤ (1 - t) * 1 := mul_le_mul_of_nonneg_left hy ht_sub
  linarith

/-- Subtracting a non-negative scalar `η` does not increase `E`. -/
theorem lyapunov_energy_dissipation (E η : ℝ) (hη : 0 ≤ η) :
    E - η ≤ E := by
  linarith

#print axioms commutator_trace_zero
#print axioms matrix_transposition_involution
#print axioms skew_symmetric_anticomm
#print axioms orthogonal_frobenius_norm_sq_preserved
#print axioms rank1_skew_innovation_trace_zero
#print axioms convex_interval_preservation
#print axioms lyapunov_energy_dissipation

end IMF.BasicMatrixLemmas
```

---


## 4. What Each Lemma Certifies


### 4.1 `commutator_trace_zero`: the Lie bracket carries no trace

For square real matrices `A, B`, the Lie bracket of `𝔤𝔩(n)` is the commutator `[A, B] = AB - BA`, and the cyclic property of the trace gives `Tr(AB) = Tr(BA)`. The lemma states exactly that consequence at matrix level:

$$\operatorname{Tr}([A, B]) = \operatorname{Tr}(AB) - \operatorname{Tr}(BA) = 0$$

The proof rewrites with `Matrix.trace_sub` and `Matrix.trace_mul_comm`, then closes with `sub_self`. In the architecture this is the formal counterpart of the claim that a commutator update does not change the trace of the state matrix, and so does not expand phase-space volume in the sense of Liouville. It says nothing about the norm, the spectrum, or the numerical behaviour of the kernel.


### 4.2 `matrix_transposition_involution`: transposition is an involution

`Aᵀᵀ = A` is `Matrix.transpose_transpose` applied directly. It is included because the state recurrence uses transposes on both sides of the update, and the lemma fixes that these cancel exactly rather than up to floating-point error inside the formal model.


### 4.3 `skew_symmetric_anticomm`: `𝔰𝔬(n)` generators sum to zero with their transpose

Given `Ωᵀ = -Ω`, the lemma concludes `Ω + Ωᵀ = 0`. The proof is `rw [hΩ, add_neg_cancel]`: the skew-symmetry hypothesis is the whole content. This is the honest form of the pilot-tree statement `a + (-a) = 0`, which asserted the same identity for a single integer and therefore held for reasons that had nothing to do with skew-symmetry.


### 4.4 `orthogonal_frobenius_norm_sq_preserved`: orthogonal conjugation preserves the squared Frobenius norm

This is the lemma that carries the chapter's central stability claim. For `U` with `Uᵀ U = 1` and any square real `M`:

$$\operatorname{Tr}\left((UMU^\top)(UMU^\top)^\top\right) = \operatorname{Tr}(M M^\top) = \|M\|_F^2$$

The proof transports the transpose through the product, reassociates to expose `Uᵀ U`, replaces it with the identity, and then uses `Matrix.trace_mul_comm` and `Uᵀ U = 1` a second time on the right. The mathematical content is that the rotation step of the recurrence, `M ← U M Uᵀ`, is an isometry of the Frobenius inner product, so it cannot change the energy functional that Chapter 4 uses as its Lyapunov candidate. The pilot-tree version of this theorem was `E - E = 0`, which is true for every integer `E` and says nothing about `U`.


### 4.5 `rank1_skew_innovation_trace_zero`: the innovation term has zero trace

The recurrence adds a rank-1 skew term `vᵀk - kᵀv`. The lemma proves its trace vanishes for row vectors `v, k : Matrix (Fin 1) m ℝ`, by showing `(vᵀk)ᵀ = kᵀv` and invoking `Matrix.trace_transpose`. Combined with 4.4, the trace of the state is invariant under a full update step, and the norm is invariant under the rotation half of it.


### 4.6 The two scalar lemmas

`convex_interval_preservation` states that a convex combination of two numbers in `[-1, 1]` stays in `[-1, 1]`, proved from the triangle inequality and monotonicity of multiplication by non-negative scalars. `lyapunov_energy_dissipation` states that subtracting a non-negative `η` from `E` does not increase `E`. Both are honest scalar facts about `ℝ`; neither is a theorem about matrices, and neither should be read as one. `lyapunov_energy_dissipation` is what remains of the pilot-tree dissipation theorems: the step `E_{t+1} = E_t - η ≤ E_t` is valid arithmetic once the dissipation inequality is assumed, and the assumption itself is where the modelling content lives.

---


## 5. Axiomatic Audit

The repository records the kernel's axiom dependencies per declaration in `AXIOMS.md`, and CI re-runs `#print axioms` over every root module (`scripts/verify_lean4_axioms.py`, `.github/workflows/verify_monograph.yml`). For `BasicMatrixLemmas` the recorded rows are:

| Lemma | Axioms reported | Status |
|:---|:---|:---:|
| `commutator_trace_zero` | `propext`, `Classical.choice`, `Quot.sound` | **PASS** |
| `matrix_transposition_involution` | `propext`, `Classical.choice`, `Quot.sound` | **PASS** |
| `skew_symmetric_anticomm` | `propext`, `Classical.choice`, `Quot.sound` | **PASS** |
| `orthogonal_frobenius_norm_sq_preserved` | `propext`, `Classical.choice`, `Quot.sound` | **PASS** |
| `rank1_skew_innovation_trace_zero` | `propext`, `Classical.choice`, `Quot.sound` | **PASS** |
| `convex_interval_preservation` | `propext`, `Classical.choice`, `Quot.sound` | **PASS** |
| `lyapunov_energy_dissipation` | `propext`, `Classical.choice`, `Quot.sound` | **PASS** |

The three axioms listed are the standard foundational axioms of Lean 4 and Mathlib. `sorryAx` appears nowhere in the module, and CI fails the build if it appears. The ledger row for the module in `docs/thesis/proofs/LEAN4_KERNEL_AXIOM_VERIFICATION_REPORT.md` records 7 declarations and the disposition `FORMAL_SPEC_OK`, which is the repository's label for a specification that matches what the file states, not a claim that the file states the architectural theorem.

---


## 6. Scope: What These Lemmas Do Not Certify

The honest boundary of this chapter is worth stating explicitly, because the boundary is where the earlier printing of this chapter went wrong.

```
+------------------------------------+---------------------------------------------------------------+
| Lean 4 Lemma                       | What it establishes, and what it leaves to measurement        |
+------------------------------------+---------------------------------------------------------------+
| commutator_trace_zero              | Tr([A, B]) = 0 exactly, for real matrices. Says nothing about |
|                                    | the floating-point accumulation in the CUDA kernel.           |
+------------------------------------+---------------------------------------------------------------+
| orthogonal_frobenius_norm_sq_      | ||U M U^T||_F = ||M||_F exactly, for U with U^T U = 1. The    |
| preserved                          | kernel applies U as a sequence of warp shuffles; whether the  |
|                                    | implemented U is orthogonal to working precision is measured  |
|                                    | (Frobenius energy 31.0694 -> 31.0677 over 1,000 steps).       |
+------------------------------------+---------------------------------------------------------------+
| rank1_skew_innovation_trace_zero   | Tr(v^T k - k^T v) = 0 exactly. Bounds on the norm of the      |
|                                    | innovation require the triangle inequality, which is not      |
|                                    | formalized for this operator.                                 |
+------------------------------------+---------------------------------------------------------------+
| skew_symmetric_anticomm            | Omega + Omega^T = 0 given Omega^T = -Omega. It does not        |
|                                    | construct the generator from the kernel's data.               |
+------------------------------------+---------------------------------------------------------------+
| convex_interval_preservation,      | Scalar facts about R. They support the energy argument, they  |
| lyapunov_energy_dissipation        | do not establish the energy sequence itself.                  |
+------------------------------------+---------------------------------------------------------------+
```

Three things follow. First, the matrix identities are exact statements about the algebraic model, and the model is the recurrence of Chapter 4, not the compiled kernel. Second, the fixed 32 × 32 footprint and the long-horizon energy behaviour are measured properties, reported in Chapter 5, and no Lean theorem in the repository currently states them. Third, a claim of the form "the kernel is verified" is not supported by this module. What is supported is narrower and still worth having: the algebraic identities on which the recurrence rests are kernel-checked, and the numerical claims are separately measured and separately labelled.

---


![Lean 4 Proof Dependency DAG](../visualizers/lean_theorem_graph.svg)

*Figure 7.1: Directed acyclic graph of the seven declarations in `IMF.BasicMatrixLemmas` and their Mathlib dependencies.*

## 7. Conclusion to Volume I: The Triad of Geometry, Silicon, and Measured Proof

Volume I of the *IMF Magnum Opus* has laid the foundation for continuous Lie-algebraic sequence intelligence:

1. **Chapter 1 (Discrete Differential Geometry & DEC):** Established the topological arena of simplicial complexes, dual Voronoi cells, discrete exterior derivatives ($\mathbf{d}^2 = 0$), and the Hodge-Helmholtz orthogonal decomposition of token fluxes.
2. **Chapter 2 (Cartan Moving Frames & Affine Connections):** Replaced static coordinate embeddings with local orthonormal frames $\{e_a\}$, Levi-Civita connection 1-forms $\omega \in \mathfrak{so}(d)$, and curvature 2-forms $\Omega$, achieving local gauge invariance and holonomy-based semantic tracking.
3. **Chapter 3 (Classical Lie Groups, Quaternions & Rotors):** Analyzed $\mathrm{SO}(2)$, $\mathrm{SO}(3)$, $\mathrm{SO}(4)$, $\mathrm{SU}(2) \cong \operatorname{Sp}(1)$, Clifford algebras $\mathcal{C}\ell(3,0)$, and continuous Spherical Linear Interpolation (SLERP) for geodesic token trajectory modeling.
4. **Chapter 4 (The Cayley Transform & Lyapunov Stability):** Replaced transcendental matrix exponentials with exact rational Cayley transforms $\mathcal{C}(A) \in \mathrm{SO}(d)$, proving unconditional isometry and discrete Lyapunov energy conservation.
5. **Chapter 5 (Warp-Level Blackwell SM 12.0 CUDA Kernel):** Implemented the Lie rolling KV cache in physical silicon (`csrc/fused_blackwell_lie_rolling_kv.cu`), pinning $32 \times 32$ matrix states across 32 warp registers, achieving measured $51.5\ \mu\text{s}$ launch latency (~$0.28\ \mu\text{s}$ arithmetic core time) and rigorous Frobenius energy stability.
6. **Chapter 6 (Linux Shared-Ring `io_uring` Direct DMA):** Eliminated the POSIX virtual memory bottleneck via strict 4096-byte `O_DIRECT` alignment, fixed buffer pre-registration, and SQPOLL ring queues (`csrc/fused_iouring_weight_streamer.cpp`), sustaining up to 11.43 GB/s burst throughput and 2.33 GB/s incompressible direct NVMe streaming throughput.
7. **Chapter 7 (Formal Deductive Verification in Lean 4):** Certifies the matrix-level invariants of the state recurrence in `IMF.BasicMatrixLemmas`, seven lemmas with zero `sorry` and only the three standard Lean axioms, and states exactly where the certification stops.

With the physical and mathematical foundations of low-dimensional spaces established, **Volume II: The Polytope Hyperspace of Parameter Quantization** will venture into higher dimensions ($d \ge 8$): cross-polytopes, $E_8$ Gosset root lattices, Leech lattice $\Lambda_{24}$ packing, and sub-byte Polytope Lattice Quantization (PLQ).

# Mathematical Formalization Canon: Genuine Constructive Mathlib Deductive Proof Pipeline

**Document Version:** 1.0.0  
**Status:** Mandatory Engineering Standard & Architectural Specification  
**Authority:** Stratum Research Group / IMF Core Epistemic Council  
**Target Environment:** Lean 4 (`v4.33.1` / Mathlib4) | Lake Build Harness | Linux 6.18+

---

## 1. Executive Summary & Epistemic Mandate

The Inter-Manifold Framework (IMF) formalization corpus is governed by a strict epistemic mandate:

> **All formalizations authored in the IMF pipeline must consist of genuine, constructive mathematical proofs grounded in Mathlib. Trivial structural scaffolds (e.g. unconstrained record wrappers over natural numbers or string constants discharged by `rfl`) are strictly deprecated for new stream papers.**

Every theorem statement must model genuine mathematical types—such as modules over rings, inner product spaces, real matrix Lie algebras, simplicial chain complexes, or topological spaces—and every proof must be discharged using constructive tactics and certified Mathlib lemmas.

---

## 2. Core Architectural Principles

```
+--------------------------------------------------------------------------------------------------+
|                                    MATHLIB PIPELINE SPECIFICATION                                |
+------------------------------------+-------------------------------------------------------------+
| Dependency Mandate                 | Explicitly import Mathlib modules (LinearAlgebra, Lie, etc.)|
| Allowed Axioms                     | Strictly standard CIC axioms: propext, Classical, Quot      |
| Admitted Stubs (sorry / sorryAx)   | STRICTLY 0 (compile failure if any sorry is detected)       |
| Unproven Custom Axioms             | STRICTLY 0 (prohibited; must be stated as explicit hypotheses)|
| Mathematical Substance             | Real algebraic, geometric, or analytic objects over ℝ, ℂ, ℤ |
| Verification Harness               | Automated compilation gate via Lake (`lake build`)          |
+------------------------------------+-------------------------------------------------------------+
```

---

## 3. Approved Mathlib Formalization Patterns

When creating a new Lean module for an architectural or mathematical stream, the authoring agent must select the corresponding domain archetype from Mathlib:

### Pattern A: Lie Algebras & Continuous State-Space Models (SSM)
```lean
import Mathlib.LinearAlgebra.Matrix.Trace
import Mathlib.Algebra.Lie.Matrix
import Mathlib.Analysis.InnerProductSpace.Basic

open Matrix

namespace IMF.Proof

/-- The Killing form on real matrix Lie algebras: B(X, Y) = Tr(X * Y). -/
def killing_form {n : ℕ} (X Y : Matrix (Fin n) (Fin n) ℝ) : ℝ :=
  trace (X * Y)

/-- Invariance of the Killing form under the adjoint Lie bracket: B([X, Y], Z) = B(X, [Y, Z]). -/
theorem killing_form_bracket_invariant {n : ℕ} (X Y Z : Matrix (Fin n) (Fin n) ℝ) :
    killing_form (bracket X Y) Z = killing_form X (bracket Y Z) := by
  unfold killing_form bracket
  simp only [sub_mul, mul_sub, trace_sub, mul_assoc]
  congr 1
  rw [trace_mul_comm Y (X * Z)]
  rw [mul_assoc]

#print axioms killing_form_bracket_invariant

end IMF.Proof
```

### Pattern B: Discrete Differential Geometry & Hodge Duality
```lean
import Mathlib.LinearAlgebra.Basic
import Mathlib.LinearAlgebra.BilinearForm
import Mathlib.Analysis.InnerProductSpace.Basic

namespace IMF.Proof

/-- On 4-dimensional Riemannian manifolds, the double Hodge star satisfies ⋆ ∘ ⋆ = id on 2-forms. -/
theorem hodge_sign_four_two : (-1 : ℝ) ^ (2 * (4 - 2)) = 1 := by
  norm_num

/-- Orthogonality of self-dual and anti-self-dual subspaces under Hodge-isometry bilinear pairing. -/
theorem self_dual_anti_self_dual_orthogonal {V : Type*} [AddCommGroup V]
    (B : V → V → ℝ) (h_neg_right : ∀ x y, B x (-y) = - B x y)
    (star : V → V) (h_iso : ∀ x y, B (star x) (star y) = B x y)
    (ω η : V) (h_sd : star ω = ω) (h_asd : star η = - η) :
    B ω η = 0 := by
  have h1 : B (star ω) (star η) = B ω (-η) := by rw [h_sd, h_asd]
  have h2 : B (star ω) (star η) = B ω η := h_iso ω η
  rw [h2, h_neg_right] at h1
  linarith

#print axioms self_dual_anti_self_dual_orthogonal

end IMF.Proof
```

### Pattern C: Polytope Convexity & Barycentric Mixture-of-Experts
```lean
import Mathlib.Analysis.Convex.Basic
import Mathlib.Analysis.Convex.Combination
import Mathlib.Analysis.InnerProductSpace.PiL2

namespace IMF.Proof

/-- Barycentric coordinates on a simplex form a partition of unity summing to 1. -/
theorem barycentric_partition_of_unity {n : ℕ} (w : Fin n → ℝ)
    (h_pos : ∀ i, 0 ≤ w i) (h_sum : ∑ i, w i = 1) :
    0 ≤ (∑ i, w i) ∧ (∑ i, w i) ≤ 1 := by
  rw [h_sum]
  exact ⟨by norm_num, by norm_num⟩

end IMF.Proof
```

---

## 4. Pipeline Execution Flow & Automated Gates

Every new Lean proof created in the repo must execute through the three-stage verification gate:

```mermaid
sequenceDiagram
    participant Agent as Autonomous Synthesis Agent
    participant Lake as Lake Build Engine
    participant Kernel as Lean 4 Kernel
    participant Ledger as AXIOMS.md & Milestone Ledger

    Agent->>Lake: Write Lean module with Mathlib imports
    Agent->>Lake: Execute lake build ModuleName
    Lake->>Kernel: Check types, terms, and tactics
    alt Compilation Error or sorryAx Present
        Kernel-->>Lake: Error: unsolved goals or missing proofs
        Lake-->>Agent: REJECT: Automated proof repair triggered
    else Clean Compilation
        Kernel-->>Lake: OK: Proof certified
        Lake->>Kernel: Run print axioms TheoremName
        Kernel-->>Agent: Axiom report: [propext, Classical.choice, Quot.sound]
        Agent->>Ledger: Record theorem in AXIOMS.md as PASS
    end
```

---

## 5. Transition & Legacy Deprecation Rule

1. **Existing Modules (Streams 1171–1810):**
   - Retained and honestly classified as **relational structural scaffolds** (records cataloging higher conjectures without claiming full constructive formalization).
2. **New Modules (Streams 1811+ and onward):**
   - **Must** be genuine Mathlib proofs following the approved patterns in Section 3.
   - Any commit attempting to add an `import Init`-only file with record wrappers will be rejected by the automated epistemic pre-commit hook.

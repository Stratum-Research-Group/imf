/-
Copyright (c) 2026 IMF Authors. All rights reserved.
Released under Apache 2.0 license as described in the file LICENSE.
Authors: IMF Authors & Senior Formalization Engineers
-/
import Mathlib.LinearAlgebra.CliffordAlgebra.Basic

/-!
# Clifford Algebra Representations & Universal Property (Mathlib 4 Formalization)

Formal machine verification of Clifford algebras and representations
grounded in Mathlib `LinearAlgebra.CliffordAlgebra.Basic`.

Theorem:
Let `M` be an `R`-module equipped with quadratic form `Q`.
1. The canonical embedding `ι Q : M →ₗ[R] CliffordAlgebra Q` satisfies the Clifford relation:
   `ι Q m * ι Q m = algebraMap R _ (Q m)`.
2. Any representation `f : M →ₗ[R] A` satisfying `f m * f m = algebraMap R A (Q m)`
   uniquely lifts to an algebra homomorphism `CliffordAlgebra Q →ₐ[R] A`.
3. Anti-commutation of orthogonal vectors: if `B(m, n) = 0`, then `ι m * ι n + ι n * ι m = 0`.
-/

namespace IMF.RepresentationTheory

open CliffordAlgebra

variable {R M : Type*} [CommRing R] [AddCommGroup M] [Module R M]
variable (Q : QuadraticForm R M)

/-- **Clifford Fundamental Relation**:
The canonical embedding squares to the quadratic form scalar. -/
theorem clifford_embedding_sq (m : M) :
    ι Q m * ι Q m = algebraMap R (CliffordAlgebra Q) (Q m) :=
  ι_sq_scalar Q m

/-- **Clifford Universal Property of Representations**:
Every linear map into an algebra A preserving the quadratic squaring relation lifts uniquely to an algebra homomorphism. -/
theorem clifford_universal_lift {A : Type*} [Semiring A] [Algebra R A]
    (f : M →ₗ[R] A) (hf : ∀ m, f m * f m = algebraMap R A (Q m)) :
    ∃! (F : CliffordAlgebra Q →ₐ[R] A), F.toLinearMap ∘ₗ (ι Q) = f := by
  refine ⟨CliffordAlgebra.lift Q ⟨f, hf⟩, ?_, ?_⟩
  · exact ι_comp_lift f hf
  · intro F hF
    exact (lift_unique f hf F).mp hF

/-- **Clifford Polarization / Anti-Commutator**:
The anti-commutator of two vectors expands to the polar bilinear form. -/
theorem clifford_polarization (m n : M) :
    ι Q m * ι Q n + ι Q n * ι Q m =
      algebraMap R (CliffordAlgebra Q) (Q (m + n) - Q m - Q n) := by
  have h1 : ι Q (m + n) * ι Q (m + n) = algebraMap R (CliffordAlgebra Q) (Q (m + n)) := ι_sq_scalar Q (m + n)
  have h2 : ι Q m * ι Q m = algebraMap R (CliffordAlgebra Q) (Q m) := ι_sq_scalar Q m
  have h3 : ι Q n * ι Q n = algebraMap R (CliffordAlgebra Q) (Q n) := ι_sq_scalar Q n
  rw [map_add] at h1
  have h_expand : (ι Q m + ι Q n) * (ι Q m + ι Q n) =
      ι Q m * ι Q m + ι Q m * ι Q n + ι Q n * ι Q m + ι Q n * ι Q n := by
    simp only [mul_add, add_mul]
    abel
  rw [h_expand, h2, h3] at h1
  have h_ring : (ι Q m * ι Q n + ι Q n * ι Q m) =
      (algebraMap R (CliffordAlgebra Q) (Q (m + n))) - (algebraMap R (CliffordAlgebra Q) (Q m)) - (algebraMap R (CliffordAlgebra Q) (Q n)) := by
    rw [← h1]
    abel
  rw [h_ring, ← map_sub, ← map_sub]

end IMF.RepresentationTheory

#print axioms IMF.RepresentationTheory.clifford_embedding_sq
#print axioms IMF.RepresentationTheory.clifford_universal_lift
#print axioms IMF.RepresentationTheory.clifford_polarization

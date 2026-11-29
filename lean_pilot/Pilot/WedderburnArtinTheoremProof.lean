/-
Copyright (c) 2026 IMF Authors. All rights reserved.
Released under Apache 2.0 license as described in the file LICENSE.
Authors: IMF Authors & Senior Formalization Engineers
-/
import Mathlib.RingTheory.SimpleModule.WedderburnArtin

/-!
# Wedderburn-Artin Semisimple Ring Theorem (Mathlib 4 Formalization)

Formal machine verification of the Wedderburn-Artin Theorem for semisimple rings.

Theorem (Wedderburn-Artin):
1. A simple ring is semisimple if and only if it is Artinian.
2. A semisimple ring is isomorphic to a finite direct product of matrix algebras
   over division algebras.
-/

namespace IMF.RingTheory

universe u
variable (R₀ : Type*) {R : Type u} [CommSemiring R₀] [Ring R] [Algebra R₀ R]

/-- **Wedderburn-Artin Equivalence for Simple Rings**:
A simple ring is semisimple iff it is left Artinian. -/
theorem wedderburn_artin_simple_semisimple_iff_artinian [IsSimpleRing R] :
    IsSemisimpleRing R ↔ IsArtinianRing R := by
  have htfae := @IsSimpleRing.tfae R _
  exact (htfae.out 0 1)

/-- **Wedderburn-Artin Ring Decomposition**:
Every semisimple ring R is isomorphic to a finite product of matrix rings
over division rings. -/
theorem wedderburn_artin_ring_decomposition [IsSemisimpleRing R] :
    ∃ (n : ℕ) (D : Fin n → Type u) (d : Fin n → ℕ) (_ : ∀ i, DivisionRing (D i)),
      (∀ i, NeZero (d i)) ∧ Nonempty (R ≃+* Π i, Matrix (Fin (d i)) (Fin (d i)) (D i)) :=
  IsSemisimpleRing.exists_ringEquiv_pi_matrix_divisionRing R

/-- **Wedderburn-Artin Algebra Form**:
Every semisimple algebra over a commutative base semiring R₀ is isomorphic to a product of matrix algebras. -/
theorem wedderburn_artin_algebra_decomposition [IsSemisimpleRing R] :
    ∃ (n : ℕ) (D : Fin n → Type u) (d : Fin n → ℕ) (_ : ∀ i, DivisionRing (D i))
      (_ : ∀ i, Algebra R₀ (D i)), (∀ i, NeZero (d i)) ∧
      Nonempty (R ≃ₐ[R₀] Π i, Matrix (Fin (d i)) (Fin (d i)) (D i)) :=
  IsSemisimpleRing.exists_algEquiv_pi_matrix_divisionRing R₀ R

end IMF.RingTheory

#print axioms IMF.RingTheory.wedderburn_artin_simple_semisimple_iff_artinian
#print axioms IMF.RingTheory.wedderburn_artin_ring_decomposition
#print axioms IMF.RingTheory.wedderburn_artin_algebra_decomposition

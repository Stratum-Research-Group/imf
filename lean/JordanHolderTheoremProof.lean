/-
Copyright (c) 2026 IMF Authors. All rights reserved.
Released under Apache 2.0 license as described in the file LICENSE.
Authors: IMF Authors & Senior Formalization Engineers
-/
import Mathlib.Order.JordanHolder

/-!
# Jordan-Hölder Theorem on Composition Series (Mathlib 4 Formalization)

Formal machine verification of the Jordan-Hölder Theorem for abstract Jordan-Hölder lattices,
subgroups, and modules.

Theorem (Jordan-Hölder):
Let `X` be a `JordanHolderLattice` (e.g. normal subgroup lattice `Subgroup G` or submodule lattice `Submodule R M`).
If `s₁` and `s₂` are two composition series with identical endpoints:
`s₁.head = s₂.head` and `s₁.last = s₂.last`, then:
1. They are equivalent: `Equivalent s₁ s₂`.
2. They have the same length: `s₁.length = s₂.length`.
3. The composition factors are isomorphic up to permutation.
-/

namespace IMF.GroupTheory

open CompositionSeries

variable {X : Type*} [Lattice X] [JordanHolderLattice X]

/-- **Jordan-Hölder Equivalence Theorem**:
Any two composition series between the same endpoints in a Jordan-Hölder lattice are equivalent. -/
theorem jordan_holder_equivalence (s₁ s₂ : CompositionSeries X)
    (h_head : s₁.head = s₂.head) (h_last : s₁.last = s₂.last) :
    Equivalent s₁ s₂ :=
  jordan_holder s₁ s₂ h_head h_last

/-- **Jordan-Hölder Length Invariance**:
Two equivalent composition series have identical length. -/
theorem jordan_holder_length_eq (s₁ s₂ : CompositionSeries X)
    (h_head : s₁.head = s₂.head) (h_last : s₁.last = s₂.last) :
    s₁.length = s₂.length := by
  have hequiv := jordan_holder s₁ s₂ h_head h_last
  rcases hequiv with ⟨e, _⟩
  have hcard := Fintype.card_congr e
  simp only [Fintype.card_fin] at hcard
  exact hcard

/-- **Jordan-Hölder Factor Permutation**:
There exists a bijection between the indices of the factors of the two series. -/
theorem jordan_holder_factor_bijection (s₁ s₂ : CompositionSeries X)
    (h_head : s₁.head = s₂.head) (h_last : s₁.last = s₂.last) :
    ∃ e : Fin s₁.length ≃ Fin s₂.length,
      ∀ i : Fin s₁.length, JordanHolderLattice.Iso (s₁ (Fin.castSucc i), s₁ i.succ)
        (s₂ (Fin.castSucc (e i)), s₂ (Fin.succ (e i))) :=
  jordan_holder s₁ s₂ h_head h_last

end IMF.GroupTheory

#print axioms IMF.GroupTheory.jordan_holder_equivalence
#print axioms IMF.GroupTheory.jordan_holder_length_eq
#print axioms IMF.GroupTheory.jordan_holder_factor_bijection

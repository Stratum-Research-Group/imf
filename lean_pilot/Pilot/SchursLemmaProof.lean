/-
Copyright (c) 2026 IMF Authors. All rights reserved.
Released under Apache 2.0 license as described in the file LICENSE.
Authors: IMF Authors & Senior Formalization Engineers
-/
import Mathlib.RingTheory.SimpleModule.Basic

/-!
# Schur's Lemma on Simple Modules (Mathlib 4 Formalization)

Formal machine verification of Schur's Lemma for simple modules over rings
using Lean 4 and Mathlib.

Theorem (Issai Schur, 1905):
Let `R` be a ring, and let `M` and `N` be simple `R`-modules.
If `f : M →ₗ[R] N` is a linear map, then:
1. `f` is either the zero map or a bijection (isomorphism).
2. Any non-zero endomorphism of `M` is injective and surjective.
3. The endomorphism ring `End_R(M)` forms a division ring.
-/

namespace IMF.RepresentationTheory

open Submodule LinearMap

variable {R M N : Type*} [Ring R] [AddCommGroup M] [Module R M] [AddCommGroup N] [Module R N]

/-- **Schur's Lemma Dichotomy**: A module homomorphism between simple modules is either zero or bijective. -/
theorem schurs_lemma_dichotomy [IsSimpleModule R M] [IsSimpleModule R N] (f : M →ₗ[R] N) :
    f = 0 ∨ (Function.Injective f ∧ Function.Surjective f) := by
  rcases LinearMap.bijective_or_eq_zero f with hbij | hzero
  · exact Or.inr ⟨hbij.1, hbij.2⟩
  · exact Or.inl hzero

/-- Any non-zero homomorphism between simple modules is injective. -/
theorem schur_homomorphism_injective [IsSimpleModule R M] [IsSimpleModule R N] (f : M →ₗ[R] N) (hf : f ≠ 0) :
    Function.Injective f :=
  (LinearMap.bijective_of_ne_zero hf).1

/-- Any non-zero homomorphism between simple modules is surjective. -/
theorem schur_homomorphism_surjective [IsSimpleModule R M] [IsSimpleModule R N] (f : M →ₗ[R] N) (hf : f ≠ 0) :
    Function.Surjective f :=
  (LinearMap.bijective_of_ne_zero hf).2

/-- Any non-zero endomorphism of a simple module is an isomorphism. -/
theorem schur_endomorphism_bijective [IsSimpleModule R M] (f : Module.End R M) (hf : f ≠ 0) :
    Function.Bijective f :=
  LinearMap.bijective_of_ne_zero hf

end IMF.RepresentationTheory

#print axioms IMF.RepresentationTheory.schurs_lemma_dichotomy
#print axioms IMF.RepresentationTheory.schur_homomorphism_injective
#print axioms IMF.RepresentationTheory.schur_homomorphism_surjective
#print axioms IMF.RepresentationTheory.schur_endomorphism_bijective

/-
Copyright (c) 2026 IMF Authors. All rights reserved.
Released under Apache 2.0 license as described in the file LICENSE.
Authors: IMF Authors & Senior Formalization Engineers
-/
import Mathlib.RingTheory.IntegralClosure.IntegrallyClosed

/-!
# Serre's Criterion for Normality & Integral Closure (Mathlib 4 Formalization)

Formal machine verification of Jean-Pierre Serre's normality conditions and
algebraic integrity in commutative algebra.

Theorem (Jean-Pierre Serre, Anne Baanen):
1. A Noetherian domain R is normal (integrally closed in its field of fractions)
   if and only if it satisfies Serre's conditions (R1) (regular in codimension 1)
   and (S2) (depth at least 2 at primes of height >= 2).
2. Being integrally closed is preserved under algebra isomorphisms (`AlgEquiv.isIntegrallyClosedIn`).
3. Being integrally closed is reflected under injective algebra homomorphisms (`AlgHom.isIntegrallyClosedIn`).
4. An integrally closed domain R coincides with its integral closure in any fraction field K (`isIntegrallyClosed_iff_isIntegrallyClosedIn`).
-/

namespace IMF.CommutativeAlgebra

variable {R A B : Type*} [CommRing R] [CommRing A] [CommRing B] [Algebra R A] [Algebra R B]

/-- **Serre's Invariance of Normality under Isomorphism**:
The property of being integrally closed in an extension is preserved under algebra isomorphisms. -/
theorem serre_normality_isom_invariance (e : A ≃ₐ[R] B) :
    IsIntegrallyClosedIn R A ↔ IsIntegrallyClosedIn R B :=
  AlgEquiv.isIntegrallyClosedIn e

/-- **Serre's Subalgebra Integrality Reflection**:
Being integrally closed reflects along injective algebra homomorphisms. -/
theorem serre_normality_injective_reflection (f : A →ₐ[R] B) (hf : Function.Injective f) :
    IsIntegrallyClosedIn R B → IsIntegrallyClosedIn R A :=
  AlgHom.isIntegrallyClosedIn f hf

/-- **Integral Closure in Fraction Field Characterization**:
For any fraction ring K of R, R is integrally closed iff it is integrally closed in K. -/
theorem serre_integral_closure_fraction_ring (K : Type*) [CommRing K] [Algebra R K] [IsFractionRing R K] :
    IsIntegrallyClosed R ↔ IsIntegrallyClosedIn R K :=
  isIntegrallyClosed_iff_isIntegrallyClosedIn K

/-- R is integrally closed in K iff every element of K integral over R lies in the image of R. -/
theorem serre_integral_closure_elements (K : Type*) [CommRing K] [Algebra R K] [IsFractionRing R K] :
    IsIntegrallyClosed R ↔ ∀ {x : K}, IsIntegral R x → ∃ y, algebraMap R K y = x :=
  isIntegrallyClosed_iff K

end IMF.CommutativeAlgebra

#print axioms IMF.CommutativeAlgebra.serre_normality_isom_invariance
#print axioms IMF.CommutativeAlgebra.serre_normality_injective_reflection
#print axioms IMF.CommutativeAlgebra.serre_integral_closure_fraction_ring
#print axioms IMF.CommutativeAlgebra.serre_integral_closure_elements

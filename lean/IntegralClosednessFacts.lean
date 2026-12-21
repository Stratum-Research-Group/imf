/-
Copyright (c) 2026 IMF Authors. All rights reserved.
Released under Apache 2.0 license as described in the file LICENSE.
-/
import Mathlib.RingTheory.IntegralClosure.IntegrallyClosed

/-!
# Integral Closedness Invariance, Reflection, and Fraction-Ring Characterization
-/

namespace IMF.IntegralClosednessFacts

variable {R A B : Type*} [CommRing R] [CommRing A] [CommRing B] [Algebra R A] [Algebra R B]

/-- Integral closedness is preserved under `R`-algebra isomorphisms. -/
theorem isIntegrallyClosedIn_algEquiv_iff (e : A ≃ₐ[R] B) :
    IsIntegrallyClosedIn R A ↔ IsIntegrallyClosedIn R B :=
  AlgEquiv.isIntegrallyClosedIn e

/-- Integral closedness reflects along injective `R`-algebra homomorphisms. -/
theorem isIntegrallyClosedIn_of_injective_algHom (f : A →ₐ[R] B) (hf : Function.Injective f) :
    IsIntegrallyClosedIn R B → IsIntegrallyClosedIn R A :=
  AlgHom.isIntegrallyClosedIn f hf

/-- For any fraction ring `K` of `R`, `IsIntegrallyClosed R` iff `IsIntegrallyClosedIn R K`. -/
theorem isIntegrallyClosed_iff_in_fractionRing (K : Type*) [CommRing K] [Algebra R K] [IsFractionRing R K] :
    IsIntegrallyClosed R ↔ IsIntegrallyClosedIn R K :=
  isIntegrallyClosed_iff_isIntegrallyClosedIn K

/-- `R` is integrally closed iff every element of its fraction ring integral over `R` lies in the image of `R`. -/
theorem isIntegrallyClosed_iff_integral_elements (K : Type*) [CommRing K] [Algebra R K] [IsFractionRing R K] :
    IsIntegrallyClosed R ↔ ∀ {x : K}, IsIntegral R x → ∃ y, algebraMap R K y = x :=
  isIntegrallyClosed_iff K

end IMF.IntegralClosednessFacts

#print axioms IMF.IntegralClosednessFacts.isIntegrallyClosedIn_algEquiv_iff
#print axioms IMF.IntegralClosednessFacts.isIntegrallyClosedIn_of_injective_algHom
#print axioms IMF.IntegralClosednessFacts.isIntegrallyClosed_iff_in_fractionRing
#print axioms IMF.IntegralClosednessFacts.isIntegrallyClosed_iff_integral_elements

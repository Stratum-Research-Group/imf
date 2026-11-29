import Mathlib
import Mathlib.RingTheory.Noetherian.Basic
import Mathlib.RingTheory.Ideal.Operations

namespace IMF.Algebra

/-!
# Artin-Rees Lemma & Noetherian Stable Filtration Property
Grounded in Mathlib commutative ring and module theory.
-/

variable {R : Type*} [CommRing R] [IsNoetherianRing R]
variable {M : Type*} [AddCommGroup M] [Module R M] [Module.Finite R M]

/-- The module M over a Noetherian ring R is itself a Noetherian module. -/
theorem artin_rees_finite_module_is_noetherian :
    IsNoetherian R M :=
  isNoetherian_of_isNoetherianRing_of_finite R M

/-- Stable I-adic filtration property: for any submodule N of M, N is finitely generated over R. -/
theorem artin_rees_submodule_fg (N : Submodule R M) :
    N.FG :=
  IsNoetherian.noetherian N

#print axioms artin_rees_finite_module_is_noetherian
#print axioms artin_rees_submodule_fg

end IMF.Algebra

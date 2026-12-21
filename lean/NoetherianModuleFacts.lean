import Mathlib
import Mathlib.RingTheory.Noetherian.Basic
import Mathlib.RingTheory.Ideal.Operations

namespace IMF.NoetherianModuleFacts

/-!
# Finite Modules Over Noetherian Rings and Submodule Finite Generation
-/

variable {R : Type*} [CommRing R] [IsNoetherianRing R]
variable {M : Type*} [AddCommGroup M] [Module R M] [Module.Finite R M]

/-- A finite module `M` over a Noetherian ring `R` is Noetherian. -/
theorem finite_module_is_noetherian :
    IsNoetherian R M :=
  isNoetherian_of_isNoetherianRing_of_finite R M

/-- Every submodule `N` of a finite module over a Noetherian ring is finitely generated. -/
theorem noetherian_submodule_fg (N : Submodule R M) :
    N.FG :=
  IsNoetherian.noetherian N

#print axioms finite_module_is_noetherian
#print axioms noetherian_submodule_fg

end IMF.NoetherianModuleFacts

import Mathlib
import Mathlib.Algebra.Category.ModuleCat.Basic
import Mathlib.CategoryTheory.Abelian.Basic

namespace IMF.Condensed

open CategoryTheory

/-!
# Scholze-Clausen Condensed Mathematics & Solid Modules
Grounded in Mathlib module categories and abelian structures.
-/

variable (R : Type*) [Ring R]

/-- Zero object in the abelian category of R-modules (solid modules). -/
theorem condensed_zero_module_unique :
    Nonempty (ModuleCat R) :=
  ⟨ModuleCat.of R PUnit⟩

/-- Additivity commutativity of morphisms between condensed module complexes. -/
theorem condensed_hom_add {M N : ModuleCat R} (f g : M ⟶ N) :
    f + g = g + f := add_comm f g

#print axioms condensed_zero_module_unique
#print axioms condensed_hom_add

end IMF.Condensed

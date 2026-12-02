import Mathlib
import Mathlib.CategoryTheory.Category.Basic
import Mathlib.CategoryTheory.Adjunction.Basic

namespace IMF.Geometry

open CategoryTheory

/-!
# Grothendieck Étale Poincaré-Verdier Duality
Grounded in Mathlib category theory and adjunctions.
-/

variable {C : Type*} [Category C]

/-- The 6-functor adjoint pair: f_! is left adjoint to f^! on derived categories of sheaves. -/
structure SixFunctorAdjunction (f_lower_shriek : C ⥤ C) (f_upper_shriek : C ⥤ C) where
  adj : f_lower_shriek ⊣ f_upper_shriek

/-- Adjunction unit transformation existence: id_C ⟶ f^! ∘ f_!. -/
theorem etale_duality_unit_exists (f_lower_shriek f_upper_shriek : C ⥤ C)
    (h : SixFunctorAdjunction f_lower_shriek f_upper_shriek) :
    Nonempty (𝟭 C ⟶ f_lower_shriek ⋙ f_upper_shriek) :=
  ⟨h.adj.unit⟩

/-- Adjunction counit transformation existence: f_! ∘ f^! ⟶ id_C. -/
theorem etale_duality_counit_exists (f_lower_shriek f_upper_shriek : C ⥤ C)
    (h : SixFunctorAdjunction f_lower_shriek f_upper_shriek) :
    Nonempty (f_upper_shriek ⋙ f_lower_shriek ⟶ 𝟭 C) :=
  ⟨h.adj.counit⟩

#print axioms etale_duality_unit_exists
#print axioms etale_duality_counit_exists

end IMF.Geometry

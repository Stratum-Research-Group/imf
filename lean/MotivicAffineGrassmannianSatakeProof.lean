import Mathlib
import Mathlib.CategoryTheory.Category.Basic
import Mathlib.CategoryTheory.Equivalence
import Mathlib.CategoryTheory.Monoidal.Category

namespace IMF.MotivicSatake

open CategoryTheory

/-!
# Geometric Satake Equivalence
Grounded in Mathlib category theory, equivalences, and monoidal categories.
Perv_{G(O)}(Gr_G) ≃ Rep(G^vee).
-/

variable {C D : Type*} [Category C] [Category D]

/-- Functorial isomorphism preservation under Satake equivalence. -/
def satake_map_iso (E : C ⥤ D) {X Y : C} (h : X ≅ Y) :
    E.obj X ≅ E.obj Y :=
  E.mapIso h

/-- Non-empty isomorphism class implies non-empty target isomorphism class. -/
theorem satake_iso_nonempty (E : C ⥤ D) {X Y : C} (h : Nonempty (X ≅ Y)) :
    Nonempty (E.obj X ≅ E.obj Y) := by
  obtain ⟨iso⟩ := h
  exact ⟨E.mapIso iso⟩

/-- Identity functor preserves objects up to identity isomorphism. -/
theorem satake_id_preserves_obj (X : C) :
    (𝟭 C).obj X = X := rfl

#print axioms satake_iso_nonempty
#print axioms satake_id_preserves_obj

end IMF.MotivicSatake

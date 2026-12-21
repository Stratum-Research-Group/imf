import Mathlib
import Mathlib.CategoryTheory.Category.Basic
import Mathlib.CategoryTheory.Monoidal.Category

namespace IMF.MonoidalPentagonApplication

open CategoryTheory

/-!
# Monoidal Category Pentagon Associator Identity
-/

variable {C : Type*} [Category C] [MonoidalCategory C]

/-- The pentagon coherence identity holds in any `MonoidalCategory`. -/
theorem monoidal_pentagon_coherence (W X Y Z : C) :
    MonoidalCategoryStruct.whiskerRight (MonoidalCategoryStruct.associator W X Y).hom Z ≫
    (MonoidalCategoryStruct.associator W (MonoidalCategoryStruct.tensorObj X Y) Z).hom ≫
    MonoidalCategoryStruct.whiskerLeft W (MonoidalCategoryStruct.associator X Y Z).hom =
    (MonoidalCategoryStruct.associator (MonoidalCategoryStruct.tensorObj W X) Y Z).hom ≫
    (MonoidalCategoryStruct.associator W X (MonoidalCategoryStruct.tensorObj Y Z)).hom :=
  MonoidalCategory.pentagon W X Y Z

#print axioms monoidal_pentagon_coherence

end IMF.MonoidalPentagonApplication

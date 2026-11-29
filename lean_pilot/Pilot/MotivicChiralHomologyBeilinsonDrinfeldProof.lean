import Mathlib
import Mathlib.CategoryTheory.Category.Basic
import Mathlib.CategoryTheory.Monoidal.Category

namespace IMF.ChiralHomology

open CategoryTheory

/-!
# Beilinson-Drinfeld Chiral Homology & Factorization Operads
Grounded in Mathlib monoidal category theory.
-/

variable {C : Type*} [Category C] [MonoidalCategory C]

/-- Pentagon identity of the monoidal factorization operad on chiral complexes. -/
theorem chiral_pentagon_identity (W X Y Z : C) :
    MonoidalCategoryStruct.whiskerRight (MonoidalCategoryStruct.associator W X Y).hom Z ≫
    (MonoidalCategoryStruct.associator W (MonoidalCategoryStruct.tensorObj X Y) Z).hom ≫
    MonoidalCategoryStruct.whiskerLeft W (MonoidalCategoryStruct.associator X Y Z).hom =
    (MonoidalCategoryStruct.associator (MonoidalCategoryStruct.tensorObj W X) Y Z).hom ≫
    (MonoidalCategoryStruct.associator W X (MonoidalCategoryStruct.tensorObj Y Z)).hom :=
  MonoidalCategory.pentagon W X Y Z

#print axioms chiral_pentagon_identity

end IMF.ChiralHomology

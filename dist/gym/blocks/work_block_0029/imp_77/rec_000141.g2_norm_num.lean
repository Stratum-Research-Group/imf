import Mathlib.Algebra.Homology.DerivedCategory.Basic
import Mathlib.Tactic.Linarith
import Mathlib.Tactic.Ring

set_option maxHeartbeats 400000
set_option autoImplicit false

universe u_2 u_3

theorem gym_calib_141 : ∀ {C : Type u_3} [inst : CategoryTheory.Category.{u_2, u_3} C] [inst_1 : CategoryTheory.Abelian C] [inst_2 : HasDerivedCategory C] {K L : CochainComplex C ℤ} (f : K ⟶ L), CategoryTheory.CategoryStruct.comp (DerivedCategory.Qh.map ((HomotopyCategory.quotient C (ComplexShape.up ℤ)).map f)) ((DerivedCategory.quotientCompQhIso C).hom.app L) = CategoryTheory.CategoryStruct.comp ((DerivedCategory.quotientCompQhIso C).hom.app K) (DerivedCategory.Q.map f) :=
by norm_num

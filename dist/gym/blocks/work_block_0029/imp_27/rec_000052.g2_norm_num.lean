import Mathlib.CategoryTheory.Monoidal.Bimon_
import Mathlib.Tactic.Linarith
import Mathlib.Tactic.Ring

set_option maxHeartbeats 400000
set_option autoImplicit false

universe u_1 u_2

theorem gym_calib_052 : ∀ {C : Type u_2} [inst : CategoryTheory.Category.{u_1, u_2} C] [inst_1 : CategoryTheory.MonoidalCategory C] [inst_2 : CategoryTheory.BraidedCategory C] (M : CategoryTheory.Bimon C), (CategoryTheory.CategoryStruct.id M).hom = CategoryTheory.CategoryStruct.id M.X :=
by norm_num

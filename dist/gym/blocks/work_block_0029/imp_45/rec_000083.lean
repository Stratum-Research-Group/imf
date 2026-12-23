import Mathlib.CategoryTheory.ObjectProperty.ColimitsCardinalClosure
import Mathlib.Tactic.Linarith
import Mathlib.Tactic.Ring

set_option maxHeartbeats 400000
set_option autoImplicit false

universe u_1 u_2 u_3 u_4 u_5

theorem gym_calib_083 : ∀ {C : Type u_5} [inst : CategoryTheory.Category.{u_3, u_5} C] (P : CategoryTheory.ObjectProperty C) (κ : Cardinal.{u_1}) (J : Type u_4) [inst_1 : CategoryTheory.Category.{u_2, u_4} J], HasCardinalLT (CategoryTheory.Arrow J) κ → (P.colimitsCardinalClosure κ).IsClosedUnderColimitsOfShape J :=
by
  first
  | assumption
  | rfl
  | simp_all
  | omega
  | linarith
  | ring
  | decide
  | norm_num
  | aesop

#print axioms gym_calib_083

import Mathlib.CategoryTheory.ObjectProperty.ColimitsCardinalClosure
import Mathlib.Tactic.Linarith
import Mathlib.Tactic.Ring

set_option maxHeartbeats 400000
set_option autoImplicit false

universe u_1 u_2 u_3

theorem gym_calib_082 : ∀ {C : Type u_3} [inst : CategoryTheory.Category.{u_2, u_3} C] (P : CategoryTheory.ObjectProperty C) (κ : Cardinal.{u_1}), P ≤ P.colimitsCardinalClosure κ :=
by norm_num

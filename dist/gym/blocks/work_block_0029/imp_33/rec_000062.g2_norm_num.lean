import Mathlib.Order.UpperLower.Principal
import Mathlib.Tactic.Linarith
import Mathlib.Tactic.Ring

set_option maxHeartbeats 400000
set_option autoImplicit false

universe u_1

theorem gym_calib_062 : ∀ {α : Type u_1} [inst : Preorder α] (a : α), ↑(UpperSet.Ici a) = Set.Ici a :=
by norm_num

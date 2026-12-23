import Mathlib.SetTheory.Cardinal.EventuallyConst
import Mathlib.Tactic.Linarith
import Mathlib.Tactic.Ring

set_option maxHeartbeats 400000
set_option autoImplicit false

universe u_1 u_2

theorem gym_calib_115 : ∀ {α : Type u_1} {β : Type u_2} [inst : LinearOrder α] [inst_1 : PartialOrder β] {f : α → β}, Monotone f → Cardinal.lift.{u_1, u_2} (Cardinal.mk β) < Cardinal.lift.{u_2, u_1} (Order.cof α) → Filter.EventuallyConst f Filter.atTop :=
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

#print axioms gym_calib_115

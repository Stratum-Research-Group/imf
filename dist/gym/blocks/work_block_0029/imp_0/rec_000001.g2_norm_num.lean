import Mathlib.Order.Heyting.Basic
import Mathlib.Tactic.Linarith
import Mathlib.Tactic.Ring

set_option maxHeartbeats 400000
set_option autoImplicit false

universe u_1 u_2

theorem gym_calib_001 : ∀ {α : Type u_1} {β : Type u_2} [inst : HImp α] [inst_1 : HImp β] (a b : α × β), (a ⇨ b).2 = a.2 ⇨ b.2 :=
by norm_num

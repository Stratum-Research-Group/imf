import Mathlib.SetTheory.Cardinal.EventuallyConst
import Mathlib.Tactic.Linarith
import Mathlib.Tactic.Ring

set_option maxHeartbeats 400000
set_option autoImplicit false

universe u_1 u_2

theorem gym_calib_114 : ∀ {α : Type u_1} {β : Type u_2} [inst : LinearOrder α] [inst_1 : PartialOrder β] {f : α → β} [Nonempty α], Monotone f → ¬IsCofinal (Set.range (Set.rangeSplitting f)) → Filter.EventuallyConst f Filter.atTop :=
by norm_num

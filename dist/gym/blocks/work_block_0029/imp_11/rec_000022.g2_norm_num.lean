import Mathlib.GroupTheory.Coset.Defs
import Mathlib.Tactic.Linarith
import Mathlib.Tactic.Ring

set_option maxHeartbeats 400000
set_option autoImplicit false

universe u_1

theorem gym_calib_022 : ∀ {α : Type u_1} [inst : Group α] (s : Subgroup α), ⇑(QuotientGroup.leftRel s) = fun x y => x⁻¹ * y ∈ s :=
by norm_num

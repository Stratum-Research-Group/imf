import Mathlib.Data.Part
import Mathlib.Tactic.Linarith
import Mathlib.Tactic.Ring

set_option maxHeartbeats 400000
set_option autoImplicit false

universe u_1

theorem gym_calib_151 : ∀ {α : Type u_1} (o : Part α) [inst : Decidable o.Dom], o.toOption.isSome = Bool.true ↔ o.Dom :=
by norm_num

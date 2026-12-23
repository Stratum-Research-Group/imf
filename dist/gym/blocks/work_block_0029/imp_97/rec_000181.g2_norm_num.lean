import Mathlib.Data.Rel.Separated
import Mathlib.Tactic.Linarith
import Mathlib.Tactic.Ring

set_option maxHeartbeats 400000
set_option autoImplicit false

universe u_1

theorem gym_calib_181 : ∀ {X : Type u_1} {R : SetRel X X}, R.IsSeparated ∅ :=
by norm_num

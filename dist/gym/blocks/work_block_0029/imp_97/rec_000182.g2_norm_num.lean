import Mathlib.Data.Rel.Separated
import Mathlib.Tactic.Linarith
import Mathlib.Tactic.Ring

set_option maxHeartbeats 400000
set_option autoImplicit false

universe u_1

theorem gym_calib_182 : ∀ {X : Type u_1} {R : SetRel X X} {x : X}, R.IsSeparated {x} :=
by norm_num

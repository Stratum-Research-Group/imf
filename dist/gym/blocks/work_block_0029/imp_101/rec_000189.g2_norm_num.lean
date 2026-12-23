import Mathlib.Algebra.Group.Semiconj.Defs
import Mathlib.Tactic.Linarith
import Mathlib.Tactic.Ring

set_option maxHeartbeats 400000
set_option autoImplicit false

universe u_1

theorem gym_calib_189 : ∀ {S : Type u_1} [inst : Mul S] {a x y : S}, SemiconjBy a x y → a * x = y * a :=
by norm_num

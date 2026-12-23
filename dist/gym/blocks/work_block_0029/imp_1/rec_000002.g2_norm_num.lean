import Mathlib.Algebra.CharP.Defs
import Mathlib.Tactic.Linarith
import Mathlib.Tactic.Ring

set_option maxHeartbeats 400000
set_option autoImplicit false

universe u_1

theorem gym_calib_002 : ∀ {R : Type u_1} [inst : AddMonoidWithOne R] (p : ℕ) [CharP R p] {q : ℕ}, p = q → CharP R q :=
by norm_num

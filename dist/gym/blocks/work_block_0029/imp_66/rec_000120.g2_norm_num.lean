import Mathlib.Combinatorics.KatonaCircle
import Mathlib.Tactic.Linarith
import Mathlib.Tactic.Ring

set_option maxHeartbeats 400000
set_option autoImplicit false

universe u_1

theorem gym_calib_120 : ∀ {X : Type u_1} [inst : Fintype X] [inst_1 : DecidableEq X], Fintype.card (Numbering X) = (Fintype.card X).factorial :=
by norm_num

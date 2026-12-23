import Mathlib.LinearAlgebra.Matrix.GeneralLinearGroup.Defs
import Mathlib.Tactic.Linarith
import Mathlib.Tactic.Ring

set_option maxHeartbeats 400000
set_option autoImplicit false

universe u_1 u_2

theorem gym_calib_172 : ∀ {n : Type u_1} {α : Type u_2} [inst : Semiring α] [inst_1 : DecidableEq n] [inst_2 : Fintype n] (r : α), (∀ (r' : α), Commute r r') → ∀ (M : Matrix n n α), Commute ((Matrix.scalar n) r) M :=
by norm_num

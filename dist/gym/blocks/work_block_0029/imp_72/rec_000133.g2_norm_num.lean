import Mathlib.Data.Fin.Pigeonhole
import Mathlib.Tactic.Linarith
import Mathlib.Tactic.Ring

set_option maxHeartbeats 400000
set_option autoImplicit false

theorem gym_calib_133 : ∀ {m n : ℕ} (f : Fin m ↪ Fin n), m ≤ n :=
by norm_num

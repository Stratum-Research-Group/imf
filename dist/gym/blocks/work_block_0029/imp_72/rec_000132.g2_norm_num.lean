import Mathlib.Data.Fin.Pigeonhole
import Mathlib.Tactic.Linarith
import Mathlib.Tactic.Ring

set_option maxHeartbeats 400000
set_option autoImplicit false

theorem gym_calib_132 : ∀ {m n : ℕ} (f : Fin m → Fin n), Function.Injective f → m ≤ n :=
by norm_num

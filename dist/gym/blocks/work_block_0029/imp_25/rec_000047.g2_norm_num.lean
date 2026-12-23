import Mathlib.MeasureTheory.Order.UpperLower
import Mathlib.Tactic.Linarith
import Mathlib.Tactic.Ring

set_option maxHeartbeats 400000
set_option autoImplicit false

universe u_1

theorem gym_calib_047 : ∀ {ι : Type u_1} [inst : Fintype ι] {s : Set (ι → ℝ)}, IsUpperSet s → MeasureTheory.MeasureSpace.volume (frontier s) = 0 :=
by norm_num

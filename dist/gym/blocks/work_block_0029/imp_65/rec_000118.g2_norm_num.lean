import Mathlib.MeasureTheory.Measure.Typeclasses.ZeroOne
import Mathlib.Tactic.Linarith
import Mathlib.Tactic.Ring

set_option maxHeartbeats 400000
set_option autoImplicit false

universe u_1

theorem gym_calib_118 : ∀ {α : Type u_1} {mα : MeasurableSpace α} (μ : MeasureTheory.Measure α) [MeasureTheory.IsZeroOneMeasure μ] (s : Set α), μ s = 0 ∨ μ s = 1 :=
by norm_num

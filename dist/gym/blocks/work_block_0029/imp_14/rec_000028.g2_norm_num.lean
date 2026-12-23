import Mathlib.MeasureTheory.MeasurableSpace.Defs
import Mathlib.Tactic.Linarith
import Mathlib.Tactic.Ring

set_option maxHeartbeats 400000
set_option autoImplicit false

universe u_1

theorem gym_calib_028 : ∀ {α : Type u_1} {s : Set α} {m : MeasurableSpace α}, MeasurableSet s → MeasurableSet sᶜ :=
by norm_num

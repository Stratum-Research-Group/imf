import Mathlib.MeasureTheory.Covering.OneDim
import Mathlib.Tactic.Linarith
import Mathlib.Tactic.Ring

set_option maxHeartbeats 400000
set_option autoImplicit false

theorem gym_calib_140 : ∀ {x y : ℝ}, x < y → Set.Icc x y ∈ (IsUnifLocDoublingMeasure.vitaliFamily MeasureTheory.MeasureSpace.volume 1).setsAt x :=
by
  first
  | assumption
  | rfl
  | simp_all
  | omega
  | linarith
  | ring
  | decide
  | norm_num
  | aesop

#print axioms gym_calib_140

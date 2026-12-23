import Mathlib.Analysis.Asymptotics.ExpGrowth
import Mathlib.Tactic.Linarith
import Mathlib.Tactic.Ring

set_option maxHeartbeats 400000
set_option autoImplicit false

theorem gym_calib_105 : ∀ {u : ℕ → ENNReal}, ExpGrowth.expGrowthSup u = LinearGrowth.linearGrowthSup (ENNReal.log ∘ u) :=
by norm_num

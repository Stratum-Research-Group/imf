import Mathlib.Analysis.Asymptotics.ExpGrowth
import Mathlib.Tactic.Linarith
import Mathlib.Tactic.Ring

set_option maxHeartbeats 400000
set_option autoImplicit false

theorem gym_calib_104 : ∀ {u : ℕ → ENNReal}, ExpGrowth.expGrowthInf u = LinearGrowth.linearGrowthInf (ENNReal.log ∘ u) :=
by norm_num

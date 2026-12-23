import Mathlib.Probability.BrownianMotion.GaussianProjectiveFamily
import Mathlib.Tactic.Linarith
import Mathlib.Tactic.Ring

set_option maxHeartbeats 400000
set_option autoImplicit false

theorem gym_calib_067 : ∀ {I : Finset NNReal} (s t : ↥I), ProbabilityTheory.BrownianReal.covMatrix I s t = ↑(Min.min ↑s ↑t) :=
by norm_num

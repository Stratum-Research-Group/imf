import Mathlib.Probability.BrownianMotion.GaussianProjectiveFamily
import Mathlib.Tactic.Linarith
import Mathlib.Tactic.Ring

set_option maxHeartbeats 400000
set_option autoImplicit false

theorem gym_calib_068 : ∀ {I J : Finset NNReal} (hJI : J ⊆ I), ((ProbabilityTheory.BrownianReal.covMatrix I).submatrix (fun i => ⟨↑i, ⋯⟩) fun i => ⟨↑i, ⋯⟩) = ProbabilityTheory.BrownianReal.covMatrix J :=
by sorry

import Mathlib.Analysis.SpecialFunctions.Exponential
import Mathlib.Tactic.Linarith
import Mathlib.Tactic.Ring

set_option maxHeartbeats 400000
set_option autoImplicit false

universe u_1 u_2

theorem gym_calib_039 : ∀ {𝕂 : Type u_1} {𝔸 : Type u_2} [inst : NontriviallyNormedField 𝕂] [inst_1 : NormedRing 𝔸] [CharZero 𝕂] [inst_3 : NormedAlgebra 𝕂 𝔸] [CompleteSpace 𝔸], 0 < (NormedSpace.expSeries 𝕂 𝔸).radius → HasStrictFDerivAt NormedSpace.exp 1 0 :=
by sorry

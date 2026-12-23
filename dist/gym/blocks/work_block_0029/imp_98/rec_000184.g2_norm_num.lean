import Mathlib.RingTheory.Valuation.DiscreteValuativeRel
import Mathlib.Tactic.Linarith
import Mathlib.Tactic.Ring

set_option maxHeartbeats 400000
set_option autoImplicit false

universe u_1

theorem gym_calib_184 : ∀ {R : Type u_1} [inst : Ring R] [inst_1 : ValuativeRel R] (v : Valuation R (WithZero (Multiplicative ℤ))) [v.Compatible], ValuativeRel.IsDiscrete R :=
by norm_num

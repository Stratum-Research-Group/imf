import Mathlib.RingTheory.Valuation.DiscreteValuativeRel
import Mathlib.Tactic.Linarith
import Mathlib.Tactic.Ring

set_option maxHeartbeats 400000
set_option autoImplicit false

universe u_1

theorem gym_calib_183 : ∀ {R : Type u_1} [inst : Semiring R] [inst_1 : ValuativeRel R], Nonempty (ValuativeRel.ValueGroupWithZero R ≃*o WithZero (Multiplicative ℤ)) ↔ ValuativeRel.IsDiscrete R ∧ ValuativeRel.IsNontrivial R ∧ MulArchimedean (ValuativeRel.ValueGroupWithZero R) :=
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

#print axioms gym_calib_183

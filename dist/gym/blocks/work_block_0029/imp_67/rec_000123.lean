import Mathlib.Topology.EMetricSpace.PairReduction
import Mathlib.Tactic.Linarith
import Mathlib.Tactic.Ring

set_option maxHeartbeats 400000
set_option autoImplicit false

universe u_1

theorem gym_calib_123 : ∀ {T : Type u_1} [inst : PseudoEMetricSpace T] {a c : ENNReal} {V : Finset T} {t : T}, 1 < a → 1 ≤ PairReduction.logSizeRadius t V a c :=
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

#print axioms gym_calib_123

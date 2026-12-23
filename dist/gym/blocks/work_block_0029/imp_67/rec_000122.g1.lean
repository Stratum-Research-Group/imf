import Mathlib.Topology.EMetricSpace.PairReduction
import Mathlib.Tactic.Linarith
import Mathlib.Tactic.Ring

set_option maxHeartbeats 400000
set_option autoImplicit false

universe u_1

theorem gym_calib_122 : ∀ {T : Type u_1} [inst : PseudoEMetricSpace T] {a : ENNReal} (t : T) (V : Finset T), 1 < a → ∀ (c : ENNReal), ∃ r, 1 ≤ r ∧ ↑{x ∈ V | EDist.edist t x ≤ ↑r * c}.card ≤ a ^ r :=
by sorry

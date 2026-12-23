import Mathlib.Combinatorics.SimpleGraph.Coloring.EdgeLabeling
import Mathlib.Tactic.Linarith
import Mathlib.Tactic.Ring

set_option maxHeartbeats 400000
set_option autoImplicit false

universe u_1 u_2

theorem gym_calib_089 : ∀ {V : Type u_1} {K : Type u_2} [inst : DecidableEq V] [inst_1 : Fintype V] [inst_2 : Fintype K], Fintype.card (SimpleGraph.TopEdgeLabeling V K) = Fintype.card K ^ (Fintype.card V).choose 2 :=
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

#print axioms gym_calib_089

import Mathlib.Topology.List
import Mathlib.Tactic.Linarith
import Mathlib.Tactic.Ring

set_option maxHeartbeats 400000
set_option autoImplicit false

universe u_1

theorem gym_calib_043 : ∀ {α : Type u_1} [inst : TopologicalSpace α] (as : List α), nhds as = Traversable.traverse nhds as :=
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

#print axioms gym_calib_043

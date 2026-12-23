import Mathlib.Combinatorics.SimpleGraph.Coloring.EdgeLabeling
import Mathlib.Tactic.Linarith
import Mathlib.Tactic.Ring

set_option maxHeartbeats 400000
set_option autoImplicit false

universe u_1 u_2

theorem gym_calib_090 : ∀ {V : Type u_1} {G : SimpleGraph V} {K : Type u_2} (C : G.EdgeLabeling K) (x y : V) (h : G.Adj x y), C.get x y h = C ⟨s(x, y), h⟩ :=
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

#print axioms gym_calib_090

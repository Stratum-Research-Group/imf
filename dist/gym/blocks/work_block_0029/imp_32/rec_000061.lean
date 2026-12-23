import Mathlib.LinearAlgebra.Dimension.ErdosKaplansky
import Mathlib.Tactic.Linarith
import Mathlib.Tactic.Ring

set_option maxHeartbeats 400000
set_option autoImplicit false

universe u_1 u_2

theorem gym_calib_061 : ∀ {K : Type u_1} [inst : DivisionRing K] {ι : Type u_2} [hι : Infinite ι], Module.rank K (ι → K) = Cardinal.mk (ι → K) :=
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

#print axioms gym_calib_061

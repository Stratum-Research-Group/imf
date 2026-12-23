import Mathlib.CategoryTheory.Sites.CoverLifting
import Mathlib.Tactic.Linarith
import Mathlib.Tactic.Ring

set_option maxHeartbeats 400000
set_option autoImplicit false

universe u_1 u_2 u_3 u_4

theorem gym_calib_069 : ∀ {C : Type u_2} [inst : CategoryTheory.Category.{u_1, u_2} C] {D : Type u_4} [inst_1 : CategoryTheory.Category.{u_3, u_4} D] (G : CategoryTheory.Functor C D) (J : CategoryTheory.GrothendieckTopology C) (K : CategoryTheory.GrothendieckTopology D) [G.IsCocontinuous J K] {U : C} {S : CategoryTheory.Sieve (G.obj U)}, S ∈ K (G.obj U) → CategoryTheory.Sieve.functorPullback G S ∈ J U :=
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

#print axioms gym_calib_069

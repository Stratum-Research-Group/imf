import Mathlib.CategoryTheory.Limits.Preorder
import Mathlib.Tactic.Linarith
import Mathlib.Tactic.Ring

set_option maxHeartbeats 400000
set_option autoImplicit false

universe u_1 u_2 u_3

theorem gym_calib_178 : ∀ {C : Type u_2} [inst : Preorder C] {J : Type u_3} [inst_1 : CategoryTheory.Category.{u_1, u_3} J] (F : CategoryTheory.Functor J C) {c : CategoryTheory.Limits.Cone F} (h : CategoryTheory.Limits.IsLimit c), IsGLB (Set.range F.obj) c.pt :=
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

#print axioms gym_calib_178

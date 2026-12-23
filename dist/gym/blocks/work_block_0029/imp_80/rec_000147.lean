import Mathlib.CategoryTheory.Shift.Quotient
import Mathlib.Tactic.Linarith
import Mathlib.Tactic.Ring

set_option maxHeartbeats 400000
set_option autoImplicit false

universe u_1 u_2 u_3

theorem gym_calib_147 : ∀ {C : Type u_2} [inst : CategoryTheory.Category.{u_1, u_2} C] (r : HomRel C) (A : Type u_3) [inst_1 : AddMonoid A] [inst_2 : CategoryTheory.HasShift C A] [inst_3 : r.IsCompatibleWithShift A] (X : C) (n : A), (CategoryTheory.shiftFunctor (CategoryTheory.Quotient r) n).obj ((CategoryTheory.Quotient.functor r).obj X) = (CategoryTheory.Quotient.functor r).obj ((CategoryTheory.shiftFunctor C n).obj X) :=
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

#print axioms gym_calib_147

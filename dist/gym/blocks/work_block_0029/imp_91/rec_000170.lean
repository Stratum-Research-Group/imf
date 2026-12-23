import Mathlib.RingTheory.HopfAlgebra.Convolution
import Mathlib.Tactic.Linarith
import Mathlib.Tactic.Ring

set_option maxHeartbeats 400000
set_option autoImplicit false

universe u_1 u_2

theorem gym_calib_170 : ∀ {R : Type u_1} {A : Type u_2} [inst : CommSemiring R] [inst_1 : Semiring A] [inst_2 : HopfAlgebra R A] (a b : A), (HopfAlgebraStruct.antipode R) (a * b) = (HopfAlgebraStruct.antipode R) b * (HopfAlgebraStruct.antipode R) a :=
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

#print axioms gym_calib_170

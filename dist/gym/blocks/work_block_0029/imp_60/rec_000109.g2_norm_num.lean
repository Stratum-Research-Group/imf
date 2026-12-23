import Mathlib.Algebra.MonoidAlgebra.Division
import Mathlib.Tactic.Linarith
import Mathlib.Tactic.Ring

set_option maxHeartbeats 400000
set_option autoImplicit false

universe u_1 u_2

theorem gym_calib_109 : ∀ {k : Type u_1} {G : Type u_2} [inst : Semiring k] [inst_1 : AddCommMonoid G] [inst_2 : IsCancelAdd G] (g : G) (x : AddMonoidAlgebra k G) (g' : G), (x.divOf g).coeff g' = x.coeff (g + g') :=
by norm_num

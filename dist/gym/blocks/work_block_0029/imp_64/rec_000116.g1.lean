import Mathlib.Algebra.Lie.Weights.Cartan
import Mathlib.Tactic.Linarith
import Mathlib.Tactic.Ring

set_option maxHeartbeats 400000
set_option autoImplicit false

universe u_1 u_2

theorem gym_calib_116 : ∀ {R : Type u_1} {L : Type u_2} [inst : CommRing R] [inst_1 : LieRing L] [inst_2 : LieAlgebra R L] [inst_3 : LieRing.IsNilpotent L], LieAlgebra.rootSpace ⊤ 0 = ⊤ :=
by sorry

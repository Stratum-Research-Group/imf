import Mathlib.LinearAlgebra.Matrix.Echelon.Decomposition
import Mathlib.Tactic.Linarith
import Mathlib.Tactic.Ring

set_option maxHeartbeats 400000
set_option autoImplicit false

universe u_1 u_2 u_3

theorem gym_calib_106 : ∀ {m : Type u_1} [inst : Fintype m] [inst_1 : LinearOrder m] {n : Type u_2} [inst_2 : Fintype n] [inst_3 : LinearOrder n] {R : Type u_3} [inst_4 : CommRing R] [IsDomain R] {A : Matrix m n R} (cert : Echelon.Decomposition A), A.rank = {i | cert.pivot i ≠ ⊤}.card :=
by sorry

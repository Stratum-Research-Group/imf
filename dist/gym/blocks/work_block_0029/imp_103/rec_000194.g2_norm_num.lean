import Mathlib.NumberTheory.Height.Projectivization
import Mathlib.Tactic.Linarith
import Mathlib.Tactic.Ring

set_option maxHeartbeats 400000
set_option autoImplicit false

universe u_1 u_2

theorem gym_calib_194 : ∀ {K : Type u_1} [inst : Field K] [inst_1 : Height.AdmissibleAbsValues K] {ι : Type u_2} [inst_2 : Finite ι] {x : ι → K} (hx : x ≠ 0), (Projectivization.mk K x hx).logHeight = Height.logHeight x :=
by norm_num

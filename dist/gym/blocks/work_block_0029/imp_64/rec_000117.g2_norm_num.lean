import Mathlib.Algebra.Lie.Weights.Cartan
import Mathlib.Tactic.Linarith
import Mathlib.Tactic.Ring

set_option maxHeartbeats 400000
set_option autoImplicit false

universe u_1 u_2

theorem gym_calib_117 : ∀ {R : Type u_1} {L : Type u_2} [inst : CommRing R] [inst_1 : LieRing L] [inst_2 : LieAlgebra R L] (H : LieSubalgebra R L) [inst_3 : LieRing.IsNilpotent ↥H] (χ : ↥H → R), LieSubmodule.comap H.incl' (LieAlgebra.rootSpace H χ) = LieModule.genWeightSpace (↥H) χ :=
by norm_num

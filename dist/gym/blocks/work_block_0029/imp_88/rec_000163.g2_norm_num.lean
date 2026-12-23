import Mathlib.RingTheory.Ideal.IsPrincipal
import Mathlib.Tactic.Linarith
import Mathlib.Tactic.Ring

set_option maxHeartbeats 400000
set_option autoImplicit false

universe u_1

theorem gym_calib_163 : ∀ {R : Type u_1} [inst : CommRing R] {I : Ideal R}, I ∈ Ideal.isPrincipalSubmonoid R ↔ Submodule.IsPrincipal I :=
by norm_num

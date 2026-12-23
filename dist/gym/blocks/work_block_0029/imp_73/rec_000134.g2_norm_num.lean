import Mathlib.NumberTheory.EllipticDivisibilitySequence
import Mathlib.Tactic.Linarith
import Mathlib.Tactic.Ring

set_option maxHeartbeats 400000
set_option autoImplicit false

universe u_1

theorem gym_calib_134 : ∀ {R : Type u_1} [inst : CommRing R] (W : ℤ → R) (a : ℤ), IsEllipticNet.atom W a a = W a * W 0 :=
by norm_num

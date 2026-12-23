import Mathlib.NumberTheory.ModularForms.Basic
import Mathlib.Tactic.Linarith
import Mathlib.Tactic.Ring

set_option maxHeartbeats 400000
set_option autoImplicit false

theorem gym_calib_055 : ∀ {f : UpperHalfPlane → ℂ}, MDiff f → ∀ (k : ℤ) (g : GL (Fin 2) ℝ), MDiff (SlashAction.map k g f) :=
by sorry

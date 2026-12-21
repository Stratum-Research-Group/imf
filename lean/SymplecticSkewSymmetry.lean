import Mathlib
import Mathlib.LinearAlgebra.BilinearForm.Basic

namespace IMF.SymplecticSkewSymmetry

/-!
# Alternating Bilinear Forms Are Skew-Symmetric
-/

set_option linter.unusedSectionVars false

variable {V : Type*} [AddCommGroup V] [Module ℝ V]

/-- A bilinear alternating 2-form `ω` satisfying `ω u u = 0`. -/
structure SymplecticForm (ω : V → V → ℝ) where
  add_left : ∀ u v w, ω (u + v) w = ω u w + ω v w
  add_right : ∀ u v w, ω u (v + w) = ω u v + ω u w
  smul_left : ∀ (c : ℝ) u v, ω (c • u) v = c * ω u v
  smul_right : ∀ (c : ℝ) u v, ω u (c • v) = c * ω u v
  alternating : ∀ u, ω u u = 0

/-- Expanding `ω (u + v) (u + v) = 0` shows `ω u v = - ω v u`. -/
theorem symplectic_skew_symmetric (ω : V → V → ℝ) (hω : SymplecticForm ω) (u v : V) :
    ω u v = - ω v u := by
  have h := hω.alternating (u + v)
  rw [hω.add_left, hω.add_right, hω.add_right] at h
  rw [hω.alternating u, hω.alternating v, zero_add, add_zero] at h
  exact eq_neg_of_add_eq_zero_left h

#print axioms symplectic_skew_symmetric

end IMF.SymplecticSkewSymmetry

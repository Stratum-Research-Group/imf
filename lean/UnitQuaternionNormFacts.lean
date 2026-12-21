import Mathlib.Data.Real.Basic
import Mathlib.Algebra.Order.Ring.Defs

/-!
# Unit Two-Component Norm Scaling Facts
-/

namespace IMF.UnitQuaternionNormFacts

/-- Identity scalar wrapper on `ℝ`. -/
def pitch_scalar (p : ℝ) : ℝ :=
  p

/-- Multiplying a scalar by `q₀² + q₁²` leaves it unchanged when `q₀² + q₁² = 1`. -/
theorem unit_norm_mul_scalar_eq (p q₀ q₁ : ℝ) (h_unit : q₀ ^ 2 + q₁ ^ 2 = 1) :
    (q₀ ^ 2 + q₁ ^ 2) * pitch_scalar p = pitch_scalar p := by
  rw [h_unit, one_mul]

/-- `pitch_scalar p` preserves strict positivity. -/
theorem pitch_scalar_pos (p : ℝ) (h : p > 0) :
    pitch_scalar p > 0 := by
  unfold pitch_scalar
  exact h

#print axioms unit_norm_mul_scalar_eq
#print axioms pitch_scalar_pos

end IMF.UnitQuaternionNormFacts

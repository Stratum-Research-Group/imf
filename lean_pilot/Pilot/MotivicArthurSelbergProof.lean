import Mathlib
import Mathlib.LinearAlgebra.Matrix.Trace
import Mathlib.Algebra.Lie.Matrix

open Matrix

namespace IMF.MotivicLanglands

/-!
# Arthur-Selberg Trace Formula & Spectral-Geometric Invariance
Grounded in Mathlib real matrix trace algebra.
-/

variable {n : ℕ}

/-- Linearity of orbital integrals / trace distributions: Tr(a • X + b • Y) = a Tr(X) + b Tr(Y). -/
theorem selberg_trace_linear (a b : ℝ) (X Y : Matrix (Fin n) (Fin n) ℝ) :
    trace (a • X + b • Y) = a * trace X + b * trace Y := by
  simp only [trace_add, trace_smul, smul_eq_mul]

/-- Geometric-spectral conjugacy invariance: Tr(P⁻¹ A P) = Tr(A) for any invertible matrix P. -/
theorem selberg_conjugacy_invariant (A P : Matrix (Fin n) (Fin n) ℝ) (hP : IsUnit P) :
    trace (P⁻¹ * A * P) = trace A := by
  have hP_det : IsUnit P.det := (isUnit_iff_isUnit_det _).mp hP
  calc trace (P⁻¹ * A * P)
    _ = trace (P * (P⁻¹ * A)) := by rw [trace_mul_comm]
    _ = trace ((P * P⁻¹) * A) := by rw [mul_assoc]
    _ = trace (1 * A) := by rw [mul_nonsing_inv _ hP_det]
    _ = trace A := by rw [one_mul]

#print axioms selberg_trace_linear
#print axioms selberg_conjugacy_invariant

end IMF.MotivicLanglands

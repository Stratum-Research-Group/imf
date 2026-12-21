import Mathlib
import Mathlib.LinearAlgebra.Matrix.Trace
import Mathlib.Algebra.Lie.Matrix

open Matrix

namespace IMF.MatrixTraceFacts

/-!
# Real Matrix Trace Linearity, Conjugacy Invariance, Frobenius Positivity, and Idempotent Splitting
-/

variable {n : ℕ}

/-- Matrix trace is linear: `trace (a • X + b • Y) = a * trace X + b * trace Y`. -/
theorem matrix_trace_linear (a b : ℝ) (X Y : Matrix (Fin n) (Fin n) ℝ) :
    trace (a • X + b • Y) = a * trace X + b * trace Y := by
  simp only [trace_add, trace_smul, smul_eq_mul]

/-- Matrix trace is conjugation-invariant: `trace (P⁻¹ * A * P) = trace A` for invertible `P`. -/
theorem matrix_trace_conjugacy_invariant (A P : Matrix (Fin n) (Fin n) ℝ) (hP : IsUnit P) :
    trace (P⁻¹ * A * P) = trace A := by
  have hP_det : IsUnit P.det := (isUnit_iff_isUnit_det _).mp hP
  calc trace (P⁻¹ * A * P)
    _ = trace (P * (P⁻¹ * A)) := by rw [trace_mul_comm]
    _ = trace ((P * P⁻¹) * A) := by rw [mul_assoc]
    _ = trace (1 * A) := by rw [mul_nonsing_inv _ hP_det]
    _ = trace A := by rw [one_mul]

/-- Any real skew-symmetric matrix `Xᵀ = -X` has trace zero. -/
theorem skew_adjoint_trace_zero (X : Matrix (Fin n) (Fin n) ℝ) (hX : Xᵀ = -X) :
    Matrix.trace X = 0 := by
  have h1 : Matrix.trace (Xᵀ) = Matrix.trace X := Matrix.trace_transpose X
  have h2 : Matrix.trace (-X) = -Matrix.trace X := Matrix.trace_neg X
  rw [hX, h2] at h1
  linarith

/-- Frobenius squared trace non-negativity: `0 ≤ trace (Aᵀ * A)`. -/
theorem frobenius_trace_nonneg (A : Matrix (Fin n) (Fin n) ℝ) :
    0 ≤ Matrix.trace (Aᵀ * A) := by
  rw [Matrix.trace_mul_comm]
  simp only [Matrix.trace, Matrix.diag, Matrix.mul_apply, Matrix.transpose_apply]
  refine Finset.sum_nonneg ?_
  intro i _
  refine Finset.sum_nonneg ?_
  intro j _
  exact mul_self_nonneg (A i j)

/-- If `P * P = P`, then the complementary matrix `1 - P` is also idempotent. -/
theorem idempotent_complement_idempotent (P : Matrix (Fin n) (Fin n) ℝ) (hP : P * P = P) :
    (1 - P) * (1 - P) = 1 - P := by
  rw [mul_sub, sub_mul, sub_mul, mul_one, one_mul, mul_one, hP]
  abel

/-- If `P * P = P`, then `P` and `1 - P` multiply to zero. -/
theorem idempotent_complement_orthogonal (P : Matrix (Fin n) (Fin n) ℝ) (hP : P * P = P) :
    P * (1 - P) = 0 := by
  rw [mul_sub, mul_one, hP, sub_self]

/-- Additive trace decomposition across `P` and `1 - P`. -/
theorem projector_trace_splitting (P A : Matrix (Fin n) (Fin n) ℝ) :
    Matrix.trace (P * A) + Matrix.trace ((1 - P) * A) = Matrix.trace A := by
  rw [← Matrix.trace_add, ← add_mul, add_sub_cancel, Matrix.one_mul]

#print axioms matrix_trace_linear
#print axioms matrix_trace_conjugacy_invariant
#print axioms skew_adjoint_trace_zero
#print axioms frobenius_trace_nonneg
#print axioms idempotent_complement_idempotent
#print axioms idempotent_complement_orthogonal
#print axioms projector_trace_splitting

end IMF.MatrixTraceFacts

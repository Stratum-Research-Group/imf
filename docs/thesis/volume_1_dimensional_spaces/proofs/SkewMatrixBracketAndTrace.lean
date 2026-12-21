import Mathlib

open Matrix

/-!
# Skew-Symmetric Matrix Commutator Closure and Trace Zero

Proves that for real skew-symmetric matrices (`Aᵀ = -A`, `Bᵀ = -B`):
1. `skew_bracket_skew`: `(A * B - B * A)ᵀ = -(A * B - B * A)`.
2. `skew_trace_zero`: `Matrix.trace A = 0`.
-/

theorem skew_bracket_skew {n : ℕ} (A B : Matrix (Fin n) (Fin n) ℝ)
    (hA : Aᵀ = -A) (hB : Bᵀ = -B) :
    (A * B - B * A)ᵀ = -(A * B - B * A) := by
  rw [transpose_sub, transpose_mul, transpose_mul, hA, hB]
  simp only [neg_mul, mul_neg, neg_neg]
  abel

theorem skew_trace_zero {n : ℕ} (A : Matrix (Fin n) (Fin n) ℝ)
    (hA : Aᵀ = -A) : Matrix.trace A = 0 := by
  have h1 : Matrix.trace Aᵀ = Matrix.trace (-A) := by rw [hA]
  rw [Matrix.trace_transpose, Matrix.trace_neg] at h1
  linarith

#print axioms skew_bracket_skew
#print axioms skew_trace_zero

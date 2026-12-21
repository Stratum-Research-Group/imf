import Mathlib

open Matrix

/-!
# Matrix Commutator Jacobi Identity and Trace Cancellation

Defines the associative matrix commutator `bracket A B = A * B - B * A` on
`Matrix (Fin n) (Fin n) ℝ` and proves the Jacobi identity and `trace (bracket A B) = 0`.
-/

def bracket {n : ℕ} (A B : Matrix (Fin n) (Fin n) ℝ) : Matrix (Fin n) (Fin n) ℝ :=
  A * B - B * A

theorem matrix_bracket_jacobi {n : ℕ} (A B C : Matrix (Fin n) (Fin n) ℝ) :
    bracket A (bracket B C) + bracket B (bracket C A) + bracket C (bracket A B) = 0 := by
  unfold bracket
  simp only [mul_sub, sub_mul, mul_assoc]
  abel

theorem matrix_bracket_trace_zero {n : ℕ} (A B : Matrix (Fin n) (Fin n) ℝ) :
    Matrix.trace (bracket A B) = 0 := by
  unfold bracket
  rw [Matrix.trace_sub, Matrix.trace_mul_comm]
  ring

#print axioms matrix_bracket_jacobi
#print axioms matrix_bracket_trace_zero

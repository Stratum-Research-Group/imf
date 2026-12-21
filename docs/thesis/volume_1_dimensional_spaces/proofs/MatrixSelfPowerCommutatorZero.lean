import Mathlib
import MatrixCommutatorJacobi

open Matrix

/-!
# Matrix Commutator With Its Own Square and Natural Powers Vanishes
-/

theorem commutator_self_sq_zero {n : ℕ} (A : Matrix (Fin n) (Fin n) ℝ) :
    bracket A (A * A) = 0 := by
  unfold bracket
  rw [mul_assoc, sub_self]

theorem commutator_self_pow_zero {n : ℕ} (A : Matrix (Fin n) (Fin n) ℝ) (k : ℕ) :
    bracket A (A ^ k) = 0 := by
  unfold bracket
  rw [← Commute.eq (Commute.pow_right (Commute.refl A) k), sub_self]

#print axioms commutator_self_sq_zero
#print axioms commutator_self_pow_zero

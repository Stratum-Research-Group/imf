import Mathlib

open Matrix

/-!
# Idempotent Matrix Complement Identities

For an idempotent matrix `P * P = P` (not necessarily symmetric):
1. `idempotent_sub_idempotent`: `(1 - P) * (1 - P) = 1 - P`.
2. `idempotent_complement_split`: `P *ᵥ x + (1 - P) *ᵥ x = x`.
3. `idempotent_mul_complement_zero`: `P * (1 - P) = 0`.
4. `complement_mul_idempotent_zero`: `(1 - P) * P = 0`.
-/

theorem idempotent_sub_idempotent {n : ℕ} (P : Matrix (Fin n) (Fin n) ℝ) (hP : P * P = P) :
    (1 - P) * (1 - P) = 1 - P := by
  calc (1 - P) * (1 - P) = 1 * (1 - P) - P * (1 - P) := by rw [sub_mul]
    _ = (1 - P) - (P * 1 - P * P) := by rw [one_mul, mul_sub]
    _ = (1 - P) - (P - P) := by rw [mul_one, hP]
    _ = 1 - P := by rw [sub_self, sub_zero]

theorem idempotent_complement_split {n : ℕ} (P : Matrix (Fin n) (Fin n) ℝ) (x : Fin n → ℝ) :
    P *ᵥ x + (1 - P) *ᵥ x = x := by
  rw [← add_mulVec, add_sub_cancel, one_mulVec]

theorem idempotent_mul_complement_zero {n : ℕ} (P : Matrix (Fin n) (Fin n) ℝ) (hP : P * P = P) :
    P * (1 - P) = 0 := by
  rw [mul_sub, mul_one, hP, sub_self]

theorem complement_mul_idempotent_zero {n : ℕ} (P : Matrix (Fin n) (Fin n) ℝ) (hP : P * P = P) :
    (1 - P) * P = 0 := by
  rw [sub_mul, one_mul, hP, sub_self]

#print axioms idempotent_sub_idempotent
#print axioms idempotent_complement_split
#print axioms idempotent_mul_complement_zero
#print axioms complement_mul_idempotent_zero

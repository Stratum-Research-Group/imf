import Mathlib

/-!
# Orthogonal Matrix Dot-Product Isometry and Natural Sum Bounds
-/

namespace IMF.NormIsometryAndNatBounds

open Matrix

/-- Real orthogonal matrix isometry: if `Uᵀ * U = 1`, then `(U *ᵥ x) ⬝ᵥ (U *ᵥ x) = x ⬝ᵥ x`. -/
theorem orthogonal_matrix_dot_isometry {n : ℕ} (U : Matrix (Fin n) (Fin n) ℝ)
    (hU : Uᵀ * U = 1) (x : Fin n → ℝ) :
    (U *ᵥ x) ⬝ᵥ (U *ᵥ x) = x ⬝ᵥ x := by
  rw [Matrix.dotProduct_mulVec, ← Matrix.mulVec_transpose, Matrix.mulVec_mulVec, hU, Matrix.one_mulVec]

/-- Sum of two natural numbers. -/
def natSumPair (a b : Nat) : Nat :=
  a + b

/-- `a ≤ a + b` on natural numbers. -/
theorem nat_le_add_right_pair (a b : Nat) :
    a ≤ natSumPair a b := by
  simp [natSumPair]

/-- If `a + b ≤ B_max`, then `a ≤ B_max`. -/
theorem nat_left_le_of_sum_le (a b B_max : Nat) (h_bounded : natSumPair a b ≤ B_max) :
    a ≤ B_max :=
  Nat.le_trans (nat_le_add_right_pair a b) h_bounded

/-- `E1 + E2 ≥ E1` on natural numbers. -/
theorem nat_add_ge_left (E1 E2 : Nat) :
    E1 + E2 ≥ E1 := by
  omega

/-- Equality preserves upper bounds `≤ B_max`. -/
theorem nat_le_iff_of_eq (E_old E_new B_max : Nat) (h_eq : E_new = E_old) :
    E_old ≤ B_max ↔ E_new ≤ B_max := by
  rw [h_eq]

#print axioms orthogonal_matrix_dot_isometry
#print axioms nat_le_add_right_pair
#print axioms nat_left_le_of_sum_le

end IMF.NormIsometryAndNatBounds

import Mathlib

/-!
# Matrix Skew-Symmetrization, Orthogonal Norm Preservation, and Elementary Nat Identities
-/

namespace IMF.MatrixNormFacts

open Matrix

/-- For any real square matrix `G`, `G - Gᵀ` is skew-symmetric. -/
theorem matrix_sub_transpose_skew {n : ℕ} (G : Matrix (Fin n) (Fin n) ℝ) :
    (G - Gᵀ)ᵀ = -(G - Gᵀ) := by
  simp [Matrix.transpose_sub, Matrix.transpose_transpose]

/-- Orthogonal transformation `Uᵀ * U = 1` preserves Euclidean dot-product norm squared. -/
theorem orthogonal_norm_preservation_real {n : ℕ} (U : Matrix (Fin n) (Fin n) ℝ)
    (hU : Uᵀ * U = 1) (x : Fin n → ℝ) :
    (U *ᵥ x) ⬝ᵥ (U *ᵥ x) = x ⬝ᵥ x := by
  rw [dotProduct_mulVec, ← mulVec_transpose, mulVec_mulVec, hU, one_mulVec]

theorem nat_add_comm_id (a b : Nat) :
    a + b = b + a := Nat.add_comm a b

theorem nat_one_mul_id (v : Nat) :
    1 * v = v := Nat.one_mul v

theorem nat_eq_one_le_one (u : Nat) (h_u : u = 1) :
    u ≤ 1 := by rw [h_u]

theorem nat_mul_one_id (x : Nat) :
    x * 1 = x := Nat.mul_one x

#print axioms matrix_sub_transpose_skew
#print axioms orthogonal_norm_preservation_real

end IMF.MatrixNormFacts

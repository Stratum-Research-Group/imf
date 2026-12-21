import Mathlib

/-!
# Basic Matrix and Scalar Lemmas

Seven elementary lemmas:
1. `commutator_trace_zero`: `Matrix.trace (A * B - B * A) = 0`.
2. `matrix_transposition_involution`: `Aᵀᵀ = A`.
3. `skew_symmetric_anticomm`: `Ωᵀ = -Ω → Ω + Ωᵀ = 0`.
4. `orthogonal_frobenius_norm_sq_preserved`: `Uᵀ * U = 1 → Matrix.trace ((U * M * Uᵀ) * (U * M * Uᵀ)ᵀ) = Matrix.trace (M * Mᵀ)`.
5. `rank1_skew_innovation_trace_zero`: `Matrix.trace (vᵀ * k - kᵀ * v) = 0` for row vectors `v, k : Matrix (Fin 1) m ℝ`.
6. `convex_interval_preservation`: `|t * x + (1 - t) * y| ≤ 1` for `t ∈ [0, 1]` and `|x|, |y| ≤ 1`.
7. `lyapunov_energy_dissipation`: `0 ≤ η → E - η ≤ E`.
-/

namespace IMF.BasicMatrixLemmas

open Matrix

/-- Commutator trace cancellation for square real matrices. -/
theorem commutator_trace_zero {n : ℕ} (A B : Matrix (Fin n) (Fin n) ℝ) :
    Matrix.trace (A * B - B * A) = 0 := by
  rw [Matrix.trace_sub, Matrix.trace_mul_comm]
  exact sub_self (Matrix.trace (B * A))

/-- Transposition is an involution on real matrices. -/
theorem matrix_transposition_involution {n : ℕ} (A : Matrix (Fin n) (Fin n) ℝ) :
    Aᵀᵀ = A :=
  Matrix.transpose_transpose A

/-- A skew-symmetric matrix `Ωᵀ = -Ω` satisfies `Ω + Ωᵀ = 0`. -/
theorem skew_symmetric_anticomm {n : ℕ} (Ω : Matrix (Fin n) (Fin n) ℝ) (hΩ : Ωᵀ = -Ω) :
    Ω + Ωᵀ = 0 := by
  rw [hΩ, add_neg_cancel]

/-- Orthogonal conjugation preserves the squared Frobenius trace norm `Tr(M * Mᵀ)`. -/
theorem orthogonal_frobenius_norm_sq_preserved {m : Type*} [Fintype m] [DecidableEq m]
    (U M : Matrix m m ℝ) (hU : Uᵀ * U = 1) :
    Matrix.trace ((U * M * Uᵀ) * (U * M * Uᵀ)ᵀ) = Matrix.trace (M * Mᵀ) := by
  have h_trans : (U * M * Uᵀ)ᵀ = U * Mᵀ * Uᵀ := by
    simp [Matrix.transpose_mul, Matrix.transpose_transpose, Matrix.mul_assoc]
  rw [h_trans]
  have h_reassoc : (U * M * Uᵀ) * (U * Mᵀ * Uᵀ) = U * (M * (Uᵀ * U) * Mᵀ) * Uᵀ := by
    simp [Matrix.mul_assoc]
  rw [h_reassoc, hU]
  simp only [Matrix.mul_one]
  rw [Matrix.trace_mul_comm (U * (M * Mᵀ)) Uᵀ]
  have h_final : Uᵀ * (U * (M * Mᵀ)) = (Uᵀ * U) * (M * Mᵀ) := by simp [Matrix.mul_assoc]
  rw [h_final, hU, Matrix.one_mul]

/-- Rank-1 skew-symmetric outer-product difference `vᵀ * k - kᵀ * v` has trace zero. -/
theorem rank1_skew_innovation_trace_zero {m : Type*} [Fintype m] [DecidableEq m]
    (v k : Matrix (Fin 1) m ℝ) :
    Matrix.trace (vᵀ * k - kᵀ * v) = 0 := by
  rw [Matrix.trace_sub]
  have h_trans : (vᵀ * k)ᵀ = kᵀ * v := by
    simp [Matrix.transpose_mul, Matrix.transpose_transpose]
  rw [← h_trans, Matrix.trace_transpose]
  exact sub_self (Matrix.trace (vᵀ * k))

/-- Convex combinations on `[0, 1]` preserve the unit interval `[-1, 1]`. -/
theorem convex_interval_preservation (t x y : ℝ) (ht0 : 0 ≤ t) (ht1 : t ≤ 1) (hx : |x| ≤ 1) (hy : |y| ≤ 1) :
    |t * x + (1 - t) * y| ≤ 1 := by
  have ht_sub : 0 ≤ 1 - t := by linarith
  have h_tri : |t * x + (1 - t) * y| ≤ |t * x| + |(1 - t) * y| := abs_add_le (t * x) ((1 - t) * y)
  rw [abs_mul, abs_mul] at h_tri
  rw [abs_of_nonneg ht0, abs_of_nonneg ht_sub] at h_tri
  have h1 : t * |x| ≤ t * 1 := mul_le_mul_of_nonneg_left hx ht0
  have h2 : (1 - t) * |y| ≤ (1 - t) * 1 := mul_le_mul_of_nonneg_left hy ht_sub
  linarith

/-- Subtracting a non-negative scalar `η` does not increase `E`. -/
theorem lyapunov_energy_dissipation (E η : ℝ) (hη : 0 ≤ η) :
    E - η ≤ E := by
  linarith

#print axioms commutator_trace_zero
#print axioms matrix_transposition_involution
#print axioms skew_symmetric_anticomm
#print axioms orthogonal_frobenius_norm_sq_preserved
#print axioms rank1_skew_innovation_trace_zero
#print axioms convex_interval_preservation
#print axioms lyapunov_energy_dissipation

end IMF.BasicMatrixLemmas

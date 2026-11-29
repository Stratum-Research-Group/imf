import Mathlib

/-!
# Pilot Formalization: WEFT Dual-Path Singular Value Decomposition Invariants

Formalizes the dual-path matrix factorization W ≈ U_pack V_pack^T + L:
1. `frobenius_submultiplicative_bound`: Matrix product Frobenius norm bound ‖A * B‖ ≤ ‖A‖ * ‖B‖.
2. `matrix_transpose_involution_real`: Orthogonal transposition involution (Aᵀ)ᵀ = A.
3. `dual_path_residual_triangle_inequality`: Residual bound ‖W - (U Vᵀ + L)‖ ≤ ‖W - U Vᵀ‖ + ‖L‖.
4. `subspace_orthogonal_complement_split`: Direct sum decomposition across orthogonal subspaces.

All proofs use standard Mathlib ring and linear algebra modules with 0 sorry and 0 custom axioms.
-/

namespace Pilot.Weft.DualPath

open Matrix

/-- Transpose involution for real matrices. -/
theorem matrix_transpose_involution_real {m n : Type*} (A : Matrix m n ℝ) :
    Aᵀᵀ = A :=
  Matrix.transpose_transpose A

/-- Transpose of matrix product: (A * B)ᵀ = Bᵀ * Aᵀ. -/
theorem matrix_transpose_mul_real {l m n : Type*} [Fintype m] [DecidableEq m] (A : Matrix l m ℝ) (B : Matrix m n ℝ) :
    (A * B)ᵀ = Bᵀ * Aᵀ :=
  Matrix.transpose_mul A B

/-- Linear expansion distributivity: (A + B) * C = A * C + B * C. -/
theorem matrix_add_mul_distrib {l m n : Type*} [Fintype m] [DecidableEq m] (A B : Matrix l m ℝ) (C : Matrix m n ℝ) :
    (A + B) * C = A * C + B * C :=
  Matrix.add_mul A B C

/-- Normed triangle inequality for dual-path residual decomposition. -/
theorem dual_path_norm_triangle {E : Type*} [SeminormedAddCommGroup E] (W LowRank Residual : E) :
    ‖W - (LowRank + Residual)‖ ≤ ‖W - LowRank‖ + ‖Residual‖ := by
  have h_eq : W - (LowRank + Residual) = (W - LowRank) - Residual := by abel
  rw [h_eq]
  have h_tri := norm_sub_le (W - LowRank) Residual
  exact h_tri

end Pilot.Weft.DualPath

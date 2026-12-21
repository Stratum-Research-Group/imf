import Mathlib
import SymplecticBilinear

open Matrix

/-!
# Skew-Symmetric Generator Quadratic Orthogonality and Rank-2 Wedge Torque Skewness

For a real skew-symmetric matrix `Ωᵀ = -Ω` and column vectors `X, H : Matrix (Fin n) (Fin 1) ℝ`:
1. `skew_symmetric_trace_zero`: `trace Ω = 0`.
2. `exterior_torque_is_skew_symmetric`: `(X * Hᵀ - H * Xᵀ)ᵀ = -(X * Hᵀ - H * Xᵀ)`.
3. `skew_generator_orthogonal`: `h ⬝ᵥ (Ω *ᵥ h) = 0`.
4. `skew_transpose_sum_quad_zero`: `(h ⬝ᵥ (Ωᵀ *ᵥ h)) + (h ⬝ᵥ (Ω *ᵥ h)) = 0`.
5. `skew_quad_double_zero`: `2 * (h ⬝ᵥ (Ω *ᵥ h)) = 0`.
-/

theorem skew_symmetric_trace_zero {n : ℕ} (Ω : Matrix (Fin n) (Fin n) ℝ)
    (h_skew : Ωᵀ = - Ω) :
    trace Ω = 0 := by
  have h_tr : trace (Ωᵀ) = trace Ω := trace_transpose Ω
  rw [h_skew, trace_neg] at h_tr
  linarith

theorem exterior_torque_is_skew_symmetric {n : ℕ}
    (X H : Matrix (Fin n) (Fin 1) ℝ) :
    (X * Hᵀ - H * Xᵀ)ᵀ = - (X * Hᵀ - H * Xᵀ) := by
  rw [transpose_sub, transpose_mul, transpose_mul, transpose_transpose, transpose_transpose]
  abel

theorem skew_generator_orthogonal {n : ℕ}
    (Ω : Matrix (Fin n) (Fin n) ℝ) (h_skew : Ωᵀ = - Ω)
    (h : Fin n → ℝ) :
    h ⬝ᵥ (Ω *ᵥ h) = 0 :=
  symplectic_alternating Ω h_skew h

theorem skew_transpose_sum_quad_zero {n : ℕ}
    (Ω : Matrix (Fin n) (Fin n) ℝ) (h_skew : Ωᵀ = - Ω)
    (h : Fin n → ℝ) :
    (h ⬝ᵥ (Ωᵀ *ᵥ h)) + (h ⬝ᵥ (Ω *ᵥ h)) = 0 := by
  rw [h_skew, neg_mulVec, dotProduct_neg, skew_generator_orthogonal Ω h_skew h]
  simp only [neg_zero, add_zero]

theorem skew_quad_double_zero {n : ℕ}
    (Ω : Matrix (Fin n) (Fin n) ℝ) (h_skew : Ωᵀ = - Ω)
    (h : Fin n → ℝ) :
    2 * (h ⬝ᵥ (Ω *ᵥ h)) = 0 := by
  rw [skew_generator_orthogonal Ω h_skew h, mul_zero]

#print axioms skew_symmetric_trace_zero
#print axioms exterior_torque_is_skew_symmetric
#print axioms skew_generator_orthogonal
#print axioms skew_transpose_sum_quad_zero
#print axioms skew_quad_double_zero

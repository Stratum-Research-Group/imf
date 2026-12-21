import Mathlib

open Matrix

/-!
# Linear Hyperplane Reflection Normal Reversal, Involution, and Dot-Product Isometry

For `α : Fin n → ℝ` with `α ⬝ᵥ α ≠ 0`, defines the reflection
`hyperplane_reflection α x = x - (2 * (x ⬝ᵥ α) / (α ⬝ᵥ α)) • α` and proves:
1. `hyperplane_reflection_normal`: `s_α(α) = -α`.
2. `hyperplane_reflection_orthogonal`: `x ⬝ᵥ α = 0 → s_α(x) = x`.
3. `hyperplane_reflection_involutive`: `s_α(s_α(x)) = x`.
4. `hyperplane_reflection_isometry`: `(s_α x) ⬝ᵥ (s_α y) = x ⬝ᵥ y`.
-/

noncomputable def hyperplane_reflection {n : ℕ} (α x : Fin n → ℝ) : Fin n → ℝ :=
  x - ((2 * (x ⬝ᵥ α) / (α ⬝ᵥ α)) • α)

theorem hyperplane_reflection_normal {n : ℕ} (α : Fin n → ℝ) (hα : α ⬝ᵥ α ≠ 0) :
    hyperplane_reflection α α = - α := by
  unfold hyperplane_reflection
  have h_div : 2 * (α ⬝ᵥ α) / (α ⬝ᵥ α) = 2 :=
    mul_div_cancel_right₀ 2 hα
  rw [h_div]
  ext i
  simp only [Pi.sub_apply, Pi.smul_apply, Pi.neg_apply, smul_eq_mul]
  ring

theorem hyperplane_reflection_orthogonal {n : ℕ} (α x : Fin n → ℝ) (h_orth : x ⬝ᵥ α = 0) :
    hyperplane_reflection α x = x := by
  unfold hyperplane_reflection
  rw [h_orth]
  simp only [mul_zero, zero_div, zero_smul, sub_zero]

theorem hyperplane_reflection_involutive {n : ℕ} (α x : Fin n → ℝ) (hα : α ⬝ᵥ α ≠ 0) :
    hyperplane_reflection α (hyperplane_reflection α x) = x := by
  unfold hyperplane_reflection
  have h_dot : (x - ((2 * (x ⬝ᵥ α) / (α ⬝ᵥ α)) • α)) ⬝ᵥ α = - (x ⬝ᵥ α) := by
    rw [sub_dotProduct, smul_dotProduct]
    simp only [smul_eq_mul]
    have h_cancel : 2 * (x ⬝ᵥ α) / (α ⬝ᵥ α) * (α ⬝ᵥ α) = 2 * (x ⬝ᵥ α) :=
      div_mul_cancel₀ (2 * (x ⬝ᵥ α)) hα
    rw [h_cancel]
    ring
  rw [h_dot]
  have h_scalar : 2 * (- (x ⬝ᵥ α)) / (α ⬝ᵥ α) = - (2 * (x ⬝ᵥ α) / (α ⬝ᵥ α)) := by
    ring
  rw [h_scalar, neg_smul, sub_neg_eq_add]
  ext i
  simp only [Pi.add_apply, Pi.sub_apply]
  ring

theorem hyperplane_reflection_isometry {n : ℕ} (α x y : Fin n → ℝ) (hα : α ⬝ᵥ α ≠ 0) :
    (hyperplane_reflection α x) ⬝ᵥ (hyperplane_reflection α y) = x ⬝ᵥ y := by
  unfold hyperplane_reflection
  rw [sub_dotProduct, dotProduct_sub, dotProduct_sub]
  simp only [smul_dotProduct, dotProduct_smul, smul_eq_mul]
  have h_symm : α ⬝ᵥ y = y ⬝ᵥ α := dotProduct_comm α y
  rw [h_symm]
  have h_cancel : 2 * (x ⬝ᵥ α) / (α ⬝ᵥ α) * (α ⬝ᵥ α) = 2 * (x ⬝ᵥ α) :=
    div_mul_cancel₀ (2 * (x ⬝ᵥ α)) hα
  rw [h_cancel]
  ring

#print axioms hyperplane_reflection_normal
#print axioms hyperplane_reflection_orthogonal
#print axioms hyperplane_reflection_involutive
#print axioms hyperplane_reflection_isometry

import Mathlib

open Matrix

/-!
# Euclidean Affine Hyperplane Reflection Involution and Isometry

For `α : Fin n → ℝ` with `α ⬝ᵥ α ≠ 0` and scalar offset `c : ℝ`, defines the
reflection `s_{α, c}(x) = x - (2 * (x ⬝ᵥ α - c) / (α ⬝ᵥ α)) • α` across the
affine hyperplane `{x | x ⬝ᵥ α = c}` and proves:
1. `affine_reflection_hyperplane_fixed`: `x ⬝ᵥ α = c → s_{α, c}(x) = x`.
2. `affine_reflection_involutive`: `s_{α, c}(s_{α, c}(x)) = x`.
3. `affine_reflection_diff`: `s_{α, c}(x) - s_{α, c}(y)` equals the linear reflection of `x - y`.
4. `affine_reflection_isometry`: Euclidean squared distance `(x - y) ⬝ᵥ (x - y)` is preserved.
-/

noncomputable def affine_reflection {n : ℕ} (α : Fin n → ℝ) (c : ℝ) (x : Fin n → ℝ) : Fin n → ℝ :=
  x - ((2 * (x ⬝ᵥ α - c) / (α ⬝ᵥ α)) • α)

theorem affine_reflection_hyperplane_fixed {n : ℕ} (α : Fin n → ℝ) (c : ℝ) (x : Fin n → ℝ)
    (h_wall : x ⬝ᵥ α = c) :
    affine_reflection α c x = x := by
  unfold affine_reflection
  rw [h_wall]
  simp only [sub_self, mul_zero, zero_div, zero_smul, sub_zero]

theorem affine_reflection_involutive {n : ℕ} (α : Fin n → ℝ) (c : ℝ) (x : Fin n → ℝ)
    (hα : α ⬝ᵥ α ≠ 0) :
    affine_reflection α c (affine_reflection α c x) = x := by
  unfold affine_reflection
  have h_dot : (x - ((2 * (x ⬝ᵥ α - c) / (α ⬝ᵥ α)) • α)) ⬝ᵥ α - c = - (x ⬝ᵥ α - c) := by
    rw [sub_dotProduct, smul_dotProduct]
    simp only [smul_eq_mul]
    have h_cancel : 2 * (x ⬝ᵥ α - c) / (α ⬝ᵥ α) * (α ⬝ᵥ α) = 2 * (x ⬝ᵥ α - c) :=
      div_mul_cancel₀ (2 * (x ⬝ᵥ α - c)) hα
    rw [h_cancel]
    ring
  rw [h_dot]
  have h_scalar : 2 * (- (x ⬝ᵥ α - c)) / (α ⬝ᵥ α) = - (2 * (x ⬝ᵥ α - c) / (α ⬝ᵥ α)) := by
    ring
  rw [h_scalar, neg_smul, sub_neg_eq_add]
  ext i
  simp only [Pi.add_apply, Pi.sub_apply]
  ring

theorem affine_reflection_diff {n : ℕ} (α : Fin n → ℝ) (c : ℝ) (x y : Fin n → ℝ) :
    affine_reflection α c x - affine_reflection α c y =
      (x - y) - ((2 * ((x - y) ⬝ᵥ α) / (α ⬝ᵥ α)) • α) := by
  unfold affine_reflection
  ext i
  simp only [Pi.sub_apply, Pi.smul_apply, smul_eq_mul, sub_dotProduct]
  ring

theorem affine_reflection_isometry {n : ℕ} (α : Fin n → ℝ) (c : ℝ) (x y : Fin n → ℝ)
    (hα : α ⬝ᵥ α ≠ 0) :
    (affine_reflection α c x - affine_reflection α c y) ⬝ᵥ
      (affine_reflection α c x - affine_reflection α c y) =
    (x - y) ⬝ᵥ (x - y) := by
  rw [affine_reflection_diff]
  simp only [sub_dotProduct, dotProduct_sub, smul_dotProduct, dotProduct_smul, smul_eq_mul]
  have h_cancel : 2 * (x ⬝ᵥ α - y ⬝ᵥ α) / (α ⬝ᵥ α) * (α ⬝ᵥ α) = 2 * (x ⬝ᵥ α - y ⬝ᵥ α) :=
    div_mul_cancel₀ (2 * (x ⬝ᵥ α - y ⬝ᵥ α)) hα
  rw [h_cancel]
  have h1 : α ⬝ᵥ x = x ⬝ᵥ α := dotProduct_comm α x
  have h2 : α ⬝ᵥ y = y ⬝ᵥ α := dotProduct_comm α y
  rw [h1, h2]
  ring

#print axioms affine_reflection_hyperplane_fixed
#print axioms affine_reflection_involutive
#print axioms affine_reflection_diff
#print axioms affine_reflection_isometry

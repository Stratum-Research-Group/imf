import Mathlib

open Finset

/-!
# Real Absolute-Value Multiplicativity and Finite Product of Multiplicative Maps

Proves `|x * y| = |x| * |y|`, `|x⁻¹| = |x|⁻¹` on `ℝ`, and finite product
multiplicativity `∏ i ∈ s, f i (x * y) = (∏ i ∈ s, f i x) * (∏ i ∈ s, f i y)`
for any finite family of multiplicative functions `f : ι → ℝ → ℝ`.
-/

theorem real_abs_mul (x y : ℝ) : |x * y| = |x| * |y| :=
  abs_mul x y

theorem real_abs_inv (x : ℝ) : |x⁻¹| = |x|⁻¹ :=
  abs_inv x

theorem finset_multiplicative_prod_mul {ι : Type*} (s : Finset ι) (f : ι → ℝ → ℝ)
    (hf : ∀ i ∈ s, ∀ a b : ℝ, f i (a * b) = f i a * f i b) (x y : ℝ) :
    (∏ i ∈ s, f i (x * y)) = (∏ i ∈ s, f i x) * (∏ i ∈ s, f i y) := by
  have h_eq : (∏ i ∈ s, f i (x * y)) = ∏ i ∈ s, (f i x * f i y) := by
    apply Finset.prod_congr rfl
    intro i hi
    exact hf i hi x y
  rw [h_eq, Finset.prod_mul_distrib]

theorem abs_mul_finset_prod_multiplicative {ι : Type*} (s : Finset ι) (f : ι → ℝ → ℝ)
    (hf : ∀ i ∈ s, ∀ a b : ℝ, f i (a * b) = f i a * f i b) (x y : ℝ) :
    (|x * y| * (∏ i ∈ s, f i (x * y))) =
      (|x| * (∏ i ∈ s, f i x)) * (|y| * (∏ i ∈ s, f i y)) := by
  rw [real_abs_mul x y, finset_multiplicative_prod_mul s f hf x y]
  ring

#print axioms real_abs_mul
#print axioms real_abs_inv
#print axioms finset_multiplicative_prod_mul
#print axioms abs_mul_finset_prod_multiplicative

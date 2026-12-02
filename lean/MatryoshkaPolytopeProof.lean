import Mathlib
import Mathlib.Analysis.Convex.Basic
import Mathlib.Analysis.Convex.Combination
import Mathlib.Analysis.InnerProductSpace.Basic

namespace IMF.Polytope

/-!
# Matryoshka Polytope Nesting & Barycentric Convex Combination
Grounded in Mathlib convex analysis and normed vector spaces.
-/

set_option linter.unusedSectionVars false

variable {V : Type*} [NormedAddCommGroup V] [NormedSpace ℝ V]

/-- A convex combination of two vectors resides strictly within any convex set containing them. -/
theorem matryoshka_convex_combination_mem {s : Set V} (hs : Convex ℝ s)
    {x y : V} (hx : x ∈ s) (hy : y ∈ s) {a b : ℝ} (ha : 0 ≤ a) (hb : 0 ≤ b) (hab : a + b = 1) :
    a • x + b • y ∈ s :=
  hs hx hy ha hb hab

/-- Nested Polytope Embedding: If Polytope S₁ is a subset of S₂, any convex state in S₁ resides in S₂. -/
theorem matryoshka_nested_containment {s₁ s₂ : Set V} (h_sub : s₁ ⊆ s₂)
    {x : V} (hx : x ∈ s₁) :
    x ∈ s₂ :=
  h_sub hx

/-- Norm bound on convex combinations in a normed space: ‖a • x + b • y‖ ≤ a‖x‖ + b‖y‖. -/
theorem matryoshka_convex_norm_bound (x y : V) {a b : ℝ} (ha : 0 ≤ a) (hb : 0 ≤ b) :
    ‖a • x + b • y‖ ≤ a * ‖x‖ + b * ‖y‖ := by
  have h := norm_add_le (a • x) (b • y)
  rw [norm_smul, norm_smul, Real.norm_of_nonneg ha, Real.norm_of_nonneg hb] at h
  exact h

#print axioms matryoshka_convex_combination_mem
#print axioms matryoshka_nested_containment
#print axioms matryoshka_convex_norm_bound

end IMF.Polytope

import Mathlib
import Mathlib.LinearAlgebra.BilinearForm.Basic

namespace IMF.BilinearFormExpansion

/-!
# Quadratic Sum Expansion for a Symmetric Bilinear Pairing
-/

set_option linter.unusedSectionVars false

variable {V : Type*} [AddCommGroup V] [Module ℝ V]

/-- Symmetric additive pairing on an `ℝ`-module `V`. -/
structure SymmetricAdditiveForm (B : V → V → ℝ) where
  symm : ∀ u v, B u v = B v u
  add_left : ∀ u v w, B (u + v) w = B u w + B v w
  add_right : ∀ u v w, B u (v + w) = B u v + B u w

/-- Binomial expansion `B(u + v, u + v) = B(u, u) + 2 * B(u, v) + B(v, v)`. -/
theorem bilinear_sum_self_expansion (B : V → V → ℝ) (hB : SymmetricAdditiveForm B) (u v : V) :
    B (u + v) (u + v) = B u u + 2 * B u v + B v v := by
  rw [hB.add_left, hB.add_right, hB.add_right]
  have h_symm : B v u = B u v := hB.symm v u
  rw [h_symm]
  ring

#print axioms bilinear_sum_self_expansion

end IMF.BilinearFormExpansion

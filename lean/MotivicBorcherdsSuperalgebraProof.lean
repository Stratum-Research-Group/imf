import Mathlib
import Mathlib.Algebra.Lie.Basic
import Mathlib.LinearAlgebra.BilinearForm.Basic

namespace IMF.Borcherds

/-!
# Borcherds Lie Superalgebras & Generalized Kac-Moody Root Pairings
Grounded in Mathlib Lie algebras and bilinear pairings.
-/

set_option linter.unusedSectionVars false

variable {V : Type*} [AddCommGroup V] [Module ℝ V]

/-- A Generalized Kac-Moody / Borcherds Cartan bilinear matrix is symmetric and bilinear. -/
structure BorcherdsBilinearForm (B : V → V → ℝ) where
  symm : ∀ u v, B u v = B v u
  add_left : ∀ u v w, B (u + v) w = B u w + B v w
  add_right : ∀ u v w, B u (v + w) = B u v + B u w

/-- Real imaginary roots and Weyl vectors satisfy bilinear expansion:
    B(ρ + α, ρ + α) = B(ρ, ρ) + 2 B(ρ, α) + B(α, α). -/
theorem borcherds_norm_expansion (B : V → V → ℝ) (hB : BorcherdsBilinearForm B) (ρ α : V) :
    B (ρ + α) (ρ + α) = B ρ ρ + 2 * B ρ α + B α α := by
  rw [hB.add_left, hB.add_right, hB.add_right]
  have h_symm : B α ρ = B ρ α := hB.symm α ρ
  rw [h_symm]
  ring

#print axioms borcherds_norm_expansion

end IMF.Borcherds

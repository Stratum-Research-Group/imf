import Mathlib
import Pilot.CayleyOrthogonal

open Matrix

namespace IMF.CayleyFormal

/-!
# Cayley Transform: Real Norm Preservation & Skew-Symmetric Lie SSM Isometry
-/

theorem cayley_inner_product_preservation {n : ℕ} (A : Matrix (Fin n) (Fin n) ℝ) (hA : Aᵀ = -A)
    (x y : Fin n → ℝ) :
    let U : Matrix (Fin n) (Fin n) ℝ := (1 + A)⁻¹ * (1 - A)
    (U *ᵥ x) ⬝ᵥ (U *ᵥ y) = x ⬝ᵥ y := by
  intro U
  have hU_ortho : Uᵀ * U = 1 := cayley_orthogonal A hA
  have h1 : (U *ᵥ x) ⬝ᵥ (U *ᵥ y) = (vecMul (U *ᵥ x) U) ⬝ᵥ y := by
    rw [dotProduct_mulVec]
  have h2 : vecMul (U *ᵥ x) U = (Uᵀ * U) *ᵥ x := by
    rw [← mulVec_transpose, mulVec_mulVec]
  rw [h1, h2, hU_ortho, one_mulVec]

theorem cayley_norm_preservation {n : ℕ} (A : Matrix (Fin n) (Fin n) ℝ) (hA : Aᵀ = -A)
    (x : Fin n → ℝ) :
    let U : Matrix (Fin n) (Fin n) ℝ := (1 + A)⁻¹ * (1 - A)
    (U *ᵥ x) ⬝ᵥ (U *ᵥ x) = x ⬝ᵥ x := by
  intro U
  exact cayley_inner_product_preservation A hA x x

#print axioms cayley_inner_product_preservation
#print axioms cayley_norm_preservation

end IMF.CayleyFormal

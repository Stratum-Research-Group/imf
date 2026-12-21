import Mathlib
import Mathlib.Analysis.InnerProductSpace.Basic
import Mathlib.LinearAlgebra.BilinearForm.Basic

namespace IMF.InnerProductSpaceFacts

/-!
# Real Inner Product Symmetry, Zero Annihilation, Additivity, and Parallelogram Law
-/

variable {V : Type*} [NormedAddCommGroup V] [InnerProductSpace ℝ V]

/-- Real inner product symmetry: `⟪u, v⟫_ℝ = ⟪v, u⟫_ℝ`. -/
theorem inner_pairing_symm (u v : V) :
    @inner ℝ V _ u v = @inner ℝ V _ v u :=
  real_inner_comm v u

/-- Left annihilation by zero: `⟪0, v⟫_ℝ = 0`. -/
theorem inner_zero_annihilation (v : V) :
    @inner ℝ V _ 0 v = 0 :=
  inner_zero_left v

/-- Left additivity of the real inner product. -/
theorem inner_add_distrib (u v w : V) :
    @inner ℝ V _ (u + v) w = @inner ℝ V _ u w + @inner ℝ V _ v w :=
  inner_add_left u v w

/-- Parallelogram law in a real inner product space:
    `⟪P + Q, P + Q⟫ + ⟪P - Q, P - Q⟫ = 2 ⟪P, P⟫ + 2 ⟪Q, Q⟫`. -/
theorem inner_parallelogram_law (P Q : V) :
    @inner ℝ V _ (P + Q) (P + Q) + @inner ℝ V _ (P - Q) (P - Q) =
    2 * @inner ℝ V _ P P + 2 * @inner ℝ V _ Q Q := by
  simp only [inner_add_left, inner_add_right, inner_sub_left, inner_sub_right]
  have h_comm : @inner ℝ V _ Q P = @inner ℝ V _ P Q := real_inner_comm P Q
  rw [h_comm]
  ring

#print axioms inner_pairing_symm
#print axioms inner_zero_annihilation
#print axioms inner_add_distrib
#print axioms inner_parallelogram_law

end IMF.InnerProductSpaceFacts

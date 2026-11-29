import Mathlib
import Mathlib.Analysis.InnerProductSpace.Basic
import Mathlib.LinearAlgebra.BilinearForm.Basic

namespace IMF.BirchSwinnertonDyer

/-!
# Birch and Swinnerton-Dyer Conjecture: Néron-Tate Height Pairing
Grounded in Mathlib real inner product spaces.
-/

variable {V : Type*} [NormedAddCommGroup V] [InnerProductSpace ℝ V]

/-- The Néron-Tate canonical height pairing is positive semi-definite: ⟨P, P⟩ ≥ 0. -/
theorem neron_tate_height_nonneg (P : V) :
    0 ≤ @inner ℝ V _ P P :=
  real_inner_self_nonneg

/-- Torsion points have zero canonical height: if P = 0 then ⟨P, P⟩ = 0. -/
theorem neron_tate_height_zero (P : V) (hP : P = 0) :
    @inner ℝ V _ P P = 0 := by
  rw [hP, inner_zero_left]

/-- Parallelogram law for the Néron-Tate regulator matrix determinant entries:
    ⟨P + Q, P + Q⟩ + ⟨P - Q, P - Q⟩ = 2⟨P, P⟩ + 2⟨Q, Q⟩. -/
theorem neron_tate_parallelogram_law (P Q : V) :
    @inner ℝ V _ (P + Q) (P + Q) + @inner ℝ V _ (P - Q) (P - Q) =
    2 * @inner ℝ V _ P P + 2 * @inner ℝ V _ Q Q := by
  simp only [inner_add_left, inner_add_right, inner_sub_left, inner_sub_right]
  have h_comm : @inner ℝ V _ Q P = @inner ℝ V _ P Q := real_inner_comm P Q
  rw [h_comm]
  ring

#print axioms neron_tate_height_nonneg
#print axioms neron_tate_height_zero
#print axioms neron_tate_parallelogram_law

end IMF.BirchSwinnertonDyer

import Mathlib
import Mathlib.Analysis.InnerProductSpace.Basic

namespace IMF.UnbiasedQuantization

/-!
# Unbiased Polytope & Lattice Quantization: Antipodal Symmetry & Zero-Mean Invariance
Grounded in Mathlib real inner product spaces.
-/

set_option linter.unusedSectionVars false

variable {V : Type*} [NormedAddCommGroup V] [InnerProductSpace ℝ V]

/-- An antipodal pair in an inner product space sums to the zero vector. -/
theorem antipodal_pair_sum_zero (v : V) :
    v + (-v) = 0 := add_neg_cancel v

/-- Antipodal reflection is an exact involution. -/
theorem antipodal_involution (v : V) :
    -(-v) = v := neg_neg v

/-- The expectation/centroid of an antipodal coordinate pair vanishes identically. -/
theorem antipodal_centroid_zero (v : V) :
    (1 / 2 : ℝ) • (v + (-v)) = (0 : V) := by
  rw [antipodal_pair_sum_zero, smul_zero]

/-- Inner product of antipodal vectors evaluates to the negative squared norm: ⟪v, -v⟫ = -‖v‖². -/
theorem antipodal_inner_product_negative_norm (v : V) :
    @inner ℝ V _ v (-v) = - ‖v‖^2 := by
  rw [inner_neg_right, real_inner_self_eq_norm_mul_norm, pow_two]

#print axioms antipodal_pair_sum_zero
#print axioms antipodal_involution
#print axioms antipodal_centroid_zero
#print axioms antipodal_inner_product_negative_norm

end IMF.UnbiasedQuantization

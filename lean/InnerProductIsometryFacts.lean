/-
Copyright (c) 2026 IMF Authors. All rights reserved.
Released under Apache 2.0 license as described in the file LICENSE.
-/
import Mathlib.Analysis.InnerProductSpace.Basic

/-!
# Real Inner Product Symmetry, Linear Isometry Norm Preservation, and Self-Inner-Product
-/

namespace IMF.InnerProductIsometryFacts

variable {E : Type*} [NormedAddCommGroup E] [InnerProductSpace ℝ E]

/-- Real inner product is symmetric: `⟪u, v⟫_ℝ = ⟪v, u⟫_ℝ`. -/
theorem real_inner_symmetric (u v : E) :
    @inner ℝ E _ u v = @inner ℝ E _ v u :=
  (real_inner_comm u v).symm

/-- A linear isometric equivalence preserves vector norms. -/
theorem linear_isometry_preserves_norm (f : E ≃ₗᵢ[ℝ] E) (v : E) :
    ‖f v‖ = ‖v‖ :=
  f.norm_map v

/-- The inner product of a vector with itself equals its squared norm. -/
theorem inner_self_norm_sq (v : E) :
    @inner ℝ E _ v v = ‖v‖ ^ 2 :=
  @inner_self_eq_norm_sq ℝ E _ _ _ v

end IMF.InnerProductIsometryFacts

#print axioms IMF.InnerProductIsometryFacts.real_inner_symmetric
#print axioms IMF.InnerProductIsometryFacts.linear_isometry_preserves_norm
#print axioms IMF.InnerProductIsometryFacts.inner_self_norm_sq

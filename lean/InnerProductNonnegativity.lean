/-
Copyright (c) 2026 IMF Authors. All rights reserved.
Released under Apache 2.0 license as described in the file LICENSE.
-/
import Mathlib.Analysis.InnerProductSpace.Basic

/-!
# Norm Non-Negativity and Positive-Coercive Sum Vanishing in Inner Product Spaces
-/

namespace IMF.InnerProductNonnegativity
set_option linter.unusedSectionVars false

variable {E : Type*} [NormedAddCommGroup E] [InnerProductSpace ℝ E]

/-- The squared norm of any vector is non-negative. -/
theorem inner_sq_nonneg (v : E) :
    0 ≤ ‖v‖ ^ 2 :=
  sq_nonneg ‖v‖

/-- A vector has zero norm if and only if it is the zero vector. -/
theorem norm_eq_zero_iff_zero (v : E) :
    ‖v‖ = 0 ↔ v = 0 :=
  norm_eq_zero

/-- If `A + B = 0` with `0 ≤ A` and `c * ‖v‖² ≤ B` for `0 < c`, then `v = 0`. -/
theorem coercive_nonneg_sum_vanishing (v : E) (A B c : ℝ) (hc : 0 < c)
    (hA : 0 ≤ A) (hB : c * ‖v‖ ^ 2 ≤ B) (hE : A + B = 0) :
    v = 0 := by
  have h_bound : c * ‖v‖ ^ 2 ≤ 0 := by linarith
  have h_sq : ‖v‖ ^ 2 ≤ 0 := by nlinarith
  have h_pos : 0 ≤ ‖v‖ ^ 2 := sq_nonneg ‖v‖
  have h_zero : ‖v‖ ^ 2 = 0 := le_antisymm h_sq h_pos
  have h_norm : ‖v‖ = 0 := sq_eq_zero_iff.mp h_zero
  exact norm_eq_zero.mp h_norm

end IMF.InnerProductNonnegativity

#print axioms IMF.InnerProductNonnegativity.inner_sq_nonneg
#print axioms IMF.InnerProductNonnegativity.norm_eq_zero_iff_zero
#print axioms IMF.InnerProductNonnegativity.coercive_nonneg_sum_vanishing

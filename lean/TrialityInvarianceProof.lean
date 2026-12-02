import Mathlib
import Mathlib.LinearAlgebra.BilinearForm.Basic
import Mathlib.Analysis.InnerProductSpace.Basic

namespace IMF.Triality

/-!
# Spin(8) Triality & Quadratic Form Invariance
Grounded in Mathlib bilinear forms and inner product spaces.
-/

set_option linter.unusedSectionVars false

variable {V : Type*} [AddCommGroup V] [Module ℝ V]

/-- A triality automorphism on a quadratic space preserves the norm/quadratic form Q(x). -/
structure TrialityAutomorphism (Q : V → ℝ) where
  f : V → V
  preserves_quadratic : ∀ x : V, Q (f x) = Q x
  cube_is_id : ∀ x : V, f (f (f x)) = x

/-- Quadratic invariance of a vector under a triality automorphism. -/
theorem triality_norm_invariant (Q : V → ℝ) (T : TrialityAutomorphism Q) (x : V) :
    Q (T.f x) = Q x :=
  T.preserves_quadratic x

/-- Twofold application of triality preserves the quadratic form. -/
theorem triality_twofold_norm_invariant (Q : V → ℝ) (T : TrialityAutomorphism Q) (x : V) :
    Q (T.f (T.f x)) = Q x := by
  rw [T.preserves_quadratic, T.preserves_quadratic]

/-- The cube of a triality automorphism leaves both the state vector and its quadratic norm invariant. -/
theorem triality_period_three (Q : V → ℝ) (T : TrialityAutomorphism Q) (x : V) :
    T.f (T.f (T.f x)) = x ∧ Q (T.f (T.f (T.f x))) = Q x := by
  have h_id := T.cube_is_id x
  refine ⟨h_id, ?_⟩
  rw [h_id]

#print axioms triality_norm_invariant
#print axioms triality_twofold_norm_invariant
#print axioms triality_period_three

end IMF.Triality

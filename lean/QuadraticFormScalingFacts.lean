/-
Copyright (c) 2026 IMF Authors. All rights reserved.
Released under Apache 2.0 license as described in the file LICENSE.
-/
import Mathlib.LinearAlgebra.QuadraticForm.Basic

/-!
# Quadratic Form Negation Invariance and Scalar Homogeneity
-/

namespace IMF.QuadraticFormScalingFacts

variable {R M : Type*} [CommRing R] [AddCommGroup M] [Module R M]

/-- Every quadratic form satisfies `Q (-v) = Q v`. -/
theorem quadratic_form_map_neg (Q : QuadraticForm R M) (v : M) :
    Q (-v) = Q v :=
  Q.map_neg v

/-- Scaling `v` by `s` scales `Q (s • v)` by `s ^ 2`. -/
theorem quadratic_form_map_smul_sq (Q : QuadraticForm R M) (s : R) (v : M) :
    Q (s • v) = s ^ 2 • Q v := by
  rw [Q.map_smul, sq]

end IMF.QuadraticFormScalingFacts

#print axioms IMF.QuadraticFormScalingFacts.quadratic_form_map_neg
#print axioms IMF.QuadraticFormScalingFacts.quadratic_form_map_smul_sq

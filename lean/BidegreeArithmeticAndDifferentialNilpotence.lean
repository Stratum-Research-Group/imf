/-
Copyright (c) 2026 IMF Authors. All rights reserved.
Released under Apache 2.0 license as described in the file LICENSE.
-/
import Mathlib.Algebra.Homology.SpectralObject.SpectralSequence

/-!
# Bidegree Shift Arithmetic and Linear Differential Nilpotence
-/

namespace IMF.BidegreeDifferential

variable {R M : Type*} [CommRing R] [AddCommGroup M] [Module R M]

/-- The bidegree shift `(p + r, q - r + 1)` changes total degree `p + q` by `1`. -/
theorem bidegree_total_degree_shift (p q r : ℤ) :
    let target_p := p + r
    let target_q := q - r + 1
    (target_p + target_q) - (p + q) = 1 := by
  dsimp
  omega

/-- If `d ∘ₗ d = 0` on an `R`-module `M`, then `d (d x) = 0` for all `x`. -/
theorem linear_differential_nilpotent (d : M →ₗ[R] M) (hd : d ∘ₗ d = 0) (x : M) :
    d (d x) = 0 := by
  have h := LinearMap.congr_fun hd x
  exact h

end IMF.BidegreeDifferential

#print axioms IMF.BidegreeDifferential.bidegree_total_degree_shift
#print axioms IMF.BidegreeDifferential.linear_differential_nilpotent

/-
Copyright (c) 2026 IMF Authors. All rights reserved.
Released under Apache 2.0 license as described in the file LICENSE.
-/
import Mathlib.Algebra.Lie.Basic

/-!
# Lie Algebra Bracket Identities and Ring Commutator Jacobi Identity
-/

namespace IMF.LieAlgebraIdentities

variable {R L : Type*} [CommRing R] [LieRing L] [LieAlgebra R L]

/-- The Lie bracket of any element with itself vanishes. -/
theorem lie_bracket_self (x : L) : ⁅x, x⁆ = 0 :=
  lie_self x

/-- The Lie bracket is skew-symmetric. -/
theorem lie_bracket_skew (x y : L) : ⁅x, y⁆ = -⁅y, x⁆ :=
  (lie_skew x y).symm

/-- The Jacobi identity holds in any Lie algebra. -/
theorem lie_jacobi_identity (x y z : L) :
    ⁅x, ⁅y, z⁆⁆ + ⁅y, ⁅z, x⁆⁆ + ⁅z, ⁅x, y⁆⁆ = 0 :=
  lie_jacobi x y z

/-- In any ring `A`, the commutator `a * b - b * a` satisfies the Jacobi identity. -/
theorem ring_commutator_jacobi {A : Type*} [Ring A] (x y z : A) :
    let bracket (a b : A) := a * b - b * a
    bracket x (bracket y z) + bracket y (bracket z x) + bracket z (bracket x y) = 0 := by
  dsimp
  simp only [mul_sub, sub_mul, mul_assoc]
  abel

end IMF.LieAlgebraIdentities

#print axioms IMF.LieAlgebraIdentities.lie_bracket_self
#print axioms IMF.LieAlgebraIdentities.lie_bracket_skew
#print axioms IMF.LieAlgebraIdentities.lie_jacobi_identity
#print axioms IMF.LieAlgebraIdentities.ring_commutator_jacobi

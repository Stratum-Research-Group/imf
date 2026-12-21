/-
Copyright (c) 2026 IMF Authors. All rights reserved.
Released under Apache 2.0 license as described in the file LICENSE.
-/
import Mathlib.Analysis.InnerProductSpace.Basic

/-!
# Commutative Multiplication Identities Over the Reals
-/

namespace IMF.CommutativeRingIdentities

/-- Four-factor associative-commutative rearrangement over `ℝ`. -/
theorem mul_four_interchange (a b c d : ℝ) :
    (a * b) * (c * d) = (a * c) * (b * d) := by
  ring

/-- Commutativity of the first two factors in a triple product over `ℝ`. -/
theorem mul_three_swap_left (a b c : ℝ) :
    a * b * c = b * a * c := by
  ring

/-- Right multiplicative identity `a * 1 = a` over `ℝ`. -/
theorem mul_one_right_real (a : ℝ) :
    a * 1 = a :=
  mul_one a

end IMF.CommutativeRingIdentities

#print axioms IMF.CommutativeRingIdentities.mul_four_interchange
#print axioms IMF.CommutativeRingIdentities.mul_three_swap_left
#print axioms IMF.CommutativeRingIdentities.mul_one_right_real

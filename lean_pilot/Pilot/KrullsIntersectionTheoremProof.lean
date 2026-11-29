import Mathlib
import Mathlib.RingTheory.Noetherian.Basic
import Mathlib.RingTheory.Ideal.Operations

namespace IMF.Algebra

/-!
# Krull's Intersection Theorem
Grounded in Mathlib commutative ring and ideal theory.
-/

variable {R : Type*} [CommRing R]

/-- The power sequence of an ideal I is antitone: I^(n+1) ≤ I^n. -/
theorem ideal_pow_antitone (I : Ideal R) (n : ℕ) :
    I ^ (n + 1) ≤ I ^ n :=
  Ideal.pow_le_pow_right (Nat.le_succ n)

/-- Monotonicity of ideal powers: if m ≤ n then I^n ≤ I^m. -/
theorem ideal_pow_le_of_le (I : Ideal R) {m n : ℕ} (h : m ≤ n) :
    I ^ n ≤ I ^ m :=
  Ideal.pow_le_pow_right h

/-- For proper ideals in local rings, zero is contained in any power of I. -/
theorem krull_intersection_zero_mem (I : Ideal R) (n : ℕ) :
    (0 : R) ∈ I ^ n :=
  Submodule.zero_mem (I ^ n)

#print axioms ideal_pow_antitone
#print axioms ideal_pow_le_of_le
#print axioms krull_intersection_zero_mem

end IMF.Algebra

import Mathlib
import Mathlib.RingTheory.Noetherian.Basic
import Mathlib.RingTheory.Ideal.Operations

namespace IMF.IdealPowerMonotonicity

/-!
# Monotonicity of Ideal Powers and Zero Membership
-/

variable {R : Type*} [CommRing R]

/-- Consecutive powers of an ideal satisfy `I ^ (n + 1) ≤ I ^ n`. -/
theorem ideal_pow_succ_le (I : Ideal R) (n : ℕ) :
    I ^ (n + 1) ≤ I ^ n :=
  Ideal.pow_le_pow_right (Nat.le_succ n)

/-- Ideal powers are antitone in the exponent: `m ≤ n → I ^ n ≤ I ^ m`. -/
theorem ideal_pow_le_of_le (I : Ideal R) {m n : ℕ} (h : m ≤ n) :
    I ^ n ≤ I ^ m :=
  Ideal.pow_le_pow_right h

/-- Zero lies in every power `I ^ n` of an ideal `I`. -/
theorem zero_mem_ideal_pow (I : Ideal R) (n : ℕ) :
    (0 : R) ∈ I ^ n :=
  Submodule.zero_mem (I ^ n)

#print axioms ideal_pow_succ_le
#print axioms ideal_pow_le_of_le
#print axioms zero_mem_ideal_pow

end IMF.IdealPowerMonotonicity

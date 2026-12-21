import Mathlib

/-!
# Equality-Substituted Subspace Dimension Bounds and Two-Term Sum Substitution
-/

theorem self_sub_zero_of_eq (d1 d2 : ℕ) (heq : d1 = d2) :
    d1 - d2 = 0 := by
  rw [heq, Nat.sub_self]

theorem le_trans_of_le_eq (a b c : ℕ) (hab : a ≤ b) (hbc : b = c) :
    a ≤ c := by
  rwa [hbc] at hab

theorem two_part_sum_eq_of_eq (g0 g1 b c : ℕ) (hsum : g0 + g1 = b) (hbc : b = c) :
    g0 + g1 = c := by
  rw [hsum, hbc]

#print axioms self_sub_zero_of_eq
#print axioms le_trans_of_le_eq
#print axioms two_part_sum_eq_of_eq

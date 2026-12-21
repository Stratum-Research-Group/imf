import Mathlib

/-!
# Affine Formula `4 + 3 * d` Lower Bound and Non-Negative Summand Upper Bound
-/

def four_add_three_mul (d : ℕ) : ℕ :=
  4 + 3 * d

theorem four_add_three_mul_at_one :
    four_add_three_mul 1 = 7 :=
  rfl

theorem four_add_three_mul_ge_seven (d : ℕ) (hd : 1 ≤ d) :
    7 ≤ four_add_three_mul d := by
  unfold four_add_three_mul
  omega

theorem left_le_of_add_eq (l1 l2 m : ℕ) (hsum : l1 + l2 = m) :
    l1 ≤ m := by
  omega

theorem two_mul_eq_of_self_add_eq (l m : ℕ) (heq : l + l = m) :
    2 * l = m := by
  omega

#print axioms four_add_three_mul_at_one
#print axioms four_add_three_mul_ge_seven
#print axioms left_le_of_add_eq
#print axioms two_mul_eq_of_self_add_eq

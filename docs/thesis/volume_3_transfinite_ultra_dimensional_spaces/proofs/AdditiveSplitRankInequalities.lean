import Mathlib

/-!
# Natural Additive Split Upper Bounds (`s = a + b`, `r ≤ a → r ≤ s`) and Even Parity
-/

theorem left_le_of_eq_add (s a b : ℕ) (h : s = a + b) :
    a ≤ s := by
  rw [h]
  exact Nat.le_add_right a b

theorem eq_left_of_eq_add_zero (s a b : ℕ) (h : s = a + b) (hb : b = 0) :
    s = a := by
  rw [h, hb, add_zero]

theorem le_sum_of_le_left (r a b s : ℕ) (hr : r ≤ a) (hs : s = a + b) :
    r ≤ s :=
  Nat.le_trans hr (left_le_of_eq_add s a b hs)

theorem even_mod_two_of_eq_two_mul (b k : ℕ) (h : b = 2 * k) :
    b % 2 = 0 := by
  rw [h]
  exact Nat.mul_mod_right 2 k

#print axioms left_le_of_eq_add
#print axioms eq_left_of_eq_add_zero
#print axioms le_sum_of_le_left
#print axioms even_mod_two_of_eq_two_mul

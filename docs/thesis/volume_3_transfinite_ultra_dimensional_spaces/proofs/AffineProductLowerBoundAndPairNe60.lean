import Mathlib

/-!
# Affine Lower Bound `c ≤ d * c + 2 * r` for `1 ≤ d` and `n ∈ {12, 24} → n ≠ 60`
-/

def affine_scaled_sum (d c r : ℕ) : ℕ :=
  d * c + 2 * r

theorem base_le_affine_scaled_sum (d c r : ℕ) (hd : 1 ≤ d) :
    c ≤ affine_scaled_sum d c r := by
  unfold affine_scaled_sum
  have h1 : 1 * c ≤ d * c := Nat.mul_le_mul_right c hd
  omega

theorem twelve_or_twenty_four_ne_sixty (n : ℕ) (h : n = 12 ∨ n = 24) :
    n ≠ 60 := by
  rcases h with rfl | rfl <;> decide

theorem int_mul_self_sub_two_eq_sq_sub_two (x : ℤ) :
    x * x - 2 = x ^ 2 - 2 := by
  ring

#print axioms base_le_affine_scaled_sum
#print axioms twelve_or_twenty_four_ne_sixty
#print axioms int_mul_self_sub_two_eq_sq_sub_two

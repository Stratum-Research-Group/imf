import Mathlib

/-!
# Sum of Anticommuting Square-Zero Ring Elements Squares to Zero

In any associative ring `V`, if `a ^ 2 = 0`, `b ^ 2 = 0`, and `a * b + b * a = 0`,
then `(a + b) ^ 2 = 0`.
-/

theorem anticommuting_square_zero_sum {V : Type*} [Ring V]
    (a b : V)
    (ha : a ^ 2 = 0)
    (hb : b ^ 2 = 0)
    (h_anticomm : a * b + b * a = 0) :
    (a + b) ^ 2 = 0 := by
  rw [pow_two (a + b)]
  rw [add_mul, mul_add, mul_add]
  rw [← pow_two a, ← pow_two b]
  rw [ha, hb]
  rw [zero_add, add_zero]
  exact h_anticomm

#print axioms anticommuting_square_zero_sum

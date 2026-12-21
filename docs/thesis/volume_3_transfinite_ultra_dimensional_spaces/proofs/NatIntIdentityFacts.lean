import Mathlib

/-!
# Natural, Integer, and Real Arithmetic Identities

Collects elementary non-circular `ℕ`, `ℤ`, and `ℝ` identities and order bounds:
addition-subtraction cancellation, parity and halving of `2 * n`, modular annihilation
of multiples, linear index translation `i + 2 * (n - i) = 2 * n - i`, additive shift
monotonicity, `p + (1 - p) = 1`, and positivity of powers and products on `ℝ`.
-/

theorem nat_add_sub_cancel_left (a b : ℕ) :
    (a + b) - a = b :=
  Nat.add_sub_cancel_left a b

theorem nat_sub_add_cancel_of_le (a b : ℕ) (h : a ≤ b) :
    (b - a) + a = b :=
  Nat.sub_add_cancel h

theorem nat_add_sub_of_le (a b : ℕ) (h : a ≤ b) :
    a + (b - a) = b :=
  Nat.add_sub_of_le h

theorem nat_double_mod_two (p : ℕ) :
    (2 * p) % 2 = 0 :=
  Nat.mul_mod_right 2 p

theorem nat_double_div_two (n : ℕ) :
    (2 * n) / 2 = n :=
  Nat.mul_div_right n (by decide : 0 < 2)

theorem nat_mul_mod_right (m k : ℕ) :
    (m * k) % m = 0 :=
  Nat.mul_mod_right m k

theorem nat_linear_index_reflection (n i : ℕ) (h : i ≤ n) :
    i + 2 * (n - i) = 2 * n - i := by
  omega

theorem int_add_sub_cancel (a b : ℤ) :
    (a + b) - b = a := by
  ring

theorem int_double_sub_self (p : ℤ) :
    2 * p - p = p := by
  ring

theorem int_neg_involutive (i : ℤ) :
    -(-i) = i :=
  neg_neg i

theorem int_add_le_add_right (w1 w2 k : ℤ) (h : w1 ≤ w2) :
    w1 + k ≤ w2 + k := by
  omega

theorem real_complement_sum_one (p : ℝ) :
    p + (1 - p) = 1 := by
  ring

theorem real_pow_pos (q : ℝ) (k : ℕ) (hq : 0 < q) :
    0 < q ^ k :=
  pow_pos hq k

theorem real_mul_pos (a b : ℝ) (ha : 0 < a) (hb : 0 < b) :
    0 < a * b :=
  mul_pos ha hb

#print axioms nat_add_sub_cancel_left
#print axioms nat_sub_add_cancel_of_le
#print axioms nat_add_sub_of_le
#print axioms nat_double_mod_two
#print axioms nat_double_div_two
#print axioms nat_mul_mod_right
#print axioms nat_linear_index_reflection
#print axioms int_add_sub_cancel
#print axioms int_double_sub_self
#print axioms int_neg_involutive
#print axioms int_add_le_add_right
#print axioms real_complement_sum_one
#print axioms real_pow_pos
#print axioms real_mul_pos

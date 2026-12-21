import Mathlib

/-!
# Integer Pair Weight Gap `(0, k - 1)` and Strict Difference Positivity
-/

def zero_and_pred_pair (k : ℕ) : ℤ × ℤ := (0, (k : ℤ) - 1)

theorem int_sub_pos_of_lt (w1 w2 : ℤ) (h : w1 < w2) :
    0 < w2 - w1 := by
  linarith

theorem zero_and_pred_pair_at_two_gap :
    (zero_and_pred_pair 2).2 - (zero_and_pred_pair 2).1 = 1 := by
  unfold zero_and_pred_pair
  rfl

#print axioms int_sub_pos_of_lt
#print axioms zero_and_pred_pair_at_two_gap

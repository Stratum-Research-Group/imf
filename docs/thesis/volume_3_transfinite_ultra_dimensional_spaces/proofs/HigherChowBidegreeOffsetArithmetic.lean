import Mathlib

/-!
# Bidegree Linear Offset `2 * q - p` Sign, Diagonal Cancellation, and Even Halving
-/

def bidegree_offset (p q : ℤ) : ℤ := 2 * q - p

theorem bidegree_offset_at_double_zero (q : ℤ) :
    bidegree_offset (2 * q) q = 0 := by
  unfold bidegree_offset
  ring

theorem bidegree_offset_two_one_zero :
    bidegree_offset 2 1 = 0 := by
  unfold bidegree_offset
  rfl

theorem bidegree_offset_neg_of_gt_double (p q : ℤ) (h_gt : 2 * q < p) :
    bidegree_offset p q < 0 := by
  unfold bidegree_offset
  linarith

theorem bidegree_double_sub_eq (p q : ℤ) :
    (p - q) - q = p - 2 * q := by
  ring

theorem nat_half_of_double (n : ℕ) :
    (2 * n) / 2 = n :=
  Nat.mul_div_right n (by decide : 0 < 2)

#print axioms bidegree_offset_at_double_zero
#print axioms bidegree_offset_two_one_zero
#print axioms bidegree_offset_neg_of_gt_double
#print axioms bidegree_double_sub_eq
#print axioms nat_half_of_double

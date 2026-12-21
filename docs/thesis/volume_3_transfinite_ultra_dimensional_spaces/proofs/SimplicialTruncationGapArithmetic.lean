import Mathlib

/-!
# Integer Truncation Gap `q - p` and Linear Offset `2 * q - p` Arithmetic
-/

def truncation_gap (p q : ℤ) : ℤ := q - p

def linear_double_offset (p q : ℤ) : ℤ := 2 * q - p

theorem truncation_gap_nonneg (p q : ℤ) (h : p ≤ q) :
    0 ≤ truncation_gap p q := by
  unfold truncation_gap
  omega

theorem truncation_gap_diag_zero (q : ℤ) :
    truncation_gap q q = 0 := by
  unfold truncation_gap
  ring

theorem truncation_gap_shift_invariant (p q : ℤ) :
    truncation_gap (p + 1) (q + 1) = truncation_gap p q := by
  unfold truncation_gap
  ring

theorem linear_double_offset_diag (q : ℤ) :
    linear_double_offset q q = q := by
  unfold linear_double_offset
  ring

theorem linear_double_offset_at_double (q : ℤ) :
    linear_double_offset (2 * q) q = 0 := by
  unfold linear_double_offset
  ring

theorem int_mul_nonneg_of_nonneg (m k : ℤ) (hm : 0 ≤ m) (hk : 0 ≤ k) :
    0 ≤ m * k :=
  mul_nonneg hm hk

#print axioms truncation_gap_nonneg
#print axioms truncation_gap_diag_zero
#print axioms truncation_gap_shift_invariant
#print axioms linear_double_offset_diag
#print axioms linear_double_offset_at_double
#print axioms int_mul_nonneg_of_nonneg

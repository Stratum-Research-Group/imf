import Mathlib

/-!
# Small Catalan Numbers (`C₀`..`C₄`), Odd-Index Zeroing, and `x² ≤ 1 → 0 ≤ 1 - x²`
-/

def catalan_num (k : ℕ) : ℕ :=
  Nat.choose (2 * k) k / (k + 1)

def even_indexed_catalan (m : ℕ) : ℕ :=
  if m % 2 = 0 then catalan_num (m / 2) else 0

theorem catalan_num_zero : catalan_num 0 = 1 := by decide
theorem catalan_num_one : catalan_num 1 = 1 := by decide
theorem catalan_num_two : catalan_num 2 = 2 := by decide
theorem catalan_num_three : catalan_num 3 = 5 := by decide
theorem catalan_num_four : catalan_num 4 = 14 := by decide

theorem even_indexed_catalan_odd_zero (k : ℕ) :
    even_indexed_catalan (2 * k + 1) = 0 := by
  unfold even_indexed_catalan
  have h_odd : (2 * k + 1) % 2 ≠ 0 := by omega
  exact if_neg h_odd

theorem one_sub_sq_nonneg_of_sq_le_one (x : ℝ) (hx : x ^ 2 ≤ 1) :
    0 ≤ 1 - x ^ 2 := by
  linarith

theorem catalan_num_two_convolution :
    catalan_num 2 = catalan_num 0 * catalan_num 1 + catalan_num 1 * catalan_num 0 := by
  decide

#print axioms catalan_num_zero
#print axioms catalan_num_one
#print axioms catalan_num_two
#print axioms catalan_num_three
#print axioms catalan_num_four
#print axioms even_indexed_catalan_odd_zero
#print axioms one_sub_sq_nonneg_of_sq_le_one
#print axioms catalan_num_two_convolution

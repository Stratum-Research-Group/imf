import Mathlib

/-!
# Sign Distinction (`1 ≠ -1` on `ℤ`) and Predecessor Lower Bound (`2 ≤ k → 1 ≤ k - 1`)
-/

theorem one_ne_neg_one_of_eq (d1 d2 : ℤ) (h1 : d1 = 1) (h2 : d2 = -1) :
    d1 ≠ d2 := by
  rw [h1, h2]
  decide

theorem pred_ge_one_of_ge_two (k : ℕ) (hk : 2 ≤ k) :
    1 ≤ k - 1 := by
  omega

#print axioms one_ne_neg_one_of_eq
#print axioms pred_ge_one_of_ge_two

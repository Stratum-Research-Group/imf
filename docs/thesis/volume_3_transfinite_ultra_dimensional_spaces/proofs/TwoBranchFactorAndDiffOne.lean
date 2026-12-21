import Mathlib

/-!
# Boolean Two-Branch Factor (`if b then 1 else 2`), Product Lower Bound, and Difference `2 - 1 = 1`
-/

def two_branch_factor (b : Bool) : ℕ :=
  if b then 1 else 2

theorem two_branch_factor_ge_one (b : Bool) :
    1 ≤ two_branch_factor b := by
  unfold two_branch_factor
  cases b <;> decide

theorem two_branch_factor_true_eq_one :
    two_branch_factor true = 1 :=
  rfl

theorem nat_mul_ge_one_of_ge_one (c1 c2 : ℕ) (h1 : 1 ≤ c1) (h2 : 1 ≤ c2) :
    1 ≤ c1 * c2 := by
  nlinarith

theorem diff_eq_one_of_eq_two_sub_one (a b : ℕ) (h : a - b = 2 - 1) :
    a - b = 1 := by
  rw [h]

#print axioms two_branch_factor_ge_one
#print axioms two_branch_factor_true_eq_one
#print axioms nat_mul_ge_one_of_ge_one
#print axioms diff_eq_one_of_eq_two_sub_one

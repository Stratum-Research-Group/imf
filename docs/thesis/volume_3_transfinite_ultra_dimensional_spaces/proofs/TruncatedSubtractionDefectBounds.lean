import Mathlib

/-!
# Conditional Defect Function `if r ≤ c then 0 else r - c` Zero and Positivity Conditions
-/

def clamped_deficit (r count : ℕ) : ℕ :=
  if r ≤ count then 0 else r - count

theorem succ_ge_two_of_ge_one (r : ℕ) (hr : 1 ≤ r) :
    2 ≤ r + 1 := by
  omega

theorem clamped_deficit_eq_zero_of_eq (r count : ℕ) (heq : count = r) :
    clamped_deficit r count = 0 := by
  unfold clamped_deficit
  rw [heq, if_pos (le_refl r)]

theorem clamped_deficit_pos_of_lt (r count : ℕ) (hlt : count < r) :
    0 < clamped_deficit r count := by
  unfold clamped_deficit
  rw [if_neg (not_le_of_gt hlt)]
  omega

theorem add_one_sub_one_nat (r : ℕ) :
    (r + 1) - 1 = r :=
  Nat.add_sub_cancel_right r 1

#print axioms succ_ge_two_of_ge_one
#print axioms clamped_deficit_eq_zero_of_eq
#print axioms clamped_deficit_pos_of_lt
#print axioms add_one_sub_one_nat

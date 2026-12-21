import Mathlib

/-!
# Integer Unit Sign (`±1`) Square, Absolute Value, and `264 % 11 = 0`
-/

def is_unit_sign (d : ℤ) : Prop :=
  d = 1 ∨ d = -1

theorem unit_sign_sq_one (d : ℤ) (h : is_unit_sign d) :
    d * d = 1 := by
  rcases h with rfl | rfl <;> rfl

theorem unit_sign_abs_one (d : ℤ) (h : is_unit_sign d) :
    |d| = 1 := by
  rcases h with rfl | rfl <;> rfl

theorem neg_one_mul_self (s : ℤ) (h : s = -1) :
    s * s = 1 := by
  rw [h]
  rfl

theorem pos_of_ge_twenty_four (e : ℕ) (h : 24 ≤ e) :
    0 < e := by
  omega

theorem two_sixty_four_mod_eleven_zero :
    264 % 11 = 0 :=
  rfl

#print axioms unit_sign_sq_one
#print axioms unit_sign_abs_one
#print axioms neg_one_mul_self
#print axioms pos_of_ge_twenty_four
#print axioms two_sixty_four_mod_eleven_zero

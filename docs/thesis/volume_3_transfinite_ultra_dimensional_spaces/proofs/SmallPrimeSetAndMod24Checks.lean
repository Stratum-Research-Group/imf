import Mathlib

/-!
# Finite Set `{2, 3, 5, 7}` Membership Bounds, Primality of `5`, and Divisors of `24`
-/

theorem eleven_add_four_eq_fifteen :
    11 + 4 = 15 :=
  rfl

theorem sixteen_lt_seventeen :
    16 < 17 := by
  decide

theorem mem_two_three_five_seven_le_seven (p : ℕ)
    (h : p = 2 ∨ p = 3 ∨ p = 5 ∨ p = 7) :
    p ≤ 7 := by
  rcases h with rfl | rfl | rfl | rfl <;> omega

theorem eleven_not_in_two_three_five_seven :
    ¬ (11 = 2 ∨ 11 = 3 ∨ 11 = 5 ∨ 11 = 7) := by
  decide

theorem thirteen_not_in_two_three_five_seven :
    ¬ (13 = 2 ∨ 13 = 3 ∨ 13 = 5 ∨ 13 = 7) := by
  decide

theorem five_is_prime :
    Nat.Prime 5 := by
  decide

theorem twenty_four_divisible_by_twelve_eight_six :
    24 % 12 = 0 ∧ 24 % 8 = 0 ∧ 24 % 6 = 0 := by
  decide

#print axioms eleven_add_four_eq_fifteen
#print axioms sixteen_lt_seventeen
#print axioms mem_two_three_five_seven_le_seven
#print axioms eleven_not_in_two_three_five_seven
#print axioms thirteen_not_in_two_three_five_seven
#print axioms five_is_prime
#print axioms twenty_four_divisible_by_twelve_eight_six

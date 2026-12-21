import Mathlib

/-!
# Natural Modulo-8 Shift Periodicity (`+ 8`, `+ 16`) and Residue Upper Bound
-/

theorem add_eight_mod_eight (n : ℕ) :
    (n + 8) % 8 = n % 8 :=
  Nat.add_mod_right n 8

theorem mod_eight_lt_eight (n : ℕ) :
    n % 8 < 8 :=
  Nat.mod_lt n (by decide : 0 < 8)

theorem add_sixteen_mod_eight (n : ℕ) :
    (n + 16) % 8 = n % 8 := by
  have h16 : 16 = 8 + 8 := rfl
  rw [h16, ← Nat.add_assoc, Nat.add_mod_right (n + 8) 8, Nat.add_mod_right n 8]

theorem int_cast_ge_two_of_ge_two (n : ℕ) (h : 2 ≤ n) :
    (2 : ℤ) ≤ (n : ℤ) := by
  omega

#print axioms add_eight_mod_eight
#print axioms mod_eight_lt_eight
#print axioms add_sixteen_mod_eight
#print axioms int_cast_ge_two_of_ge_two

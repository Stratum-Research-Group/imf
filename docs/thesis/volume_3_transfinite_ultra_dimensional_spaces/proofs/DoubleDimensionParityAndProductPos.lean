import Mathlib

/-!
# Double-Dimension Inequalities (`h = 2 * k → k ≤ h`, `h % 2 = 0`) and Positive Product on `ℕ`
-/

theorem sum_eq_two_mul_of_eq (v vp h k : ℕ) (hsum : v + vp = h) (hdbl : h = 2 * k) :
    v + vp = 2 * k := by
  rw [hsum, hdbl]

theorem le_of_eq_two_mul (h k : ℕ) (hdbl : h = 2 * k) :
    k ≤ h := by
  rw [hdbl]
  exact Nat.le_mul_of_pos_left k (by decide : 0 < 2)

theorem prod_ge_one_of_ge_one (d m : ℕ) (hd : 1 ≤ d) (hm : 1 ≤ m) :
    1 ≤ d * m := by
  nlinarith

theorem mod_two_zero_of_eq_two_mul (h k : ℕ) (hdbl : h = 2 * k) :
    h % 2 = 0 := by
  rw [hdbl]
  exact Nat.mul_mod_right 2 k

#print axioms sum_eq_two_mul_of_eq
#print axioms le_of_eq_two_mul
#print axioms prod_ge_one_of_ge_one
#print axioms mod_two_zero_of_eq_two_mul

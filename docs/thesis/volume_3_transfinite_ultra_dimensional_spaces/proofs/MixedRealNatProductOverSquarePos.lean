import Mathlib

/-!
# Mixed Real-Natural Product Over Square Positivity and Mod-2 Congruence
-/

theorem mixed_real_nat_over_sq_pos (a b : ℝ) (m t : ℕ)
    (ha : 0 < a) (hb : 0 < b) (hm : 1 ≤ m) (ht : 1 ≤ t) :
    0 < (a * b * (m : ℝ)) / ((t : ℝ) ^ 2) := by
  have hm_r : (0 : ℝ) < (m : ℝ) := Nat.cast_pos.mpr (by omega)
  have ht_r : (0 : ℝ) < (t : ℝ) := Nat.cast_pos.mpr (by omega)
  exact div_pos (mul_pos (mul_pos ha hb) hm_r) (sq_pos_of_pos ht_r)

theorem mod_two_eq_of_eq (r1 r2 : ℕ) (h : r1 = r2) :
    r1 % 2 = r2 % 2 := by
  rw [h]

#print axioms mixed_real_nat_over_sq_pos
#print axioms mod_two_eq_of_eq

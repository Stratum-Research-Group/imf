import Mathlib

/-!
# Scalar Contraction Step Bound and Natural Index Inequalities
-/

namespace IMF.AETHER

/-- Scalar contraction step: if `|x'| ≤ ρ * |x|` with `0 ≤ ρ ≤ 1`, then `|x'| ≤ |x|`. -/
theorem scalar_contraction_step_bound (ρ x x' : ℝ) (_hρ0 : 0 ≤ ρ) (hρ1 : ρ ≤ 1)
    (hstep : |x'| ≤ ρ * |x|) :
    |x'| ≤ |x| := by
  have hx : 0 ≤ |x| := abs_nonneg x
  calc
    |x'| ≤ ρ * |x| := hstep
    _ ≤ 1 * |x| := mul_le_mul_of_nonneg_right hρ1 hx
    _ = |x| := one_mul _

theorem nat_add_mul_two_ge_1 (n : Nat) : (n + 1) * 2 ≥ n * 2 :=
  Nat.mul_le_mul_right 2 (Nat.le_add_right n 1)

theorem nat_lt_pow2_le_pred_2 (k : Nat) (h : k < 4) : k ≤ 3 :=
  Nat.le_pred_of_lt h

theorem nat_add_mul_two_ge_2 (n : Nat) : (n + 2) * 2 ≥ n * 2 :=
  Nat.mul_le_mul_right 2 (Nat.le_add_right n 2)

theorem nat_lt_pow2_le_pred_3 (k : Nat) (h : k < 8) : k ≤ 7 :=
  Nat.le_pred_of_lt h

theorem nat_add_mul_two_ge_3 (n : Nat) : (n + 3) * 2 ≥ n * 2 :=
  Nat.mul_le_mul_right 2 (Nat.le_add_right n 3)

theorem nat_lt_pow2_le_pred_4 (k : Nat) (h : k < 16) : k ≤ 15 :=
  Nat.le_pred_of_lt h

theorem nat_add_mul_two_ge_4 (n : Nat) : (n + 4) * 2 ≥ n * 2 :=
  Nat.mul_le_mul_right 2 (Nat.le_add_right n 4)

theorem nat_lt_pow2_le_pred_5 (k : Nat) (h : k < 32) : k ≤ 31 :=
  Nat.le_pred_of_lt h

theorem nat_add_mul_two_ge_5 (n : Nat) : (n + 5) * 2 ≥ n * 2 :=
  Nat.mul_le_mul_right 2 (Nat.le_add_right n 5)

theorem nat_lt_pow2_le_pred_6 (k : Nat) (h : k < 64) : k ≤ 63 :=
  Nat.le_pred_of_lt h

theorem nat_add_mul_two_ge_6 (n : Nat) : (n + 6) * 2 ≥ n * 2 :=
  Nat.mul_le_mul_right 2 (Nat.le_add_right n 6)

theorem nat_lt_pow2_le_pred_7 (k : Nat) (h : k < 128) : k ≤ 127 :=
  Nat.le_pred_of_lt h

theorem nat_add_mul_two_ge_7 (n : Nat) : (n + 7) * 2 ≥ n * 2 :=
  Nat.mul_le_mul_right 2 (Nat.le_add_right n 7)

theorem nat_lt_pow2_le_pred_8 (k : Nat) (h : k < 256) : k ≤ 255 :=
  Nat.le_pred_of_lt h

theorem nat_add_mul_two_ge_8 (n : Nat) : (n + 8) * 2 ≥ n * 2 :=
  Nat.mul_le_mul_right 2 (Nat.le_add_right n 8)

theorem nat_add_mul_two_ge_9 (n : Nat) : (n + 9) * 2 ≥ n * 2 :=
  Nat.mul_le_mul_right 2 (Nat.le_add_right n 9)

theorem nat_add_mul_two_ge_10 (n : Nat) : (n + 10) * 2 ≥ n * 2 :=
  Nat.mul_le_mul_right 2 (Nat.le_add_right n 10)

#print axioms scalar_contraction_step_bound

end IMF.AETHER

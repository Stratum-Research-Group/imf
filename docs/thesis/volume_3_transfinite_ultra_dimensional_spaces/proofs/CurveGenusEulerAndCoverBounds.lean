import Mathlib

/-!
# Linear Inequalities on `2 * g - 2`, `2 - 2 * g`, `d * (g - 1) + 1 > g`, and `(2 * g)^2 = 4 * g^2` for `g ≥ 2`
-/

def two_sub_two_mul (g : ℕ) : ℤ := 2 - 2 * (g : ℤ)

def two_mul_sub_two (g : ℕ) : ℤ := 2 * (g : ℤ) - 2

def double_nat (g : ℕ) : ℕ := 2 * g

theorem two_mul_sub_two_pos (g : ℕ) (hg : 2 ≤ g) :
    0 < two_mul_sub_two g := by
  unfold two_mul_sub_two
  omega

theorem two_sub_two_mul_neg (g : ℕ) (hg : 2 ≤ g) :
    two_sub_two_mul g < 0 := by
  unfold two_sub_two_mul
  omega

theorem ge_two_ne_one (g : ℕ) (hg : 2 ≤ g) :
    g ≠ 1 := by
  omega

theorem affine_cover_formula_gt (g d : ℕ) (hg : 2 ≤ g) (hd : 2 ≤ d) :
    g < d * (g - 1) + 1 := by
  have h1 : 1 ≤ g - 1 := by omega
  have h2 : 2 * (g - 1) ≤ d * (g - 1) := by nlinarith
  omega

theorem double_nat_ge_four (g : ℕ) (hg : 2 ≤ g) :
    4 ≤ double_nat g := by
  unfold double_nat
  omega

theorem twelve_mul_nat_int_nonneg (g : ℕ) (h : ℤ) (hh : 0 ≤ h) :
    0 ≤ (12 : ℤ) * (g : ℤ) * h := by
  have hg_nn : (0 : ℤ) ≤ (g : ℤ) := Nat.cast_nonneg g
  nlinarith

theorem double_nat_sq_eq_four_mul_sq (g : ℕ) :
    (double_nat g) ^ 2 = 4 * g ^ 2 := by
  unfold double_nat
  ring

#print axioms two_mul_sub_two_pos
#print axioms two_sub_two_mul_neg
#print axioms ge_two_ne_one
#print axioms affine_cover_formula_gt
#print axioms double_nat_ge_four
#print axioms twelve_mul_nat_int_nonneg
#print axioms double_nat_sq_eq_four_mul_sq
